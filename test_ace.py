import os
import sys
from playwright.sync_api import sync_playwright

ACE_EMAIL = os.environ["ACE_EMAIL"]
ACE_PASSWORD = os.environ["ACE_PASSWORD"]

DASHBOARD_URL = "https://acegrading.com/user/dashboard"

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

            print("Waiting for login form...")

            page.get_by_label("Email", exact=True).fill(ACE_EMAIL)
            page.get_by_label("Password", exact=True).fill(ACE_PASSWORD)

            print("Submitting login...")
            page.get_by_role(
                "button", name="Log in", exact=True
            ).click()

            page.wait_for_url("**/user/dashboard**")

            print("Dashboard reached.")

            page.get_by_text(
                "Your Submissions In Progress",
                exact=True
            ).wait_for(timeout=60000)

            print("SUCCESS: ACE dashboard loaded.")

        finally:
            browser.close()

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAILED:", type(exc).__name__)
        sys.exit(1)
