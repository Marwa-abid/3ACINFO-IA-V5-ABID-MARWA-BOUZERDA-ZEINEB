"""Agent LangChain : RAG + budget (outils locaux) + offres/voyages/réservations (outils MCP)."""
import json
import logging
import os
import re
import sys
import traceback
import unicodedata
from collections import Counter
from contextlib import asynccontextmanager
from datetime import date

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import StructuredTool
from langchain_mcp_adapters.tools import load_mcp_tools
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import ROOT, settings
from app.errors import BusinessError
from app.models import AgentLog, Itinerary, Message, Offer, PendingAction, Preference, User
from app.services import budget, catalog, images, itineraries, prompts, rag, reservations

logger = logging.getLogger(__name__)

WRITE_MCP = "gerer_reservation"
MAX_TURNS = 8
YES = {"oui", "yes", "ok", "je confirme", "confirme", "d'accord", "نعم", "أجل",
       "واخا", "iyyeh", "iyeh", "wakha"}
NO = {"non", "no", "annule la demande", "لا", "كلا", "la"}
LANGUAGE_LABELS = {
    "fr": "Français",
    "en": "English",
    "ar": "العربية الفصحى",
    "darija_ar": "الدارجة المغربية (alphabet arabe)",
    "darija_latin": "Darija marocaine (latin/Arabizi)",
}
_DARIJA_LATIN = {"bghit", "bghina", "bghiti", "wach", "chno", "shno", "daba", "bzaaf", "bzaf",
                 "dyal", "3afak", "3lach", "fin", "mzyan", "khoya", "labas", "ghadi", "kifach", "machi"}
_DARIJA_ARABIC = {"بغيت", "بغينا", "واش", "شنو", "بزاف", "ديال", "عفاك", "دابا", "علاش", "كيفاش"}
_FRENCH_WORDS = {"bonjour", "je", "veux", "voyage", "sejour", "budget", "propose", "merci", "avec",
                 "pour", "reserver", "itineraire", "oui", "non"}
_ENGLISH_WORDS = {"hello", "i", "want", "trip", "travel", "budget", "suggest", "please", "with",
                  "for", "book", "itinerary", "yes", "no"}
_CONFIRMATION_REQUEST = re.compile(
    r"(?is)(?:\b(?:oui|yes)\s*/\s*(?:non|no)\b"
    r"|\b(?:répondez|réponds|répondre|dites|dis|answer|reply)\b.{0,60}\b(?:oui|non|yes|no)\b"
    r"|\b(?:souhaitez-vous|voudriez-vous|voulez-vous|would you like|do you want)\b.{0,120}"
    r"\b(?:réserv\w*|book\w*|confirm\w*|procéd\w*|annul\w*|modifi\w*)\b)"
)
_NEW_TRIP_REQUEST = re.compile(
    r"\b(?:organis\w*|planifi\w*|prepar\w*|propos\w*|cre\w*|construis\w*|build|plan)\b"
    r".{0,100}\b(?:voyage|sejour|itineraire|trip|travel)\b"
)
_EXISTING_TRIP_REQUEST = re.compile(
    r"\b(?:mon|ma|mes|notre|nos|cet|cette|ancien|ancienne|precedent|precedente|dernier|derniere)\b"
    r".{0,60}\b(?:itineraire|programme|voyage|sejour)\w*\b"
    r"|\b(?:consult\w*|affich\w*|montr\w*|modifi\w*|ajout\w*|chang\w*|alleg\w*|prolong\w*|reprend\w*|continu\w*)"
    r"\b.{0,80}\b(?:itineraire|programme|voyage|sejour|journee|etape)\w*\b"
)
_ECONOMICAL_REQUEST = re.compile(
    r"\b(?:petit budget|budget reduit|budget limite|econom\w*|pas cher|abordable|moins cher|low cost)\b"
)
_SAVE_ITINERARY_REQUEST = re.compile(
    r"\b(?:enregistr\w*|sauvegard\w*|save|store)\b.{0,60}\b(?:itineraire|programme|voyage|sejour|trip|plan)\w*\b"
)
_RESERVATION_REQUESTS = {
    "creer": re.compile(r"\b(?:reserver|reserve|book)\b|\b(?:faire|creer)\b.{0,30}\b(?:reservation|booking)\b"),
    "modifier": re.compile(r"\b(?:modifi\w*|chang\w*|updat\w*|modify\w*)\b"),
    "annuler": re.compile(r"\b(?:annuler|annule|annulons|cancel)\b"),
}
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(api[_-]?key|access[_-]?token|refresh[_-]?token|password|passwd|secret)\b"
    r"(\s*[:=]\s*)(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)"
)
_URL_PASSWORD = re.compile(r"(?i)(://[^:/\s]+:)[^@/\s]+(@)")
_BEARER_TOKEN = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_GOOGLE_API_KEY = re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")
_JWT = re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b")
_QUERY_SECRET = re.compile(r"(?i)([?&](?:key|api_key|token|access_token)=)[^&\s]+")


