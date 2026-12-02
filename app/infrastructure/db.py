from functools import lru_cache

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from .config import DATABASE_URL


@lru_cache(maxsize=1)
def get_engine():
    return create_engine(DATABASE_URL, pool_pre_ping=True)


def get_session():
    with sessionmaker(bind=get_engine(), expire_on_commit=False)() as s:
        yield s


def ping() -> bool:
    with Session(get_engine()) as s:
        return s.execute(text("SELECT 1")).scalar() == 1
