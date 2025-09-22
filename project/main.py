# main.py
from fastapi import FastAPI
import uvicorn
from Users.router import router as users_router
from JWT.router import router as jwt_router
from Company.router import router as company_router
from database import async_session_factory
from my_script import seed_database
from Company.models import Organization
from sqlalchemy.future import select

app = FastAPI(
    title="Справочник организаций",
    description="API для работы со справочником организаций, зданий и видов деятельности",
)


@app.on_event("startup")
async def startup_event():
    async with async_session_factory() as db:
        result = await db.execute(select(Organization).limit(1))
        exists = result.scalar_one_or_none()

        if not exists:
            print("Данных нет — запускаем seed_database...")
            await seed_database(db)
        else:
            print("Данные уже есть, сид не запускаем")

app.include_router(users_router, prefix="/api/users", tags=["Пользователи"])
app.include_router(jwt_router, prefix="/api/JWT", tags=["JWT"])
app.include_router(company_router, prefix="/api/company", tags=["справочник"])


if __name__ == "__main__":
    uvicorn.run('main:app', reload=True)
