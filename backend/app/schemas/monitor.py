from pydantic import BaseModel, HttpUrl
from datetime import datetime
from typing import Optional, List
from app.models.monitor import MonitorType, MonitorStatus


class MonitorBase(BaseModel):
    name: str
    type: MonitorType
    target: str
    interval: int = 60


class MonitorCreate(MonitorBase):
    locations: List[str] = []  # location codes


class MonitorUpdate(BaseModel):
    name: Optional[str] = None
    interval: Optional[int] = None
    target: Optional[str] = None
    type: Optional[MonitorType] = None


class MonitorResponse(MonitorBase):
    id: int
    status: MonitorStatus
    created_at: datetime
    last_check: Optional[datetime] = None
    last_status_code: Optional[int] = None
    last_response_time: Optional[float] = None
    last_error_message: Optional[str] = None
    locations: List[str] = []
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.strftime('%Y-%m-%dT%H:%M:%SZ') if v else None
        }


class MonitorListResponse(BaseModel):
    monitors: List[MonitorResponse]
    total: int
