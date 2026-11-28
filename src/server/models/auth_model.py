import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from server.db.base import Base


class AccountStatus(enum.StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DISABLED = "disabled"


class Auth(Base):
    __tablename__ = "auth"
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.customer_id", ondelete="CASCADE"), primary_key=True
    )
    user_name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))  # store a hash, never plain text
    account_status: Mapped[AccountStatus] = mapped_column(
        Enum(
            AccountStatus,
            name="ck_auth_account_status",
            native_enum=False,
            length=20,
            values_callable=lambda e: [member.value for member in e],
            create_constraint=True,
            validate_strings=True,
        ),
        default=AccountStatus.ACTIVE,
        server_default=AccountStatus.ACTIVE.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"Auth(customer_id={self.customer_id}, user_name={self.user_name!r})"
