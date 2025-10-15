from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class MonitorCheck(Base):
    """History of monitor checks for uptime calculations"""
    __tablename__ = "monitor_checks"
    
    id = Column(Integer, primary_key=True, index=True)
    monitor_id = Column(Integer, ForeignKey('monitors.id', ondelete='CASCADE'), nullable=False)
    checked_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    is_up = Column(Boolean, nullable=False)
    status_code = Column(Integer, nullable=True)
    response_time = Column(Float, nullable=True)  # in milliseconds
    error_message = Column(String, nullable=True)
    
    # Relationship
    monitor = relationship("Monitor", back_populates="checks")
