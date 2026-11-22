"""Initialize/migrate the local SQLite store and load verified aggregates."""
import json

from backend.app.database.connection import database_connection, initialize_database
from backend.app.services.research_data import seed_aggregate_research


def main():
    applied = initialize_database()
    with database_connection() as connection:
        result = seed_aggregate_research(connection)
    print(json.dumps({"migrations_applied": applied, **result}, indent=2))


if __name__ == "__main__":
    main()
