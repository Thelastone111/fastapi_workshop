from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

# Подключение к БД
DATABASE_ASYNC = "sqlite+aiosqlite:///./chatbot.db"
DATABASE_SYNC = "sqlite:///./chatbot.db"

engine = create_async_engine(url=DATABASE_ASYNC, echo=False)

AsyncSessionLocal = async_sessionmaker(bind=engine, expire_on_commit=False)
