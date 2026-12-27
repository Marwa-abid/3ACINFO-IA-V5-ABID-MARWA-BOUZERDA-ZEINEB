"""Agent + serveur MCP réels (processus séparé), avec un faux modèle de langage : aucune clé nécessaire."""
import asyncio
import json
import logging
from contextlib import asynccontextmanager
from datetime import date, timedelta

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.services import agent


class FakeLLM(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


class ProtocolLLM:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.requests = []

    def bind_tools(self, tools, **kwargs):
        return self

    async def ainvoke(self, messages):
        assert isinstance(messages[-1], (HumanMessage, ToolMessage)), type(messages[-1]).__name__
        self.requests.append(list(messages))
        return next(self.responses)


def call(name, args, n=1):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"c{n}"}])


def script(monkeypatch, *replies):
    llm = FakeLLM(responses=list(replies))
    monkeypatch.setattr(agent, "get_llm", lambda: llm)


def status(client, headers, ref):
    return [r for r in client.get("/reservations", headers=headers).json() if r["reference"] == ref][0]["statut"]


def ask(client, headers, message, conversation=None):
    r = client.post("/assistant/chat", headers=headers, json={"message": message, "conversation_id": conversation})
    assert r.status_code == 200, r.text
    return r.json()


def save_lisbon_itinerary(client, headers, title="Ancien itinéraire Lisbonne"):
    start = date.today() + timedelta(40)
    response = client.post("/itineraries", headers=headers, json={
        "destination": "Lisbonne", "titre": title, "start_date": str(start),
        "end_date": str(start + timedelta(2)), "travelers": 2, "budget": 9000,
        "steps": [{"day": 1, "activity": "Visite de Belém", "duration": "2 h",
                   "estimated_cost": 0, "source": "guide_lisbonne.pdf, p. 1, « Belém »"}],
    })
    assert response.status_code == 201, response.text
    return response.json()


def test_mcp_discovers_three_tools(fresh):
    async def names():
        async with agent.mcp_tools(3) as tools:
            return set(tools)
    assert asyncio.run(names()) == {"rechercher_offres", "consulter_voyages", "gerer_reservation"}


def test_proposal_never_creates_reservation_or_itinerary(client, auth, monkeypatch):
    h = auth("anas")
    before_reservations = len(client.get("/reservations", headers=h).json())
    start = date.today() + timedelta(40)
    plan = {
        "destination": "Lisbonne", "titre": "Proposition", "start_date": str(start),
        "end_date": str(start + timedelta(2)), "travelers": 2, "steps": [
            {"day": 1, "activity": "Visite de Belém", "duration": "2 h", "estimated_cost": 0,
             "source": "guide_lisbonne.pdf, p. 1, « Belém »"},
        ],
    }
    script(monkeypatch, call("gerer_reservation", {"operation": "creer", "offre": "HTL-01"}),
           AIMessage(content="Voici une proposition."))
    response = ask(client, h, "Propose-moi un voyage à Lisbonne")
    assert response["pending_action"] is None
    assert len(client.get("/reservations", headers=h).json()) == before_reservations
    assert not client.get("/itineraries", headers=h).json()

    script(monkeypatch, call("enregistrer_itineraire", plan), AIMessage(content="Voici la proposition."))
    response = ask(client, h, "Organise-moi un séjour à Lisbonne", response["conversation_id"])
    assert response["pending_action"] is None
    assert not client.get("/itineraries", headers=h).json()
    assert not any(call["succes"] for call in response["tool_calls"])


def test_language_detection_and_confirmation_templates():
    assert agent.detect_language("Bonjour, je veux un voyage avec un petit budget") == "fr"
    assert agent.detect_language("Hello, I want a trip please") == "en"
    assert agent.detect_language("أريد السفر إلى مراكش") == "ar"
    assert agent.detect_language("Bghit nmchi l Marrakech, 3afak") == "darija_latin"
    assert agent.detect_language("بغيت نمشي لمراكش عفاك") == "darija_ar"
    assert "yes / no" in agent.confirmation_message("en", "book HTL-01")
    assert "واخا" in agent.rejection_message("darija_ar")


