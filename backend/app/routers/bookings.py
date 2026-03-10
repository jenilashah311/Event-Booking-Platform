from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from app.db import get_db
from app.models import Booking, Event, User
from app.schemas import BookingCreate, BookingResponse, BookingWithUser
from app.auth import get_current_user, require_organizer
from app.services.booking_service import create_booking_with_lock

router = APIRouter(prefix="/events", tags=["bookings"])


@router.post("/{event_id}/book", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def book_event(
    event_id: int,
    booking_data: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Book tickets for an event.
    
    Uses row-level locking to prevent double-booking when multiple users
    attempt to book simultaneously.
    """
    booking = create_booking_with_lock(
        db=db,
        event_id=event_id,
        user_id=current_user.id,
        quantity=booking_data.quantity
    )
    
    # Refresh to get the event relationship
    db.refresh(booking)
    
    # Build response with event details
    from app.schemas import EventResponse
    response = BookingResponse.model_construct(
        id=booking.id,
        user_id=booking.user_id,
        event_id=booking.event_id,
        quantity=booking.quantity,
        status=booking.status,
        created_at=booking.created_at
    )
    if booking.event:
        event_response = EventResponse.model_construct(
            id=booking.event.id,
            title=booking.event.title,
            description=booking.event.description,
            starts_at=booking.event.starts_at,
            venue=booking.event.venue,
            total_tickets=booking.event.total_tickets,
            tickets_sold=booking.event.tickets_sold,
            created_by=booking.event.created_by,
            created_at=booking.event.created_at,
            remaining_tickets=booking.event.total_tickets - booking.event.tickets_sold
        )
        response.event = event_response
    
    return response


@router.get("/{event_id}/bookings", response_model=List[BookingWithUser])
def get_event_bookings(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer)
):
    """Get all bookings for an event (organizer only)"""
    # Check if event exists and belongs to organizer
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )
    
    if event.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view bookings for your own events"
        )
    
    bookings = (
        db.query(Booking)
        .filter(Booking.event_id == event_id)
        .options(joinedload(Booking.user))
        .all()
    )
    
    # Build response with user details
    response_bookings = []
    for booking in bookings:
        from app.schemas import UserResponse
        user_response = UserResponse.model_validate(booking.user) if booking.user else None
        booking_response = BookingWithUser.model_construct(
            id=booking.id,
            user_id=booking.user_id,
            event_id=booking.event_id,
            quantity=booking.quantity,
            status=booking.status,
            created_at=booking.created_at,
            user=user_response
        )
        response_bookings.append(booking_response)
    
    return response_bookings


@router.get("/bookings/me", response_model=List[BookingResponse])
def get_my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get current user's bookings"""
    bookings = (
        db.query(Booking)
        .filter(Booking.user_id == current_user.id)
        .options(joinedload(Booking.event))
        .all()
    )
    
    # Add event details to response
    response_bookings = []
    for booking in bookings:
        booking_response = BookingResponse.model_construct(
            id=booking.id,
            user_id=booking.user_id,
            event_id=booking.event_id,
            quantity=booking.quantity,
            status=booking.status,
            created_at=booking.created_at
        )
        if booking.event:
            from app.schemas import EventResponse
            event_response = EventResponse.model_construct(
                id=booking.event.id,
                title=booking.event.title,
                description=booking.event.description,
                starts_at=booking.event.starts_at,
                venue=booking.event.venue,
                total_tickets=booking.event.total_tickets,
                tickets_sold=booking.event.tickets_sold,
                created_by=booking.event.created_by,
                created_at=booking.event.created_at,
                remaining_tickets=booking.event.total_tickets - booking.event.tickets_sold
            )
            booking_response.event = event_response
        response_bookings.append(booking_response)
    
    return response_bookings
