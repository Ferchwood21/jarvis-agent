"""Cada función con @tool expone al agente una operación de services."""

from langchain_core.tools import tool

from app.services import general
from app.services.google import calendar, docs, drive, gmail, tasks
from app.services.research import academic_search_tools as academic
from app.services.research import web_search_tools as web
from app.services.research import writer_tools as reports


# Conversación y fecha

@tool(return_direct=True)
def respond(message: str) -> str:
    """Entrega texto en el chat, incluidos borradores de correo, explicaciones, saludos y resúmenes."""
    return general.respond(message)


@tool
def get_current_datetime(timezone: str = "America/Mexico_City") -> str:
    """Consulta la fecha, el día y la hora actuales en una zona horaria IANA."""
    return general.get_current_datetime(timezone)


# Google Calendar

@tool(return_direct=True)
def calendar_summary(*, today: bool) -> str:
    """Responde directamente con el resumen de la agenda de hoy o de los próximos siete días."""
    return calendar.calendar_summary(today=today)


@tool
def list_events(max_results: int = 10, days_ahead: int = 7) -> str:
    """Lista los próximos eventos del calendario."""
    return calendar.google_list_events(max_results, days_ahead)


@tool
def create_event(
    title: str,
    start_datetime: str,
    end_datetime: str,
    description: str = "",
    attendees: list[str] | None = None,
    add_meet: bool = False,
) -> str:
    """Crea un evento en Google Calendar con inicio y fin en formato ISO 8601."""
    return calendar.google_create_event(
        title=title,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
        description=description,
        attendees=attendees,
        add_meet=add_meet,
    )


@tool
def update_event(
    event_id: str,
    title: str | None = None,
    start_datetime: str | None = None,
    end_datetime: str | None = None,
    description: str | None = None,
) -> str:
    """Actualiza un evento por ID. Usa el formato ISO 8601 para el inicio y el fin."""
    return calendar.google_update_event(
        event_id=event_id,
        title=title,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
        description=description,
    )


@tool
def delete_event(event_id: str) -> str:
    """Elimina un evento de Google Calendar."""
    return calendar.google_delete_event(event_id)


@tool
def find_free_slots(
    date: str, duration_minutes: int = 60, working_hours: tuple = (9, 18)
) -> str:
    """Busca huecos libres para una fecha YYYY-MM-DD dentro del horario indicado."""
    return calendar.google_find_free_slots(
        date=date,
        duration_minutes=duration_minutes,
        working_hours=working_hours,
    )


# Gmail

@tool
def send_email(to: str, subject: str, body: str) -> str:
    """Envía un correo electrónico a través de Gmail."""
    return gmail.google_send_email(to=to, subject=subject, body=body)


@tool
def list_emails(max_results: int = 10, query: str = "") -> str:
    """Lista correos de Gmail y permite filtrar con una consulta de búsqueda de Gmail."""
    return gmail.google_list_emails(max_results, query)


@tool
def read_email(message_id: str) -> str:
    """Lee el contenido completo de un correo."""
    return gmail.google_read_email(message_id)


@tool
def reply_email(message_id: str, body: str) -> str:
    """Responde a un correo existente manteniendo el hilo."""
    return gmail.google_reply_email(message_id, body)


@tool
def mark_as_read(message_id: str) -> str:
    """Marca un correo como leído."""
    return gmail.google_mark_as_read(message_id)


@tool
def archive_email(message_id: str) -> str:
    """Archiva un correo (quita de la bandeja de entrada)."""
    return gmail.google_archive_email(message_id)


# Google Tasks

@tool
def list_task_lists() -> str:
    """Lista todas las listas de tareas disponibles."""
    return tasks.google_list_task_lists()


@tool
def list_tasks(tasklist_id: str = "@default", show_completed: bool = False) -> str:
    """Lista las tareas de una lista específica."""
    return tasks.google_list_tasks(tasklist_id, show_completed)


@tool
def create_task(
    title: str,
    notes: str = "",
    due_date: str | None = None,
    tasklist_id: str = "@default",
) -> str:
    """Crea una tarea en Google Tasks con fecha límite opcional en formato YYYY-MM-DD."""
    return tasks.google_create_task(
        title=title,
        notes=notes,
        due_date=due_date,
        tasklist_id=tasklist_id,
    )