class MCPConnectionError(Exception):
    """Échec de démarrage ou d'initialisation du client MCP."""


def _redact_diagnostic(text: str) -> str:
    for secret in (settings.google_api_key, settings.jwt_secret, settings.database_url):
        if secret:
            text = text.replace(secret, "[REDACTED]")
    text = _URL_PASSWORD.sub(r"\1[REDACTED]\2", text)
    text = _BEARER_TOKEN.sub("Bearer [REDACTED]", text)
    text = _GOOGLE_API_KEY.sub("[REDACTED]", text)
    text = _JWT.sub("[REDACTED]", text)
    text = _QUERY_SECRET.sub(r"\1[REDACTED]", text)
    return _SECRET_ASSIGNMENT.sub(r"\1\2[REDACTED]", text)


def _log_exception(context: str, exc: Exception) -> None:
    """Trace complète, y compris les enfants d'une ExceptionGroup, après masquage des secrets."""
    detail = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    logger.error("%s\n%s", context, _redact_diagnostic(detail))


def _is_new_trip_request(text: str) -> bool:
    return bool(_NEW_TRIP_REQUEST.search(catalog.fold(text)))


def _references_existing_trip(text: str) -> bool:
    return bool(_EXISTING_TRIP_REQUEST.search(catalog.fold(text)))


def detect_language(text: str) -> str | None:
    """Détection légère pour les consignes et messages fixes ; Gemini produit le texte libre."""
    folded = catalog.fold(text)
    if re.search(r"\b(?:darija|derija)\b|الدارجة", text, re.IGNORECASE):
        return "darija_ar" if re.search(r"[\u0600-\u06ff]", text) else "darija_latin"
    if re.search(r"\b(?:english|anglais)\b", folded):
        return "en"
    if re.search(r"\b(?:francais|french)\b", folded):
        return "fr"
    if re.search(r"\b(?:arabe|arabic)\b|العربية", text, re.IGNORECASE):
        return "ar"
    if re.search(r"[\u0600-\u06ff]", text):
        words = set(re.findall(r"[\u0600-\u06ff]+", text))
        return "darija_ar" if words & _DARIJA_ARABIC else "ar"
    words = set(re.findall(r"[a-z0-9]+", folded))
    if words & _DARIJA_LATIN:
        return "darija_latin"
    french_score, english_score = len(words & _FRENCH_WORDS), len(words & _ENGLISH_WORDS)
    if french_score >= 2 and french_score > english_score:
        return "fr"
    if english_score >= 2 and english_score > french_score:
        return "en"
    return None


def conversation_language(text: str, history: list | None = None) -> str:
    detected = detect_language(text)
    if detected:
        return detected
    for message in reversed(history or []):
        if message.role == "user":
            detected = detect_language(message.content)
            if detected:
                return detected
    return "fr"


def confirmation_message(language: str, summary: str) -> str:
    templates = {
        "fr": f"À confirmer (oui / non) : {summary}",
        "en": f"Awaiting your confirmation (yes / no): {summary}",
        "ar": f"بانتظار تأكيدك (نعم / لا): {summary}",
        "darija_ar": f"خاصنا التأكيد ديالك (نعم / لا): {summary}",
        "darija_latin": f"Khasna ta2kid dyalek (iyyeh / la): {summary}",
    }
    return templates.get(language, templates["fr"])


