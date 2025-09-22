from sqlalchemy import Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from Users.models import Base
from sqlalchemy.orm import validates
from sqlalchemy.orm import object_session


class Building(Base):
    __tablename__ = "buildings"
    id = Column(Integer, primary_key=True)
    address = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    organizations = relationship("Organization", back_populates="building")


class Activity(Base):
    __tablename__ = "activities"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    parent_id = Column(Integer, ForeignKey("activities.id"), nullable=True)
    level = Column(Integer, nullable=False)
    parent = relationship("Activity", remote_side=[id], backref="children")
    organizations = relationship("Organization", secondary="organization_activities")

    @validates('parent_id')
    def validate_parent(self, key, parent_id):
        if parent_id is not None:
            # Эта проверка будет работать в контексте сессии
            session = object_session(self)
            if session:
                parent = session.get(Activity, parent_id)
                if parent is None:
                    raise ValueError(f"Parent activity with id {parent_id} does not exist")
                if parent.level >= 3:
                    raise ValueError("Maximum activity depth of 3 exceeded")
                self.level = parent.level + 1
            else:
                # Если нет сессии, откладываем проверку
                pass
        else:
            self.level = 1
        return parent_id


class Organization(Base):
    __tablename__ = "organizations"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    building_id = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    building = relationship("Building", back_populates="organizations")
    phones = relationship("OrganizationPhone", back_populates="organization")
    activities = relationship("Activity", secondary="organization_activities")


class OrganizationPhone(Base):
    __tablename__ = "organization_phones"
    id = Column(Integer, primary_key=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    phone_number = Column(String, nullable=False)
    organization = relationship("Organization", back_populates="phones")


class OrganizationActivity(Base):
    __tablename__ = "organization_activities"
    organization_id = Column(Integer, ForeignKey("organizations.id"), primary_key=True)
    activity_id = Column(Integer, ForeignKey("activities.id"), primary_key=True)

