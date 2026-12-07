import os
import sys
from urllib.parse import urlparse
from supabase import create_client

SUPABASE_URL = os.environ["SUPABASE_URL"].strip()
SUPABASE_KEY = os.environ["SUPABASE_KEY"].strip()

TABLES = [
    "customers",
    "square_submissions",
    "ace_submissions",
    "status_history",
    "notifications"
]


def safe_error(value):
    return str(value).replace(
        SUPABASE_KEY, "[REDACTED]"
    )


def main():
    print("Connecting to Supabase...")

    print("\n--- CONFIGURATION CHECK ---")

    parsed_url = urlparse(SUPABASE_URL)

    print(
        "Project URL format valid:",
        parsed_url.scheme == "https"
        and bool(parsed_url.hostname)
        and parsed_url.hostname.endswith(".supabase.co")
    )

    print(
        "Secret key format valid:",
        SUPABASE_KEY.startswith("sb_secret_")
    )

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
            failed += 1

            print(f"\nFAILED: {table}")
            print("Error type:", type(exc).__name__)

            print(
                "Error code:",
                safe_error(getattr(exc, "code", "Unknown"))
            )

            print(
                "Error message:",
                safe_error(getattr(exc, "message", str(exc)))
            )

            print(
                "Details:",
                safe_error(getattr(exc, "details", "None"))
            )

            print(
                "Hint:",
                safe_error(getattr(exc, "hint", "None"))
            )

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
