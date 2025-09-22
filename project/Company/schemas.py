from pydantic import BaseModel, ConfigDict
from typing import List, Optional


class OrganizationPhoneResponse(BaseModel):
    phone_number: str

class ActivityResponse(BaseModel):
    name: str


class BuildingBase(BaseModel):
    address: str
    latitude: float
    longitude: float


class OrganizationBase(BaseModel):
    name: str
    phone_numbers: List[str]
    building_id: int
    activities: List[str]


class OrganizationResponse(BaseModel):
    name: str
    building_id: int
    phones: List[OrganizationPhoneResponse]  # или List[str] если хотите только номера
    activities: List[ActivityResponse]       # или List[str] если хотите только названия

    model_config = ConfigDict(from_attributes=True)


class ActivityBase(BaseModel):
    name: str
    parent_id: Optional[int]


class GeoSearchRequest(BaseModel):
    latitude: float
    longitude: float
    radius: Optional[float]
    min_lat: Optional[float]
    max_lat: Optional[float]
    min_lon: Optional[float]
    max_lon: Optional[float]