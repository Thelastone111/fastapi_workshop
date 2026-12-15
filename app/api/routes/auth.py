from fastapi import APIRouter, HTTPException
from app.api.deps import SessionDep
from app.core.security import create_access_token
from app.models.users import UserCreate, UserLogin, UserOut
from app.models.tokens import Token
from app.repositories.users import get_user_by_username, create_user, authenticate_user

router = APIRouter(prefix="/auth", tags=["auth"])


# Регистрация
@router.post("/register", response_model=UserOut, status_code=201, summary="Регистрация пользователя")
async def register(session: SessionDep, user_in: UserCreate) -> UserOut:
    existing = await get_user_by_username(session, user_in.username)
    if existing:
        raise HTTPException(status_code=400, detail="Пользователь уже существует")
    user = await create_user(session, user_in)
    return user


# Авторизация
@router.post("/login", response_model=Token, summary="Авторизация пользователя")
async def login(session: SessionDep, user_in: UserLogin) -> Token:
    user = await authenticate_user(session, user_in.username, user_in.password)
    if not user:
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    access_token = create_access_token({"sub": str(user.id), "username": user.username})
    return Token(access_token=access_token, token_type="bearer")
