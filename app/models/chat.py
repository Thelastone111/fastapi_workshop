from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from pydantic import BaseModel, Field, field_validator
from app.models import Base


# Модель сессии
class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="sessions")
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")


# Модель сообщения
class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False)
    sender = Column(String(32), nullable=False)
    text = Column(String(2000), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    session = relationship("Session", back_populates="messages")


# Схемы чата
class SessionOut(BaseModel):
    id: int
    user_id: int
    created_at: datetime
    model_config = {"from_attributes": True}


class MessageCreate(BaseModel):
    session_id: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Текст сообщения не может быть пустым")
        return cleaned


class MessageOut(BaseModel):
    id: int
    session_id: int
    sender: str
    text: str
    created_at: datetime
    model_config = {"from_attributes": True}


class ChatResponse(BaseModel):
    user_message: MessageOut
    bot_message: MessageOut