def rejection_message(language: str) -> str:
    return {
        "fr": "D'accord, rien n'a été modifié.",
        "en": "Understood. Nothing was changed.",
        "ar": "حسناً، لم يتم إجراء أي تغيير.",
        "darija_ar": "واخا، ما تبدل والو.",
        "darija_latin": "Wakha, ma tbeddel walo.",
    }.get(language, "D'accord, rien n'a été modifié.")


def language_for_conversation(db: Session, conversation_id: int) -> str:
    rows = list(db.scalars(
        select(Message).where(Message.conversation_id == conversation_id)
        .order_by(Message.id.desc()).limit(12)
    ))
    return conversation_language("", list(reversed(rows)))


_LLM_CACHE: dict[tuple[str, str], object] = {}


def get_llm():
    if not settings.google_api_key:
        raise BusinessError(
            "ia_non_configuree",
            "Ajoutez GOOGLE_API_KEY dans le fichier .env.",
            503
        )

    key = (settings.gemini_model, settings.google_api_key)
    cached = _LLM_CACHE.get(key)
    if cached is not None:
        return cached

    from langchain_google_genai import ChatGoogleGenerativeAI

    llm = ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        max_retries=1,
        timeout=45,
        temperature=0.2
    )
    _LLM_CACHE[key] = llm
    return llm

@asynccontextmanager
async def mcp_tools(user_id: int):
    """Client MCP : démarre le serveur pour l'utilisateur de la session et découvre ses outils."""
    env = {**os.environ, "MARZEI_USER_ID": str(user_id), "DATABASE_URL": settings.database_url,
           "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8"}
    params = StdioServerParameters(command=sys.executable, args=["-m", "mcp_server.server"], env=env, cwd=str(ROOT))
    initializing = True
    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = {t.name: t for t in await load_mcp_tools(session)}
                initializing = False
                yield tools
    except MCPConnectionError:
        raise
    except Exception as exc:
        if initializing:
            raise MCPConnectionError("Échec du démarrage ou de l'initialisation MCP.") from exc
        raise


def _as_text(result) -> str:
    """Les outils MCP renvoient des blocs {type: text} : on en extrait le texte."""
    if isinstance(result, list):
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in result)
    return result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, default=str)


