from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db


async def get_session(session: AsyncSession = Depends(get_db)) -> AsyncSession:
    return session


def get_engine(request: Request):
    return request.app.state.engine
