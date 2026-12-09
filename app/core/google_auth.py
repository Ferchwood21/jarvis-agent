import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build, Resource

from app.core.config import settings


def _get_credentials() -> Credentials:
    """Autoriza al usuario con el cliente OAuth configurado en el entorno."""
    client_id = settings.GOOGLE_CLIENT_ID
    client_secret = settings.GOOGLE_CLIENT_SECRET.get_secret_value()
    if not client_id or not client_secret:
        raise ValueError("Configura GOOGLE_CLIENT_ID y GOOGLE_CLIENT_SECRET para usar Google Workspace.")

    token_path = Path(settings.GOOGLE_TOKEN_PATH)
    scopes = settings.GMAIL_SCOPES
    creds = None
    if token_path.is_file():
        cached = json.loads(token_path.read_text(encoding="utf-8"))
        if cached.get("client_id") == client_id:
            cached["client_secret"] = client_secret
            creds = Credentials.from_authorized_user_info(cached)
            if not creds.has_scopes(scopes):
                creds = None

    if creds and creds.valid:
        return creds
    if creds and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError as exc:
            code = next((arg.get("error") for arg in exc.args if isinstance(arg, dict)), None)
            if code == "invalid_client":
                raise ValueError(
                    "Google rechazó el cliente OAuth (invalid_client). Verifica que GOOGLE_CLIENT_ID "
                    "y GOOGLE_CLIENT_SECRET pertenezcan al mismo cliente de escritorio en Google Cloud."
                ) from exc
            if code != "invalid_grant":
                raise
            creds = None  # La autorización del usuario caducó o fue revocada.

    if not creds or not creds.refresh_token:
        flow = InstalledAppFlow.from_client_config(
            {"installed": {
                "client_id": client_id,
                "client_secret": client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }},
            scopes,
        )
        creds = flow.run_local_server(port=0)

    # Reemplaza el token solo cuando la escritura haya terminado.
    with NamedTemporaryFile(dir=token_path.parent, delete=False, mode="w", encoding="utf-8") as tmp:
        temp_path = Path(tmp.name)
        try:
            tmp.write(creds.to_json(strip=["client_secret"]))
            tmp.close()
            temp_path.replace(token_path)
        finally:
            temp_path.unlink(missing_ok=True)

    return creds


def get_gmail_service() -> Resource:
    """Return an authorized Gmail API service instance."""
    return build("gmail", "v1", credentials=_get_credentials())


def get_calendar_service() -> Resource:
    """Return an authorized Google Calendar API service instance."""
    return build("calendar", "v3", credentials=_get_credentials())


def get_tasks_service() -> Resource:
    """Return an authorized Google Tasks API service instance."""
    return build("tasks", "v1", credentials=_get_credentials())


def get_drive_service() -> Resource:
    """Return an authorized Google Drive API service instance."""
    return build("drive", "v3", credentials=_get_credentials())


def get_docs_service() -> Resource:
    """Return an authorized Google Docs API service instance."""
    return build("docs", "v1", credentials=_get_credentials())