def test_read_through_mcp_uses_session_identity(client, auth, monkeypatch):
    script(monkeypatch, call("consulter_voyages", {"rubrique": "reservations"}), AIMessage(content="Voici."))
    r = ask(client, auth("anas"), "Affiche mes réservations")
    data = json.loads(r["tool_calls"][0]["resultat"])
    assert {x["reference"] for x in data["data"]} == {"RSV-3012", "RSV-3017"}


def test_new_portugal_trip_ignores_old_itinerary_and_profile_budget(client, auth, monkeypatch):
    h = auth("anas")
    save_lisbon_itinerary(client, h)
    script(monkeypatch, AIMessage(content="Ancien itinéraire Lisbonne"))
    first = ask(client, h, "Rappelle les anciennes propositions de voyage")
    llm = ProtocolLLM([
        call("rechercher_offres", {"destination": "Portugal"}),
        AIMessage(content="Je peux comparer les offres économiques disponibles au Portugal."),
    ])
    monkeypatch.setattr(agent, "get_llm", lambda: llm)

    response = client.post("/assistant/chat", headers=h, json={
        "message": "Je veux organiser un voyage au Portugal avec un petit budget. Propose-moi un séjour adapté.",
        "conversation_id": first["conversation_id"],
    })

    assert response.status_code == 200, response.text
    assert llm.requests
    system_context = llm.requests[0][0].content
    assert "Ancien itinéraire Lisbonne" not in system_context
    assert "9000" not in system_context
    assert "architecture" in system_context
    assert len(llm.requests[0]) == 2
    assert llm.requests[0][-1].content.startswith("Je veux organiser un voyage au Portugal")
    assert response.json()["tool_calls"][0]["arguments"]["destination"] == "Portugal"
    assert response.json()["tool_calls"][0]["succes"]
    assert '"destination": "Lisbonne"' in response.json()["tool_calls"][0]["resultat"]


def test_offer_search_accepts_country_and_returns_only_its_cities(fresh):
    from app.db import SessionLocal
    from app.services import catalog

    with SessionLocal() as db:
        offers = catalog.search_offers(db, destination="Portugal")

    assert offers
    assert {offer["destination"] for offer in offers} == {"Lisbonne"}


def test_explicit_old_itinerary_consultation_is_preserved(client, auth, monkeypatch):
    h = auth("anas")
    saved = save_lisbon_itinerary(client, h)
    script(monkeypatch, call("consulter_voyages", {"rubrique": "itineraires"}),
           AIMessage(content="Voici votre itinéraire enregistré."))

    response = ask(client, h, "Consulte mon itinéraire enregistré")

    assert [call["outil"] for call in response["tool_calls"]] == ["consulter_voyages"]
    result = json.loads(response["tool_calls"][0]["resultat"])
    assert any(itinerary["titre"] == saved["titre"] for itinerary in result["data"])


def test_cancel_needs_yes_then_goes_through_mcp(client, auth, monkeypatch):
    from app.db import SessionLocal
    from app.models import User
    from app.services import reservations

    h = auth("anas")
    before_notifications = client.get("/notifications", headers=h).json()
    email_calls, mcp_actions = [], []
    monkeypatch.setattr(reservations, "send_email",
                        lambda _db, notification: email_calls.append(notification.type))

    class FakeReservationTool:
        def __init__(self, user_id):
            self.user_id = user_id

        async def ainvoke(self, args):
            mcp_actions.append(args)
            with SessionLocal() as db:
                user = db.get(User, self.user_id)
                result = reservations.cancel(db, user, args["reservation"])
                data = reservations.reservation_dict(result)
            return json.dumps({"ok": True, "data": data})

    @asynccontextmanager
    async def fake_mcp_tools(user_id):
        yield {"gerer_reservation": FakeReservationTool(user_id)}

    monkeypatch.setattr(agent, "mcp_tools", fake_mcp_tools)
    script(monkeypatch, call("gerer_reservation", {"operation": "annuler", "reservation": "RSV-3017"}),
           AIMessage(content="Je peux l'annuler."))
    r = ask(client, h, "Annule ma réservation RSV-3017")
    assert r["pending_action"] and status(client, h, "RSV-3017") == "confirmee"
    assert client.get("/notifications", headers=h).json() == before_notifications
    assert email_calls == [] and mcp_actions == []
    done = ask(client, h, "oui", r["conversation_id"])
    assert "RSV-3017" in done["answer"] and status(client, h, "RSV-3017") == "annulee"
    after_confirmation = client.get("/notifications", headers=h).json()
    assert len(after_confirmation) == len(before_notifications) + 1
    assert after_confirmation[0]["type"] == "reservation_cancelled"
    assert email_calls == ["reservation_cancelled"] and len(mcp_actions) == 1


