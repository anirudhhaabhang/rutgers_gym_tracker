# Rutgers Gym Tracker (Backend)

A schedule-aware Python poller + FastAPI server that tracks Google Maps busyness for the five Rutgers–New Brunswick Recreation Centers and caches the results locally in `rutgers_gym_busyness.json`.

## Folder Structure
```
rutgers_gym_tracker/
├── poll_gyms.py                 # Background poller (schedule & holiday aware)
├── api.py                       # FastAPI server exposing /api/gyms
├── rutgers_gym_busyness.json    # Auto-updated JSON cache
├── requirements.txt             # Python dependencies
└── README.md                    # Setup instructions
```

## Quick Start

1. **Create and activate a virtual environment (recommended):**
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
   *(Requires Python 3.10+ and `git` installed to pull `LivePopularTimes` from GitHub.)*

3. **Run both scripts in two separate terminal windows (with `.venv` activated):**
   - **Terminal 1 (poller):**
     ```bash
     python poll_gyms.py
     ```
   - **Terminal 2 (API server):**
     ```bash
     uvicorn api:app --reload --port 8000
     ```

4. **Test the API:**
   Open `http://localhost:8000/api/gyms` in your browser.
