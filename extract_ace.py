import os
import sys
import re
from collections import Counter
from playwright.sync_api import sync_playwright

ACE_EMAIL = os.environ["ACE_EMAIL"]
ACE_PASSWORD = os.environ["ACE_PASSWORD"]

DASHBOARD_URL = "https://acegrading.com/user/dashboard"


def extract_submissions(page):
    submissions = {}
    skipped = 0

    rows = page.locator("div[wire\\:key]").all()

    for row in rows:
        submission_id = row.get_attribute("wire:key")

        if not submission_id or not submission_id.isdigit():
            continue

        if not row.is_visible():
            continue

        try:
            button = row.locator("button:visible").first

            if button.count() == 0:
                continue

            left = button.locator(
                'div[class*="w-3/5"][class*="text-left"]'
            ).first

            right = button.locator(
                'div[class*="flex-col"][class*="items-end"]'
            ).first

            if left.count() == 0 or right.count() == 0:
                skipped += 1
                continue

            spans = left.locator("span").all_inner_texts()

            if len(spans) < 3:
                skipped += 1
                continue

            displayed_id = spans[0].strip()

            if displayed_id != submission_id:
                skipped += 1
                continue

            reference = left.locator("p").first

            customer_reference = (
                reference.inner_text().strip()
                if reference.count() > 0
                else ""
            )

            status = right.locator(
                "p"
            ).first.inner_text().strip()

            quantity_text = right.locator(
                "span"
            ).first.inner_text().strip()

            quantity_match = re.search(
                r"(\d+)", quantity_text
            )

            if not status or not quantity_match:
                skipped += 1
                continue

            submissions[submission_id] = {
                "submission_id": submission_id,
                "customer_reference": customer_reference,
                "service_type": spans[1].strip(),
                "service_level": spans[2].strip(),
                "status": status,
                "card_quantity": int(
                    quantity_match.group(1)
                )
            }

        except Exception:
            skipped += 1

    return list(submissions.values()), skipped


def main():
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
                raise RuntimeError("Access challenge detected")

            if "in progress submissions" not in body:
                raise RuntimeError("Dashboard not detected")

            submissions, skipped = extract_submissions(page)

            statuses = Counter(
                item["status"] for item in submissions
            )

            services = Counter(
                item["service_level"] for item in submissions
            )

            total_cards = sum(
                item["card_quantity"]
                for item in submissions
            )

            print("\n--- ACE SUBMISSION SUMMARY ---")
            print("Submissions extracted:", len(submissions))
            print("Total cards:", total_cards)
            print("Rows skipped:", skipped)

            print("\n--- STATUS BREAKDOWN ---")

            for status, count in sorted(statuses.items()):
                print(f"{status}: {count}")

            print("\n--- SERVICE LEVEL BREAKDOWN ---")

            for service, count in sorted(services.items()):
                print(f"{service}: {count}")

            print("\n--- EXTRACTION RESULT ---")

            if not submissions:
                print("FAILED: No submissions extracted.")
                sys.exit(1)

            if skipped:
                print("WARNING: Some rows could not be parsed.")

            print("SUCCESS: Submission data extracted.")
            print("No customer names exported.")
            print("No submissions modified.")
            print("No emails sent.")

        finally:
            browser.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAILED:", type(exc).__name__)
        sys.exit(1)
