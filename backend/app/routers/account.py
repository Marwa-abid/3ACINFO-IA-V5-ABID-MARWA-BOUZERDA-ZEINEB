from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import BusinessError, not_found
from app.models import AgentLog, Notification, Preference, User
from app.schemas import PreferenceIn, RegisterIn, UserAdminIn
from app.security import check_password, create_token, current_user, hash_password, require

router = APIRouter()


def public(u: User) -> dict:
    return {"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role, "active": u.active}


@router.post("/auth/register", status_code=201, tags=["auth"])
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise BusinessError("email_utilise", "Cet e-mail est déjà utilisé.", 409)
    user = User(email=email, full_name=body.full_name, password_hash=hash_password(body.password))
    user.preferences = Preference()
    db.add(user)
    db.commit()
    return public(user)


@router.post("/auth/login", tags=["auth"])
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    ident = form.username.strip().lower()
    if "@" in ident:
        user = db.scalar(select(User).where(User.email == ident))
    else:
        candidates = list(db.scalars(select(User).where(
            or_(User.email.like(f"{ident}@%"), func.lower(User.full_name) == ident)
        ).order_by(User.id)))
        user = next((u for u in candidates if u.active and check_password(form.password, u.password_hash)), None)
        if user is None and candidates:
            user = candidates[0]
    if not user or not user.active or not check_password(form.password, user.password_hash):
        raise BusinessError("identifiants_invalides", "Identifiant ou mot de passe incorrect.", 401)
    return {"access_token": create_token(user), "token_type": "bearer", "user": public(user)}


@router.get("/me", tags=["profil"])
def me(user: User = Depends(current_user)):
    return public(user)


@router.get("/me/preferences", response_model=PreferenceIn, tags=["profil"])
def get_preferences(user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.scalar(select(Preference).where(Preference.user_id == user.id))
    return PreferenceIn.model_validate(p, from_attributes=True) if p else PreferenceIn()


@router.put("/me/preferences", response_model=PreferenceIn, tags=["profil"])
def set_preferences(body: PreferenceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.scalar(select(Preference).where(Preference.user_id == user.id)) or Preference(user_id=user.id)
    for key, value in body.model_dump().items():
        setattr(p, key, value)
    db.add(p)
    db.commit()
    return body


@router.get("/notifications", tags=["notifications"])
def notifications(unread_only: bool = False, user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(Notification).where(Notification.user_id == user.id).order_by(Notification.id.desc()).limit(50)
    if unread_only:
        q = q.where(Notification.read.is_(False))
    return [{"id": n.id, "title": n.title, "body": n.body, "type": n.type, "read": n.read,
             "created_at": n.created_at}
            for n in db.scalars(q)]


@router.get("/notifications/unread-count", tags=["notifications"])
def unread_notification_count(user: User = Depends(current_user), db: Session = Depends(get_db)):
    count = db.scalar(select(func.count(Notification.id)).where(
        Notification.user_id == user.id, Notification.read.is_(False)
    ))
    return {"count": count or 0}


@router.post("/notifications/{notification_id}/read", tags=["notifications"])
def mark_read(notification_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    n = db.get(Notification, notification_id)
    if not n or n.user_id != user.id:
        raise not_found("Notification")
    n.read = True
    db.commit()
    return {"ok": True}


@router.post("/notifications/read-all", tags=["notifications"])
def mark_all_read(user: User = Depends(current_user), db: Session = Depends(get_db)):
    result = db.execute(update(Notification).where(
        Notification.user_id == user.id, Notification.read.is_(False)
    ).values(read=True))
    db.commit()
    return {"ok": True, "updated": result.rowcount}


@router.get("/admin/users", tags=["admin"])
def users(_: User = Depends(require("admin")), db: Session = Depends(get_db)):
    return [public(u) for u in db.scalars(select(User))]


@router.patch("/admin/users/{user_id}", tags=["admin"])
def update_user(user_id: int, body: UserAdminIn, admin: User = Depends(require("admin")),
                db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise not_found("Utilisateur")
    if user.id == admin.id:
        raise BusinessError("interdit", "Vous ne pouvez pas modifier votre propre rôle.", 403)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(user, key, value)
    db.commit()
    return public(user)


@router.get("/admin/agent-logs", tags=["admin"])
def logs(limit: int = 100, _: User = Depends(require("admin")), db: Session = Depends(get_db)):
    return [{"user_id": x.user_id, "tool": x.tool, "arguments": x.arguments, "result": x.result,
             "success": x.success, "created_at": x.created_at}
            for x in db.scalars(select(AgentLog).order_by(AgentLog.id.desc()).limit(min(limit, 500)))]
