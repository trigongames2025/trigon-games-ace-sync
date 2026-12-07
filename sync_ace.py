import os
import sys
from datetime import datetime, timezone

from playwright.sync_api import sync_playwright
from supabase import create_client

from extract_ace import (
    extract_submissions,
    ACE_EMAIL,
    ACE_PASSWORD,
    DASHBOARD_URL
)

SUPABASE_URL = os.environ["SUPABASE_URL"].strip()
SUPABASE_KEY = os.environ["SUPABASE_KEY"].strip()

DRY_RUN = (
    os.getenv("DRY_RUN", "true").lower() != "false"
)


def retrieve_ace_submissions():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        try:
            page = browser.new_page()
            page.set_default_timeout(30000)

            print("Opening ACE Grading...")

            page.goto(
                DASHBOARD_URL,
                wait_until="domcontentloaded"
            )

            print("Logging in...")

            page.get_by_label(
                "Email", exact=True
            ).fill(ACE_EMAIL)

            page.get_by_label(
                "Password", exact=True
            ).fill(ACE_PASSWORD)

            page.get_by_role(
                "button", name="Log in", exact=True
            ).click()

            page.wait_for_url(
                "**/user/dashboard**",
                timeout=60000
            )

            print("Dashboard reached.")
            print("Waiting for submission data...")

            page.wait_for_timeout(15000)

            body = page.locator("body").inner_text().lower()

            if any(marker in body for marker in [
                "verify you are human",
                "access denied",
                "just a moment"
            ]):
                raise RuntimeError(
                    "Access challenge detected"
                )

            if "in progress submissions" not in body:
                raise RuntimeError(
                    "Dashboard not detected"
                )

            submissions, skipped = extract_submissions(page)

            if not submissions:
                raise RuntimeError(
                    "No submissions extracted"
                )

            if skipped:
                raise RuntimeError(
                    "Incomplete extraction"
                )

            return submissions

        finally:
            browser.close()


def retrieve_database_submissions(supabase):
    records = {}
    offset = 0
    page_size = 500

    while True:
        response = (
            supabase.table("ace_submissions")
            .select(
                "ace_submission_id,"
                "current_status,"
                "status_version,"
                "customer_reference,"
                "service_type,"
                "service_level,"
                "card_quantity"
            )
            .order("ace_submission_id")
            .range(offset, offset + page_size - 1)
            .execute()
        )

        rows = response.data

        for row in rows:
            records[row["ace_submission_id"]] = row

        if len(rows) < page_size:
            break

        offset += page_size

    return records


def main():
    print("Dry run:", DRY_RUN)

    submissions = retrieve_ace_submissions()

    print("ACE submissions extracted:", len(submissions))

    supabase = create_client(
        SUPABASE_URL,
        SUPABASE_KEY
    )

    existing = retrieve_database_submissions(supabase)

    print("Existing database records:", len(existing))

    now = datetime.now(timezone.utc).isoformat()

    created = 0
    updated = 0
    unchanged = 0
    details_updated = 0

    seen_ids = set()

    print("\n--- SYNCHRONISATION ---")

    for item in submissions:
        submission_id = item["submission_id"]
        seen_ids.add(submission_id)

        current_status = item["status"]

        payload = {
            "customer_reference": item["customer_reference"],
            "service_type": item["service_type"],
            "service_level": item["service_level"],
            "card_quantity": item["card_quantity"],
            "current_status": current_status,
            "last_checked_at": now
        }

        previous = existing.get(submission_id)

        if previous is None:
            print("NEW:", current_status)

            if not DRY_RUN:
                supabase.table(
                    "ace_submissions"
                ).insert({
                    **payload,
                    "ace_submission_id": submission_id,
                    "status_version": 1,
                    "first_seen_at": now,
                    "status_changed_at": now
                }).execute()

            created += 1
            continue

        old_status = previous["current_status"]

        if old_status != current_status:
            print(
                "STATUS CHANGE:",
                old_status,
                "->",
                current_status
            )

            updated += 1

        elif any(
            previous.get(field) != payload[field]
            for field in [
                "customer_reference",
                "service_type",
                "service_level",
                "card_quantity"
            ]
        ):
            print("DETAILS UPDATED")
            details_updated += 1

        else:
            print("UNCHANGED:", current_status)
            unchanged += 1

        if not DRY_RUN:
            supabase.table(
                "ace_submissions"
            ).update(payload).eq(
                "ace_submission_id",
                submission_id
            ).execute()

    missing = set(existing) - seen_ids

    print("\n--- SYNC SUMMARY ---")
    print("Dry run:", DRY_RUN)
    print("ACE submissions:", len(submissions))
    print("New submissions:", created)
    print("Status changes:", updated)
    print("Details updated:", details_updated)
    print("Unchanged:", unchanged)
    print("Missing from active dashboard:", len(missing))

    print("No submissions deleted.")
    print("No customer emails sent.")
    print("No customer names printed.")

    if DRY_RUN:
        print("PREVIEW ONLY: No database changes made.")
    else:
        print("SUCCESS: Database synchronised.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAILED:", type(exc).__name__)
        print("Error code:", getattr(exc, "code", "Unknown"))
        sys.exit(1)
