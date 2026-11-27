"""Create or promote the documented Ada account without resetting its password."""

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user import User


def main() -> None:
    email = settings.initial_admin_email.strip().casefold()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                name="Ada Lovelace",
                email=email,
                password_hash=hash_password(settings.initial_admin_password),
                is_admin=True,
            )
            db.add(user)
        elif not user.is_admin:
            user.is_admin = True
        db.commit()


if __name__ == "__main__":
    main()
