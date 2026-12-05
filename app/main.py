"""Torrent server. Run locally with:  uvicorn app.main:app --reload"""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from typing import Literal

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.crowd import CrowdState, main_route
from app.graph import load_graph
from app.ai import MAX_AUDIO, explain, parse_request, parse_voice
from app import demo
from app.routing import find_routes, plan

load_dotenv()

SENSOR_TOKEN = os.getenv("SENSOR_TOKEN", "")
try:
    PACKED_COUNT = max(1, int(os.getenv("PACKED_COUNT", "60")))
except ValueError:
    PACKED_COUNT = 60

app = FastAPI(title="Torrent")
graph = load_graph()                      # from data/graph.graphml, never downloads
start_node, end_node, main_edges = main_route(graph)
node_lists = find_routes(graph, start_node, end_node, main_edges)   # fast / hybrid / calm, once
crowd = CrowdState(PACKED_COUNT)
last_choice = {}  # (preference, max_minutes, scene) -> last recommendation, for the sticky rule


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
    scene: Literal[demo.NAMES] = "none",              # a scripted demo scene, or "none" = live count
):
    return route_answer(preference, max_minutes, request, wait=False, scene=scene)  # polled every 3 s: never wait for Gemini


class AskRequest(BaseModel):
    text: str = Field(default="", max_length=1000)


@app.post("/api/ask")
def ask(req: AskRequest):
    """Free text -> Gemini JSON settings -> route -> one-sentence explanation."""
    parsed = parse_request(req.text)
    return {**route_answer(parsed["preference"], parsed["max_minutes"], parsed["summary"], scene=parsed["scene"]),
            "parsed": parsed}


AUDIO_TYPES = ("audio/wav", "audio/x-wav", "audio/wave")


@app.post("/api/voice")
async def voice(request: Request):
    """A short WAV voice clip -> Gemini listens -> same answer as /api/ask, plus the transcript."""
    mime = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if mime not in AUDIO_TYPES:
        raise HTTPException(415, "Send the recording as audio/wav")
    audio = await request.body()
    if len(audio) < 1000:
        raise HTTPException(400, "Recording is empty or too short")
    if len(audio) > MAX_AUDIO:
        raise HTTPException(413, "Recording is too long (keep it under about 30 s)")
    parsed = parse_voice(audio, "audio/wav")
    if parsed is None:
        raise HTTPException(422, "Couldn't understand that. Try again, or type your request.")
    return {**route_answer(parsed["preference"], parsed["max_minutes"], parsed["summary"], scene=parsed["scene"]),
            "parsed": parsed}


def route_answer(preference="balanced", max_minutes=None, request_summary="", wait=True, scene="none"):
    # A demo scene uses its simulated count; otherwise the live Bluetooth count.
    now = demo.crowd_summary(scene) if scene in demo.SCENES else crowd.summary()
    key = (preference, max_minutes, scene)
    result = plan(graph, node_lists, main_edges, now["level"], preference, max_minutes,
                  previous=last_choice.get(key))
    last_choice[key] = result["recommended"]
    sentence, source = explain(result, now, request_summary, wait)
    to_venue = now.get("scene") == "arrive"
    if to_venue:
        demo.reverse_routes(result)
    return {**result, "crowd_now": now, "direction": "to_venue" if to_venue else "to_mrt",
            "explanation": sentence, "explanation_source": source}


PAGE = Path(__file__).resolve().parent / "static" / "index.html"


@app.get("/")
def page():
    return FileResponse(PAGE)


app.mount("/static", StaticFiles(directory=PAGE.parent), name="static")   # street.js (3D view)


@app.get("/health")
def health():
    return {"ok": True, "graph_points": len(graph)}
