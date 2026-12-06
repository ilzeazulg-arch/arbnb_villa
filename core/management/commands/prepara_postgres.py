"""
Comando de una sola vez: crea la base 'arbnb_villa' y su usuario dentro de la
instancia Postgres existente (villa360-db). Es idempotente: si ya existen,
solo actualiza la contraseña y refuerza los permisos.

Nota Render/Postgres 15: el usuario maestro no siempre puede usar
CREATE DATABASE ... OWNER <rol> ("must be able to SET ROLE"), así que se
crea la base normal y se conceden los permisos con GRANT (mismo efecto).
Se ejecuta automáticamente en render-start.sh ANTES de migrate, solo cuando
POSTGRES_MASTER_URL está definida.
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

        host, puerto = p.hostname, p.port or 5432
        self.stdout.write(f"· Conectando a la instancia {host}:{puerto} ...")
        try:
            conn = psycopg2.connect(
                dbname=p.path.lstrip("/") or "postgres",
                user=p.username, password=p.password,
                host=host, port=puerto, sslmode="require", connect_timeout=15,
            )
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"No se pudo conectar a la instancia maestra: {exc}"))
            return

        conn.autocommit = True  # necesario: CREATE DATABASE no puede ir en transacción
        try:
            with conn.cursor() as cur:
                # --- usuario ---
                cur.execute("SELECT 1 FROM pg_roles WHERE rolname='arbnb_user'")
                if cur.fetchone():
                    cur.execute("ALTER USER arbnb_user WITH PASSWORD %s", (nueva_pass,))
                    self.stdout.write("· usuario 'arbnb_user' ya existía (contraseña actualizada)")
                else:
                    cur.execute("CREATE USER arbnb_user WITH PASSWORD %s", (nueva_pass,))
                    self.stdout.write("· usuario 'arbnb_user' creado")

                # --- base ---
                cur.execute("SELECT 1 FROM pg_database WHERE datname='arbnb_villa'")
                ya_estaba = bool(cur.fetchone())
                if ya_estaba:
                    self.stdout.write("· base 'arbnb_villa' ya existía")
                else:
                    try:
                        cur.execute("CREATE DATABASE arbnb_villa OWNER arbnb_user")
                        self.stdout.write("· base 'arbnb_villa' creada con dueño propio")
                    except psycopg2.Error as exc:
                        # Render PG15: el maestro no puede SET ROLE al nuevo rol.
                        self.stdout.write(f"· sin permiso para OWNER directo ({str(exc).strip()[:70]}); "
                                          "se crea la base normal y se dan permisos con GRANT")
                        cur.execute("CREATE DATABASE arbnb_villa")
                        self.stdout.write("· base 'arbnb_villa' creada")

                # --- permisos (cubren ambos caminos) ---
                try:
                    from psycopg2 import sql
                    cur.execute(sql.SQL("GRANT {} TO {}").format(
                        sql.Identifier("arbnb_user"), sql.Identifier(p.username)))
                    self.stdout.write("· rol arbnb_user concedido al usuario maestro")
                except Exception as exc:
                    self.stdout.write(f"· (aviso) no se pudo conceder el rol al maestro: {str(exc).strip()[:70]}")
                cur.execute("GRANT ALL PRIVILEGES ON DATABASE arbnb_villa TO arbnb_user")
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"Error preparando la base: {exc}"))
            return
        finally:
            conn.close()

        # --- permisos dentro de la nueva base (schema public) ---
        try:
            conn2 = psycopg2.connect(
                dbname="arbnb_villa", user=p.username, password=p.password,
                host=host, port=puerto, sslmode="require", connect_timeout=15,
            )
            conn2.autocommit = True
            with conn2.cursor() as cur2:
                cur2.execute("GRANT ALL PRIVILEGES ON SCHEMA public TO arbnb_user")
                cur2.execute("GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO arbnb_user")
                cur2.execute("GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO arbnb_user")
            conn2.close()
            self.stdout.write("· permisos completos en schema 'public' para arbnb_user")
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"No se pudieron dar permisos dentro de la base: {exc}"))
            return

        self.stdout.write(self.style.SUCCESS("LISTO. Esta es tu DATABASE_URL (cópiala en Environment):"))
        self.stdout.write(f"postgres://arbnb_user:{nueva_pass}@{host}:{puerto}/arbnb_villa")
