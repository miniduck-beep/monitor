import asyncio
import logging
from datetime import datetime
from app.database import AsyncSessionLocal
from app.services.monitor_checker import check_all_monitors

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run_monitor_checks():
    """Background task to check monitors periodically"""
    
    while True:
        try:
            logger.info(f"Starting monitor check cycle at {datetime.utcnow()}")
            
            async with AsyncSessionLocal() as db:
                await check_all_monitors(db)
            
            # Wait 60 seconds before next check
            await asyncio.sleep(60)
            
        except Exception as e:
            logger.error(f"Error in monitor check cycle: {e}")
            await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(run_monitor_checks())
