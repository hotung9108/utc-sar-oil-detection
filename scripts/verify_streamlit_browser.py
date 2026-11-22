"""Optional browser smoke check. Start Streamlit at 127.0.0.1:8501 first.

Run: uv run --no-project --with playwright python scripts/verify_streamlit_browser.py
Uses installed Microsoft Edge; screenshots remain under ignored .cache/.
"""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

url = os.environ.get('STREAMLIT_URL', 'http://127.0.0.1:8501')
out = Path('.cache/streamlit_ux')
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 1050}, device_scale_factor=1)
    page.goto(url)
    page.get_by_role('button', name='Phân tích ảnh', exact=True).wait_for(timeout=60000)
    page.screenshot(path=str(out / '01_input.png'), full_page=True)
    page.get_by_role('button', name='Phân tích ảnh', exact=True).click()
    page.get_by_test_id('stDownloadButton').wait_for(timeout=60000)
    page.get_by_text('Kết quả phân tích', exact=True).scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    page.screenshot(path=str(out / '02_result.png'), full_page=True)
    page.get_by_role('tab', name='Đối chiếu nhãn', exact=True).click()
    page.get_by_text('Phát hiện đúng:', exact=False).wait_for(timeout=30000)
    page.wait_for_timeout(500)
    page.screenshot(path=str(out / '03_truth.png'), full_page=True)
    assert page.get_by_text('Phát hiện đúng:', exact=False).count() > 0
    page.get_by_role('tab', name='Đặc trưng vùng', exact=True).click()
    page.wait_for_timeout(500)
    page.screenshot(path=str(out / '04_features.png'), full_page=True)
    assert page.get_by_test_id('stDownloadButton').count() > 0
    page.set_viewport_size({'width': 390, 'height': 844})
    page.reload()
    page.get_by_role('button', name='Phân tích ảnh', exact=True).wait_for(timeout=60000)
    page.screenshot(path=str(out / '05_mobile_input.png'), full_page=True)
    assert page.locator('[data-testid="stException"]').count() == 0
    browser.close()
print('Browser flows passed; screenshots:', out)