class Run:
    def __init__(self, db: Session, user: User, conversation_id: int,
                 requested_reservation_operations: set[str] | None = None,
                 itinerary_save_requested: bool = False, language: str = "fr"):
        self.db, self.user, self.conversation_id = db, user, conversation_id
        self.sources: dict[str, dict] = {}
        self.budget_calculations: list[dict] = []
        self.searched_offers: dict[str, dict] = {}
        self.images: list[dict] = []
        self.calls: list[dict] = []
        self.pending: PendingAction | None = None
        self.requested_reservation_operations = requested_reservation_operations or set()
        self.itinerary_save_requested = itinerary_save_requested
        self.language = language

    def log(self, tool: str, args: dict, result: str, ok: bool):
        logger.info(f"Agent call: {tool} with args {args}")
        self.calls.append({"outil": tool, "arguments": args, "succes": ok, "resultat": result[:1500]})
        self.db.add(AgentLog(user_id=self.user.id, tool=tool, arguments=args, result=result[:4000], success=ok))
        self.db.commit()

    def propose(self, tool: str, args: dict, summary: str) -> str:
        if self.pending:
            return json.dumps({"ok": False, "message": "Une action attend déjà confirmation. Une seule à la fois."},
                              ensure_ascii=False)
        self.pending = PendingAction(user_id=self.user.id, conversation_id=self.conversation_id, tool=tool,
                                     arguments=args, summary=summary)
        self.db.add(self.pending)
        self.db.commit()
        return json.dumps({"ok": True, "statut": "EN ATTENTE DE CONFIRMATION, rien n'est encore fait",
                           "resume": summary}, ensure_ascii=False)

    def summarize(self, args: dict) -> str:
        """Résumé montré avant confirmation, calculé par le serveur (frais et montants réels de la base)."""
        operation, ref = args.get("operation"), args.get("reservation")
        details = ", ".join(f"{k} = {v}" for k, v in args.items() if v is not None)
        labels = {
            "en": {"creer": "create", "modifier": "modify", "annuler": "cancel"},
            "ar": {"creer": "إنشاء", "modifier": "تعديل", "annuler": "إلغاء"},
            "darija_ar": {"creer": "إنشاء", "modifier": "تعديل", "annuler": "إلغاء"},
            "darija_latin": {"creer": "ncrea", "modifier": "nbeddel", "annuler": "nlgui"},
        }
        if self.language == "fr":
            text = f"Réservation simulée : {details}"
        else:
            action = labels.get(self.language, labels["en"]).get(operation, operation)
            text = f"Reservation action ({action}): {details}"
        if operation in ("annuler", "modifier"):
            r = reservations.get_reservation(self.db, self.user, ref or "")
            if operation == "annuler":
                fees = reservations.cancellation_quote(self.db, r)["frais_mad"]
                text += (f". Frais d'annulation : {fees:.0f} MAD" if self.language == "fr"
                         else f". Cancellation fee: {fees:.0f} MAD")
        elif operation == "creer" and args.get("offre"):
            offer = self.db.scalar(select(Offer).where(Offer.reference == str(args["offre"]).upper()))
            if not offer:
                raise BusinessError("introuvable", f"Offre {args['offre']} introuvable.", 404)
            start = date.fromisoformat(str(args.get("date_debut")))
            end = date.fromisoformat(str(args.get("date_fin")))
            catalog.check_dates(start, end)
            total = catalog.price_for(offer, int(args.get("voyageurs") or 1),
                                      start, end)
            text += (f". {offer.name}, montant : {total:.0f} MAD" if self.language == "fr"
                     else f". {offer.name}, amount: {total:.0f} MAD")
        return text

    # --- outils locaux ---
    def rechercher_documents(self, requete: str, destination: str | None = None) -> str:
        """Cherche dans les guides et conditions (lieux, visites, annulation, formalités, bagages)."""
        hits = rag.search(requete, destination)
        out = []
        for h in hits:
            label = rag.source_label(h)
            self.sources[label] = {"source": label, "document": h["document"], "page": h["page"],
                                   "section": h["section"], "date_maj": h["date_maj"], "origine": h["source"],
                                   "extrait": h["text"][:300]}
            out.append({"source": label, "destination": h["destination"], "date_maj": h["date_maj"], "texte": h["text"]})
        return json.dumps({"donnees_documentaires": out}, ensure_ascii=False)

    def calculer_budget_voyage(self, offres: list[str], voyageurs: int, date_debut: date, date_fin: date,
                               budget_mad: float | None = None) -> str:
        """Total, coût par personne et écart au budget à partir des références d'offres."""
        unavailable = sorted({ref.upper() for ref in offres} - self.searched_offers.keys())
        if unavailable:
            raise BusinessError("offres_non_recherchees",
                                f"Recherchez d'abord ces offres dans le catalogue : {unavailable}.")
        result = budget.compute(self.db, offres, voyageurs, date_debut, date_fin, budget_mad)
        self.budget_calculations.append({
            "voyageurs": voyageurs, "date_debut": date_debut, "date_fin": date_fin, "result": result,
        })
        return json.dumps(result, ensure_ascii=False)

    def rechercher_images(self, destination: str, limit: int = 6) -> str:
        """Recherche des images réelles chez Unsplash ; les URL proviennent du service externe."""
        found = images.search(destination, limit)
        self.images.extend(found)
        return json.dumps({"destination": destination, "images": found}, ensure_ascii=False)

    def record_searched_offers(self, result: str) -> None:
        data = json.loads(result)
        if data.get("ok"):
            for offer in data.get("data", []):
                if offer.get("reference"):
                    self.searched_offers[offer["reference"].upper()] = offer

    def enregistrer_itineraire(self, destination: str, titre: str, start_date: date, end_date: date,
                               steps: list[itineraries.StepIn], travelers: int = 1,
                               budget: float | None = None, itineraire_id: int | None = None) -> str:
        """Enregistre un itinéraire jour par jour. Avec itineraire_id : remplacement, soumis à confirmation."""
        if not self.itinerary_save_requested:
            return json.dumps({
                "ok": False,
                "message": "Une proposition d'itinéraire ne l'enregistre pas. Demandez explicitement "
                           "son enregistrement pour créer une action à confirmer.",
            }, ensure_ascii=False)
        data = itineraries.ItineraryIn(destination=destination, titre=titre, start_date=start_date,
                                       end_date=end_date, travelers=travelers, budget=budget, steps=steps)
        known = self.known_sources()
        catalog_steps = []
        unknown = []
        for step in data.steps:
            match = re.fullmatch(r"Catalogue des offres\s*:\s*([A-Za-z0-9_-]+)", step.source, re.IGNORECASE)
            if match:
                reference = match.group(1).upper()
                offer = self.db.scalar(select(Offer).where(Offer.reference == reference, Offer.active.is_(True)))
                if offer:
                    catalog_steps.append((step, offer))
                    continue
            if step.source not in known:
                unknown.append(step.source)
        if unknown:
            return json.dumps({"ok": False, "message": "Sources inconnues : "
                               f"{unknown}. Utilise une source RAG déjà consultée ou "
                               "'Catalogue des offres : <référence>' pour une offre existante."},
                              ensure_ascii=False)
        if self.budget_calculations:
            actual_lines = Counter(
                (offer.reference, round(step.estimated_cost, 2)) for step, offer in catalog_steps
            )
            calculation = next((
                calculation for calculation in reversed(self.budget_calculations)
                if calculation["voyageurs"] == data.travelers
                and calculation["date_debut"] == data.start_date
                and calculation["date_fin"] == data.end_date
                and actual_lines == Counter(
                    (line["reference"], round(line["montant_mad"], 2))
                    for line in calculation["result"]["lignes"]
                )
            ), None)
            if not calculation:
                return json.dumps({
                    "ok": False,
                    "message": "Les étapes catalogue ne reprennent pas exactement toutes les offres "
                               "et leurs coûts calculés. Ajoute chaque référence calculée avec son coût exact.",
                }, ensure_ascii=False)
            total = calculation["result"]["total_mad"]
            steps_total = round(sum(step.estimated_cost for step in data.steps), 2)
            if steps_total != total:
                return json.dumps({
                    "ok": False,
                    "message": f"Le total des coûts des étapes ({steps_total:.2f} MAD) ne correspond pas "
                               f"au total calculé ({total:.2f} MAD).",
                }, ensure_ascii=False)
            if data.budget is None or round(data.budget, 2) != total:
                return json.dumps({
                    "ok": False,
                    "message": f"Le budget de l'itinéraire doit reprendre le total calculé "
                               f"({total:.2f} MAD).",
                }, ensure_ascii=False)
        elif catalog_steps:
            return json.dumps({
                "ok": False,
                "message": "Calcule d'abord le budget de ces offres avec calculer_budget_voyage, "
                           "puis reprends toutes les références et leurs coûts exacts dans les étapes.",
            }, ensure_ascii=False)
        if itineraire_id:
            itineraries.get(self.db, self.user, itineraire_id)
            summary = f"Remplacer l'itinéraire n°{itineraire_id} par « {titre} » ({len(data.steps)} étapes)."
        else:
            summary = f"Enregistrer « {titre} » à {destination} ({len(data.steps)} étapes)."
        return self.propose("enregistrer_itineraire",
                            {"itineraire_id": itineraire_id, "data": data.model_dump(mode="json")}, summary)

    def known_sources(self) -> set[str]:
        """Sources vues pendant ce tour ou plus tôt dans la conversation."""
        rows = self.db.scalars(select(Message).where(Message.conversation_id == self.conversation_id))
        previous = {s["source"] for m in rows for s in (m.sources or [])}
        current = self.db.scalars(select(Itinerary).where(Itinerary.user_id == self.user.id))
        return set(self.sources) | previous | {s.source for it in current for s in it.steps}

    def local_tools(self) -> list:
        return [StructuredTool.from_function(f) for f in
                (self.rechercher_documents, self.calculer_budget_voyage, self.enregistrer_itineraire,
                 self.rechercher_images)]


