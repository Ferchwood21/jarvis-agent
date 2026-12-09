from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def respond(message: str) -> str:
    """Responde al usuario en el chat. Úsala para saludos, agradecimientos y conversación general."""
    return message


def get_current_datetime(timezone: str = "America/Mexico_City") -> str:
    """Consulta la fecha, el día y la hora actuales en una zona horaria IANA."""
    try:
        now = datetime.now(ZoneInfo(timezone))
    except (ValueError, ZoneInfoNotFoundError):
        return f"Zona horaria desconocida: {timezone}. Usa una zona como America/Mexico_City."

    weekdays = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
    return f"{weekdays[now.weekday()]}, {now:%Y-%m-%d %H:%M:%S %z} ({timezone})"
