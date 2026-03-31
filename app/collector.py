import os
import json
import asyncio
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models import Product, PriceHistory, EventOutbox

logger = logging.getLogger(__name__)

async def fetch_json_with_retry(filepath: str, max_retries: int = 3) -> dict:
    """
    Simulates async data fetching over network with retry logic.
    Instead of HTTP, it reads local JSON.
    """
    for attempt in range(max_retries):
        try:
            # Simulate network latency
            await asyncio.sleep(0.1)
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data
        except Exception as e:
            logger.warning(f"Attempt {attempt + 1} failed for {filepath}: {e}")
            if attempt == max_retries - 1:
                logger.error(f"Failed to fetch {filepath} after {max_retries} attempts.")
                raise
            await asyncio.sleep(0.5 * (attempt + 1)) # Exponential backoff

async def process_product(session: AsyncSession, data: dict, source_name: str, source_id: str):
    # Normalize data based on source
    try:
        brand = data.get("brand", "")
        model = data.get("model", "")
        price = data.get("price", 0.0)
        currency = data.get("currency") or data.get("metadata", {}).get("currency", "USD")
        product_url = data.get("product_url", "")
        
        image_url = data.get("image_url", "")
        if not image_url and "main_images" in data and len(data["main_images"]) > 0:
            image_url = data["main_images"][0].get("url", "")

        # Check if product exists
        stmt = select(Product).where(Product.source_id == source_id, Product.source == source_name)
        result = await session.execute(stmt)
        product = result.scalar_one_or_none()

        if product:
            old_price = product.current_price
            if old_price != price:
                product.current_price = price
                # Add price history
                ph = PriceHistory(product_id=product.id, price=price)
                session.add(ph)
                
                # Emit event
                event_payload = {
                    "product_id": product.id,
                    "old_price": old_price,
                    "new_price": price,
                    "source": source_name,
                    "brand": brand,
                    "timestamp": asyncio.get_event_loop().time()
                }
                outbox = EventOutbox(
                    event_type="price_changed",
                    payload=event_payload
                )
                session.add(outbox)
                logger.info(f"Price updated for {source_id}: {old_price} -> {price}")
        else:
            product = Product(
                source=source_name,
                source_id=source_id,
                brand=brand,
                model=model,
                product_url=product_url,
                image_url=image_url,
                currency=currency,
                current_price=price
            )
            session.add(product)
            await session.flush() # To get the product id
            ph = PriceHistory(product_id=product.id, price=price)
            session.add(ph)
            logger.info(f"New product added: {source_name} - {source_id}")

    except Exception as e:
        logger.error(f"Error processing {source_name} {source_id}: {e}")

async def run_collection(session: AsyncSession, data_dir: str = "sample_products"):
    files = []
    if os.path.exists(data_dir):
        files = [f for f in os.listdir(data_dir) if f.endswith(".json")]
    
    logger.info(f"Found {len(files)} items to collect.")

    # Process concurrently in small batches to mimic async network requests
    batch_size = 10
    for i in range(0, len(files), batch_size):
        batch = files[i:i + batch_size]
        tasks = []
        for filename in batch:
            # deduce source and source_id from filename (e.g., 1stdibs_chanel_belts_01.json)
            parts = filename.split("_")
            source = parts[0]
            # Use filename as source_id for simplicity, since it uniquely identifies the file
            source_id = filename.replace(".json", "")
            filepath = os.path.join(data_dir, filename)
            tasks.append((filepath, source, source_id))

        fetched_results = []
        for filepath, src, s_id in tasks:
            try:
                data = await fetch_json_with_retry(filepath)
                fetched_results.append((data, src, s_id))
            except Exception:
                pass
        
        for data, src, s_id in fetched_results:
            await process_product(session, data, src, s_id)
            
        await session.commit()
    logger.info("Collection finished.")
