import sys
from loguru import logger


# Настройка логирования
def setup_logging() -> None:
    logger.remove()
    logger.add(
        sink=sys.stderr,
        level="INFO",
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | {level} | {message}",
    )
    logger.add(
        sink="app.log",
        level="INFO",
        rotation="5 MB",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
    )
