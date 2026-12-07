import os
import sys
import re
from playwright.sync_api import sync_playwright

ACE_EMAIL = os.environ["ACE_EMAIL"]
ACE_PASSWORD = os.environ["ACE_PASSWORD"]

DASHBOARD_URL = "https://acegrading.com/user/dashboard"


def main():
    stage = "Browser setup"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        try:
            page = browser.new_page()
            page.set_default_timeout(60000)

            stage = "Opening website"
            print("Opening ACE Grading...", flush=True)

            response = page.goto(
                DASHBOARD_URL,
                wait_until="domcontentloaded"
            )

            if response:
                print("HTTP status:", response.status)

            stage = "Login form"
            print("Waiting for login form...")

            page.get_by_label(
                "Email", exact=True
            ).fill(ACE_EMAIL)

            page.get_by_label(
                "Password", exact=True
            ).fill(ACE_PASSWORD)

            stage = "Submitting login"
            print("Submitting login...")

            page.get_by_role(
                "button", name="Log in", exact=True
            ).click()

            stage = "Dashboard navigation"

            page.wait_for_url(
                "**/user/dashboard**",
                timeout=60000
            )

            print("Dashboard URL reached.")

            stage = "Dashboard verification"
            print("Waiting for dashboard content...")

            dashboard = page.get_by_text(
                re.compile(
                    r"Your Submissions In Progress",
                    re.IGNORECASE
                )
            ).first

            dashboard.wait_for(
                state="visible",
                timeout=60000
            )

            print("SUCCESS: ACE dashboard loaded.")

            print(
                "In Progress tab detected:",
                page.get_by_text(
                    "In Progress Submissions",
                    exact=True
                ).count() > 0
            )

            print(
                "Completed tab detected:",
                page.get_by_text(
                    "Completed Submissions",
                    exact=True
                ).count() > 0
            )

            print("Connection test complete.")
            print("No submissions modified.")
            print("No customer emails sent.")

        except Exception as exc:
            print("FAILED STAGE:", stage)
            print("ERROR TYPE:", type(exc).__name__)

            print(
                "Dashboard URL detected:",
                "/user/dashboard" in page.url
            )

            print(
                "Login form detected:",
                page.locator(
                    'input[type="password"]'
                ).count() > 0
            )

            sys.exit(1)

        finally:
            browser.close()


if __name__ == "__main__":
    main()
