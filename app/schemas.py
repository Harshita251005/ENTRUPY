from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class PriceHistoryBase(BaseModel):
    price: float
    recorded_at: datetime
    
    class Config:
        from_attributes = True

class ProductBase(BaseModel):
    source: str
    source_id: str
    brand: str
    model: str
    product_url: str
    image_url: str
    currency: str
    current_price: float

class ProductResponse(ProductBase):
    id: str
    created_at: datetime
    updated_at: datetime
    price_history: List[PriceHistoryBase] = []

    class Config:
        from_attributes = True

class ActivityItem(BaseModel):
    id: str
    model: str
    brand: str
    action: str
    time_ago: str

class AnalyticsResponse(BaseModel):
    total_products: int
    products_by_source: dict
    average_price_by_brand: dict
    trends: dict = {}
    recent_activity: List[ActivityItem] = []
    top_products: List[dict] = []

class EventPayload(BaseModel):
    product_id: str
    old_price: float
    new_price: float
    source: str
    brand: str
    timestamp: datetime
