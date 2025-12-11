from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta
import threading
import time
import os

app = Flask(__name__)
DB_URL = os.environ.get("DATABASE_URL", "sqlite:///telemed.db")
app.config['SQLALCHEMY_DATABASE_URI'] = DB_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Slot(db.Model):
    __tablename__ = 'slots'
    id = db.Column(db.Integer, primary_key=True)
    doctor = db.Column(db.String, nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    total = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Booking(db.Model):
    __tablename__ = 'bookings'
    id = db.Column(db.Integer, primary_key=True)
    slot_id = db.Column(db.Integer, db.ForeignKey('slots.id'), nullable=False)
    user_name = db.Column(db.String, nullable=False)
    status = db.Column(db.String, nullable=False, default='PENDING')  # PENDING, CONFIRMED, FAILED
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)

db.create_all()

LOCK = threading.Lock()

@app.route('/admin/create_slot', methods=['POST'])
def create_slot():
    data = request.json or {}
    doctor = data.get('doctor')
    start_time = data.get('start_time')  # ISO string
    total = int(data.get('total', 1))
    if not doctor or not start_time:
        return jsonify({"error":"doctor and start_time required"}), 400
    try:
        st = datetime.fromisoformat(start_time)
    except Exception:
        return jsonify({"error":"start_time must be ISO format"}), 400
    slot = Slot(doctor=doctor, start_time=st, total=total)
    db.session.add(slot)
    db.session.commit()
    return jsonify({"ok": True, "slot_id": slot.id}), 201

@app.route('/slots', methods=['GET'])
def list_slots():
    slots = Slot.query.order_by(Slot.start_time).all()
    result = []
    for s in slots:
        booked = Booking.query.filter(Booking.slot_id==s.id, Booking.status=='CONFIRMED').count()
        pending = Booking.query.filter(Booking.slot_id==s.id, Booking.status=='PENDING').count()
        result.append({
            "id": s.id,
            "doctor": s.doctor,
            "start_time": s.start_time.isoformat(),
            "total": s.total,
            "confirmed": booked,
            "pending": pending,
            "available": max(0, s.total - booked - pending)
        })
    return jsonify(result)

@app.route('/book', methods=['POST'])
def book_slot():
    # Booking must be atomic and avoid overbooking
    data = request.json or {}
    slot_id = data.get('slot_id')
    user_name = data.get('user_name', 'anonymous')
    if not slot_id:
        return jsonify({"error":"slot_id required"}), 400

    # Use DB transaction + application-level lock for SQLite safe concurrency
    with LOCK:
        slot = Slot.query.filter_by(id=slot_id).with_for_update().first()
        if not slot:
            return jsonify({"error":"slot not found"}), 404
        confirmed = Booking.query.filter_by(slot_id=slot.id, status='CONFIRMED').count()
        pending = Booking.query.filter_by(slot_id=slot.id, status='PENDING').count()
        available = slot.total - confirmed - pending
        if available <= 0:
            # No slots available
            b = Booking(slot_id=slot.id, user_name=user_name, status='FAILED', created_at=datetime.utcnow())
            db.session.add(b)
            db.session.commit()
            return jsonify({"status":"FAILED", "message":"No slots available"}), 409

        # create a pending booking that expires in 2 minutes
        expires = datetime.utcnow() + timedelta(seconds=int(os.environ.get("BOOKING_TIMEOUT_SECONDS", 120)))
        b = Booking(slot_id=slot.id, user_name=user_name, status='PENDING', expires_at=expires)
        db.session.add(b)
        db.session.commit()
        # Simulate immediate confirmation for demo; in production you'd verify payment etc.
        b.status = 'CONFIRMED'
        db.session.commit()
        return jsonify({"status":"CONFIRMED", "booking_id": b.id}), 201

def expire_bookings_worker():
    while True:
        now = datetime.utcnow()
        expired = Booking.query.filter(Booking.status=='PENDING', Booking.expires_at <= now).all()
        if expired:
            for b in expired:
                b.status = 'FAILED'
                db.session.add(b)
            db.session.commit()
        time.sleep(5)

# Start background thread (only for development/demo)
t = threading.Thread(target=expire_bookings_worker, daemon=True)
t.start()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
