from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.api.routes.auth import router as auth_router
from app.api.routes.chat import router as chat_router
from app.core.logging import setup_logging
from app.core.middleware import setup_middleware

setup_logging()

app = FastAPI(
    title="Чат-бот поддержки",
    description="API и веб-приложение чат-бота поддержки",
    version="1.0.0",
)

setup_middleware(app)

app.include_router(auth_router)
app.include_router(chat_router)

app.mount("/static", StaticFiles(directory="static"), name="static")


# Главная страница
@app.get("/", include_in_schema=False)
async def root():
    return FileResponse("static/index.html")
