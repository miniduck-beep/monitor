import asyncio
import httpx
import logging
import time
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.monitor import Monitor, MonitorStatus, MonitorType
from app.models.monitor_check import MonitorCheck
from app.models.user import User
from app.services.email import send_monitor_alert

logger = logging.getLogger(__name__)


class CheckResult:
    """Result of a monitor check"""
    def __init__(self, is_up: bool, status_code: int = None, response_time: float = None, error: str = None):
        self.is_up = is_up
        self.status_code = status_code
        self.response_time = response_time
        self.error = error


async def check_http_monitor(target: str, timeout: int = 10) -> CheckResult:
    """Check HTTP/HTTPS monitor with detailed results"""
    try:
        # Ensure target has protocol
        if not target.startswith(('http://', 'https://')):
            target = f'https://{target}'
        
        start_time = time.time()
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(target)
            response_time = (time.time() - start_time) * 1000  # Convert to ms
            
            # Status logic:
            # 200-299: UP
            # 300-399: WARNING (redirects - working but not ideal)
            # 400+: DOWN
            status_code = response.status_code
            if 200 <= status_code < 300:
                is_up = True
            elif 300 <= status_code < 400:
                is_up = True  # Still working, but we'll mark as WARNING in status
            else:
                is_up = False
            
            return CheckResult(
                is_up=is_up,
                status_code=status_code,
                response_time=response_time
            )
    except Exception as e:
        error_msg = str(e)
        logger.error(f"HTTP check failed for {target}: {error_msg}")
        return CheckResult(is_up=False, error=error_msg)


async def check_ping_monitor(target: str) -> CheckResult:
    """Check ping monitor using system ping"""
    try:
        start_time = time.time()
        process = await asyncio.create_subprocess_exec(
            'ping', '-c', '1', '-W', '5', target,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        response_time = (time.time() - start_time) * 1000
        
        is_up = process.returncode == 0
        
        # Try to extract actual ping time from output
        if is_up and stdout:
            try:
                # Parse "time=22.7 ms" from ping output
                import re
                match = re.search(r'time=(\d+\.?\d*)', stdout.decode())
                if match:
                    response_time = float(match.group(1))
            except:
                pass
        
        return CheckResult(
            is_up=is_up,
            response_time=response_time if is_up else None,
            error=stderr.decode() if not is_up else None
        )
    except Exception as e:
        logger.error(f"Ping check failed for {target}: {e}")
        return CheckResult(is_up=False, error=str(e))


async def check_port_monitor(target: str, timeout: int = 5) -> CheckResult:
    """Check TCP port"""
    try:
        # Parse host:port
        if ':' not in target:
            return CheckResult(is_up=False, error="Invalid format, expected host:port")
        
        host, port_str = target.rsplit(':', 1)
        port = int(port_str)
        
        # Try to connect
        start_time = time.time()
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=timeout
        )
        response_time = (time.time() - start_time) * 1000
        
        writer.close()
        await writer.wait_closed()
        
        return CheckResult(is_up=True, response_time=response_time)
    except Exception as e:
        logger.error(f"Port check failed for {target}: {e}")
        return CheckResult(is_up=False, error=str(e))


async def check_monitor(monitor: Monitor) -> CheckResult:
    """Check monitor based on type"""
    
    if monitor.type in [MonitorType.HTTP, MonitorType.HTTPS]:
        return await check_http_monitor(monitor.target)
    elif monitor.type == MonitorType.PING:
        return await check_ping_monitor(monitor.target)
    elif monitor.type == MonitorType.PORT:
        return await check_port_monitor(monitor.target)
    
    return CheckResult(is_up=False, error="Unknown monitor type")


async def update_monitor_status(db: AsyncSession, monitor: Monitor, result: CheckResult):
    """Update monitor status and send alerts if needed"""
    
    old_status = monitor.status
    
    # Determine new status based on result
    if result.is_up:
        # Check if it's a redirect (300-399)
        if result.status_code and 300 <= result.status_code < 400:
            new_status = MonitorStatus.WARNING
        else:
            new_status = MonitorStatus.UP
    else:
        new_status = MonitorStatus.DOWN
    
    # Always update check details
    monitor.last_check = datetime.utcnow()
    monitor.last_status_code = result.status_code
    monitor.last_response_time = result.response_time
    monitor.last_error_message = result.error
    
    # Save check history
    check_record = MonitorCheck(
        monitor_id=monitor.id,
        checked_at=datetime.utcnow(),
        is_up=result.is_up,
        status_code=result.status_code,
        response_time=result.response_time,
        error_message=result.error
    )
    db.add(check_record)
    
    # Update status if changed
    if old_status != new_status:
        monitor.status = new_status
        
        # Load user for notifications
        result_user = await db.execute(
            select(User).where(User.id == monitor.user_id)
        )
        user = result_user.scalar_one_or_none()
        
        if user and user.notification_email:
            # Send alert based on user preferences
            should_notify = (
                (new_status in [MonitorStatus.DOWN, MonitorStatus.WARNING] and user.notify_on_down) or
                (new_status == MonitorStatus.UP and old_status in [MonitorStatus.DOWN, MonitorStatus.WARNING] and user.notify_on_up)
            )
            
            if should_notify:
                try:
                    status_text = new_status.value
                    details = f"Status code: {result.status_code}, Response time: {result.response_time:.0f}ms" if result.status_code else result.error or ""
                    
                    await send_monitor_alert(
                        user.notification_email,
                        monitor.name,
                        status_text,
                        monitor.target,
                        details
                    )
                except Exception as e:
                    logger.error(f"Failed to send alert: {e}")
        
        logger.info(f"Monitor {monitor.id} status changed: {old_status} -> {new_status}")
    
    await db.commit()


async def check_all_monitors(db: AsyncSession):
    """Check all active monitors"""
    
    result = await db.execute(
        select(Monitor).where(
            Monitor.status != MonitorStatus.PAUSED
        )
    )
    monitors = result.scalars().all()
    
    logger.info(f"Checking {len(monitors)} monitors...")
    
    for monitor in monitors:
        try:
            result = await check_monitor(monitor)
            await update_monitor_status(db, monitor, result)
        except Exception as e:
            logger.error(f"Error checking monitor {monitor.id}: {e}")
    
    logger.info(f"Finished checking {len(monitors)} monitors")
