import uuid
import datetime
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Integer, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    source = Column(String, index=True) # e.g. 'grailed', 'fashionphile', '1stdibs'
    source_id = Column(String, index=True) # unique ID from the source 
    brand = Column(String, index=True)
    model = Column(String)
    product_url = Column(String)
    image_url = Column(String)
    currency = Column(String)
    current_price = Column(Float)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    price_history = relationship("PriceHistory", back_populates="product", cascade="all, delete-orphan", lazy="selectin")

class PriceHistory(Base):
    __tablename__ = "price_histories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(String, ForeignKey("products.id"), index=True)
    price = Column(Float)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    product = relationship("Product", back_populates="price_history")

class EventOutbox(Base):
    __tablename__ = "event_outbox"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_type = Column(String) # e.g. "price_changed"
    payload = Column(JSON)
    status = Column(String, default="pending", index=True) # pending, completed, failed
    retry_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    next_retry_at = Column(DateTime, default=datetime.datetime.utcnow)

class ApiKey(Base):
    __tablename__ = "api_keys"

    key = Column(String, primary_key=True)
    owner_name = Column(String, nullable=False)
    request_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
