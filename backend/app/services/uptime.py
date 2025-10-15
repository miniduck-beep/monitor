from datetime import datetime, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.monitor_check import MonitorCheck


async def calculate_uptime(db: AsyncSession, monitor_id: int, hours: int = 24) -> dict:
    """Calculate uptime percentage for a monitor"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    # Get all checks in the time period
    result = await db.execute(
        select(MonitorCheck).where(
            MonitorCheck.monitor_id == monitor_id,
            MonitorCheck.checked_at >= start_time
        ).order_by(MonitorCheck.checked_at.desc())
    )
    checks = result.scalars().all()
    
    if not checks:
        return {
            "uptime_percentage": None,
            "total_checks": 0,
            "successful_checks": 0,
            "failed_checks": 0,
            "average_response_time": None
        }
    
    total_checks = len(checks)
    successful_checks = sum(1 for c in checks if c.is_up)
    failed_checks = total_checks - successful_checks
    uptime_percentage = (successful_checks / total_checks) * 100 if total_checks > 0 else 0
    
    # Calculate average response time from successful checks
    response_times = [c.response_time for c in checks if c.is_up and c.response_time is not None]
    average_response_time = sum(response_times) / len(response_times) if response_times else None
    
    return {
        "uptime_percentage": round(uptime_percentage, 2),
        "total_checks": total_checks,
        "successful_checks": successful_checks,
        "failed_checks": failed_checks,
        "average_response_time": round(average_response_time, 2) if average_response_time else None,
        "period_hours": hours
    }
