# 🤖 Jarvis Agent

Asistente de IA construido con **LangGraph** + **FastAPI** que puede enviar correos por Gmail, agendar eventos en Google Calendar y consultar la fecha/hora actual. Soporta múltiples proveedores de LLM: **OpenAI**, **Google Gemini** y **Ollama** (modelos locales).

## Arquitectura

```
jarvis-agent/
├── app/
│   ├── main.py                 # FastAPI app
│   ├── agent/
│   │   ├── graph.py            # ReAct agent (LangGraph)
│   │   ├── memory.py           # Checkpointer para memoria conversacional
│   │   ├── prompts.py          # System prompt + few-shot examples
│   │   ├── select_llm.py       # Selector dinámico de LLM
│   │   └── tools.py            # Tools: Gmail, Calendar, DateTime
│   ├── api/
│   │   ├── routes.py           # POST /chat/
│   │   └── schemas.py          # Request/Response models
│   ├── core/
│   │   ├── config.py           # Settings (pydantic-settings)
│   │   └── google_auth.py      # OAuth2 helper para Google APIs
│   └── services/
│       └── chat_service.py     # Lógica de invocación del agente
├── chat_cli.py                 # Cliente CLI para probar el chatbot
├── pyproject.toml
└── .env                        # Variables de entorno (no commitear)
```

## Tools disponibles

| Tool | Descripción |
|------|-------------|
| `send_email` | Envía un correo electrónico vía Gmail API |
| `create_calendar_event` | Crea un evento en Google Calendar |
| `list_calendar_events` | Busca y lista los próximos eventos en Google Calendar |
| `get_current_datetime` | Obtiene fecha y hora actual por zona horaria |

## Proveedores de LLM soportados

| Proveedor | Modelos | Requiere API Key |
|-----------|---------|-------------------|
| **OpenAI** | `gpt-4o-mini` (default), cualquier modelo de OpenAI | Sí (`OPENAI_API_KEY`) |
| **Gemini** | `gemini-2.5-flash` (default), cualquier modelo de Gemini | Sí (`GOOGLE_API_KEY`) |
| **Ollama** | `llama3.1:8b` (recomendado), `llama3.1` (etiqueta predeterminada) | No (corre local) |

El proveedor se selecciona con la variable de entorno `LLM_PROVIDER`.

