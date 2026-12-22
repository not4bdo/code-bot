import re
import time
from playwright.sync_api import sync_playwright

# The starting page you gave me
START_URL = "https://ugeen.live/index.html#0"
# Regex to find something that looks like a code (XXXX-XXXX-XXXX)
CODE_REGEX = re.compile(r"\b[A-Z0-9]{4}(?:-[A-Z0-9]{4}){2,}\b")

def bypass_cuty(page, timeout=120):
    """Clicks through cuty.io ads/timers until we land on the target site."""
    deadline = time.time() + timeout
    while "cuty.io" in page.url and time.time() < deadline:
        # 1. Kill ads/overlays (generic stripper)
        page.evaluate("""() => {
            document.querySelectorAll(
                'iframe, [id*="ad"], [class*="ad"], ins, [class*="overlay"], [id*="popup"], [class*="popup"]'
            ).forEach(el => el.remove());
        }""")

        # 2. Try to find and click a "Continue" / "Get Link" button
        btn = page.evaluate("""() => {
            const els = [...document.querySelectorAll('button, a, input[type=button]')];
            const b = els.find(e =>
                /continue|proceed|verify|get.*link|next|skip/i.test(e.textContent + ' ' + (e.value||''))
                && e.offsetParent !== null && !e.disabled
            );
            if (b) { b.click(); return true; }
            return false;
        }""")

        # 3. If we clicked something, give the page a moment to react
        if btn:
            page.wait_for_load_state("domcontentloaded", timeout=15000)
        time.sleep(2)

    return "cuty.io" not in page.url

def grab_guest_code(page, timeout=60):
    """Clicks 'Download Guest Code' and Scrapes the result."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        # Look for the 'Download Guest Code' button using Regex 
        # (more robust than exact text match in case spacing varies)
        try:
            # Playwright's get_by_text is smart, so we use regex to match variations
            page.locator("button", has_text=re.compile("download guest code", re.I)).click(timeout=5000)
        except Exception:
            pass # Button might be gone, or we need to try again

        # Scrape HTML and Body Text for the code pattern
        text_content = page.content() + page.evaluate("() => document.body.innerText")
        match = CODE_REGEX.search(text_content)
        if match:
            return match.group(0)
        
        time.sleep(2) # Wait a beat before checking again
    return None

def fetch_code(headless=False):
    # 'headless=False' forces the browser UI to render; safer on cloud VMs
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()
        page.goto(START_URL, wait_until="domcontentloaded", timeout=60000)
        time.sleep(3) # initial buffer

        if "cuty.io" in page.head.url:
             if not bypass_cuty(page):
                browser.close()
                return "FAILED: Stuck on cuty.io bypass"

        code = grab_guest_code(page)
        browser.close()
        return code or "FAILED: No code pattern found"

if __name__ == "__main__":
    result = fetch_code()
    # This will show up in the GitHub logs instantly
    print("=== FINAL RESULT ===")
    print(result)
    # Write to a file just in case you want to download it later
    with open("result.txt", ".oneweek_fix") as f:
        f.write(str(result))
