# Jarvis Agent

Jarvis es un asistente conversacional con un solo agente. El chat envía cada mensaje al modelo, que puede contestar directamente o invocar herramientas y usar sus resultados para responder. Cada `session_id` tiene su propio historial en memoria mientras el servidor está en ejecución.

## Probar el chat

Necesitas Python 3.12 o posterior, `uv` y un modelo con soporte de herramientas. Desde la raíz del proyecto, instala las dependencias y copia el ejemplo si aún no tienes un archivo `.env`.

```bash
uv sync
cp -n .env.example .env
```

El ejemplo usa Ollama. Con el servidor de Ollama en ejecución, descarga el modelo y arranca Jarvis.

```bash
ollama pull llama3.1
uv run uvicorn app.main:app --reload
```

En otra terminal, abre el chat.

```bash
uv run python chat_cli.py
```

Prueba «¿Qué fecha es hoy?» y después «¿Y en Tokio?». La herramienta de fecha lee el reloj del sistema y usa `America/Mexico_City` por defecto. Para conversar y consultar el reloj basta con configurar el modelo.

## Configurar el modelo

Selecciona el proveedor en `.env`. Jarvis también acepta `TEMPERATURE` y `MAX_TOKENS` según el proveedor.

| `LLM_PROVIDER` | Configuración |
| --- | --- |
| `ollama` | `OLLAMA_MODEL` y `OLLAMA_BASE_URL` (por defecto `http://localhost:11434`) |
| `openai` | `OPENAI_API_KEY` y `OPENAI_MODEL` (por defecto `gpt-4o-mini`) |
| `gemini` | `GOOGLE_API_KEY` y `GEMINI_MODEL` (por defecto `gemini-2.5-flash`) |

## Herramientas

- **Fecha y hora.** Consulta cualquier zona horaria IANA.
- **Google Workspace.** Trabaja con Calendar, Gmail, Tasks, Drive y Docs según los permisos concedidos.
- **Investigación.** Busca en DuckDuckGo, Wikipedia, arXiv, PubMed y Semantic Scholar. Para usar Tavily, configura `TAVILY_API_KEY`.
- **Informes.** Genera archivos Markdown, Word y PDF en `output/research/`.

### Autorizar las herramientas de Google

Jarvis identifica la aplicación con las variables de entorno de un cliente OAuth de escritorio.

1. Selecciona el proyecto de Google Cloud desde el que usarás Gmail, Calendar u otras APIs de Workspace. [Configurar un proyecto personal en Google Cloud](https://console.cloud.google.com/auth/overview/personal)
2. Elige **Aplicación de escritorio (Desktop app)** y completa la creación del cliente OAuth. Si ya tienes un proyecto con audiencia **Externa** en estado **Prueba**, agrega tu cuenta en **Audiencia → Usuarios de prueba** y crea el cliente de escritorio desde **Clientes**. [Audiencia](https://console.cloud.google.com/auth/audience) · [Clientes OAuth](https://console.cloud.google.com/auth/clients)
3. En tu `.env`, pon el ID del cliente en `GOOGLE_CLIENT_ID` y el secreto activo **de ese mismo cliente** en `GOOGLE_CLIENT_SECRET`. La variable `GOOGLE_API_KEY` corresponde al modelo Gemini. Si migras una instalación anterior, renombra `CLIENT_ID` y `CLIENT_SECRET` y elimina la línea `GOOGLE_CREDENTIALS_PATH`. Reinicia el servidor para que lea los cambios.
4. Abre cada API, comprueba que esté seleccionado el mismo proyecto y pulsa **Habilitar**. [Gmail API](https://console.cloud.google.com/apis/library/gmail.googleapis.com) · [Google Calendar API](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com) · [Google Tasks API](https://console.cloud.google.com/apis/library/tasks.googleapis.com)

Jarvis solicita permisos para enviar correos, gestionar calendarios y gestionar tareas. Para leer o modificar correos, configura el permiso Gmail correspondiente en `GMAIL_SCOPES`. Para Drive y Docs, habilita sus APIs y añade los permisos que necesites. Vuelve a autorizar la cuenta si amplías los permisos. [Configuración de permisos](app/core/config.py)

En la primera operación de Workspace, Jarvis abre el navegador para que autorices tu cuenta y guarda el token en `GOOGLE_TOKEN_PATH` (por defecto, `token.json`). Con una autorización vigente del mismo cliente y los permisos necesarios, Jarvis puede renovar el acceso en segundo plano. Mantén `.env` y `token.json` fuera de Git.

### El navegador no se abre o aparece `invalid_client`

Si la operación funciona, Jarvis ya tiene autorización. Si Google devuelve `invalid_client`, comprueba el ID y el secreto activo en **Clientes**, corrige la pareja en `.env`, reinicia el servidor y vuelve a probar con «¿Qué eventos tengo hoy?». Puedes conservar `token.json`. Si Google rechaza la renovación porque la autorización caducó o fue revocada (`invalid_grant`), Jarvis vuelve a abrir el navegador para solicitar consentimiento. [Clientes OAuth](https://console.cloud.google.com/auth/clients)

### Error `403 access_denied` al autorizar Google

Si Google muestra **Access blocked** e indica que la aplicación solo admite usuarios de prueba, la cuenta seleccionada necesita acceso al proyecto OAuth de Jarvis.

1. Abre **Audiencia** en Google Cloud y selecciona el proyecto al que pertenece tu `GOOGLE_CLIENT_ID`. [Abrir Audiencia](https://console.cloud.google.com/auth/audience)
2. En **Usuarios de prueba → Agregar usuarios**, escribe el correo de la cuenta que usarás en Jarvis y pulsa **Guardar**. Si otra persona administra el proyecto, pídele que agregue esa cuenta. [Guía de Google sobre usuarios de prueba](https://support.google.com/cloud/answer/15549945?hl=es)
3. Repite la consulta de Calendar en Jarvis. En el navegador, elige la cuenta que acabas de agregar y acepta los permisos.

## API

`POST /chat/?session_id=demo` recibe un mensaje y devuelve la respuesta del agente. Reutiliza el mismo identificador para continuar la conversación.

```bash
curl 'http://localhost:8000/chat/?session_id=demo' \
  -H 'Content-Type: application/json' \
  -d '{"message":"¿Qué fecha es hoy?"}'
```

`GET /health` devuelve `{"status":"ok"}`.

## Desarrollo

El grafo conecta el modelo, las herramientas y la memoria de sesión. [graph.py](app/agents/graph.py)

Para añadir una herramienta, implementa la operación como una función de Python en `app/services/`. En `app/agents/tools.py`, importa su módulo, define una función con `@tool` que reciba los parámetros y llame al servicio, y añádela a `TOOLS`. La consulta de fecha muestra el patrón completo. [Servicio de fecha](app/services/general.py) · [Definiciones de herramientas](app/agents/tools.py)

Las instrucciones de Jarvis están en [prompts.py](app/agents/prompts.py) y la selección del modelo en [select_llm.py](app/agents/select_llm.py).

Ejecuta las pruebas con `uv run python -m unittest discover -s tests -p 'test_*.py'`.