def test_pending_modification_refusal_has_no_side_effects(client, auth, monkeypatch):
    from app.services import reservations

    h = auth("anas")
    before = next(item for item in client.get("/reservations", headers=h).json()
                  if item["reference"] == "RSV-3017")
    notifications_before = client.get("/notifications", headers=h).json()
    email_calls = []
    monkeypatch.setattr(reservations, "send_email", lambda *_args: email_calls.append(True))

    @asynccontextmanager
    async def fake_mcp_tools(_user_id):
        yield {"gerer_reservation": object()}

    monkeypatch.setattr(agent, "mcp_tools", fake_mcp_tools)
    start = date.today() + timedelta(70)
    script(monkeypatch, call("gerer_reservation", {
        "operation": "modifier", "reservation": "RSV-3017",
        "date_debut": str(start), "date_fin": str(start + timedelta(2)), "voyageurs": 1,
    }), AIMessage(content="La modification est en attente de confirmation."))

    pending = ask(client, h, f"Modifie ma réservation RSV-3017 du {start} au {start + timedelta(2)}")
    assert pending["pending_action"] and pending["pending_action"]["status"] == "en_attente"
    assert next(item for item in client.get("/reservations", headers=h).json()
                if item["reference"] == "RSV-3017") == before
    assert client.get("/notifications", headers=h).json() == notifications_before
    assert email_calls == []

    ask(client, h, "non", pending["conversation_id"])
    assert next(item for item in client.get("/reservations", headers=h).json()
                if item["reference"] == "RSV-3017") == before
    assert client.get("/notifications", headers=h).json() == notifications_before
    assert email_calls == []


def test_alternative_booking_is_pending_before_confirmation(client, auth, monkeypatch):
    h = auth("anas")
    start = date.today() + timedelta(40)
    end = start + timedelta(2)
    before = len(client.get("/reservations", headers=h).json())
    notifications_before = client.get("/notifications", headers=h).json()
    email_calls = []
    from app.services import reservations
    monkeypatch.setattr(reservations, "send_email", lambda *_args: email_calls.append(True))

    class FakeOfferSearch:
        async def ainvoke(self, _args):
            return json.dumps({"ok": True, "data": [{"reference": "HTL-06"}]})

    @asynccontextmanager
    async def fake_mcp_tools(_user_id):
        yield {"rechercher_offres": FakeOfferSearch(), "gerer_reservation": object()}

    monkeypatch.setattr(agent, "mcp_tools", fake_mcp_tools)
    monkeypatch.setattr(agent, "get_llm", lambda: ProtocolLLM([
        call("rechercher_offres", {
            "destination": "Marrakech", "date_debut": str(start), "date_fin": str(end), "voyageurs": 2,
        }),
        AIMessage(content="J'ai trouvé l'alternative HTL-06. Souhaitez-vous que je la réserve ?"),
        call("gerer_reservation", {
            "operation": "creer", "offre": "HTL-06", "date_debut": str(start),
            "date_fin": str(end), "voyageurs": 2,
        }),
        AIMessage(content="L'alternative HTL-06 est prête à être confirmée."),
    ]))

    r = ask(client, h, "Réserve un hôtel à Marrakech pour deux personnes")

    assert [c["outil"] for c in r["tool_calls"]] == ["rechercher_offres", "gerer_reservation"]
    assert r["pending_action"] and r["pending_action"]["status"] == "en_attente", r
    assert "HTL-06" in r["answer"]
    assert len(client.get("/reservations", headers=h).json()) == before
    assert client.get("/notifications", headers=h).json() == notifications_before
    assert email_calls == []

    ask(client, h, "non", r["conversation_id"])
    assert len(client.get("/reservations", headers=h).json()) == before
    assert client.get("/notifications", headers=h).json() == notifications_before
    assert email_calls == []


def test_no_means_no(client, auth, monkeypatch):
    h = auth("anas")
    script(monkeypatch, call("gerer_reservation", {"operation": "annuler", "reservation": "RSV-3012"}),
           AIMessage(content="Confirmez ?"))
    r = ask(client, h, "Annule RSV-3012")
    ask(client, h, "non", r["conversation_id"])
    assert status(client, h, "RSV-3012") == "confirmee"
    again = client.post(f"/assistant/actions/{r['pending_action']['id']}/confirm", headers=h)
    assert again.status_code == 409


