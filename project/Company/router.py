from fastapi import FastAPI, APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import text
from database import async_session_factory
from typing import List, Annotated
from geoalchemy2.functions import ST_DWithin, ST_SetSRID, ST_MakePoint
from .schemas import OrganizationBase, GeoSearchRequest, BuildingBase, ActivityBase, OrganizationResponse
from .models import Organization, OrganizationActivity, OrganizationPhone, Building, Activity
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy import and_
from JWT.router import check_access_token
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


http_bearer = HTTPBearer()

async def check_token(creds: HTTPAuthorizationCredentials = Depends(http_bearer)):
    token = creds.credentials
    if not await check_access_token(token):
        raise HTTPException(status_code=403, detail="Invalid or expired token")

router = APIRouter()

# Тут можно включит защиту по JWT токенам
# router = APIRouter(dependencies=[Depends(check_token)],)

async def get_session_local():
    async with async_session_factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session_local)]


@router.get(
    "/buildings/{building_id}/organizations",
    response_model=List[OrganizationResponse],
    summary="Получить список организаций в здании",
    description="Возвращает список всех организаций, находящихся в здании с указанным ID."
)
async def get_organizations_in_building(building_id: int, db: SessionDep):
    result = await db.execute(
        select(Organization)
        .options(selectinload(Organization.phones))
        .options(selectinload(Organization.activities))
        .filter(Organization.building_id == building_id)
    )
    organizations = result.unique().scalars().all()
    return organizations


@router.get(
    "/activities/{activity_id}/organizations",
    response_model=List[OrganizationResponse],
    summary="Получить организации по виду деятельности",
    description="Возвращает список организаций, связанных с указанным видом деятельности (по ID)."
)
async def get_organizations_by_activity(activity_id: int, db: SessionDep):
    result = await db.execute(
        select(Organization)
        .options(selectinload(Organization.phones))
        .options(selectinload(Organization.activities))
        .join(OrganizationActivity)
        .filter(OrganizationActivity.activity_id == activity_id)
    )
    organizations = result.scalars().all()
    return organizations


@router.post(
    "/geo/organizations",
    response_model=List[OrganizationBase],
    summary="Поиск организаций по географическим координатам",
    description="Ищет организации в заданном радиусе (в метрах) или прямоугольной области по координатам. "
                "Для радиусного поиска указывается `radius`, для прямоугольного — `min_lat`, `max_lat`, `min_lon`, `max_lon`."
)
async def get_organizations_by_geo(request: GeoSearchRequest, db: SessionDep):
    if request.radius:
        query = text("""
            SELECT o.*, 
                   (6371000 * acos(cos(radians(:lat)) * cos(radians(b.latitude)) * 
                   cos(radians(b.longitude) - radians(:lon)) + 
                   sin(radians(:lat)) * sin(radians(b.latitude)))) AS distance
            FROM organizations o
            JOIN buildings b ON o.building_id = b.id
            WHERE (6371000 * acos(cos(radians(:lat)) * cos(radians(b.latitude)) * 
                  cos(radians(b.longitude) - radians(:lon)) + 
                  sin(radians(:lat)) * sin(radians(b.latitude)))) <= :radius
            ORDER BY distance
        """)
        result = await db.execute(query, {
            "lon": request.longitude, 
            "lat": request.latitude, 
            "radius": request.radius
        })
    else:
        result = await db.execute(
            select(Organization)
            .join(Building)
            .filter(
                and_(
                    Building.latitude.between(request.min_lat, request.max_lat),
                    Building.longitude.between(request.min_lon, request.max_lon)
                )
            )
        )
    
    organization_ids = [row[0] for row in result.fetchall()] if request.radius else [org.id for org in result.scalars().all()]
    
    if not organization_ids:
        return []
    
    result = await db.execute(
        select(Organization)
        .options(
            selectinload(Organization.phones),
            selectinload(Organization.activities)
        )
        .filter(Organization.id.in_(organization_ids))
    )
    organizations = result.scalars().all()
    
    organizations_data = []
    for org in organizations:
        org_data = {
            "name": org.name,
            "building_id": org.building_id,
            "phone_numbers": [phone.phone_number for phone in org.phones],
            "activities": [activity.name for activity in org.activities]
        }
        organizations_data.append(org_data)
    
    return organizations_data


@router.get(
    "/buildings",
    response_model=List[BuildingBase],
    summary="Получить список всех зданий",
    description="Возвращает список всех зданий, зарегистрированных в справочнике."
)
async def get_buildings(db: SessionDep):
    result = await db.execute(select(Building))
    buildings = result.scalars().all()
    return buildings


@router.get(
    "/organizations/{organization_id}",
    response_model=OrganizationResponse,
    summary="Получить информацию об организации",
    description="Возвращает данные об организации по её ID. Если организация не найдена, возвращает ошибку 404."
)
async def get_organization(organization_id: int, db: SessionDep):
    result = await db.execute(
        select(Organization)
        .options(selectinload(Organization.phones))
        .options(selectinload(Organization.activities))
        .filter(Organization.id == organization_id)
    )
    organization = result.unique().scalar_one_or_none() 
    if organization is None:
        raise HTTPException(status_code=404, detail="Организация не найдена")
    return organization


@router.get(
    "/activities/search",
    response_model=List[OrganizationBase],
    summary="Поиск организаций по названию вида деятельности",
    description="Ищет организации, связанные с указанным видом деятельности (по названию) и всеми его подвидами в дереве. "
                "Например, поиск по 'Еда' вернет организации, связанные с 'Еда', 'Мясная продукция' и 'Молочная продукция'."
)
async def search_organizations_by_activity(activity_name: str, db: SessionDep):
    result = await db.execute(
        select(Activity).filter(Activity.name == activity_name)
    )
    activity = result.scalar_one_or_none()
    if not activity:
        raise HTTPException(status_code=404, detail="Вид деятельности не найден")

    query = """
        WITH RECURSIVE activity_tree AS (
            SELECT id FROM activities WHERE id = :activity_id
            UNION ALL
            SELECT a.id FROM activities a
            JOIN activity_tree at ON a.parent_id = at.id
        )
        SELECT DISTINCT o.* 
        FROM organizations o
        JOIN organization_activities oa ON o.id = oa.organization_id
        WHERE oa.activity_id IN (SELECT id FROM activity_tree)
    """
    result = await db.execute(text(query), {"activity_id": activity.id})
    
    organization_ids = [row.id for row in result.fetchall()]
    if not organization_ids:
        return []

    result = await db.execute(
        select(Organization)
        .filter(Organization.id.in_(organization_ids))
        .options(
            selectinload(Organization.phones),
            selectinload(Organization.activities)
        )
    )
    organizations = result.scalars().all()

    response = []
    for org in organizations:
        response.append(
            OrganizationBase(
                name=org.name,
                phone_numbers=[phone.phone_number for phone in org.phones],
                building_id=org.building_id,
                activities=[activity.name for activity in org.activities]
            )
        )
    
    return response

@router.get(
    "/organizations-search",
    response_model=List[OrganizationResponse],
    summary="Поиск организаций по названию",
    description="Ищет организации, чьи названия содержат указанную подстроку (регистронезависимый поиск)."
)
async def search_organizations_by_name(name: str, db: SessionDep):
    result = await db.execute(
        select(Organization)
        .options(
            selectinload(Organization.phones),
            selectinload(Organization.activities)
        )
        .filter(Organization.name.ilike(f"%{name}%"))
    )
    organizations = result.scalars().all()
    return organizations