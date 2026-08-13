from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models import Event, Booking, BookingStatus
from app.redis import redis_client


LUA_RESERVE_TICKETS = """
local ticket_key = KEYS[1]
local quantity = tonumber(ARGV[1])
local total_tickets = tonumber(ARGV[2])
local tickets_sold = tonumber(ARGV[3])

local current = redis.call('get', ticket_key)
if not current then
    local remaining = total_tickets - tickets_sold
    redis.call('set', ticket_key, remaining)
    current = remaining
else
    current = tonumber(current)
end

if current >= quantity then
    local new_remaining = current - quantity
    redis.call('set', ticket_key, new_remaining)
    return new_remaining
else
    return -1
end
"""


import threading

db_lock = threading.Lock()


def create_booking_with_lock(
    db: Session,
    event_id: int,
    user_id: int,
    quantity: int
) -> Booking:
    """
    Create a booking with proper concurrency control using Redis atomic reservation.
    
    This function uses a Lua script to reserve tickets in Redis first.
    If successful, it commits to PostgreSQL, completely removing row locks.
    """
    with db_lock:
        event = db.query(Event).filter(Event.id == event_id).first()
        
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )
    
    redis_key = f"event:{event_id}:tickets"
    redis_success = False
    
    try:
        # Execute atomic reservation in Redis
        # Returns new remaining tickets, or -1 if insufficient
        res = redis_client.eval(
            LUA_RESERVE_TICKETS,
            1,
            redis_key,
            quantity,
            event.total_tickets,
            event.tickets_sold
        )
        
        if res == -1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Not enough tickets available."
            )
        redis_success = True
    except HTTPException:
        raise
    except Exception as e:
        # Fallback to database checks if Redis is down
        with db_lock:
            remaining = event.total_tickets - event.tickets_sold
        if remaining < quantity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Not enough tickets available. Only {remaining} remaining."
            )

    try:
        with db_lock:
            # Atomic database increment for tickets_sold
            db.query(Event).filter(Event.id == event_id).update(
                {Event.tickets_sold: Event.tickets_sold + quantity}
            )
            
            booking = Booking(
                user_id=user_id,
                event_id=event_id,
                quantity=quantity,
                status=BookingStatus.CONFIRMED
            )
            
            db.add(booking)
            db.commit()
            db.expire(event)
            db.refresh(booking)
        
        return booking
        
    except Exception as e:
        with db_lock:
            db.rollback()
        # Compensating transaction to refund tickets in Redis
        if redis_success:
            try:
                redis_client.incrby(redis_key, quantity)
            except Exception:
                pass
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Booking failed: {str(e)}"
        )




