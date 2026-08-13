from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Event, User
from app.schemas import EventCreate, EventResponse
from app.auth import get_current_user, require_organizer

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    event_data: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer)
):
    """Create a new event (organizer only)"""
    db_event = Event(
        **event_data.model_dump(),
        created_by=current_user.id
    )
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    
    # Build response with remaining tickets
    return EventResponse.model_construct(
        id=db_event.id,
        title=db_event.title,
        description=db_event.description,
        starts_at=db_event.starts_at,
        venue=db_event.venue,
        total_tickets=db_event.total_tickets,
        tickets_sold=db_event.tickets_sold,
        created_by=db_event.created_by,
        created_at=db_event.created_at,
        remaining_tickets=db_event.total_tickets - db_event.tickets_sold
    )


@router.get("", response_model=List[EventResponse])
def list_events(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all events"""
    events = db.query(Event).offset(skip).limit(limit).all()
    
    response_events = []
    for event in events:
        event_response = EventResponse.model_construct(
            id=event.id,
            title=event.title,
            description=event.description,
            starts_at=event.starts_at,
            venue=event.venue,
            total_tickets=event.total_tickets,
            tickets_sold=event.tickets_sold,
            created_by=event.created_by,
            created_at=event.created_at,
            remaining_tickets=event.total_tickets - event.tickets_sold
        )
        response_events.append(event_response)
    
    return response_events


@router.get("/{event_id}", response_model=EventResponse)
def get_event(event_id: int, db: Session = Depends(get_db)):
    """Get event details"""
    from app.redis import redis_client
    cache_key = f"event:{event_id}:details"
    
    try:
        cached_event = redis_client.get(cache_key)
        if cached_event:
            event_resp = EventResponse.model_validate_json(cached_event)
            # Fetch live remaining tickets from the reservation key
            live_tickets = redis_client.get(f"event:{event_id}:tickets")
            if live_tickets is not None:
                remaining = int(live_tickets)
                event_resp.remaining_tickets = remaining
                event_resp.tickets_sold = event_resp.total_tickets - remaining
            return event_resp
    except Exception:
        pass

    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )
    
    response_data = EventResponse.model_construct(
        id=event.id,
        title=event.title,
        description=event.description,
        starts_at=event.starts_at,
        venue=event.venue,
        total_tickets=event.total_tickets,
        tickets_sold=event.tickets_sold,
        created_by=event.created_by,
        created_at=event.created_at,
        remaining_tickets=event.total_tickets - event.tickets_sold
    )

    try:
        # Cache the details for 60 seconds
        redis_client.setex(cache_key, 60, response_data.model_dump_json())
    except Exception:
        pass
    
    return response_data