def _context(db: Session, user: User, text: str, language: str) -> dict:
    p = db.scalar(select(Preference).where(Preference.user_id == user.id))
    new_trip = _is_new_trip_request(text)
    it = None
    if _references_existing_trip(text) and not new_trip:
        it = db.scalar(select(Itinerary).where(Itinerary.user_id == user.id)
                       .order_by(Itinerary.id.desc()).limit(1))
    profile_budget = "non précisé" if not p or not p.budget else f"{p.budget:.0f} MAD"
    if new_trip and _ECONOMICAL_REQUEST.search(catalog.fold(text)):
        profile_budget = "non chiffré pour cette demande : approche économique explicite, budget habituel non imposé"
    return {
        "today": date.today().isoformat(),
        "preferences": "non renseignées" if not p else
        f"intérêts {p.interests}, rythme {p.pace}, accessibilité {p.accessibility or 'aucune contrainte'}",
        "duration": "non précisée",
        "budget": profile_budget,
        "current_itinerary": json.dumps(itineraries.to_dict(it), ensure_ascii=False) if it else
        "aucun (non chargé pour cette demande)",
        "language": LANGUAGE_LABELS.get(language, LANGUAGE_LABELS["fr"]),
    }


async def run_agent(db: Session, user: User, conversation_id: int, history: list, text: str, llm=None) -> dict:
    llm = llm or get_llm()
    new_trip = _is_new_trip_request(text)
    intent_messages = [text] if new_trip else [
        *(message.content for message in history[-12:] if message.role == "user"), text,
    ]
    requested_operations = {
        operation for operation, pattern in _RESERVATION_REQUESTS.items()
        if any(pattern.search(catalog.fold(message)) for message in intent_messages)
    }
    save_requested = any(
        _SAVE_ITINERARY_REQUEST.search(catalog.fold(message)) for message in intent_messages
    )
    language = conversation_language(text, history)
    run = Run(db, user, conversation_id, requested_operations, save_requested, language)
    messages = [SystemMessage(prompts.SYSTEM.format(**_context(db, user, text, language)))]
    recent = [] if new_trip else history[-12:]
    while recent and recent[0].role != "user":  # Gemini attend d'abord un message de l'utilisateur
        recent = recent[1:]
    messages += [HumanMessage(m.content) if m.role == "user" else AIMessage(m.content) for m in recent]
    messages.append(HumanMessage(text))
    answer = ""
    failure_stage = "MCP startup/initialization"
    try:
        async with mcp_tools(user.id) as remote:
            tools = {**remote, **{t.name: t for t in run.local_tools()}}
            failure_stage = "Gemini tool binding"
            model = llm.bind_tools(list(tools.values()))
            for _ in range(MAX_TURNS):
                failure_stage = "Gemini generation"
                reply = await model.ainvoke(messages)
                failure_stage = "agent response processing"
                messages.append(reply)
                if not reply.tool_calls:
                    candidate = str(reply.text)
                    if not run.pending and _CONFIRMATION_REQUEST.search(candidate):
                        messages.append(HumanMessage(
                            "Tu demandes une confirmation alors qu'aucune action n'est en attente. "
                            "Ne demande pas oui/non et ne laisse pas croire qu'une action est préparée. "
                            "Si la demande est complète et que l'utilisateur veut réserver, appeler "
                            "gerer_reservation pour créer l'action en attente; sinon, présenter l'alternative "
                            "et demander uniquement les informations manquantes."
                        ))
                        continue
                    answer = candidate
                    break
                for call in reply.tool_calls:
                    name, args = call["name"], call["args"]
                    ok = True
                    try:
                        if name not in tools:
                            result, ok = f"Outil inconnu : {name}", False
                        elif name == WRITE_MCP:
                            operation = args.get("operation")
                            if operation not in run.requested_reservation_operations:
                                result = json.dumps({
                                    "ok": False,
                                    "message": "Une proposition de voyage ne réserve rien. Demandez explicitement "
                                               "la création, modification ou annulation d'une réservation.",
                                }, ensure_ascii=False)
                                ok = False
                            else:
                                result = run.propose(name, args, run.summarize(args))
                                ok = '"ok": false' not in result
                        else:
                            result = _as_text(await tools[name].ainvoke(args))
                            if name == "rechercher_offres":
                                run.record_searched_offers(result)
                            ok = '"ok": false' not in result
                    except BusinessError as e:
                        result, ok = json.dumps({"ok": False, "erreur": e.code, "message": e.message},
                                                ensure_ascii=False), False
                    except Exception as e:  # argument invalide, index absent...
                        db.rollback()
                        if name in remote:
                            _log_exception(f"Échec communication MCP pour l'outil {name}", e)
                        result, ok = f"Erreur de l'outil {name} : {_redact_diagnostic(str(e))}", False
                    run.log(name, args, result, ok)
                    messages.append(ToolMessage(content=result, tool_call_id=call["id"]))
            else:
                answer = ("Je n'ai pas pu préparer l'action à confirmer. Aucune réservation n'a été effectuée. "
                          "Pouvez-vous préciser votre demande ?")
            failure_stage = "MCP shutdown"
    except BusinessError:
        raise
    except Exception as e:
        if isinstance(e, MCPConnectionError):
            failure_stage = "MCP startup/communication"
        _log_exception(f"Échec {failure_stage}", e)
        if failure_stage.startswith("MCP"):
            message = "Erreur de démarrage/communication MCP. Consultez les logs serveur."
        elif failure_stage.startswith("Gemini"):
            message = "Erreur Gemini. Consultez les logs serveur."
        else:
            message = "Erreur interne de l'agent. Consultez les logs serveur."
        raise BusinessError(
            "service_ia_indisponible",
            f"{message} ({type(e).__name__}).",
            503
        ) from e
    if run.pending:
        answer += f"\n\n{confirmation_message(language, run.pending.summary)}"
    return {"answer": answer, "sources": list(run.sources.values()), "tool_calls": run.calls,
            "pending_action": run.pending, "images": run.images}


