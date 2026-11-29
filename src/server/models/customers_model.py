import enum

from datetime import datetime
from sqlalchemy import DateTime, String, func , Enum
from sqlalchemy.orm import Mapped, mapped_column

from server.db.base import Base

class AccountStatus(enum.StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DISABLED = "disabled"


class Customers(Base):
    __tablename__ = "customers"
    customer_id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100) , index= True)
    last_name: Mapped[str] = mapped_column(String(100) , index = True)
    email_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    mobile_number: Mapped[str | None] = mapped_column(String(20) , unique= True , index = True)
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
            index= True
        )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"Customers(customer_id={self.customer_id}, email_id={self.email_id!r})"
