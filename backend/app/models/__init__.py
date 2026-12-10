"""Import every table model here so SQLModel knows about all tables."""
from app.models.user import User

__all__ = ["User"]
