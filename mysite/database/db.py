from sqlalchemy.engine import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DB_URL = 'sqlite:///./ajybek_booking.db'
engine = create_engine(DB_URL)

SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()