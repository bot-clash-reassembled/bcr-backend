from sqlalchemy import String, Boolean, UniqueConstraint, sql as sa_sql, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str] = mapped_column(String(128))
    # TODO: Drop this column in favor of TelegramUser.telegram_id
    telegram_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # TODO: Drop this column in favor of TelegramUser.telegram_username
    telegram_username: Mapped[str | None] = mapped_column(String(32), nullable=True)
    default_league_id: Mapped[int | None] = mapped_column(nullable=True)
    is_system: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=sa_sql.false()
    )
    is_banned: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=sa_sql.false()
    )
    country_code: Mapped[str | None] = mapped_column(String(2), nullable=True)

    __table_args__ = (
        # TODO: Drop this constraint along with telegram_id column
        UniqueConstraint("telegram_id", name="uq__telegram_id"),
        UniqueConstraint("username", name="uq__username"),
    )


class TelegramUser(Base):
    __tablename__ = "telegram_users"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    full_name: Mapped[str] = mapped_column(String(128))
    telegram_id: Mapped[str] = mapped_column(String(32), nullable=True)
    telegram_username: Mapped[str] = mapped_column(String(32), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "user_id", "telegram_id", name="uq__user_id_telegram_id"
        ),
    )


class GitHubUser(Base):
    __tablename__ = "github_users"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    full_name: Mapped[str] = mapped_column(String(128))
    github_id: Mapped[str] = mapped_column(String(32), nullable=True)
    github_username: Mapped[str] = mapped_column(String(40), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "user_id", "github_id", name="uq__user_id_github_id"
        ),
    )
