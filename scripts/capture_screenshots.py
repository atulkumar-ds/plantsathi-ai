"""Automated Screenshot Capture for PlantSathi AI Submission.

Launches Chrome via Playwright, navigates through the active Streamlit app on
http://127.0.0.1:8501, and captures genuine full-page screenshots of all major
functional sections for the academic report and presentation.
"""

import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

SCREENSHOT_DIR = Path("docs/screenshots")
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
STREAMLIT_URL = "http://127.0.0.1:8501"

def capture_all():
    print("Starting Playwright to capture genuine application screenshots...")
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--window-size=1440,1080"]
        )
        context = browser.new_context(viewport={"width": 1440, "height": 1080})
        page = context.new_page()

        print(f"Connecting to {STREAMLIT_URL}...")
        page.goto(STREAMLIT_URL, wait_until="networkidle")
        time.sleep(3)

        # 1. Capture Dashboard (default page)
        print("Capturing 01_dashboard.png...")
        page.screenshot(path=str(SCREENSHOT_DIR / "01_dashboard.png"))

        # Helper to click sidebar radio button
        def click_nav(label_text):
            page.locator(f'label:has-text("{label_text}")').click()
            time.sleep(3)

        # 2. Ask PlantSathi
        print("Navigating to Ask PlantSathi...")
        click_nav("Ask PlantSathi")
        print("Clicking Pump P-101 Lubricant button...")
        try:
            btn = page.locator('button:has-text("Pump P-101 Lubricant")').first
            if btn.is_visible():
                btn.click()
                print("Clicked prompt button, waiting for RAG inference and citations...")
                page.wait_for_selector('text=Verifiable Source Citations', timeout=50000)
                time.sleep(4)
        except Exception as e:
            print(f"Note on prompt click: {e}")
        print("Capturing 02_ask_plantsathi.png...")
        page.screenshot(path=str(SCREENSHOT_DIR / "02_ask_plantsathi.png"))

        # 3. Knowledge Base
        print("Capturing 03_knowledge_base.png...")
        click_nav("Knowledge Base")
        page.screenshot(path=str(SCREENSHOT_DIR / "03_knowledge_base.png"))

        # 4. Document Management
        print("Capturing 04_document_management.png...")
        click_nav("Document Management")
        page.screenshot(path=str(SCREENSHOT_DIR / "04_document_management.png"))

        # 5. Voice Copilot
        print("Capturing 05_voice_copilot.png...")
        click_nav("Voice Copilot")
        time.sleep(2)
        page.screenshot(path=str(SCREENSHOT_DIR / "05_voice_copilot.png"))

        # 6. System Status
        print("Capturing 06_system_status.png...")
        click_nav("System Status")
        page.screenshot(path=str(SCREENSHOT_DIR / "06_system_status.png"))

        browser.close()
        print("All screenshots successfully captured in docs/screenshots/!")

if __name__ == "__main__":
    capture_all()
