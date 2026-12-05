"""Torrent server. Run locally with:  uvicorn app.main:app --reload"""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from typing import Literal

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.crowd import CrowdState, main_route
from app.graph import load_graph
from app.ai import explain, parse_request
from app.routing import plan

load_dotenv()

SENSOR_TOKEN = os.getenv("SENSOR_TOKEN", "")
try:
    PACKED_COUNT = max(1, int(os.getenv("PACKED_COUNT", "60")))
except ValueError:
    PACKED_COUNT = 60

app = FastAPI(title="Torrent")
graph = load_graph()                      # from data/graph.graphml, never downloads
start_node, end_node, main_edges = main_route(graph)
crowd = CrowdState(PACKED_COUNT)
last_choice = {}  # (preference, max_minutes) -> last recommendation, for the sticky rule


class SensorReading(BaseModel):
    count: int = Field(strict=True, ge=0, le=5000)  # whole number, 0 to 5000


@app.post("/sensor")
def post_sensor(reading: SensorReading, x_sensor_token: str = Header(default="")):
    if not SENSOR_TOKEN:
        raise HTTPException(503, "Server has no SENSOR_TOKEN set")
    if not secrets.compare_digest(x_sensor_token, SENSOR_TOKEN):
        raise HTTPException(401, "Wrong or missing X-Sensor-Token")
    crowd.update(reading.count)
    return {"ok": True, **crowd.summary()}


@app.get("/api/crowd")
def get_crowd():
    return {**crowd.summary(), "main_route_segments": len(main_edges)}


@app.get("/api/route")
def get_route(
    preference: Literal["speed", "balanced", "calm"] = "balanced",
    max_minutes: float | None = Query(default=None, gt=0, le=120),
    request: str = Query(default="", max_length=80),  # Gemini's summary of what the user asked
):
    return route_answer(preference, max_minutes, request, wait=False)  # polled every 3 s: never wait for Gemini


class AskRequest(BaseModel):
    text: str = Field(default="", max_length=1000)


@app.post("/api/ask")
def ask(req: AskRequest):
    """Free text -> Gemini JSON settings -> route -> one-sentence explanation."""
    parsed = parse_request(req.text)
    return {**route_answer(parsed["preference"], parsed["max_minutes"], parsed["summary"]), "parsed": parsed}


def route_answer(preference="balanced", max_minutes=None, request_summary="", wait=True):
    key = (preference, max_minutes)
    result = plan(graph, start_node, end_node, main_edges, crowd.level(), preference, max_minutes,
                  previous=last_choice.get(key))
    last_choice[key] = result["recommended"]
    now = crowd.summary()
    sentence, source = explain(result, now, request_summary, wait)
    return {**result, "crowd_now": now, "explanation": sentence, "explanation_source": source}


PAGE = Path(__file__).resolve().parent / "static" / "index.html"


@app.get("/")
def page():
    return FileResponse(PAGE)


@app.get("/health")
def health():
    return {"ok": True, "graph_points": len(graph)}
