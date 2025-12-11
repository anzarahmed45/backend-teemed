# TeleMed Backend (Flask)

## Overview
A small Flask backend to manage doctor slots and bookings. Built for the Modex assessment-style project.

## Setup (local)
1. Create virtualenv: `python -m venv venv && source venv/bin/activate`
2. Install: `pip install -r requirements.txt`
3. Run: `export FLASK_APP=app.py && flask run` or `python app.py`
4. Default DB: sqlite file `telemed.db` created in working directory.

## Endpoints
- `POST /admin/create_slot` JSON `{ "doctor": "Dr A", "start_time": "2025-12-15T14:00:00", "total": 3 }`
- `GET /slots` lists slots with availability
- `POST /book` JSON `{ "slot_id": 1, "user_name": "Alice" }`

## Concurrency
- Uses a Python threading.Lock around critical booking path and DB transactions to avoid overbooking in SQLite (suitable for demo).
- For production, use PostgreSQL with row-level locking or advisory locks; see system_design.md.

