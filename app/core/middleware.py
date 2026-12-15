import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger


# Настройка middleware
def setup_middleware(app: FastAPI) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Логирование запросов
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start_time = time.perf_counter()
        try:
            response = await call_next(request)
            elapsed = (time.perf_counter() - start_time) * 1000
            if response.status_code >= 400:
                logger.warning(f"{request.method} {request.url.path} -> {response.status_code} ({elapsed:.1f} ms)")
            else:
                logger.info(f"{request.method} {request.url.path} -> {response.status_code} ({elapsed:.1f} ms)")
            return response
        except Exception as exc:
            logger.error(f"Ошибка {request.method} {request.url.path}: {exc}")
            raise