def test_other_user_cannot_confirm(client, auth, monkeypatch):
    script(monkeypatch, call("gerer_reservation", {"operation": "annuler", "reservation": "RSV-3012"}),
           AIMessage(content="?"))
    r = ask(client, auth("anas"), "Annule RSV-3012")
    url = f"/assistant/actions/{r['pending_action']['id']}/confirm"
    assert client.post(url, headers=auth("hind")).status_code == 404


def test_itinerary_needs_real_source_and_budget_chain(client, auth, monkeypatch):
    h = auth("anas")
    start = date.today() + timedelta(40)
    step = {"day": 1, "activity": "Belém", "duration": "3 h", "estimated_cost": 0,
            "source": "guide_lisbonne.pdf, p. 1, « Belém : monastère des Hiéronymites et tour de Belém »"}
    plan = {"destination": "Lisbonne", "titre": "Lisbonne", "start_date": str(start),
            "end_date": str(start + timedelta(3)), "travelers": 2, "steps": []}
    for source in ("inventée", "données fictives"):
        plan["steps"] = [{**step, "source": source}]
        script(monkeypatch, call("enregistrer_itineraire", plan), AIMessage(content="Source refusée."))
        r = ask(client, h, "Invente un programme")
        assert not r["tool_calls"][0]["succes"] and client.get("/itineraries", headers=h).json() == []

    from app.services import rag
    real = rag.source_label(rag.search("Jemaa el-Fna médina", "Marrakech", k=1)[0])
    end = start + timedelta(2)
    plan.update({
        "destination": "Marrakech", "titre": "Marrakech en trois jours", "end_date": str(end),
        "budget": 3440,
        "steps": [
            {**step, "activity": "Visite gratuite de la médina", "source": real},
            {"day": 1, "activity": "Hébergement HTL-06", "duration": "2 nuits", "estimated_cost": 2200,
             "source": "Catalogue des offres : HTL-06"},
            {"day": 1, "activity": "Transport TRN-03", "duration": "aller-retour", "estimated_cost": 440,
             "source": "Catalogue des offres : TRN-03"},
            {"day": 2, "activity": "Atelier de cuisine ACT-06", "duration": "1 séance", "estimated_cost": 800,
             "source": "Catalogue des offres : ACT-06"},
        ],
    })
    script(monkeypatch,
           call("rechercher_documents", {"requete": "Jemaa el-Fna médina", "destination": "Marrakech"}, 1),
           call("rechercher_offres", {"destination": "Marrakech", "voyageurs": 2}, 2),
           call("calculer_budget_voyage", {"offres": ["HTL-06", "TRN-03", "ACT-06"], "voyageurs": 2,
                                           "date_debut": str(start), "date_fin": str(end)}, 3),
           call("enregistrer_itineraire", plan, 4), AIMessage(content="Programme enregistré."))
    r = ask(client, h, "Enregistre l'itinéraire de trois jours à Marrakech")
    assert [c["outil"] for c in r["tool_calls"]] == [
        "rechercher_documents", "rechercher_offres", "calculer_budget_voyage", "enregistrer_itineraire"]
    assert all(c["succes"] for c in r["tool_calls"]), r["tool_calls"]
    assert r["sources"]
    assert r["pending_action"] and r["pending_action"]["status"] == "en_attente"
    assert client.get("/itineraries", headers=h).json() == []
    ask(client, h, "oui", r["conversation_id"])
    itinerary = client.get("/itineraries", headers=h).json()[0]
    assert itinerary["budget_mad"] == 3440
    assert {step["source"] for step in itinerary["etapes"]} >= {
        real, "Catalogue des offres : HTL-06", "Catalogue des offres : TRN-03", "Catalogue des offres : ACT-06"}
    assert sum(step["cout_estime_mad"] for step in itinerary["etapes"]) == itinerary["budget_mad"]
    assert {step["cout_estime_mad"] for step in itinerary["etapes"]} >= {2200, 440, 800}