@tool
def complete_task(task_id: str, tasklist_id: str = "@default") -> str:
    """Marca una tarea como completada."""
    return tasks.google_complete_task(task_id, tasklist_id)


@tool
def update_task(
    task_id: str,
    tasklist_id: str = "@default",
    title: str | None = None,
    notes: str | None = None,
    due_date: str | None = None,
) -> str:
    """Actualiza una tarea. Usa YYYY-MM-DD si cambias la fecha límite."""
    return tasks.google_update_task(
        task_id=task_id,
        tasklist_id=tasklist_id,
        title=title,
        notes=notes,
        due_date=due_date,
    )


@tool
def delete_task(task_id: str, tasklist_id: str = "@default") -> str:
    """Elimina una tarea de Google Tasks."""
    return tasks.google_delete_task(task_id, tasklist_id)


# Google Drive

@tool
def list_files(
    max_results: int = 10,
    query: str = "",
    folder_id: str | None = None,
) -> str:
    """Lista archivos de Drive por carpeta o filtro de búsqueda de Google Drive."""
    return drive.google_list_files(max_results=max_results, query=query, folder_id=folder_id)


@tool
def search_files(search_term: str, max_results: int = 10) -> str:
    """Busca archivos en Google Drive por nombre o contenido."""
    return drive.google_search_files(search_term, max_results)


@tool
def read_file(file_id: str) -> str:
    """Lee un archivo de Google Drive. Admite Google Docs, Sheets y texto plano."""
    return drive.google_read_file(file_id)


@tool
def create_document(title: str, content: str = "", folder_id: str | None = None) -> str:
    """Crea un nuevo Google Doc en Drive."""
    return drive.google_create_document(title=title, content=content, folder_id=folder_id)


@tool
def upload_file(
    file_path: str,
    file_name: str,
    mime_type: str = "application/octet-stream",
    folder_id: str | None = None,
) -> str:
    """Sube un archivo local a Google Drive."""
    return drive.google_upload_file(
        file_path=file_path,
        file_name=file_name,
        mime_type=mime_type,
        folder_id=folder_id,
    )


@tool
def delete_file(file_id: str) -> str:
    """Elimina un archivo de Google Drive moviéndolo a la papelera."""
    return drive.google_delete_file(file_id)


@tool
def share_file(file_id: str, email: str, role: str = "reader") -> str:
    """Comparte un archivo de Drive con el rol reader, writer o commenter."""
    return drive.google_share_file(file_id=file_id, email=email, role=role)


# Google Docs

@tool
def docs_get(document_id: str) -> str:
    """Obtiene el contenido completo de un Google Doc."""
    return docs.google_docs_get(document_id)


@tool
def docs_create(title: str, content: str = "", folder_id: str | None = None) -> str:
    """Crea un nuevo Google Doc con contenido inicial."""
    return docs.google_docs_create(title=title, content=content, folder_id=folder_id)


@tool
def docs_append(document_id: str, content: str) -> str:
    """Agrega texto al final de un Google Doc existente."""
    return docs.google_docs_append(document_id, content)


@tool
def docs_replace_text(document_id: str, old_text: str, new_text: str) -> str:
    """Reemplaza un texto específico dentro de un Google Doc."""
    return docs.google_docs_replace_text(
        document_id=document_id,
        old_text=old_text,
        new_text=new_text,
    )


@tool
def docs_insert_at(document_id: str, content: str, index: int = 1) -> str:
    """Inserta texto en un Google Doc. El índice 1 es el inicio del documento."""
    return docs.google_docs_insert_at(document_id=document_id, content=content, index=index)


@tool
def docs_clear(document_id: str) -> str:
    """Borra todo el contenido de un Google Doc."""
    return docs.google_docs_clear(document_id)


@tool
def docs_overwrite(document_id: str, new_content: str) -> str:
    """Reemplaza todo el contenido de un Google Doc con texto nuevo."""
    return docs.google_docs_overwrite(document_id, new_content)


# Búsqueda web

@tool
def duckduckgo_search(query: str) -> str:
    """Realiza una búsqueda general en la web usando DuckDuckGo."""
    return web.duckduckgo_search(query)


