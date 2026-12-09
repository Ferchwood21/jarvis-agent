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

### 2. Configurar Google OAuth

Jarvis identifica la aplicación con las variables de entorno de un cliente OAuth de escritorio.

1. Selecciona el proyecto de Google Cloud desde el que usarás Gmail, Calendar u otras APIs de Workspace. [Configurar un proyecto personal en Google Cloud](https://console.cloud.google.com/auth/overview/personal)
2. Elige **Aplicación de escritorio (Desktop app)** y completa la creación del cliente OAuth. Si ya tienes un proyecto con audiencia **Externa** en estado **Prueba**, agrega tu cuenta en **Audiencia → Usuarios de prueba** y crea el cliente de escritorio desde **Clientes**. [Audiencia](https://console.cloud.google.com/auth/audience) · [Clientes OAuth](https://console.cloud.google.com/auth/clients)
3. En tu `.env`, pon el ID del cliente en `GOOGLE_CLIENT_ID` y el secreto activo **de ese mismo cliente** en `GOOGLE_CLIENT_SECRET`. La variable `GOOGLE_API_KEY` corresponde al modelo Gemini. Si migras una instalación anterior, renombra `CLIENT_ID` y `CLIENT_SECRET` y elimina la línea `GOOGLE_CREDENTIALS_PATH`. Reinicia el servidor para que lea los cambios.
4. Abre cada API, comprueba que esté seleccionado el mismo proyecto y pulsa **Habilitar**. [Gmail API](https://console.cloud.google.com/apis/library/gmail.googleapis.com) · [Google Calendar API](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com) · [Google Tasks API](https://console.cloud.google.com/apis/library/tasks.googleapis.com)

Jarvis solicita permisos para enviar correos, gestionar calendarios y gestionar tareas. Para leer o modificar correos, configura el permiso Gmail correspondiente en `GMAIL_SCOPES`. Para Drive y Docs, habilita sus APIs y añade los permisos que necesites. Vuelve a autorizar la cuenta si amplías los permisos. [Configuración de permisos](app/core/config.py)

### 3. Variables de entorno

Crea un archivo `.env` en la raíz. La configuración varía según el proveedor de LLM que elijas:

#### Opción A: OpenAI

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini          # opcional, default: gpt-4o-mini

GMAIL_SENDER_EMAIL=tu-email@gmail.com
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_TOKEN_PATH=token.json
```

#### Opción B: Gemini

```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=AIza...
GEMINI_MODEL=gemini-2.5-flash     # opcional, default: gemini-2.5-flash

GMAIL_SENDER_EMAIL=tu-email@gmail.com
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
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
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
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

En el chat, pregunta «¿Qué eventos tengo hoy?». Jarvis abre el navegador para que autorices tu cuenta y guarda el token en `GOOGLE_TOKEN_PATH` (por defecto, `token.json`). Con una autorización vigente del mismo cliente y los permisos necesarios, Jarvis puede renovar el acceso en segundo plano. Mantén `.env` y `token.json` fuera de Git.

Si prefieres autorizar Google antes de arrancar Jarvis, puedes ejecutar este comando opcional desde la raíz.

```bash
uv run python -c "from app.core.google_auth import get_calendar_service; get_calendar_service()"
```

#### El navegador no se abre o aparece `invalid_client`

Si la operación funciona, Jarvis ya tiene autorización. Si Google devuelve `invalid_client`, comprueba el ID y el secreto activo en **Clientes**, corrige la pareja en `.env`, reinicia el servidor y vuelve a probar con «¿Qué eventos tengo hoy?». Puedes conservar `token.json`. Si Google rechaza la renovación porque la autorización caducó o fue revocada (`invalid_grant`), Jarvis vuelve a abrir el navegador para solicitar consentimiento. [Clientes OAuth](https://console.cloud.google.com/auth/clients)

#### Error `403 access_denied` al autorizar Google

Si Google muestra **Access blocked** e indica que la aplicación solo admite usuarios de prueba, la cuenta seleccionada necesita acceso al proyecto OAuth de Jarvis.

1. Abre **Audiencia** en Google Cloud y selecciona el proyecto al que pertenece tu `GOOGLE_CLIENT_ID`. [Abrir Audiencia](https://console.cloud.google.com/auth/audience)
2. En **Usuarios de prueba → Agregar usuarios**, escribe el correo de la cuenta que usarás en Jarvis y pulsa **Guardar**. Si otra persona administra el proyecto, pídele que agregue esa cuenta. [Guía de Google sobre usuarios de prueba](https://support.google.com/cloud/answer/15549945?hl=es)
3. Repite la consulta de Calendar en Jarvis. En el navegador, elige la cuenta que acabas de agregar y acepta los permisos.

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
