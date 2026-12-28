"""One bounded intent graph. No provider calls inside an owner transaction."""

import re
from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Literal, TypedDict

import httpx
from pydantic import Field

from app.core.errors import ApplicationError
from app.modules.profiles.schemas import Input


class Message(Input):
    message: Annotated[str, Field(min_length=1, max_length=1000)]
    clarification: Annotated[str, Field(max_length=500)] = ""


class Choice(Input):
    tool: Literal[
        "reminder",
        "plan",
        "habit",
        "water",
        "journal",
        "memory",
        "recall",
        "notes",
        "resources",
        "clarify",
    ]
    title: Annotated[str, Field(max_length=1000)] = ""
    day: Literal["today", "tomorrow"] | None = None
    clock: Annotated[str, Field(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")] | None = None
    repeat: Literal["once", "daily"] | None = None
    category: Literal["personal", "work"] = "personal"


class State(TypedDict, total=False):
    message: str
    raw: str
    choice: Choice


def schedule_matches(message: str, choice: Choice) -> bool:
    text = message.lower()
    times = re.findall(
        r"\b(\d{1,2})(?::(\d{2}))?\s*([ap]\.?m\.?(?!\w))|\b(\d{1,2}):(\d{2})\b", text
    )
    if len(times) != 1:
        return False
    hour, minute, suffix, h24, m24 = times[0]
    if suffix:
        if not 1 <= int(hour) <= 12:
            return False
        hours = int(hour) % 12 + (12 if suffix.startswith("p") else 0)
    else:
        hours = int(h24)
    if choice.clock != f"{hours:02}:{int(minute or m24 or '0'):02}":
        return False
    days = re.findall(r"\b(today|tomorrow|yesterday|tonight)\b", text)
    if choice.tool == "plan":
        return days in ([], ["today"])
    repeats = re.findall(r"\b(once|one-time|daily|every day|weekly|monthly)\b", text)
    return days == [choice.day] and repeats in (
        [["once"], ["one-time"]] if choice.repeat == "once" else [["daily"], ["every day"]]
    )


def validate(state: State) -> State:
    choice = Choice.model_validate_json(state["raw"])
    if choice.tool == "reminder" and (
        not choice.clock
        or not choice.day
        or not choice.repeat
        or not choice.title
        or len(choice.title) > 200
    ):
        choice = Choice(tool="clarify")
    if choice.tool == "plan" and (not choice.clock or choice.day != "today"):
        choice = Choice(tool="clarify")
    if choice.tool in {"reminder", "plan"} and not schedule_matches(state["message"], choice):
        choice = Choice(tool="clarify")
    return {"choice": choice}


def interpret(message: str, now: datetime, provider: Callable[[str], str]) -> Choice:
    from langgraph.graph import END, START, StateGraph
    from langsmith import tracing_context

    def extract(state: State) -> State:
        return {"raw": provider(message)}

    with tracing_context(enabled=False):
        try:
            graph = StateGraph(State)
            graph.add_node("extract", extract)
            graph.add_node("validate", validate)
            graph.add_edge(START, "extract")
            graph.add_edge("extract", "validate")
            graph.add_edge("validate", END)
            return Choice.model_validate(graph.compile().invoke({"message": message})["choice"])
        except ApplicationError:
            raise
        except Exception:
            raise ApplicationError(
                503, "assistant_unavailable", "Assistant unavailable. Use direct controls or retry."
            ) from None


def groq(message: str, model: str, key: str, now: datetime) -> str:
    headers = {"Authorization": "Bearer " + key}
    with httpx.Client(
        base_url="https://api.groq.com/openai/v1/", headers=headers, timeout=12, trust_env=False
    ) as client:
        models = client.get("models")
        if models.status_code == 429:
            raise ApplicationError(429)
        models.raise_for_status()
        if not any(m["id"] == model for m in models.json()["data"]):
            raise ApplicationError(503)
        instructions = """Return one JSON object. tool is reminder, plan (disruption until a time today),
habit, water, journal (record work), memory (explicit remember), recall (search memories),
notes (search work notes), resources (learn), or clarify. No other keys except optional title
(exact text copied from the request, no inventions), day (today or tomorrow), clock (local HH:MM),
repeat (once or daily), category (work or personal). For plan give the proposed earliest restart
clock at the end of urgent work today. Use clarify for multiple actions, unclear times, missing
date or recurrence, unsupported actions, or missing information. Never assume repeat. Local now """
        response = client.post(
            "chat/completions",
            json={
                "model": model,
                "temperature": 0,
                "max_tokens": 250,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": instructions + now.isoformat()},
                    {"role": "user", "content": message},
                ],
            },
        )
        if response.status_code == 429:
            raise ApplicationError(429)
        response.raise_for_status()
        return str(response.json()["choices"][0]["message"]["content"])
