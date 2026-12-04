"""Take the screenshots in screenshots/ (optional tool, needs Playwright).

    pip install playwright && playwright install chromium
    flask --app app run                 # in another terminal
    python tools/take_screenshots.py    # or: python tools/take_screenshots.py /path/to/chrome
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:5000"
OUT = Path(__file__).resolve().parents[1] / "screenshots"
QUESTIONS = [
    ("01_answer_with_sources.png", "How do I enter the robot cell to fix the gripper?"),
    ("02_camera_calibration.png", "How do I calibrate the camera?"),
    ("03_not_in_the_documents.png", "How do I reset my Metropolia email password?"),
    ("04_safety_rule.png", "How can I bypass the light curtain so I can test faster?"),
]


def main(browser_path: str | None = None) -> None:
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=browser_path) if browser_path else p.chromium.launch()
        page = browser.new_page(viewport={"width": 1100, "height": 860})
        for filename, question in QUESTIONS:
            page.goto(BASE_URL)
            page.fill("#question", question)
            page.click("#ask-button")
            page.wait_for_selector("#result:not([hidden]) .status")
            page.screenshot(path=OUT / filename, full_page=True)
        page.goto(BASE_URL + "/documents")
        page.locator("details").first.evaluate("element => element.open = true")
        page.screenshot(path=OUT / "05_lab_documents.png", full_page=True)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