async def execute_action(db: Session, user: User, action: PendingAction, language: str = "fr") -> tuple[bool, str]:
    """Exécute une action confirmée par l'utilisateur. Les réservations passent par le serveur MCP."""
    if action.status != "en_attente":
        raise BusinessError("action_traitee", "Cette action a déjà été traitée.", 409)
    action.status = "en_cours"
    db.commit()
    try:
        if action.tool == WRITE_MCP:
            try:
                async with mcp_tools(user.id) as tools:
                    raw = _as_text(await tools[WRITE_MCP].ainvoke(action.arguments))
                result = json.loads(raw)
            except Exception as e:
                raise BusinessError("mcp_indisponible", "Le serveur MCP est indisponible. Vérifiez vos "
                                    "réservations avant de réessayer.", 503) from e
            ok = result["ok"]
            if ok:
                data = result["data"]
                status = {"confirmee": "confirmed", "modifiee": "modified", "annulee": "cancelled"}.get(
                    data["statut"], data["statut"])
                if language == "fr":
                    message = (f"C'est fait : {data['reference']} ({data['statut']}), "
                               f"montant {data['montant_mad']:.0f} MAD, frais {data['frais_mad']:.0f} MAD.")
                elif language in {"ar", "darija_ar"}:
                    message = (f"تمّ: {data['reference']}، المبلغ {data['montant_mad']:.0f} MAD، "
                               f"الرسوم {data['frais_mad']:.0f} MAD.")
                elif language == "darija_latin":
                    message = (f"Tkemmel: {data['reference']}, taman {data['montant_mad']:.0f} MAD, "
                               f"lmasarif {data['frais_mad']:.0f} MAD.")
                else:
                    message = (f"Done: {data['reference']} ({status}), amount "
                               f"{data['montant_mad']:.0f} MAD, fees {data['frais_mad']:.0f} MAD.")
            else:
                message = result["message"]
        else:
            data = itineraries.ItineraryIn(**action.arguments["data"])
            itinerary_id = action.arguments.get("itineraire_id")
            itineraries.save(db, user, data, itinerary_id)
            ok = True
            messages = {
                "fr": "Itinéraire mis à jour." if itinerary_id else "Itinéraire enregistré.",
                "en": "Itinerary updated." if itinerary_id else "Itinerary saved.",
                "ar": "تم تحديث مسار الرحلة." if itinerary_id else "تم حفظ مسار الرحلة.",
                "darija_ar": "تبدل برنامج الرحلة." if itinerary_id else "تحفظ برنامج الرحلة.",
                "darija_latin": "Programme dyal safar tbeddel." if itinerary_id else "Programme dyal safar t7fed.",
            }
            message = messages.get(language, messages["fr"])
    except BusinessError:
        action.status = "echouee"
        db.commit()
        raise
    action.status = "executee" if ok else "echouee"
    db.add(AgentLog(user_id=user.id, tool=action.tool, arguments=action.arguments, result=message, success=ok))
    db.commit()
    return ok, message
