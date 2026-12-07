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

            js_errors = []
            livewire_statuses = []

            page.on(
                "pageerror",
                lambda error: js_errors.append(1)
            )

            def check_response(response):
                if "/livewire/update" in response.url:
                    livewire_statuses.append(response.status)
                    print(
                        "Livewire HTTP status:",
                        response.status,
                        flush=True
                    )

            page.on("response", check_response)

            print("Opening ACE Grading...")
            page.goto(
                DASHBOARD_URL,
                wait_until="domcontentloaded"
            )

            print("Entering credentials...")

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

            print("Dashboard URL reached.")
            print("Waiting for dynamic content...")

            page.wait_for_timeout(15000)

            print("\n--- DASHBOARD DIAGNOSTICS ---")

            body = page.locator("body").inner_text().lower()

            markers = [
                "in progress submissions",
                "completed submissions",
                "your submissions in progress",
                "grading reports",
                "affiliate dashboard",
                "total submissions",
                "cards graded",
                "awaiting arrival",
                "label printing",
                "assembly",
                "just a moment",
                "verify you are human",
                "access denied"
            ]

            for marker in markers:
                print(f"{marker}: {marker in body}")

            print(
                "Livewire loaded:",
                page.evaluate(
                    "typeof window.Livewire !== 'undefined'"
                )
            )

            print("Livewire responses:", livewire_statuses)
            print("JavaScript errors:", len(js_errors))

            print(
                "Login form present:",
                page.locator(
                    'input[type="password"]'
                ).count() > 0
            )

            print("--- END DIAGNOSTICS ---")
            print("No customer data exported.")
            print("No customer emails sent.")

        except Exception as exc:
            print("ERROR TYPE:", type(exc).__name__)
            sys.exit(1)

        finally:
            browser.close()


if __name__ == "__main__":
    main()
