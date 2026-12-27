import asyncio
import re
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import BusinessError, not_found
from app.models import Conversation, Destination, Document, Message, Offer, PendingAction, Preference, User
from app.schemas import ChatIn, PlanIn, QuestionIn, SuggestIn
from app.security import current_user, require
from app.services import agent, catalog, prompts, rag

router = APIRouter()


def _conversation(db: Session, user: User, conversation_id: int | None, title: str) -> Conversation:
    if conversation_id:
        conv = db.get(Conversation, conversation_id)
        if not conv or conv.user_id != user.id:
            raise not_found("Conversation")
        return conv
    conv = Conversation(user_id=user.id, title=title[:80])
    db.add(conv)
    db.commit()
    return conv


def _action_dict(a: PendingAction | None):
    return None if a is None else {"id": a.id, "summary": a.summary, "status": a.status}


def _reply(db: Session, conv: Conversation, question: str, result: dict) -> dict:
    db.add(Message(conversation_id=conv.id, role="user", content=question))
    db.add(Message(conversation_id=conv.id, role="assistant", content=result["answer"],
                   sources=result["sources"], tool_calls=result["tool_calls"]))
    db.commit()
    return {**result, "pending_action": _action_dict(result["pending_action"]), "conversation_id": conv.id}


def _decide(db: Session, user: User, action: PendingAction, accept: bool) -> str:
    language = agent.language_for_conversation(db, action.conversation_id)
    if not accept:
        if action.status != "en_attente":
            raise BusinessError("action_traitee", "Cette action a déjà été traitée.", 409)
        action.status = "refusee"
        db.commit()
        return agent.rejection_message(language)
    return asyncio.run(agent.execute_action(db, user, action, language))[1]


def _chat(db: Session, user: User, text: str, conversation_id: int | None) -> dict:
    conv = _conversation(db, user, conversation_id, text)
    pending = db.scalar(select(PendingAction).where(
        PendingAction.conversation_id == conv.id, PendingAction.status == "en_attente"
    ).order_by(PendingAction.id.desc()).limit(1))
    if pending:
        word = text.strip().casefold().rstrip(" .!")
        if word in agent.YES | agent.NO:
            answer = _decide(db, user, pending, word in agent.YES)
            return _reply(db, conv, text, {
                "answer": answer, "sources": [], "tool_calls": [], "pending_action": None, "images": [],
            })
        # Toute autre réponse abandonne la proposition : on ne garde jamais un « oui » en suspens.
        pending.status = "abandonnee"
        db.commit()
    history = list(db.scalars(select(Message).where(Message.conversation_id == conv.id).order_by(Message.id)))
    result = asyncio.run(agent.run_agent(db, user, conv.id, history, text))
    return _reply(db, conv, text, result)


