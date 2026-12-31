"""Browser checks for comparison coverage and existing benchmark switches."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/2026-12-31/browser-check"
OUTPUT.mkdir(exist_ok=True)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


handler = functools.partial(QuietHandler, directory=str(ROOT))
records = []
gemma=json.loads((ROOT/'data/2026-12-31/gemma-school/gemma-summary.json').read_text())
first=gemma['comparisons'][0]
school_prefill=f"{first['prefill'][0]:.2f}"
school_decode=f"{first['decode'][0]:.2f}"
distributed_path=ROOT/'data/2026-12-31/distributed-school/distributed-summary.json'
scale_expected={'qwen':'0.782','llama':'0.289'}
if distributed_path.exists():
    measured=json.loads(distributed_path.read_text())
    for family,layout in [('qwen','tp2'),('llama','tp4')]:
        item=next(v for v in measured['comparisons'] if v['family']==family and v['layout']==layout)
        scale_expected[family]=f"{item['execLLM']['decode_tok_s']:.3f}"
with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_address[1]}"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True,
            executable_path=os.environ.get("CHROMIUM_EXECUTABLE", "/usr/bin/chromium"))
        for width in [1440, 768, 390]:
            page = browser.new_page(viewport={"width": width, "height": 1000},
                                    reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(address, wait_until="networkidle")
            assert page.locator("#results .chart-row").count() == 4
            assert page.locator("#gemma-engine-support tbody tr").count() == 4
            for name in ["Strata", "Magnitude"]:
                row = page.locator("#gemma-engine-support tbody tr").filter(has_text=name)
                assert row.locator("td").all_text_contents() == [
                    "Gemma 3 unsupported", "Gemma 3 unsupported"]
            assert page.locator("#results .chart-value").first.text_content().startswith(school_prefill)
            page.locator('[data-metric="decode"]').click()
            assert page.locator("#results .chart-value").first.text_content().startswith(school_decode)
            page.locator('#cpu-system').select_option('ryzen')
            assert page.locator("#results .chart-value").first.text_content().startswith("54.25")
            assert 'Ryzen' in page.locator('#results').get_attribute('data-hardware')
            page.locator('[data-metric="prefill"]').click()
            assert page.locator("#results .chart-value").first.text_content().startswith("760.20")
            page.locator('#cpu-system').select_option('school')
            assert page.locator("#results .chart-value").first.text_content().startswith(school_prefill)
            page.locator('#results button.chart-value').first.click()
            assert page.locator('#hardware-tooltip').is_visible()
            assert 'i7-13700' in page.locator('#hardware-tooltip').inner_text()
            page.keyboard.press('Escape')
            assert page.locator('#hardware-tooltip').is_hidden()
            assert page.locator('#gemma-engine-support').is_visible()
            for model, first_value in scale_expected.items():
                page.locator(f'[data-scale="{model}"]').click()
                assert page.locator("#scale .chart-value").first.text_content().startswith(first_value)
                assert page.locator("#distributed-engines tbody tr").count() == 3
                assert page.locator("#distributed-engines").is_visible()
                assert page.locator("#scale .performance-chart").count() == 2
                if distributed_path.exists():
                    assert page.locator('#scale .chart-value').count()==8
                    assert 'Measured via CPU RPC' in page.locator('#distributed-engines').inner_text()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), width
            page.locator('[data-metric="prefill"]').click()
            page.locator("#performance").screenshot(path=str(OUTPUT / f"performance-{width}.png"))
            page.goto(address + "/sources/engine-comparison-20261231.html", wait_until="networkidle")
            assert page.locator("h1").text_content() == "Which engines cover these tests?"
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), width
            for link in page.locator("a").all():
                href = link.get_attribute("href")
                if href.startswith("../data/"):
                    response = page.request.get(address + "/" + href[3:])
                    assert response.status == 200, href
            assert not errors, errors
            records.append(dict(width=width, js_errors=errors, switches_passed=True,
                                no_overflow=True, evidence_links_passed=True))
            page.close()
        browser.close()
    server.shutdown()
(OUTPUT / "results.json").write_text(json.dumps(records, indent=2) + "\n")
print(json.dumps(records, indent=2))