@tool
def duckduckgo_search_results(query: str, max_results: int = 5) -> str:
    """Busca en la web y retorna resultados detallados con título, link y snippet."""
    return web.duckduckgo_search_results(query, max_results)


@tool
def tavily_search(query: str, max_results: int = 5) -> str:
    """Busca en la web con Tavily y devuelve fuentes y contenido relevante."""
    return web.tavily_search(query, max_results)


@tool
def tavily_get_page_content(url: str) -> str:
    """Extrae el contenido completo de una página web usando Tavily."""
    return web.tavily_get_page_content(url)


@tool
def wikipedia_search(query: str) -> str:
    """Busca un tema en Wikipedia y devuelve un resumen."""
    return web.wikipedia_search(query)


@tool
def wikipedia_get_full_article(query: str) -> str:
    """Obtiene el artículo completo de Wikipedia sobre un tema."""
    return web.wikipedia_get_full_article(query)


# Búsqueda académica

@tool
def arxiv_search(query: str, max_results: int = 5) -> str:
    """Busca artículos científicos en arXiv y devuelve sus resúmenes y enlaces."""
    return academic.arxiv_search(query, max_results)


@tool
def arxiv_get_paper(arxiv_id: str) -> str:
    """Consulta un artículo de arXiv por su identificador o URL de resumen."""
    return academic.arxiv_get_paper(arxiv_id)


@tool
def pubmed_search(query: str, max_results: int = 5) -> str:
    """Busca publicaciones médicas y científicas en PubMed."""
    return academic.pubmed_search(query, max_results)


@tool
def semantic_scholar_search(query: str, max_results: int = 5) -> str:
    """Busca artículos científicos y métricas de citación en Semantic Scholar."""
    return academic.semantic_scholar_search(query, max_results)


@tool
def semantic_scholar_get_citations(paper_id: str, max_results: int = 10) -> str:
    """Obtiene las referencias citadas por un paper específico en Semantic Scholar."""
    return academic.semantic_scholar_get_citations(paper_id, max_results)


# Informes

@tool
def write_markdown_report(title: str, content: str) -> str:
    """Guarda un informe en un archivo .md cuando el usuario pide un archivo Markdown."""
    return reports.write_markdown_report(title, content)


@tool
def write_docx_report(title: str, content: str, references: list[str] | None = None) -> str:
    """Genera un informe Word con contenido Markdown y referencias opcionales."""
    return reports.write_docx_report(title=title, content=content, references=references)


@tool
def write_pdf_report(title: str, content: str, references: list[str] | None = None) -> str:
    """Genera un informe PDF con contenido Markdown y referencias opcionales."""
    return reports.write_pdf_report(title=title, content=content, references=references)


@tool
def format_apa_reference(
    authors: str,
    year: str,
    title: str,
    journal: str = "",
    volume: str = "",
    pages: str = "",
    doi: str = "",
    url: str = "",
) -> str:
    """Formatea una referencia bibliográfica en estilo APA 7ma edición."""
    return reports.format_apa_reference(
        authors=authors,
        year=year,
        title=title,
        journal=journal,
        volume=volume,
        pages=pages,
        doi=doi,
        url=url,
    )


TOOLS = [
    respond,
    get_current_datetime,
    calendar_summary,
    list_events,
    create_event,
    update_event,
    delete_event,
    find_free_slots,
    send_email,
    list_emails,
    read_email,
    reply_email,
    mark_as_read,
    archive_email,
    list_task_lists,
    list_tasks,
    create_task,
    complete_task,
    update_task,
    delete_task,
    list_files,
    search_files,
    read_file,
    create_document,
    upload_file,
    delete_file,
    share_file,
    docs_get,
    docs_create,
    docs_append,
    docs_replace_text,
    docs_insert_at,
    docs_clear,
    docs_overwrite,
    duckduckgo_search,
    duckduckgo_search_results,
    tavily_search,
    tavily_get_page_content,
    wikipedia_search,
    wikipedia_get_full_article,
    arxiv_search,
    arxiv_get_paper,
    pubmed_search,
    semantic_scholar_search,
    semantic_scholar_get_citations,
    write_markdown_report,
    write_docx_report,
    write_pdf_report,
    format_apa_reference,
]
