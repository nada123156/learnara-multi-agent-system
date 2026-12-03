"""Alembic environment: tells Alembic how to connect and which models to compare.

You rarely need to edit this file. When new models are added in later tasks,
they must be imported somewhere that is loaded here, so that
`alembic revision --autogenerate` can see them.
"""

from logging.config import fileConfig

from alembic import context

from app.core.database import Base, engine

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# The tables Alembic compares against when autogenerating migrations.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Write migration SQL to the screen instead of running it (alembic ... --sql)."""
    context.configure(
        url=engine.url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Connect to the database and apply migrations."""
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
