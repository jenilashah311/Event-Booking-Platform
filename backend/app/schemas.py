from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional
from app.models import UserRole, BookingStatus


# User Schemas
class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)
    role: UserRole = UserRole.USER


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(UserBase):
    id: int
    role: UserRole
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


# Event Schemas
class EventBase(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    starts_at: datetime
    venue: str = Field(..., min_length=1)
    total_tickets: int = Field(..., gt=0)


class EventCreate(EventBase):
    pass


class EventResponse(EventBase):
    id: int
    tickets_sold: int
    created_by: int
    created_at: datetime
    remaining_tickets: int

    class Config:
        from_attributes = True


# Booking Schemas
class BookingCreate(BaseModel):
    quantity: int = Field(default=1, gt=0)


class BookingResponse(BaseModel):
    id: int
    user_id: int
    event_id: int
    quantity: int
    status: BookingStatus
    created_at: datetime
    event: Optional[EventResponse] = None

    class Config:
        from_attributes = True


class BookingWithUser(BookingResponse):
    user: UserResponse

    class Config:
        from_attributes = True
