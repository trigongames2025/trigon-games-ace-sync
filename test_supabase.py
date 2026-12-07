import os
import sys
import uuid
from supabase import create_client

SUPABASE_URL = os.environ["SUPABASE_URL"].strip()
SUPABASE_KEY = os.environ["SUPABASE_KEY"].strip()


def main():
    supabase = create_client(
        SUPABASE_URL,
        SUPABASE_KEY
    )

    test_id = "TEST-" + uuid.uuid4().hex
    table = supabase.table("ace_submissions")
    failed = False

    print("--- DATABASE WRITE TEST ---")

    try:
        print("Testing INSERT...")

        table.insert({
            "ace_submission_id": test_id,
            "customer_reference": "Test Submission",
            "service_type": "Grading",
            "service_level": "CORE",
            "card_quantity": 1,
            "current_status": "Awaiting Arrival"
        }).execute()

        print("SUCCESS: Record inserted.")

        print("Testing SELECT...")

        result = (
            table.select("*")
            .eq("ace_submission_id", test_id)
            .single()
            .execute()
        )

        if result.data["current_status"] != "Awaiting Arrival":
            raise RuntimeError("Unexpected initial status")

        print("SUCCESS: Record retrieved.")

        print("Testing UPDATE...")

        table.update({
            "current_status": "Arrived",
            "previous_status": "Awaiting Arrival",
            "status_version": 2
        }).eq(
            "ace_submission_id", test_id
        ).execute()

        result = (
            table.select("*")
            .eq("ace_submission_id", test_id)
            .single()
            .execute()
        )

        if result.data["current_status"] != "Arrived":
            raise RuntimeError("Status update failed")

        if result.data["status_version"] != 2:
            raise RuntimeError("Version update failed")

        print("SUCCESS: Record updated.")

    except Exception as exc:
        failed = True
        print("FAILED:", type(exc).__name__)
        print("Error code:", getattr(exc, "code", "Unknown"))

    finally:
        try:
            print("Removing temporary test record...")

            table.delete().eq(
                "ace_submission_id", test_id
            ).execute()

            result = (
                table.select("ace_submission_id")
                .eq("ace_submission_id", test_id)
                .execute()
            )

            if result.data:
                raise RuntimeError("Cleanup failed")

            print("SUCCESS: Test record removed.")

        except Exception as exc:
            failed = True
            print("FAILED: Test record cleanup.")
            print("Temporary record ID:", test_id)

    print("\n--- TEST SUMMARY ---")

    if failed:
        print("Database write test failed.")
        sys.exit(1)

    print("SUCCESS: All database write tests passed.")
    print("No test records remaining.")
    print("No customer emails sent.")


if __name__ == "__main__":
    main()