@router.post("/assistant/chat", tags=["assistant"])
def chat(body: ChatIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _chat(db, user, body.message, body.conversation_id)


@router.post("/assistant/plan", tags=["assistant"])
def plan(body: PlanIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    catalog.check_dates(body.start_date, body.end_date)
    catalog.find_destination(db, body.destination)
    p = db.scalar(select(Preference).where(Preference.user_id == user.id))
    text = prompts.ITINERARY.format_messages(
        destination=body.destination, duration=(body.end_date - body.start_date).days + 1,
        travelers=body.travelers, start=body.start_date, end=body.end_date, budget=body.budget,
        origin=body.origin, preferences=p.interests if p else [])[0].content
    return _chat(db, user, text, None)


def _ask(prompt, **values) -> str:
    llm = agent.get_llm()
    try:
        return str(llm.invoke(prompt.format_messages(**values)).text)
    except Exception as e:
        raise BusinessError("service_ia_indisponible", f"Service IA indisponible ({type(e).__name__}).", 503) from e


@router.post("/assistant/suggest-destinations", tags=["assistant"])
def suggest(body: SuggestIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Destination).where(
        Destination.seasons != "") .order_by(Destination.name))
    listing = "\n".join(f"- {d.name} ({d.country}) : {d.trip_types} ; saisons {d.seasons}" for d in rows)
    p = db.scalar(select(Preference).where(Preference.user_id == user.id))
    return {"answer": _ask(prompts.SUGGESTION, catalogue=listing, wish=body.wish, duration=body.duration,
                           budget=body.budget or "non précisé", preferences=p.interests if p else [])}


@router.post("/assistant/explain-conditions", tags=["assistant"])
def explain(body: QuestionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        hits = rag.search(body.question)
    except RuntimeError as e:
        raise BusinessError("index_absent", str(e), 503)
    p = db.scalar(select(Preference).where(Preference.user_id == user.id))
    context = "\n\n".join(f"[{rag.source_label(h)}]\n{h['text']}" for h in hits)
    answer = _ask(prompts.CONDITIONS, context=context, question=body.question, duration="non précisée",
                  budget=(p.budget if p else None) or "non précisé", preferences=p.interests if p else [])
    return {"answer": answer, "sources": [rag.source_label(h) for h in hits]}


@router.post("/assistant/actions/{action_id}/{decision}", tags=["assistant"])
def decide(action_id: int, decision: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if decision not in ("confirm", "reject"):
        raise not_found("Décision")
    action = db.get(PendingAction, action_id)
    if not action or action.user_id != user.id:
        raise not_found("Action")
    answer = _decide(db, user, action, decision == "confirm")
    db.add(Message(conversation_id=action.conversation_id, role="assistant", content=answer))
    db.commit()
    return {"answer": answer, "status": action.status}


@router.get("/conversations", tags=["assistant"])
def conversations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.id.desc())
    return [{"id": c.id, "title": c.title, "created_at": c.created_at} for c in db.scalars(q)]


@router.get("/conversations/{conversation_id}", tags=["assistant"])
def messages(conversation_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    conv = _conversation(db, user, conversation_id, "")
    q = select(Message).where(Message.conversation_id == conv.id).order_by(Message.id)
    return [{"role": m.role, "content": m.content, "sources": m.sources, "tool_calls": m.tool_calls,
             "created_at": m.created_at} for m in db.scalars(q)]


@router.get("/search", tags=["documents"])
def semantic_search(q: str, destination: str | None = None, _: User = Depends(current_user)):
    """Recherche documentaire seule (utile pour tester le RAG sans le modèle de langage)."""
    try:
        return rag.search(q, destination)
    except RuntimeError as e:
        raise BusinessError("index_absent", str(e), 503)


def reindex(db: Session) -> list[dict]:
    try:
        documents = rag.build_index()
    except Exception as e:
        raise BusinessError("indexation_impossible", f"Indexation impossible : {e}", 503) from e
    known = {d.filename: d for d in db.scalars(select(Document))}
    for item in documents:
        doc = known.pop(item["filename"], None) or Document(filename=item["filename"])
        doc.meta, doc.chunks = item["meta"], item["chunks"]
        db.add(doc)
    for doc in known.values():
        db.delete(doc)
    db.commit()
    return documents


@router.get("/documents", tags=["documents"])
def documents(_: User = Depends(require("admin")), db: Session = Depends(get_db)):
    return [{"id": d.id, "filename": d.filename, "meta": d.meta, "chunks": d.chunks, "uploaded_at": d.uploaded_at}
            for d in db.scalars(select(Document).order_by(Document.filename))]


@router.post("/documents", status_code=201, tags=["documents"])
def upload(file: UploadFile = File(...), _: User = Depends(require("admin")), db: Session = Depends(get_db)):
    name = re.sub(r"[^\w.\- ]", "_", Path((file.filename or "").replace("\\", "/")).name)
    if Path(name).suffix.lower() not in rag.EXTENSIONS:
        raise BusinessError("format_refuse", "Formats acceptés : PDF, DOCX, TXT, MD.")
    content = file.file.read(5_000_001)
    if len(content) > 5_000_000:
        raise BusinessError("trop_volumineux", "5 Mo maximum.", 413)
    rag.upload_dir().mkdir(parents=True, exist_ok=True)
    target = rag.upload_dir() / name
    if target.exists() or (rag.CORPUS_DIR / name).exists():
        raise BusinessError("existe_deja", "Un document porte déjà ce nom.", 409)
    target.write_bytes(content)
    try:
        rag.chunk_document(target)
    except Exception as e:
        target.unlink()
        raise BusinessError("fichier_illisible", "Le fichier ne peut pas être lu.") from e
    reindex(db)
    return {"filename": name}


@router.post("/documents/reindex", tags=["documents"])
def rebuild(_: User = Depends(require("admin")), db: Session = Depends(get_db)):
    return reindex(db)
