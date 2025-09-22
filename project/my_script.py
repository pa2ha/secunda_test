from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from geoalchemy2.functions import ST_SetSRID, ST_MakePoint
from Company.models import Building, Activity, Organization, OrganizationPhone, OrganizationActivity
import asyncio
from database import async_session_factory

async def seed_database(db: AsyncSession):
    """
    Заполняет базу данных тестовыми данными для справочника организаций.
    """
    buildings = [
        Building(
            address="г. Москва, ул. Ленина 1, офис 3",
            latitude=55.7558,
            longitude=37.6173
        ),
        Building(
            address="г. Москва, ул. Блюхера 32/1",
            latitude=55.7590,
            longitude=37.6225
        ),
        Building(
            address="г. Москва, ул. Тверская 10",
            latitude=55.7580,
            longitude=37.6100
        ),
    ]
    db.add_all(buildings)
    await db.flush()

    activities = [
        Activity(name="Еда", level=1, parent_id=None),
        Activity(name="Мясная продукция", level=2, parent_id=1),
        Activity(name="Молочная продукция", level=2, parent_id=1),
        Activity(name="Автомобили", level=1, parent_id=None),
        Activity(name="Грузовые", level=2, parent_id=4),
        Activity(name="Легковые", level=2, parent_id=4),
        Activity(name="Запчасти", level=3, parent_id=6),
        Activity(name="Аксессуары", level=3, parent_id=6),
    ]
    db.add_all(activities)
    await db.flush()

    organizations = [
        Organization(name="ООО Рога и Копыта", building_id=1),
        Organization(name="ЗАО АвтоМир", building_id=2),
        Organization(name="ИП Молоко", building_id=3),
    ]
    db.add_all(organizations)
    await db.flush()

    phones = [
        OrganizationPhone(organization_id=1, phone_number="2-222-222"),
        OrganizationPhone(organization_id=1, phone_number="3-333-333"),
        OrganizationPhone(organization_id=2, phone_number="8-923-666-13-13"),
        OrganizationPhone(organization_id=3, phone_number="4-444-444"),
    ]
    db.add_all(phones)
    await db.flush()

    org_activities = [
        OrganizationActivity(organization_id=1, activity_id=2),  # Рога и Копыта -> Мясная продукция
        OrganizationActivity(organization_id=1, activity_id=3),  # Рога и Копыта -> Молочная продукция
        OrganizationActivity(organization_id=2, activity_id=5),  # АвтоМир -> Грузовые
        OrganizationActivity(organization_id=2, activity_id=7),  # АвтоМир -> Запчасти
        OrganizationActivity(organization_id=3, activity_id=3),  # ИП Молоко -> Молочная продукция
    ]
    db.add_all(org_activities)

    await db.commit()
    print("База данных успешно заполнена тестовыми данными!")

async def main():
    async with async_session_factory() as db:
        await seed_database(db)

if __name__ == "__main__":
    asyncio.run(main())