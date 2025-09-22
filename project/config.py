from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    SQL_DATABASE: str
    SQL_USER: str
    SQL_PASSWORD: str
    SQL_HOST: str
    SQL_PORT: int
    BROKER_URL: str
    RESULT_BACKEND: str
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_DAYS: int
    REFRESH_TOKEN_EXPIRE_DAYS: int

    @property
    def DATABASE_URL_asyncpg(self):
        return f"postgresql+asyncpg://{self.SQL_USER}:{self.SQL_PASSWORD}@{self.SQL_HOST}:{self.SQL_PORT}/{self.SQL_DATABASE}"
    

    # @property
    # def DATABASE_URL_psycopg(self):
    #     return f"postgresql+psycopg://{self.SQL_USER}:{self.SQL_PASSWORD}@{self.SQL_HOST}:{self.SQL_PORT}/{self.SQL_DATABASE}"

    model_config = SettingsConfigDict(env_file='.env.dev')


settings = Settings()
