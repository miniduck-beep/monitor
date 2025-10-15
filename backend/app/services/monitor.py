from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from app.models.monitor import Monitor, MonitorInstance, MonitorStatus, MonitorType
from app.models.user import User
from app.models.subscription import Subscription
from app.models.worker import WorkerNode
from app.schemas.monitor import MonitorCreate, MonitorUpdate
from app.integrations.uptime_kuma import kuma_client
import logging

logger = logging.getLogger(__name__)


class MonitorService:
    
    @staticmethod
    async def create_monitor(
        db: AsyncSession,
        user: User,
        monitor_data: MonitorCreate
    ) -> Monitor:
        """Create a new monitor and deploy it to Uptime Kuma workers"""
        
        # Load user with subscription
        result = await db.execute(
            select(User).where(User.id == user.id).options(
                selectinload(User.subscription).selectinload(Subscription.plan)
            )
        )
        user = result.scalar_one()
        
        subscription = user.subscription
        if not subscription:
            raise HTTPException(status_code=400, detail="No active subscription")
        
        plan_limits = subscription.plan.limits
        
        # Count existing monitors
        result = await db.execute(
            select(Monitor).where(
                Monitor.user_id == user.id,
                Monitor.parent_monitor_id.is_(None)
            )
        )
        existing_monitors = result.scalars().all()
        
        if len(existing_monitors) >= plan_limits.get("max_monitors", 0):
            raise HTTPException(
                status_code=400,
                detail=f"Monitor limit reached. Your plan allows {plan_limits['max_monitors']} monitors."
            )
        
        # Validate interval
        min_interval = plan_limits.get("min_interval", 60)
        if monitor_data.interval < min_interval:
            raise HTTPException(
                status_code=400,
                detail=f"Minimum interval for your plan is {min_interval} seconds"
            )
        
        # Validate locations
        max_locations = plan_limits.get("max_locations", 1)
        locations = monitor_data.locations if monitor_data.locations else ["default"]
        
        if len(locations) > max_locations:
            raise HTTPException(
                status_code=400,
                detail=f"Your plan allows monitoring from {max_locations} location(s)"
            )
        
        # Create parent monitor
        monitor = Monitor(
            user_id=user.id,
            name=monitor_data.name,
            type=monitor_data.type,
            target=monitor_data.target,
            interval=monitor_data.interval,
            status=MonitorStatus.PENDING
        )
        db.add(monitor)
        await db.flush()
        
        # Deploy to workers in each location
        for location_code in locations:
            # Find active worker in this location
            result = await db.execute(
                select(WorkerNode).where(
                    WorkerNode.location_code == location_code,
                    WorkerNode.is_active == True
                )
            )
            worker = result.scalar_one_or_none()
            
            if not worker:
                logger.warning(f"No active worker found for location {location_code}")
                continue
            
            try:
                # Prepare monitor data for Uptime Kuma
                kuma_monitor_data = {
                    "type": monitor_data.type.value,
                    "name": f"{user.email} - {monitor_data.name}",
                    "url": monitor_data.target if monitor_data.type in [MonitorType.HTTP, MonitorType.HTTPS] else None,
                    "hostname": monitor_data.target if monitor_data.type == MonitorType.PING else None,
                    "port": int(monitor_data.target.split(":")[-1]) if monitor_data.type == MonitorType.PORT else None,
                    "interval": monitor_data.interval,
                    "maxretries": 3,
                    "notificationIDList": []
                }
                
                # Add monitor to Uptime Kuma
                # Note: This is a placeholder - actual implementation depends on Uptime Kuma API
                # For MVP, we'll store it but actual integration needs to be tested
                
                # Create monitor instance
                instance = MonitorInstance(
                    monitor_id=monitor.id,
                    worker_id=worker.id,
                    kuma_monitor_id=None  # Will be filled after successful creation
                )
                db.add(instance)
                
            except Exception as e:
                logger.error(f"Failed to create monitor on worker {worker.name}: {e}")
                raise HTTPException(status_code=500, detail=f"Failed to deploy monitor: {str(e)}")
        
        monitor.status = MonitorStatus.UP
        await db.commit()
        await db.refresh(monitor)
        
        return monitor
    
    @staticmethod
    async def get_user_monitors(db: AsyncSession, user: User) -> List[Monitor]:
        """Get all monitors for a user"""
        result = await db.execute(
            select(Monitor)
            .where(
                Monitor.user_id == user.id,
                Monitor.parent_monitor_id.is_(None)
            )
            .options(selectinload(Monitor.instances).selectinload(MonitorInstance.worker))
        )
        return result.scalars().all()
    
    @staticmethod
    async def get_monitor(db: AsyncSession, monitor_id: int, user: User) -> Monitor:
        """Get a specific monitor"""
        result = await db.execute(
            select(Monitor)
            .where(
                Monitor.id == monitor_id,
                Monitor.user_id == user.id
            )
            .options(selectinload(Monitor.instances).selectinload(MonitorInstance.worker))
        )
        monitor = result.scalar_one_or_none()
        if not monitor:
            raise HTTPException(status_code=404, detail="Monitor not found")
        return monitor
    
    @staticmethod
    async def delete_monitor(db: AsyncSession, monitor_id: int, user: User):
        """Delete a monitor"""
        monitor = await MonitorService.get_monitor(db, monitor_id, user)
        
        # Delete from Uptime Kuma workers
        for instance in monitor.instances:
            try:
                # Delete from Uptime Kuma
                # await kuma_client.delete_monitor(instance.kuma_monitor_id)
                pass
            except Exception as e:
                logger.error(f"Failed to delete monitor from worker: {e}")
        
        await db.delete(monitor)
        await db.commit()
    
    @staticmethod
    async def pause_monitor(db: AsyncSession, monitor_id: int, user: User) -> Monitor:
        """Pause a monitor"""
        monitor = await MonitorService.get_monitor(db, monitor_id, user)
        monitor.status = MonitorStatus.PAUSED
        await db.commit()
        await db.refresh(monitor)
        return monitor
    
    @staticmethod
    async def resume_monitor(db: AsyncSession, monitor_id: int, user: User) -> Monitor:
        """Resume a monitor"""
        monitor = await MonitorService.get_monitor(db, monitor_id, user)
        monitor.status = MonitorStatus.UP
        await db.commit()
        await db.refresh(monitor)
        return monitor
