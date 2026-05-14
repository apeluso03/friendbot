import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    created_at: datetime
    is_active: bool

    model_config = {"from_attributes": True}


class BotConfigCreate(BaseModel):
    discord_token: str
    persona_name: str
    response_mode: str = "mention"
    random_response_chance: float = 0.30
    max_history_messages: int = 20


class BotConfigUpdate(BaseModel):
    discord_token: Optional[str] = None
    persona_name: Optional[str] = None
    response_mode: Optional[str] = None
    random_response_chance: Optional[float] = None
    max_history_messages: Optional[int] = None


class BotConfigResponse(BaseModel):
    id: uuid.UUID
    persona_name: str
    response_mode: str
    random_response_chance: float
    max_history_messages: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ExampleCountResponse(BaseModel):
    count: int


class SubscriptionStatusResponse(BaseModel):
    status: str
    current_period_end: Optional[datetime] = None
    stripe_customer_id: Optional[str] = None


class CheckoutResponse(BaseModel):
    url: str


class DashboardResponse(BaseModel):
    bot: Optional[BotConfigResponse] = None
    subscription: Optional[SubscriptionStatusResponse] = None
    example_count: int = 0
