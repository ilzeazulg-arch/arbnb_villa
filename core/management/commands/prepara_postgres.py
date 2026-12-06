"""
Comando de una sola vez: crea la base 'arbnb_villa' y su usuario dentro de la
instancia Postgres existente (villa360-db). Es idempotente: si ya existen,
solo actualiza la contraseña. Se ejecuta automáticamente en render-start.sh
ANTES de migrate, solo cuando POSTGRES_MASTER_URL está definida.
"""
import os
from urllib.parse import urlparse

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Crea la base arbnb_villa y su usuario dentro de la instancia Postgres maestra."

    def handle(self, *args, **options):
        master = os.environ.get("POSTGRES_MASTER_URL", "").strip()
        nueva_pass = os.environ.get("POSTGRES_NUEVA_PASSWORD", "").strip() or "Villa2024Arbnb"

        if not master:
            self.stdout.write("· POSTGRES_MASTER_URL no definida: se omite la preparación de la base.")
            return

        try:
            import psycopg2
        except ImportError:
            self.stdout.write(self.style.ERROR("psycopg2 no está instalado; no se puede preparar la base."))
            return

        p = urlparse(master)
        if not p.hostname or not p.username:
            self.stdout.write(self.style.ERROR(
                "POSTGRES_MASTER_URL no se leyó bien (sin host o usuario). "
                "Cópiala de nuevo usando el botón de copiar de Render, "
                "debe verse así: postgres://usuario:password@host:5432/nombre_base"
            ))
            return
        self.stdout.write(f"· Conectando a la instancia {p.hostname}:{p.port or 5432} ...")
        try:
            conn = psycopg2.connect(
                dbname=p.path.lstrip("/") or "postgres",
                user=p.username,
                password=p.password,
                host=p.hostname,
                port=p.port or 5432,
                sslmode="require",
                connect_timeout=15,
            )
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"No se pudo conectar a la instancia maestra: {exc}"))
            return

        conn.autocommit = True  # necesario: CREATE DATABASE no puede ir en transacción
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM pg_roles WHERE rolname='arbnb_user'")
                if cur.fetchone():
                    cur.execute("ALTER USER arbnb_user WITH PASSWORD %s", (nueva_pass,))
                    self.stdout.write("· usuario 'arbnb_user' ya existía (contraseña actualizada)")
                else:
                    cur.execute("CREATE USER arbnb_user WITH PASSWORD %s", (nueva_pass,))
                    self.stdout.write("· usuario 'arbnb_user' creado")

                cur.execute("SELECT 1 FROM pg_database WHERE datname='arbnb_villa'")
                if cur.fetchone():
                    self.stdout.write("· base 'arbnb_villa' ya existía")
                else:
                    cur.execute("CREATE DATABASE arbnb_villa OWNER arbnb_user")
                    self.stdout.write("· base 'arbnb_villa' creada")

                cur.execute("GRANT ALL PRIVILEGES ON DATABASE arbnb_villa TO arbnb_user")
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"Error preparando la base: {exc}"))
            return
        finally:
            conn.close()

        host = p.hostname
        puerto = p.port or 5432
        self.stdout.write(self.style.SUCCESS("LISTO. Esta es tu DATABASE_URL (cópiala en Environment):"))
        self.stdout.write(f"postgres://arbnb_user:{nueva_pass}@{host}:{puerto}/arbnb_villa")
