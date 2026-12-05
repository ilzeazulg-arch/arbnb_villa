# Villa de Allende · Estancias & Turismo

Aplicación web estilo **Airbnb** para Villa de Allende, Estado de México (a 30 min de
Valle de Bravo): alojamientos junto a la laguna, guía turística, artesanías, historia,
tradiciones, galería fotográfica, sistema de **cuentas de usuario** y **panel de
administración** propio.

Construida con **Django** (solo Python, sin frameworks de front) y diseño propio con
CSS factorizado.

## Características

- **Portada tipo Airbnb**: hero a pantalla completa, estancias destacadas, turismo,
  sección de historia, postales y llamadas a la acción.
- **Alojamientos**: listado con búsqueda, filtro por tipo y capacidad, paginación y
  ficha de detalle con widget de reserva (fechas y huéspedes).
- **Reservas**: registro de reservas para usuarios autenticados, panel "Mis reservas"
  y cancelación.
- **Cuentas**: inicio de sesión y creación de cuenta (layout dividido, estilo de la
  referencia visual).
- **Contenido de la Villa**: páginas de Turismo, Artesanías, Historia (línea del
  tiempo) y Tradiciones.
- **Galería** con mosaico y lightbox.
- **Panel de administración** (`/panel/`, solo staff): dashboard con métricas,
  gestión de reservas (confirmar/cancelar), catálogos y accesos rápidos.
- **Django Admin** (`/admin/`) para CRUD completo de todos los modelos.

## Herencia y factorización (resumen)

- **Plantillas**: todo hereda de `templates/base.html` (bloques `title`, `navbar`,
  `content`, `footer`, `extra_css`). El panel hereda de `templates/panel/base_panel.html`.
  Piezas comunes incluidas con `{% include %}`: navbar, footer, avisos, tarjeta de
  alojamiento y paginación.
- **CSS**: `static/css/base.css` define variables (`:root`), reset, tipografía,
  botones, navbar y footer; `components.css` reutiliza esas variables para tarjetas,
  formularios y estados; `pages.css`, `auth.css` y `panel.css` solo añaden estilos
  específicos de cada vista. Sin estilos duplicados.
- **Imágenes**: todas en `static/img/` organizadas por secciones
  (`alojamientos/`, `turismo/`, `artesanias/`, `galeria/`, `hero/`).

## Puesta en marcha

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo       # crea usuarios demo + contenido
python manage.py runserver
```

Abre <http://127.0.0.1:8000/>

### Usuarios de demostración

| Usuario     | Contraseña  | Rol                                   |
|-------------|-------------|---------------------------------------|
| `admin`     | `villa2024` | Administrador (panel + Django admin)  |
| `anfitrion` | `villa2024` | Anfitrión de ejemplo                  |
| `viajero`   | `villa2024` | Viajero con reservas demo             |

> Crea tus propios administradores con `python manage.py createsuperuser`.

## Estructura

```
villa-allende/
├── manage.py
├── requirements.txt
├── villaallende/          # configuración del proyecto
├── core/                  # app principal
│   ├── models.py          # Alojamiento, Reserva, LugarTuristico, Artesanía, Tradición, Foto
│   ├── views/             # site.py (público) + panel.py (admin)
│   ├── forms.py           # Registro, Reserva y Búsqueda
│   ├── admin.py           # Django admin
│   ├── context.py         # enlaces de navegación compartidos
│   └── management/commands/seed_demo.py
├── templates/
│   ├── base.html          # plantilla madre (herencia)
│   ├── includes/          # navbar, footer, avisos, tarjetas, paginación
│   ├── core/              # páginas públicas + auth/
│   └── panel/             # panel de administración
└── static/
    ├── css/               # base, components, pages, auth, panel
    ├── js/main.js         # menú móvil, navbar al scroll, lightbox
    └── img/               # imágenes por sección
```

## Notas

- Las imágenes incluidas son **ilustraciones generadas por código** (placeholders
  originales, libres de derechos). Sustitúyelas por fotos reales manteniendo las
  rutas de `static/img/`.
- El archivo `db.sqlite3` incluido ya trae los datos demo; si prefieres partir de
  cero, bórralo y ejecuta `migrate` + `seed_demo`.

## Despliegue en Render (gratis)

1. En [render.com](https://render.com) crea un **Web Service** conectado a este repo
   (o usa el Blueprint con el archivo `render.yaml` incluido).
2. Configuración:
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `bash render-start.sh` (migre, recopila estáticos, siembra datos y arranca Gunicorn en cada arranque)
   - **Variables de entorno:**
     - `DJANGO_DEBUG=false`
     - `DJANGO_SECRET_KEY` → genera una en el botón "Generate"
     - `CSRF_TRUSTED_ORIGINS` → `https://TU-NOMBRE.onrender.com` (para que funcionen los formularios)
