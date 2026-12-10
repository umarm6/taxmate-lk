"""Import every table model here so SQLModel (and Alembic) know about all tables."""
from app.models.income import Income
from app.models.user import User

__all__ = ["Income", "User"]
