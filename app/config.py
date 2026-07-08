from pydantic_settings import BaseSettings
import os

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
ENV_FILE = os.path.join(BASE_DIR, '.env')

class Settings(BaseSettings):
    SQLALCHEMY_DATABASE_URI:str
    SECRET_KEY:str
    ALGORITHM:str
    PROJECT_NAME:str = "Issue Tracking System FastApi"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    DATABASE_URL: str

    SMTP_HOST: str

    SMTP_PORT: int

    SMTP_USERNAME: str

    SMTP_PASSWORD: str

    SMTP_FROM_EMAIL: str
    
    class Config:
        env_file = ENV_FILE
        env_file_encoding = 'utf-8'

settings = Settings()
