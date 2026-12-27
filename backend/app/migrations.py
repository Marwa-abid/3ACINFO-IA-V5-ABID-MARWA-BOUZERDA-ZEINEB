"""Migrations additives minimales pour les tables déjà créées par SQLAlchemy."""
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def migrate_notifications(engine: Engine) -> None:
    if not inspect(engine).has_table("notifications"):
        return
    columns = {column["name"] for column in inspect(engine).get_columns("notifications")}
    if "type" not in columns:
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE notifications ADD COLUMN type VARCHAR(40) NOT NULL DEFAULT 'info'"
            ))
