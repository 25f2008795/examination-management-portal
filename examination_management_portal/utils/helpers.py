from datetime import date
from sqlalchemy.exc import IntegrityError
from core.extensions import db
from core.models import Booking


def book_slot(student, slot):
    # returns an error message, or None if the booking worked
    exam=slot.exam

    # rule 1: booking must be open (status AND dates)
    if not exam.booking_open:
        return "Booking is not open for this examination"

    # rule 2: the slot must have a free seat (no overbooking)
    if slot.status!="Available" or slot.available_seats<=0:
        return "This slot is full"

    # rule 3: the slot date must not be over
    if slot.date<date.today():
        return "This slot date has already passed"

    # rule 4: no duplicate booking for the same examination
    for b in student.bookings:
        if b.exam_id==exam.id and b.status!="Cancelled":
            return "You have already booked this examination"

    booking=Booking(student_id=student.id, slot_id=slot.id, exam_id=exam.id)
    slot.available_seats=slot.available_seats-1
    slot.refresh_status()          # becomes "Full" when seats reach 0
    db.session.add(booking)

    try:
        db.session.commit()
    except IntegrityError:
        # the database unique index stopped a duplicate
        db.session.rollback()
        return "You have already booked this examination"
    return None


def cancel_booking(booking):
    # returns an error message, or None if the cancel worked
    if