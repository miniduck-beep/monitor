from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum
from app.database import Base


class MonitorType(str, Enum):
    HTTP = "http"
    HTTPS = "https"
    PING = "ping"
    PORT = "port"


class MonitorStatus(str, Enum):
    UP = "up"
    WARNING = "warning"
    DOWN = "down"
    PENDING = "pending"
    PAUSED = "paused"


class Monitor(Base):
    __tablename__ = "monitors"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    type = Column(SQLEnum(MonitorType), nullable=False)
    target = Column(String, nullable=False)  # URL, IP, or hostname
    interval = Column(Integer, default=60)  # seconds
    status = Column(SQLEnum(MonitorStatus), default=MonitorStatus.PENDING)
    parent_monitor_id = Column(Integer, ForeignKey("monitors.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_check = Column(DateTime, nullable=True)
    last_status_code = Column(Integer, nullable=True)
    last_response_time = Column(Float, nullable=True)
    last_error_message = Column(String, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="monitors")
    instances = relationship("MonitorInstance", back_populates="monitor", cascade="all, delete-orphan")
    child_monitors = relationship("Monitor", remote_side=[parent_monitor_id])
    checks = relationship("MonitorCheck", back_populates="monitor", cascade="all, delete-orphan")


class MonitorInstance(Base):
    __tablename__ = "monitor_instances"
    
    id = Column(Integer, primary_key=True, index=True)
    monitor_id = Column(Integer, ForeignKey("monitors.id"), nullable=False)
    worker_id = Column(Integer, ForeignKey("worker_nodes.id"), nullable=False)
    kuma_monitor_id = Column(Integer, nullable=True)  # ID in Uptime Kuma
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    monitor = relationship("Monitor", back_populates="instances")
    worker = relationship("WorkerNode", back_populates="monitor_instances")
