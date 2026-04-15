from pathlib import Path
from typing import Annotated

from fastapi import Depends
from sqlmodel import Session, SQLModel, create_engine

data_dir = Path("/app/data") if Path("/app/data").exists() else Path("data")
data_dir.mkdir(exist_ok=True)

DATABASE_URL = f"sqlite:///{data_dir}/shopping_advisor.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
