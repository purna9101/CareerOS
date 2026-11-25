from sqlalchemy import CheckConstraint,Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship  
from app.database import Base


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    company = Column(String(255), nullable=False,index=True)
    position = Column(String(255),nullable=False)
    status = Column(String, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    owner  = relationship("User", back_populates="applications")

    __table_args__ = (
        CheckConstraint(
            "status in ('applied', 'interview', 'offer', 'selected', 'rejected', 'ghosted')",
            name='valid_application_status',
        ),

    )


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(255), nullable=False, unique=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    applications = relationship("Application", back_populates="owner",cascade="all, delete-orphan")



