"""Crée la base MySQL « marzeitrip » et son utilisateur, à partir du DATABASE_URL du fichier .env."""
from getpass import getpass

import pymysql
from sqlalchemy.engine import make_url

from app.config import settings


def main():
    url = make_url(settings.database_url)
    if not url.drivername.startswith("mysql"):
        print("DATABASE_URL n'est pas MySQL : rien à créer.")
        return
    if not url.password or url.password.startswith("CHOISISSEZ"):
        raise SystemExit("Mettez un vrai mot de passe dans DATABASE_URL (.env).")
    if not url.database.isidentifier() or not url.username.isidentifier():
        raise SystemExit("Nom de base ou d'utilisateur invalide.")
    root = getpass("Mot de passe root MySQL (non affiché) : ")
    conn = pymysql.connect(host=url.host or "localhost", port=url.port or 3306, user="root", password=root,
                           charset="utf8mb4")
    with conn, conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{url.database}` CHARACTER SET utf8mb4")
        for host in ("localhost", "127.0.0.1"):
            cur.execute("CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s", (url.username, host, url.password))
            cur.execute(f"GRANT ALL PRIVILEGES ON `{url.database}`.* TO %s@%s", (url.username, host))
    print("Base et utilisateur prêts.")


if __name__ == "__main__":
    main()
