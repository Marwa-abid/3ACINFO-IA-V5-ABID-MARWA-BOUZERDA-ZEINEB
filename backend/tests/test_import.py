from app.db import SessionLocal
from app.services import catalog, rag
from scripts import import_real_data as imp


def test_import_builds_offers_and_guide(fresh):
    places = {"Hébergements": [{"name": "Hôtel Exemple", "wheelchair": "yes"}], "Visites": [{"name": "Musée X"}]}
    with SessionLocal() as db:
        tokyo = catalog.find_destination(db, "Tokyo")
        assert imp.add_offers(db, tokyo, places) == 2
        assert imp.add_offers(db, tokyo, places) == 0  # relançable sans doublons
        assert catalog.search_offers(db, destination="Tokyo", accessible=True)
    text = imp.guide_document("Tokyo", "Intro\n== Voir ==\nTemple.\n=== Asakusa ===\nSensō-ji.", "https://x")
    assert "## Voir" in text and "## Asakusa" in text
    path = rag.upload_dir()
    path.mkdir(parents=True, exist_ok=True)
    (path / "t.md").write_text(text, encoding="utf-8")
    meta, chunks = rag.chunk_document(path / "t.md")
    (path / "t.md").unlink()
    assert meta["destination"] == "Tokyo" and len(chunks) >= 1
