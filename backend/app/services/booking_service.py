from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import HTTPException, status
from app.models import Event, Booking, BookingStatus, User


def create_booking_with_lock(
    db: Session,
    event_id: int,
    user_id: int,
    quantity: int
) -> Booking:
    """
    Create a booking with proper concurrency control using row-level locking.
    
    This function uses SELECT FOR UPDATE to lock the event row, preventing
    race conditions when multiple users book tickets simultaneously.
    """
    try:
        # Lock the event row for update
        event = db.query(Event).filter(Event.id == event_id).with_for_update().first()
        
        if not event:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found"
            )
        
        # Calculate remaining tickets
        remaining = event.total_tickets - event.tickets_sold
        
        # Check if enough tickets are available
        if remaining < quantity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Not enough tickets available. Only {remaining} tickets remaining."
            )
        
        # Update tickets sold
        event.tickets_sold += quantity
        
        # Create booking
        booking = Booking(
            user_id=user_id,
            event_id=event_id,
            quantity=quantity,
            status=BookingStatus.CONFIRMED
        )
        
        db.add(booking)
        db.commit()
        db.refresh(booking)
        
        return booking
        
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Booking failed: {str(e)}"
        )
