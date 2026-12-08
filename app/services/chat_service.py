import json
import re

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from app.agents.graph import agent

def parse_agent_response(message: BaseMessage) -> str:
    incomplete = "No pude completar la consulta. Inténtalo de nuevo."
    if not isinstance(message, AIMessage) or message.tool_calls or message.invalid_tool_calls:
        return incomplete
    content = message.content
    
    if isinstance(content, list):
        text_parts = []
        for part in content:
            if isinstance(part, dict) and "text" in part:
                text_parts.append(part["text"])
            elif isinstance(part, str):
                text_parts.append(part)
        content = "".join(text_parts)

    text = content.strip()
    if not text or re.fullmatch(r"tool call:\s*\w+", text, re.IGNORECASE):
        return incomplete
    if text.startswith("{"):
        try:
            payload = json.loads(text)
        except ValueError:
            return text
        if isinstance(payload.get("name"), str) and (
            isinstance(payload.get("parameters"), dict) or isinstance(payload.get("arguments"), dict)
        ):
            return incomplete
    return text

async def handle_message(session_id: str, message: str) -> dict:
    config = {"configurable": {"thread_id": session_id}}

    result = await agent.ainvoke(
        {"messages": [HumanMessage(content=message)]}, 
        config=config
    )

    last_message = result["messages"][-1]
    
    clean_text = parse_agent_response(last_message)

    return {
        "session_id": session_id, 
        "response": clean_text
    }
