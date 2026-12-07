import os
import sys
from supabase import create_client

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]

TABLES = [
    "customers",
    "square_submissions",
    "ace_submissions",
    "status_history",
    "notifications"
]


def main():
    print("Connecting to Supabase...")

    supabase = create_client(
        SUPABASE_URL,
        SUPABASE_KEY
    )

    print("\n--- DATABASE CONNECTION TEST ---")

    failed = 0

    for table in TABLES:
        try:
            response = (
                supabase.table(table)
                .select("*", count="exact", head=True)
                .execute()
            )

            print(
                f"SUCCESS: {table} "
                f"- {response.count} records"
            )

        except Exception as exc:
            print(
                f"FAILED: {table} "
                f"- {type(exc).__name__}"
            )
            failed += 1

    print("\n--- TEST SUMMARY ---")
    print("Tables tested:", len(TABLES))
    print("Successful:", len(TABLES) - failed)
    print("Failed:", failed)

    if failed:
        sys.exit(1)

    print("SUCCESS: Supabase connection established.")
    print("No database records modified.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAILED:", type(exc).__name__)
        sys.exit(1)
