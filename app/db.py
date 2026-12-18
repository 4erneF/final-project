from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import Settings

engine = create_async_engine(Settings().database_dsn())
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session():
    async with SessionLocal() as session:
        yield session
