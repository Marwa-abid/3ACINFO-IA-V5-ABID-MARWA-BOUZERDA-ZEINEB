from app.db import Base, SessionLocal, engine
from app.routers.assistant import reindex

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        docs = reindex(db)
    print(f"{len(docs)} documents, {sum(d['chunks'] for d in docs)} fragments indexés.")
