from fastapi import APIRouter, HTTPException, Path
from app.api.deps import SessionDep, CurrentUserDep
from app.models.chat import SessionOut, MessageCreate, MessageOut, ChatResponse
from app.repositories.chat import (
    create_chat_session,
    get_chat_session,
    get_user_sessions,
    add_message_pair,
    get_session_messages,
    clear_session_messages,
)

router = APIRouter(tags=["chat"])


# Создание сессии
@router.post("/chat/session", response_model=SessionOut, status_code=201, summary="Создать новую сессию")
async def create_session(session: SessionDep, current_user: CurrentUserDep) -> SessionOut:
    return await create_chat_session(session, current_user.id)


@router.get("/chat/sessions", response_model=list[SessionOut], summary="Список сессий пользователя")
async def list_sessions(session: SessionDep, current_user: CurrentUserDep) -> list[SessionOut]:
    return await get_user_sessions(session, current_user.id)


# Отправка сообщения
@router.post("/chat/message", response_model=ChatResponse, summary="Отправить сообщение боту")
async def send_message(
    session: SessionDep,
    current_user: CurrentUserDep,
    message_in: MessageCreate,
) -> ChatResponse:
    chat_session = await get_chat_session(session, message_in.session_id)
    if not chat_session:
        raise HTTPException(status_code=404, detail="Сессия не найдена")
    if chat_session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к данной сессии")

    user_msg, bot_msg = await add_message_pair(session, message_in.session_id, message_in.text)
    return ChatResponse(user_message=user_msg, bot_message=bot_msg)


# История диалога
@router.get("/chat/history/{session_id}", response_model=list[MessageOut], summary="Получить историю диалога")
async def get_history(
    session: SessionDep,
    current_user: CurrentUserDep,
    session_id: int = Path(gt=0),
) -> list[MessageOut]:
    chat_session = await get_chat_session(session, session_id)
    if not chat_session:
        raise HTTPException(status_code=404, detail="Сессия не найдена")
    if chat_session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к данной сессии")

    return await get_session_messages(session, session_id)


# Очистка истории
@router.delete("/chat/history/{session_id}", summary="Очистить историю диалога")
async def clear_history(
    session: SessionDep,
    current_user: CurrentUserDep,
    session_id: int = Path(gt=0),
) -> dict:
    chat_session = await get_chat_session(session, session_id)
    if not chat_session:
        raise HTTPException(status_code=404, detail="Сессия не найдена")
    if chat_session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к данной сессии")

    await clear_session_messages(session, session_id)
    return {"detail": "История диалога очищена"}
