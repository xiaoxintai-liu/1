from app.models import AsyncSessionFactory
from fastapi_mail import FastMail, ConnectionConfig

from app.config import settings


async def get_session():
    async with AsyncSessionFactory() as session:
        try:
            yield session
        finally:
            await session.close()


conf = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
    MAIL_STARTTLS=settings.MAIL_STARTTLS,
    MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
    USE_CREDENTIALS=True
)


def get_mail():
    return FastMail(conf)