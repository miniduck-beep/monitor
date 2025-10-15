from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import timedelta
import secrets

from app.database import get_db
from app.models.user import User
from app.models.subscription import Subscription, Plan
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token
from app.schemas.settings import UserSettingsUpdate
from app.services.auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_active_user
)
from app.services.email import send_verification_email
from app.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Register a new user"""
    
    # Check if user exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Generate verification token
    verification_token = secrets.token_urlsafe(32)
    
    # Create user
    user = User(
        email=user_data.email,
        password_hash=get_password_hash(user_data.password),
        is_verified=False,  # Require email verification
        verification_token=verification_token,
        notification_email=user_data.email  # Set default notification email
    )
    db.add(user)
    await db.flush()
    
    # Assign Free plan
    result = await db.execute(select(Plan).where(Plan.name == "Free"))
    free_plan = result.scalar_one_or_none()
    
    if not free_plan:
        # Create default plans if they don't exist
        free_plan = Plan(
            name="Free",
            price_usdt=0,
            limits={
                "max_monitors": 5,
                "max_locations": 1,
                "min_interval": 60
            },
            description="Free tier with basic monitoring"
        )
        db.add(free_plan)
        await db.flush()
    
    subscription = Subscription(
        user_id=user.id,
        plan_id=free_plan.id,
        expires_at=None  # Free plan never expires
    )
    db.add(subscription)
    
    await db.commit()
    await db.refresh(user)
    
    # Send verification email
    await send_verification_email(user.email, verification_token)
    
    return user


@router.get("/verify")
async def verify_email(token: str, db: AsyncSession = Depends(get_db)):
    """Verify email with token"""
    
    result = await db.execute(
        select(User).where(User.verification_token == token)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification token"
        )
    
    if user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already verified"
        )
    
    user.is_verified = True
    user.verification_token = None
    await db.commit()
    
    return {"message": "Email successfully verified"}


@router.post("/login", response_model=Token)
async def login(user_data: UserLogin, db: AsyncSession = Depends(get_db)):
    """Login user"""
    
    result = await db.execute(select(User).where(User.email == user_data.email))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(user_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified. Please check your email for verification link."
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_active_user)):
    """Get current user info"""
    return current_user


@router.put("/settings")
async def update_settings(
    settings: UserSettingsUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user notification settings"""
    
    if settings.notification_email is not None:
        current_user.notification_email = settings.notification_email
    if settings.telegram_chat_id is not None:
        current_user.telegram_chat_id = settings.telegram_chat_id
    if settings.notify_on_down is not None:
        current_user.notify_on_down = settings.notify_on_down
    if settings.notify_on_up is not None:
        current_user.notify_on_up = settings.notify_on_up
    
    await db.commit()
    
    return {"message": "Settings updated successfully"}


@router.post("/test-notification")
async def test_notification(
    channel: str,
    current_user: User = Depends(get_current_active_user)
):
    """Send test notification to configured channel"""
    from app.services.email import send_email
    
    if channel == "email":
        if not current_user.notification_email:
            raise HTTPException(
                status_code=400,
                detail="Email для уведомлений не настроен"
            )
        
        subject = "🔔 Тестовое уведомление - Uptime Nexus"
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #4F46E5;">⚡ Uptime Nexus</h2>
                    <div style="background: #10B981; color: white; padding: 20px; border-radius: 5px; margin: 20px 0;">
                        <h3 style="margin: 0;">✅ Тестовое уведомление</h3>
                        <p style="margin: 10px 0 0 0;">Ваши уведомления настроены правильно!</p>
                    </div>
                    <p>Это тестовое сообщение от системы мониторинга Uptime Nexus.</p>
                    <p>Если вы получили это письмо, значит уведомления на email работают корректно.</p>
                    <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                    <p style="color: #666; font-size: 14px;">
                        Email: {current_user.notification_email}<br>
                        Время отправки: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}
                    </p>
                    <p style="color: #666; font-size: 14px;">
                        <a href="http://100.121.222.76:8088/pages/dashboard.html" 
                           style="color: #4F46E5; text-decoration: none;">Перейти в Dashboard →</a>
                    </p>
                </div>
            </body>
        </html>
        """
        
        try:
            await send_email(current_user.notification_email, subject, body)
            return {"success": True, "message": f"Тестовое уведомление отправлено на {current_user.notification_email}"}
        except Exception as e:
            logger.error(f"Failed to send test notification: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Ошибка отправки: {str(e)}"
            )
    
    elif channel == "telegram":
        if not current_user.telegram_chat_id:
            raise HTTPException(
                status_code=400,
                detail="Telegram Chat ID не настроен"
            )
        
        # TODO: Implement Telegram bot integration
        return {
            "success": False, 
            "message": "Telegram уведомления пока не реализованы. Скоро будут!"
        }
    
    else:
        raise HTTPException(
            status_code=400,
            detail="Неизвестный канал уведомлений"
        )