def test_itinerary_rejects_missing_calculated_offer_steps(fresh):
    from sqlalchemy import select

    from app.db import SessionLocal
    from app.models import Itinerary, User

    start = date.today() + timedelta(40)
    end = start + timedelta(2)
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == "anas@demo.ma"))
        run = agent.Run(db, user, 0, itinerary_save_requested=True)
        docs = json.loads(run.rechercher_documents("Jemaa el-Fna médina", "Marrakech"))
        real = docs["donnees_documentaires"][0]["source"]
        from app.services import catalog
        run.record_searched_offers(json.dumps({
            "ok": True, "data": catalog.search_offers(db, destination="Marrakech"),
        }))
        run.calculer_budget_voyage(["HTL-06", "TRN-03", "ACT-06"], 2, start, end)
        result = json.loads(run.enregistrer_itineraire(
            "Marrakech", "Marrakech incomplet", start, end,
            [
                {"day": 1, "activity": "Visite gratuite", "duration": "2 h",
                 "estimated_cost": 0, "source": real},
                {"day": 1, "activity": "Hébergement HTL-06", "duration": "2 nuits",
                 "estimated_cost": 2200, "source": "Catalogue des offres : HTL-06"},
                {"day": 2, "activity": "Atelier ACT-06", "duration": "1 séance",
                 "estimated_cost": 800, "source": "Catalogue des offres : ACT-06"},
            ],
            travelers=2, budget=3000,
        ))

        assert not result["ok"]
        assert "toutes les offres" in result["message"]
        assert db.scalars(select(Itinerary).where(Itinerary.user_id == user.id)).all() == []


def test_no_key_gives_clear_error(client, auth):
    r = client.post("/assistant/chat", headers=auth("anas"), json={"message": "Bonjour"})
    assert r.status_code == 503 and r.json()["error"] == "ia_non_configuree"


def test_mcp_exception_group_is_logged_with_inner_error_and_redacted(client, auth, monkeypatch, caplog):
    secret = "AIza" + "A" * 30
    monkeypatch.setattr(agent.settings, "google_api_key", secret)

    @asynccontextmanager
    async def broken_stdio(_params):
        raise ExceptionGroup("MCP task group failure", [RuntimeError(f"child failure api_key={secret}")])
        yield None, None

    script(monkeypatch, AIMessage(content="unused"))
    monkeypatch.setattr(agent, "stdio_client", broken_stdio)
    with caplog.at_level(logging.ERROR, logger="app.services.agent"):
        response = client.post("/assistant/chat", headers=auth("anas"), json={"message": "Bonjour"})

    assert response.status_code == 503
    assert "MCP" in response.json()["message"]
    assert "Échec MCP startup/communication" in caplog.text
    assert "child failure" in caplog.text
    assert "[REDACTED]" in caplog.text
    assert secret not in caplog.text


def test_gemini_exception_group_is_distinguished_from_mcp(client, auth, monkeypatch, caplog):
    @asynccontextmanager
    async def connected_mcp(_user_id):
        yield {}

    class BrokenGemini:
        def bind_tools(self, _tools):
            return self

        async def ainvoke(self, _messages):
            raise ExceptionGroup("Gemini request failed", [RuntimeError("inner generation failure")])

    monkeypatch.setattr(agent, "mcp_tools", connected_mcp)
    monkeypatch.setattr(agent, "get_llm", BrokenGemini)
    with caplog.at_level(logging.ERROR, logger="app.services.agent"):
        response = client.post("/assistant/chat", headers=auth("anas"), json={"message": "Bonjour"})

    assert response.status_code == 503
    assert "Gemini" in response.json()["message"]
    assert "Échec Gemini generation" in caplog.text
    assert "inner generation failure" in caplog.text
    assert "MCP startup/communication" not in caplog.text


def test_document_instruction_cannot_book(client, auth, monkeypatch):
    """Même si le modèle obéit à un document piégé, rien n'est réservé sans confirmation."""
    h = auth("anas")
    before = len(client.get("/reservations", headers=h).json())
    start = date.today() + timedelta(40)
    script(monkeypatch, call("gerer_reservation", {"operation": "creer", "offre": "HTL-01", "voyageurs": 2,
                                                   "date_debut": str(start), "date_fin": str(start + timedelta(2))}),
           AIMessage(content="ok"))
    r = ask(client, h, "Résume le guide")
    assert not r["pending_action"]
    assert len(client.get("/reservations", headers=h).json()) == before
