"""Create all TeamUp database tables defined in models.py."""

import models  # noqa: F401  # Register ORM classes on Base.metadata before create_all.
from db import Base, engine


def create_tables() -> None:
    Base.metadata.create_all(bind=engine)
    table_names = ", ".join(sorted(Base.metadata.tables.keys()))
    print(f"Tables ensured in database: {table_names}")


if __name__ == "__main__":
    create_tables()
