from pydantic import BaseModel, EmailStr
from typing import Optional


class UserSettingsUpdate(BaseModel):
    notification_email: Optional[EmailStr] = None
    telegram_chat_id: Optional[str] = None
    notify_on_down: Optional[bool] = True
    notify_on_up: Optional[bool] = True
