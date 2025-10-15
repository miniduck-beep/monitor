from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class WorkerNode(Base):
    __tablename__ = "worker_nodes"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)  # Frankfurt, New York
    location_code = Column(String, unique=True, nullable=False)  # de-fra, us-nyc
    url = Column(String, nullable=False)  # https://kuma-1.myservice.com
    api_key_encrypted = Column(String, nullable=True)
    username = Column(String, nullable=True)
    password_encrypted = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_health_check = Column(DateTime, nullable=True)
    
    # Relationships
    monitor_instances = relationship("MonitorInstance", back_populates="worker")
