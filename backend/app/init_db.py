"""
Initialize database with default plans and workers
Run this once after database is created
"""
import asyncio
from sqlalchemy import select
from app.database import AsyncSessionLocal, engine, Base
from app.models.subscription import Plan
from app.models.worker import WorkerNode


async def init_plans():
    """Initialize default subscription plans"""
    async with AsyncSessionLocal() as session:
        # Check if plans exist
        result = await session.execute(select(Plan))
        existing_plans = result.scalars().all()
        
        if existing_plans:
            print("Plans already exist, skipping...")
            return
        
        plans = [
            Plan(
                name="Free",
                price_usdt=0,
                limits={
                    "max_monitors": 5,
                    "max_locations": 1,
                    "min_interval": 60
                },
                description="Free tier with basic monitoring",
                is_active=True
            ),
            Plan(
                name="Standard",
                price_usdt=5.00,
                limits={
                    "max_monitors": 20,
                    "max_locations": 1,
                    "min_interval": 30
                },
                description="Standard plan with single location monitoring",
                is_active=True
            ),
            Plan(
                name="Pro",
                price_usdt=20.00,
                limits={
                    "max_monitors": 100,
                    "max_locations": 10,
                    "min_interval": 10
                },
                description="Pro plan with multi-location monitoring",
                is_active=True
            )
        ]
        
        for plan in plans:
            session.add(plan)
        
        await session.commit()
        print("✅ Created 3 subscription plans")


async def init_workers():
    """Initialize default worker node"""
    async with AsyncSessionLocal() as session:
        # Check if workers exist
        result = await session.execute(select(WorkerNode))
        existing_workers = result.scalars().all()
        
        if existing_workers:
            print("Workers already exist, skipping...")
            return
        
        # Add default worker (existing Uptime Kuma instance)
        worker = WorkerNode(
            name="Default",
            location_code="default",
            url="http://uptime-kuma:3001",  # Will be updated in .env
            is_active=True
        )
        
        session.add(worker)
        await session.commit()
        print("✅ Created default worker node")


async def main():
    """Main initialization function"""
    print("Initializing database...")
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    print("✅ Database tables created")
    
    # Initialize plans
    await init_plans()
    
    # Initialize workers
    await init_workers()
    
    print("✅ Database initialization complete!")


if __name__ == "__main__":
    asyncio.run(main())
