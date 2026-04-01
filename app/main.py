from fastapi import FastAPI, Depends, HTTPException, Security, BackgroundTasks, Query
from fastapi.security.api_key import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from sqlalchemy.orm import selectinload
from typing import List
import logging
import asyncio
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

from app.database import engine, Base, get_db, AsyncSessionLocal
from app.models import Product, PriceHistory, EventOutbox, ApiKey
from app.schemas import ProductResponse, AnalyticsResponse
from app.collector import run_collection
from app.notifier import outbox_processor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

API_KEY = os.environ.get("ENTRUPY_API_KEY", "super-secret-key")
api_key_header = APIKeyHeader(name=os.environ.get("ENTRUPY_API_KEY_NAME", "X-API-Key"), auto_error=False)

async def get_api_key(api_key: str = Security(api_key_header), db: AsyncSession = Depends(get_db)):
    if not api_key:
        raise HTTPException(status_code=403, detail="Could not validate credentials")
    stmt = select(ApiKey).where(ApiKey.key == api_key)
    result = await db.execute(stmt)
    db_key = result.scalar_one_or_none()
    
    if db_key:
        db_key.request_count += 1
        await db.commit()
        return db_key.key
    raise HTTPException(status_code=403, detail="Could not validate credentials")

# Initialize app
app = FastAPI(title="Product Price Monitoring API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with AsyncSessionLocal() as session:
        stmt = select(ApiKey).where(ApiKey.key == API_KEY)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            session.add(ApiKey(key=API_KEY, owner_name="System Admin"))
            await session.commit()
            
    logger.info("Database initialized with seed keys")
    asyncio.create_task(outbox_processor())

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", include_in_schema=False)
async def serve_frontend():
    return RedirectResponse(url='/static/index.html')

@app.post("/api/v1/refresh")
async def trigger_refresh(background_tasks: BackgroundTasks, _ = Depends(get_api_key)):
    """Triggers an async data refresh in the background."""
    async def run_refresh():
        # Get a new db session for background task
        from app.database import AsyncSessionLocal
        async with AsyncSessionLocal() as session:
            await run_collection(session)
    
    background_tasks.add_task(run_refresh)
    return {"status": "accepted", "message": "Refresh triggered successfully"}

@app.get("/api/v1/products", response_model=List[ProductResponse])
async def list_products(
    source: str = None,
    category: str = None,
    min_price: float = None,
    max_price: float = None,
    limit: int = Query(50, le=100),
    page: int = Query(1, ge=1),
    db: AsyncSession = Depends(get_db),
    _ = Depends(get_api_key)
):
    stmt = select(Product).options(selectinload(Product.price_history))
    if source:
        stmt = stmt.where(Product.source == source)
    if min_price is not None:
        stmt = stmt.where(Product.current_price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.current_price <= max_price)
    
    offset = (page - 1) * limit
    stmt = stmt.limit(limit).offset(offset)
    result = await db.execute(stmt)
    products = result.scalars().all()
    return products

@app.get("/api/v1/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: str, db: AsyncSession = Depends(get_db), _ = Depends(get_api_key)):
    stmt = select(Product).where(Product.id == product_id)
    result = await db.execute(stmt)
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
        
    return product

@app.get("/api/v1/analytics", response_model=AnalyticsResponse)
async def get_analytics(db: AsyncSession = Depends(get_db), _ = Depends(get_api_key)):
    # Total products
    total_stmt = select(func.count(Product.id))
    total_result = await db.execute(total_stmt)
    total_products = total_result.scalar() or 0
    
    # Products by source
    source_stmt = select(Product.source, func.count(Product.id)).group_by(Product.source)
    source_result = await db.execute(source_stmt)
    products_by_source = {row[0]: row[1] for row in source_result.all()}
    
    # Average price by brand
    brand_stmt = select(Product.brand, func.avg(Product.current_price)).group_by(Product.brand)
    brand_result = await db.execute(brand_stmt)
    average_price_by_brand = {row[0]: round(row[1], 2) for row in brand_result.all() if row[0]}
    
    # Recent Activity
    activity_stmt = select(Product).order_by(Product.updated_at.desc()).limit(5)
    activity_result = await db.execute(activity_stmt)
    recent_activity = [
        {
            "id": p.id,
            "model": p.model,
            "brand": p.brand,
            "action": "Price Updated" if p.updated_at > p.created_at else "Item Added",
            "time_ago": "Just now" # simplified for demo
        } for p in activity_result.scalars().all()
    ]
    
    # Top Products
    top_stmt = select(Product).order_by(Product.current_price.desc()).limit(5)
    top_result = await db.execute(top_stmt)
    top_products = [
        {"id": p.id, "model": p.model, "brand": p.brand, "price": p.current_price, "currency": p.currency} 
        for p in top_result.scalars().all()
    ]
    
    # Trend Indicators (Mocked)
    trends = {
        "total": "+12%",
        "avg": "-2%",
        "activity": "+5%"
    }
    
    return {
        "total_products": total_products,
        "products_by_source": products_by_source,
        "average_price_by_brand": average_price_by_brand,
        "trends": trends,
        "recent_activity": recent_activity,
        "top_products": top_products
    }
