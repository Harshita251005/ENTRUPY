import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

DATABASE_URL = "sqlite+aiosqlite:///./price_monitor.db"

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
    # Needed for SQLite concurrent access to avoid locking errors in some edge cases
    connect_args={"check_same_thread": False} 
)

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