3. Listo: Render instalará dependencias, migrará, recopilará estáticos, sembrará los
   datos demo y arrancará con Gunicorn + WhiteNoise.

**Nota importante:** el plan gratuito usa disco efímero; la base SQLite se reinicia en
cada despliegue (por eso `seed_demo` corre en cada build). Para datos persistentes
usa un disco pagado o una base de datos Postgres de Render.

## Asistente Temix 🐆 y comentarios de la comunidad

- **Temix, el leopardo guía** (esquina inferior derecha): mascota animada en SVG
  con playera verde **CECyTEM** en plateado. Responde por chat sobre alojamientos y
  precios (lee datos vivos de `/api/asistente/alojamientos/`), turismo, artesanías,
  tradiciones, historia, cómo llegar y cómo reservar. Con chips de preguntas rápidas,
  indicador de escritura y animaciones (cola, parpadeo, respiración).
- **Comentarios**: secciones de comunidad en Turismo, Artesanías, Historia,
  Tradiciones y en cada ficha de alojamiento. Solo usuarios con sesión pueden
  publicar; todos pueden leer. Los administradores los moderan desde
  **Panel → Comentarios** (mostrar/ocultar).

## 🗄️ Base de datos real (Postgres en Render)

- El proyecto lee `DATABASE_URL`. En Render, el `render.yaml` ya crea una base
  Postgres gratuita y conecta la variable automáticamente (Blueprint).
- Si despliegas manualmente: crea una **Postgres** en Render → Internal
  Database URL → pégala como variable de entorno `DATABASE_URL` del web service.
- Las migraciones y el seed corren solos al arrancar (`render-start.sh`).

## ✉️ Correo de verificación

Al registrarse, el sitio envía un correo con enlace de verificación
(`/cuenta/verificar/<token>/`). Sin verificación no se puede iniciar sesión.

Variables de entorno (sin ellas, los correos se imprimen en los logs de Render):

| Variable | Ejemplo (Gmail) |
|---|---|
| `SMTP_HOST` | `smtp.gmail.com` |
| `SMTP_PORT` | `587` |
| `SMTP_USER` | `tucorreo@gmail.com` |
| `SMTP_PASS` | contraseña de aplicación de Gmail |
| `DEFAULT_FROM_EMAIL` | `Villa de Allende <tucorreo@gmail.com>` |

## 💬 WhatsApp (nuevas reservas)

Cada reserva nueva envía un mensaje de WhatsApp al administrador. Hay dos
formas, en orden de preferencia:

**Opción recomendada — Green API (gratis, conexión por QR):**
1. Crea cuenta en `green-api.com` → **Add instance** (plan gratis).
2. Escanea el **QR** con el WhatsApp del número que recibirá los avisos
   (WhatsApp → Dispositivos vinculados), igual que WhatsApp Web.
3. Copia tus datos: `idInstance` y `apiTokenInstance`.
4. En Render agrega:
   - `GREENAPI_ID_INSTANCE` → tu idInstance
   - `GREENAPI_API_TOKEN` → tu apiTokenInstance

**Opción simple — CallMeBot:** manda `I allow callmebot to send me messages`
a `+34 644 66 32 62` y usa la apikey que responde como `CALLMEBOT_APIKEY`
(cuando el servicio tenga cupo disponible).

**Opción robusta — Twilio:** ver tabla siguiente (requiere sandbox/join).

| Variable | Descripción |
|---|---|
| `TWILIO_ACCOUNT_SID` | SID de tu cuenta Twilio |
| `TWILIO_AUTH_TOKEN` | Token de Twilio |
| `TWILIO_WHATSAPP_FROM` | `whatsapp:+14155238886` (sandbox) o tu número aprobado |
| `WHATSAPP_DESTINO` | `whatsapp:+5215615535795` (ya configurado) |

> Nota del sandbox de Twilio: el destinatario debe enviar primero un mensaje
> `join <código>` al número del sandbox para poder recibir mensajes.

## 📊 Estadísticas y mapa

- El dashboard del panel (`/panel/`) incluye gráficas (Chart.js): reservas por
  mes, usuarios nuevos, estados, top alojamientos y comentarios por sección,
  más el historial de notificaciones enviadas.
- La página de turismo incluye un mapa (Leaflet/OpenStreetMap) con los lugares
  turísticos y botón **"Mi ubicación"** que sigue tu posición en tiempo real.
