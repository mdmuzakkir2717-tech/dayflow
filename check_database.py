
from database.db import get_connection

connection = get_connection()

tables = [
    "sections",
    "section_items",
    "progress_history"
]

for table in tables:
    print(f"\n--- {table} ---")

    columns = connection.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    if not columns:
        print("Table does not exist.")
        continue

    for column in columns:
        print(column["name"], "|", column["type"])

connection.close()
