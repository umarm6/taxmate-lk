"""Alembic environment — tells Alembic WHICH database and WHICH tables.

Laravel analogy: this is what makes `php artisan migrate` know your DB and models.
"""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlmodel import SQLModel

import app.models  # noqa: F401 — registers all tables on SQLModel.metadata
from app.config import settings

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)   # from .env

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Autogenerate compares the DATABASE with these model definitions
target_metadata = SQLModel.metadata


def run_migrations_offline() -> None:
    """Write SQL to the screen instead of running it:  alembic upgrade head --sql"""
    context.configure(url=settings.database_url, target_metadata=target_metadata,
                      literal_binds=True, dialect_opts={"paramstyle": "named"},
                      render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(config.get_section(config.config_ini_section, {}),
                                     prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # SQLite can't ALTER most things in place; batch mode copies the table instead
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