## Requisitos

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (gestor de paquetes)
- Proyecto en Google Cloud con **Gmail API**, **Google Calendar API** y **Google Tasks API** habilitadas para las herramientas de Google
- Credenciales OAuth2 tipo **Desktop app**
- **Según el proveedor de LLM elegido:**
  - **OpenAI:** una API key de [OpenAI](https://platform.openai.com/)
  - **Gemini:** una API key de [Google AI Studio](https://aistudio.google.com/)
  - **Ollama:** [Ollama](https://ollama.com/) instalado y corriendo localmente

## Setup

### 1. Clonar e instalar dependencias

```bash
git clone https://github.com/tu-usuario/jarvis-agent.git
cd jarvis-agent
uv sync
```

### 2. Obtener credentials.json de Google Cloud

`credentials.json` identifica a Jarvis ante Google. Descarga este archivo una vez para tu instalación local.

1. Para usar Jarvis con tu propia cuenta, inicia sesión con esa cuenta y selecciona o crea un proyecto de uso personal. Solo la cuenta que lo crea podrá autorizar a Jarvis. [Configurar un proyecto personal en Google Cloud](https://console.cloud.google.com/auth/overview/personal)
2. Elige **Aplicación de escritorio (Desktop app)** y completa la creación del cliente OAuth. Si ya tienes un proyecto con audiencia **Externa** en estado **Prueba**, agrega tu cuenta en **Audiencia → Usuarios de prueba** y crea el cliente de escritorio desde **Clientes**. [Audiencia](https://console.cloud.google.com/auth/audience) · [Clientes OAuth](https://console.cloud.google.com/auth/clients)
3. En el diálogo de creación del cliente, pulsa **Descargar JSON** antes de cerrarlo. Renombra el archivo a `credentials.json` y colócalo en la raíz de `jarvis-agent`, junto a `pyproject.toml`. [Guía de Google Auth Platform](https://support.google.com/cloud/answer/15544987?hl=es)
4. Abre cada API, comprueba que esté seleccionado el mismo proyecto y pulsa **Habilitar**. [Gmail API](https://console.cloud.google.com/apis/library/gmail.googleapis.com) · [Google Calendar API](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com) · [Google Tasks API](https://console.cloud.google.com/apis/library/tasks.googleapis.com)

Jarvis solicita permisos para enviar correos, gestionar calendarios y gestionar tareas. Para usar Drive y Docs también tendrás que habilitar sus APIs, añadir los permisos correspondientes en `GMAIL_SCOPES` y volver a autorizar la cuenta. [Configuración de permisos](app/core/config.py)

### 3. Variables de entorno

Crea un archivo `.env` en la raíz. La configuración varía según el proveedor de LLM que elijas:

#### Opción A: OpenAI

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini          # opcional, default: gpt-4o-mini

GMAIL_SENDER_EMAIL=tu-email@gmail.com
GOOGLE_CREDENTIALS_PATH=credentials.json
GOOGLE_TOKEN_PATH=token.json
```

#### Opción B: Gemini

```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=AIza...
GEMINI_MODEL=gemini-2.5-flash     # opcional, default: gemini-2.5-flash

GMAIL_SENDER_EMAIL=tu-email@gmail.com
GOOGLE_CREDENTIALS_PATH=credentials.json
GOOGLE_TOKEN_PATH=token.json
```

#### Opción C: Ollama (modelos locales)

En macOS con Homebrew, instala Ollama e inicia el servidor local.

```bash
brew install ollama
brew services start ollama
```

Con el servidor en marcha, descarga **Llama 3.1 de 8B**, el modelo recomendado para las llamadas a herramientas de Jarvis.

```bash
ollama pull llama3.1:8b
```

Selecciona el modelo en el archivo `.env` de la raíz del proyecto.

```env
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.1:8b
OLLAMA_BASE_URL=http://localhost:11434  # opcional, default: http://localhost:11434

GMAIL_SENDER_EMAIL=tu-email@gmail.com
GOOGLE_CREDENTIALS_PATH=credentials.json
GOOGLE_TOKEN_PATH=token.json
```

#### Variables compartidas (opcionales)

```env
TEMPERATURE=0.7    # default: 0.7
MAX_TOKENS=4096    # default: 4096
```

Con `OPENAI_MODEL=gpt-6-luna`, Jarvis omite `temperature` en la petición para que OpenAI use el único valor admitido por ese modelo (1). Los demás modelos reciben el valor configurado en `TEMPERATURE`.

### 4. Ejecutar Jarvis y autorizar Google al primer uso

Desde la raíz del proyecto, inicia el servidor.

```bash
uv run uvicorn app.main:app --reload
```

En otra terminal, corre el cliente CLI:

```bash
uv run python chat_cli.py
```

En el chat, pregunta «¿Qué eventos tengo hoy en Google Calendar?». La primera vez que Jarvis consulte Google con tus credenciales, se abrirá el navegador. Elige tu cuenta y autoriza el acceso. Jarvis guardará la autorización en `GOOGLE_TOKEN_PATH` (por defecto, `token.json`) y la reutilizará en las siguientes sesiones. Puedes comprobar los archivos con `ls -l credentials.json token.json`.

Si prefieres autorizar Google antes de arrancar Jarvis, puedes ejecutar este comando opcional desde la raíz.

```bash
uv run python -c "from app.core.google_auth import get_calendar_service; get_calendar_service()"
```

#### Error `403 access_denied` al autorizar Google

Si Google muestra **Access blocked** e indica que la aplicación solo admite usuarios de prueba, la cuenta seleccionada necesita acceso al proyecto OAuth de Jarvis.

1. Abre **Audiencia** en Google Cloud y selecciona el proyecto cuyo ID coincide con el campo `project_id` de tu `credentials.json`. [Abrir Audiencia](https://console.cloud.google.com/auth/audience)
2. En **Usuarios de prueba → Agregar usuarios**, escribe el correo de la cuenta que usarás en Jarvis y pulsa **Guardar**. Si otra persona administra el proyecto, pídele que agregue esa cuenta. [Guía de Google sobre usuarios de prueba](https://support.google.com/cloud/answer/15549945?hl=es)
3. Repite la consulta de Calendar en Jarvis. En el navegador, elige la cuenta que acabas de agregar y acepta los permisos. Puedes usar el mismo `credentials.json`. Jarvis generará `token.json` al completar la autorización.

## API

### `POST /chat/?session_id={id}`

**Request:**
```json
{
  "message": "Manda un correo a pedro@gmail.com diciendo que la junta es mañana"
}
```

**Response:**
```json
{
  "session_id": "abc-123",
  "response": "Perfecto, voy a enviar el correo..."
}
```

### `GET /health`

Retorna `{"status": "ok"}`.

## Stack

- **LangGraph** — Orquestación del agente ReAct
- **LangChain** — Tools, prompts, chat models
- **OpenAI / Gemini / Ollama** — LLM (configurable vía `LLM_PROVIDER`)
- **FastAPI** — API REST
- **Google APIs** — Gmail y Calendar
- **pydantic-settings** — Configuración tipada desde `.env`
