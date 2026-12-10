"""Import every table model here so SQLModel (and Alembic) know about all tables."""
from app.models.chat import ChatMessage, Conversation
from app.models.expense import EXPENSE_CATEGORIES, Expense
from app.models.income import Income
from app.models.invoice import Invoice
from app.models.user import User

__all__ = ["ChatMessage", "Conversation", "EXPENSE_CATEGORIES", "Expense", "Income", "Invoice", "User"]
