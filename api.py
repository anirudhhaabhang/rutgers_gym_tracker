import json
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Rutgers Gym Busyness API")

# Allow your frontend to fetch data from any origin during development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

DATA_FILE = Path(__file__).resolve().parent / "rutgers_gym_busyness.json"


@app.get("/")
def root():
    return {"status": "ok", "endpoint": "/api/gyms"}


@app.get("/api/gyms")
def get_gyms():
    if not DATA_FILE.exists():
        return {"updated_at": None, "timezone": "America/New_York", "gyms": {}}
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))
