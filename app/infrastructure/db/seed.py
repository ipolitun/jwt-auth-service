import asyncio

from sqlalchemy import delete

from app.infrastructure.db.session import AsyncSessionLocal
from app.infrastructure.db.models import User
from app.application.auth.schemas import UserRole
from app.infrastructure.security.password import hash_password


async def seed():
    async with AsyncSessionLocal() as session:
        # проверяем, есть ли уже пользователи
        existing = await session.execute(
            User.__table__.select().limit(1)
        )
        if existing.first():
            print("Users already exist, skipping seed")
            return

        users = [
            User(
                email="admin@example.com",
                password_hash=hash_password("admin123"),
                role=UserRole.ADMIN,
            ),
            User(
                email="user@example.com",
                password_hash=hash_password("user123"),
                role=UserRole.USER,
            ),
        ]

        session.add_all(users)
        await session.commit()

        print("Test users created")


if __name__ == "__main__":
    asyncio.run(seed())