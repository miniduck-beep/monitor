from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from typing import List

from app.database import get_db
from app.models.user import User
from app.models.monitor import Monitor, MonitorInstance
from app.schemas.monitor import MonitorCreate, MonitorUpdate, MonitorResponse, MonitorListResponse
from app.services.auth import get_current_active_user
from app.services.monitor import MonitorService

router = APIRouter(prefix="/monitors", tags=["Monitors"])


@router.post("", response_model=MonitorResponse, status_code=status.HTTP_201_CREATED)
async def create_monitor(
    monitor_data: MonitorCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Create a new monitor"""
    monitor = await MonitorService.create_monitor(db, current_user, monitor_data)
    
    # Reload monitor with instances to get locations
    from sqlalchemy import select
    result = await db.execute(
        select(Monitor)
        .where(Monitor.id == monitor.id)
        .options(selectinload(Monitor.instances).selectinload(MonitorInstance.worker))
    )
    monitor = result.scalar_one()
    
    # Get locations for response
    locations = [instance.worker.location_code for instance in monitor.instances]
    
    response = MonitorResponse(
        id=monitor.id,
        name=monitor.name,
        type=monitor.type,
        target=monitor.target,
        interval=monitor.interval,
        status=monitor.status,
        created_at=monitor.created_at,
        last_check=monitor.last_check,
        last_status_code=monitor.last_status_code,
        last_response_time=monitor.last_response_time,
        last_error_message=monitor.last_error_message,
        locations=locations
    )
    
    return response


@router.get("", response_model=MonitorListResponse)
async def get_monitors(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all monitors for current user"""
    monitors = await MonitorService.get_user_monitors(db, current_user)
    
    monitor_responses = []
    for monitor in monitors:
        locations = [instance.worker.location_code for instance in monitor.instances]
        monitor_responses.append(
            MonitorResponse(
                id=monitor.id,
                name=monitor.name,
                type=monitor.type,
                target=monitor.target,
                interval=monitor.interval,
                status=monitor.status,
                created_at=monitor.created_at,
                last_check=monitor.last_check,
                last_status_code=monitor.last_status_code,
                last_response_time=monitor.last_response_time,
                last_error_message=monitor.last_error_message,
                locations=locations
            )
        )
    
    return MonitorListResponse(monitors=monitor_responses, total=len(monitor_responses))


@router.get("/{monitor_id}", response_model=MonitorResponse)
async def get_monitor(
    monitor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific monitor"""
    monitor = await MonitorService.get_monitor(db, monitor_id, current_user)
    
    locations = [instance.worker.location_code for instance in monitor.instances]
    
    return MonitorResponse(
        id=monitor.id,
        name=monitor.name,
        type=monitor.type,
        target=monitor.target,
        interval=monitor.interval,
        status=monitor.status,
        created_at=monitor.created_at,
        last_check=monitor.last_check,
        locations=locations
    )


@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_monitor(
    monitor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Delete a monitor"""
    await MonitorService.delete_monitor(db, monitor_id, current_user)
    return None


@router.post("/{monitor_id}/pause", response_model=MonitorResponse)
async def pause_monitor(
    monitor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Pause a monitor"""
    monitor = await MonitorService.pause_monitor(db, monitor_id, current_user)
    
    locations = [instance.worker.location_code for instance in monitor.instances]
    
    return MonitorResponse(
        id=monitor.id,
        name=monitor.name,
        type=monitor.type,
        target=monitor.target,
        interval=monitor.interval,
        status=monitor.status,
        created_at=monitor.created_at,
        last_check=monitor.last_check,
        locations=locations
    )


@router.post("/{monitor_id}/resume", response_model=MonitorResponse)
async def resume_monitor(
    monitor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Resume a monitor"""
    monitor = await MonitorService.resume_monitor(db, monitor_id, current_user)
    
    locations = [instance.worker.location_code for instance in monitor.instances]
    
    return MonitorResponse(
        id=monitor.id,
        name=monitor.name,
        type=monitor.type,
        target=monitor.target,
        interval=monitor.interval,
        status=monitor.status,
        created_at=monitor.created_at,
        last_check=monitor.last_check,
        locations=locations
    )


@router.get("/{monitor_id}/uptime")
async def get_monitor_uptime(
    monitor_id: int,
    hours: int = 24,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get uptime statistics for a monitor"""
    from sqlalchemy import select
    from app.services.uptime import calculate_uptime
    
    # Check monitor ownership
    result = await db.execute(
        select(Monitor).where(Monitor.id == monitor_id, Monitor.user_id == current_user.id)
    )
    monitor = result.scalar_one_or_none()
    
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    
    stats = await calculate_uptime(db, monitor_id, hours)
    return stats


@router.get("/{monitor_id}/history")
async def get_monitor_history(
    monitor_id: int,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get check history for a monitor"""
    from sqlalchemy import select
    from app.models.monitor_check import MonitorCheck
    
    # Check monitor ownership
    result = await db.execute(
        select(Monitor).where(Monitor.id == monitor_id, Monitor.user_id == current_user.id)
    )
    monitor = result.scalar_one_or_none()
    
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    
    # Get recent checks
    result = await db.execute(
        select(MonitorCheck)
        .where(MonitorCheck.monitor_id == monitor_id)
        .order_by(MonitorCheck.checked_at.desc())
        .limit(limit)
    )
    checks = result.scalars().all()
    
    return [{
        "checked_at": check.checked_at.isoformat(),
        "is_up": check.is_up,
        "status_code": check.status_code,
        "response_time": check.response_time,
        "error_message": check.error_message
    } for check in checks]


@router.put("/{monitor_id}", response_model=MonitorResponse)
async def update_monitor(
    monitor_id: int,
    monitor_data: MonitorUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Update a monitor"""
    from sqlalchemy import select
    
    # Check monitor ownership
    result = await db.execute(
        select(Monitor).where(
            Monitor.id == monitor_id,
            Monitor.user_id == current_user.id
        )
    )
    monitor = result.scalar_one_or_none()
    
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    
    # Update fields if provided
    if monitor_data.name is not None:
        monitor.name = monitor_data.name
    if monitor_data.interval is not None:
        monitor.interval = monitor_data.interval
    if monitor_data.target is not None:
        monitor.target = monitor_data.target
    if monitor_data.type is not None:
        monitor.type = monitor_data.type
    
    await db.commit()
    await db.refresh(monitor)
    
    # Reload with instances
    result = await db.execute(
        select(Monitor)
        .where(Monitor.id == monitor_id)
        .options(selectinload(Monitor.instances).selectinload(MonitorInstance.worker))
    )
    monitor = result.scalar_one()
    
    locations = [instance.worker.location_code for instance in monitor.instances]
    
    return MonitorResponse(
        id=monitor.id,
        name=monitor.name,
        type=monitor.type,
        target=monitor.target,
        interval=monitor.interval,
        status=monitor.status,
        created_at=monitor.created_at,
        last_check=monitor.last_check,
        last_status_code=monitor.last_status_code,
        last_response_time=monitor.last_response_time,
        last_error_message=monitor.last_error_message,
        locations=locations
    )
