"""SQLAlchemy database setup. Configure MySQL through DATABASE_URL in .env."""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL=os.getenv("DATABASE_URL","mysql+pymysql://urban_user:CHANGE_THIS_PASSWORD@127.0.0.1:3306/urban_risk")
connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {}
engine=create_engine(DATABASE_URL,pool_pre_ping=True,connect_args=connect_args)
SessionLocal=sessionmaker(bind=engine,autoflush=False,autocommit=False,expire_on_commit=False)

class Base(DeclarativeBase):
    """Base class that registers ORM tables for schema creation."""
    pass

def get_db():
    """Yield one request-scoped database session and always close it afterward."""
    db=SessionLocal()
    try: yield db
    finally: db.close()
