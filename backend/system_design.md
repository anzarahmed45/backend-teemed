# System Design — TeleMed (short)

This document briefly summarizes architecture and scaling notes.

## High-level Architecture
- Frontend: React + TypeScript
- Backend: Flask (Python) with REST APIs
- Database: SQLite for demo; PostgreSQL recommended in production.

## Database Design
- Slot table (id, doctor, start_time, total)
- Booking table (id, slot_id, user_name, status, expires_at)
- In production: use Postgres with proper transactions and row-level FOR UPDATE.

## Concurrency Control
- Demo: application-level LOCK + SQL transaction.
- Prod: Use DB transactions + `SELECT ... FOR UPDATE`, or optimistic locking via version columns, or a message queue to serialize bookings.

## Scaling
- Move DB to managed Postgres, enable read replicas.
- Use Redis for caching slot availability.
- Use background worker (Celery/RabbitMQ) for expiry and heavy tasks.
