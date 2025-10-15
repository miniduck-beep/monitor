from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.database import get_db
from app.models.user import User
from app.models.subscription import Plan
from app.schemas.subscription import PlanResponse, SubscriptionResponse
from app.services.auth import get_current_active_user

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


@router.get("/plans", response_model=List[PlanResponse])
async def get_plans(db: AsyncSession = Depends(get_db)):
    """Get all available plans"""
    result = await db.execute(select(Plan).where(Plan.is_active == True))
    plans = result.scalars().all()
    return plans


@router.get("/my", response_model=SubscriptionResponse)
async def get_my_subscription(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get current user's subscription"""
    await db.refresh(current_user, ["subscription"])
    if not current_user.subscription:
        raise HTTPException(status_code=404, detail="No active subscription")
    
    await db.refresh(current_user.subscription, ["plan"])
    return current_user.subscription
