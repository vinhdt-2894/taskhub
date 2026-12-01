from psycopg.errors import UniqueViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UserAlreadyExistsError
from app.models.user import User


async def get_user_by_username(db: AsyncSession, username: str) -> User | None:
    return await db.scalar(select(User).where(User.username == username))


async def create_user(
    db: AsyncSession, *, username: str, email: str, full_name: str, hashed_password: str
) -> User:
    user = User(
        username=username, email=email.lower(), full_name=full_name, hashed_password=hashed_password
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        if isinstance(exc.orig, UniqueViolation) and exc.orig.diag.constraint_name in {
            "users_username_key",
            "uq_users_email_lower",
        }:
            raise UserAlreadyExistsError() from exc
        raise
    return user
