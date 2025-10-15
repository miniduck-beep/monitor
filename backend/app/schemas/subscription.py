from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict


class PlanResponse(BaseModel):
    id: int
    name: str
    price_usdt: float
    limits: Dict
    description: Optional[str] = None
    
    class Config:
        from_attributes = True


class SubscriptionResponse(BaseModel):
    id: int
    plan: PlanResponse
    expires_at: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True
