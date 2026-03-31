import asyncio
import logging
from datetime import datetime, timedelta
from app.database import AsyncSessionLocal
from app.models import EventOutbox
from sqlalchemy.future import select

logger = logging.getLogger(__name__)

# Configurable mock webhook URL (in a real app this would be driven by a WebhookRegistration table)
MOCK_WEBHOOK_URL = "http://localhost:8000/webhook-test-receiver"

async def send_webhook(event: EventOutbox):
    # Simulate an async HTTP POST to a webhook endpoint
    import httpx
    try:
        async with httpx.AsyncClient() as client:
            logger.info(f"Firing webhook for event {event.id}...")
            # We mock a tiny sleep to simulate network
            await asyncio.sleep(0.5)
            # In a real scenario, we do: response = await client.post(MOCK_WEBHOOK_URL, json=event.payload)
            # Since we don't have a real endpoint, we just mock success
            success = True 
            
            if success:
                return True
    except Exception as e:
        logger.error(f"Webhook failed for event {event.id}: {e}")
    return False

async def outbox_processor():
    logger.info("Outbox processor started.")
    while True:
        try:
            async with AsyncSessionLocal() as session:
                now = datetime.utcnow()
                stmt = select(EventOutbox).where(
                    EventOutbox.status == "pending",
                    EventOutbox.next_retry_at <= now
                ).order_by(EventOutbox.created_at.asc()).limit(10)
                
                result = await session.execute(stmt)
                events = result.scalars().all()
                
                for event in events:
                    success = await send_webhook(event)
                    if success:
                        event.status = "completed"
                    else:
                        event.retry_count += 1
                        if event.retry_count >= 5:
                            event.status = "failed"
                        else:
                            # Exponential backoff
                            delay = 2 ** event.retry_count
                            event.next_retry_at = datetime.utcnow() + timedelta(seconds=delay)
                
                if events:
                    await session.commit()
                    
        except asyncio.CancelledError:
            logger.info("Outbox processor cancelled.")
            break
        except Exception as e:
            logger.error(f"Error in outbox processor: {e}")
        
        # Poll every 5 seconds
        await asyncio.sleep(5)
