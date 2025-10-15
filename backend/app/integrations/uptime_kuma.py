import httpx
import socketio
from typing import Optional, Dict, Any
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class UptimeKumaClient:
    """Client for interacting with Uptime Kuma API via Socket.IO"""
    
    def __init__(self, base_url: str, username: Optional[str] = None, password: Optional[str] = None):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.password = password
        self.sio = socketio.AsyncClient()
        self.connected = False
        
    async def connect(self):
        """Connect to Uptime Kuma Socket.IO"""
        try:
            await self.sio.connect(self.base_url)
            self.connected = True
            
            # Login if credentials provided
            if self.username and self.password:
                await self.login()
                
            logger.info(f"Connected to Uptime Kuma at {self.base_url}")
        except Exception as e:
            logger.error(f"Failed to connect to Uptime Kuma: {e}")
            raise
    
    async def disconnect(self):
        """Disconnect from Uptime Kuma"""
        if self.connected:
            await self.sio.disconnect()
            self.connected = False
    
    async def login(self) -> Dict[str, Any]:
        """Login to Uptime Kuma"""
        response = await self.sio.call("login", {
            "username": self.username,
            "password": self.password
        })
        return response
    
    async def add_monitor(self, monitor_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Add a new monitor to Uptime Kuma
        
        monitor_data example:
        {
            "type": "http",
            "name": "My Website",
            "url": "https://example.com",
            "interval": 60,
            "maxretries": 0,
            "notificationIDList": []
        }
        """
        if not self.connected:
            await self.connect()
        
        response = await self.sio.call("add", monitor_data)
        return response
    
    async def edit_monitor(self, monitor_id: int, monitor_data: Dict[str, Any]) -> Dict[str, Any]:
        """Edit existing monitor"""
        if not self.connected:
            await self.connect()
        
        monitor_data["id"] = monitor_id
        response = await self.sio.call("editMonitor", monitor_data)
        return response
    
    async def delete_monitor(self, monitor_id: int) -> Dict[str, Any]:
        """Delete monitor"""
        if not self.connected:
            await self.connect()
        
        response = await self.sio.call("deleteMonitor", monitor_id)
        return response
    
    async def pause_monitor(self, monitor_id: int) -> Dict[str, Any]:
        """Pause monitor"""
        if not self.connected:
            await self.connect()
        
        response = await self.sio.call("pauseMonitor", monitor_id)
        return response
    
    async def resume_monitor(self, monitor_id: int) -> Dict[str, Any]:
        """Resume monitor"""
        if not self.connected:
            await self.connect()
        
        response = await self.sio.call("resumeMonitor", monitor_id)
        return response
    
    async def get_monitor_list(self) -> Dict[str, Any]:
        """Get list of all monitors"""
        if not self.connected:
            await self.connect()
        
        response = await self.sio.call("getMonitorList")
        return response
    
    async def check_health(self) -> bool:
        """Check if Uptime Kuma is accessible"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/api/status-page/heartbeat/public_uptime-kuma", timeout=5.0)
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Health check failed for {self.base_url}: {e}")
            return False


# Global client instance
kuma_client = UptimeKumaClient(
    base_url=settings.UPTIME_KUMA_URL,
    username=settings.UPTIME_KUMA_USERNAME,
    password=settings.UPTIME_KUMA_PASSWORD
)
