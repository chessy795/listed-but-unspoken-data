"""Release test on a disposable offline Chromium context, using the actual file."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


def check(page, path):
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda r: requests.append(r.url) if r.url.startswith("http") else None)
    page.goto(path.resolve().as_uri())
    phrase = page.locator("#phrase")
    query = page.get_by_role("searchbox")
    language = page.get_by_role("combobox")
    expect(phrase).to_have_text("break the ice")
    expect(page.locator("#summary")).to_contain_text("98 hits across 81 videos")
    for lang, total in [
        ("it", "3,766"), ("pt", "3,195"), ("es", "6,120"), ("de", "7,204"),
        ("ko", "15,401"), ("ja", "11,984"), ("zh", "51,055"), ("fr", "9,475"),
        ("ru", "3,150"), ("tl", "515"), ("yue", "2,283"), ("en", "23,620"),
    ]:
        language.select_option(lang)
        expect(page.locator("#total")).to_have_text(total + " forms")
    query.fill("at the end of the day")
    expect(page.locator("#records li")).to_have_count(2)
    expect(page.locator("#summary")).to_contain_text("4,551 hits")
    with TemporaryDirectory() as temp:
        with page.expect_download() as download:
            page.locator("#save").click()
        saved = Path(temp) / "entry.json"
        download.value.save_as(saved)
        export = json.loads(saved.read_text(encoding="utf-8"))
        assert export["form"]["count"] == 4551 and len(export["form"]["entries"]) == 2
        assert "key" not in export["form"]
    query.fill("snap, crackle and pop")
    expect(page.locator("#qualifier")).to_contain_text("false-match review")
    query.fill("super trouper")
    expect(page.locator("#qualifier")).to_contain_text("No hits were observed")
    query.fill("no such entry 421738")
    expect(page.locator("#nothing")).to_be_visible()
    expect(page.locator("#save")).not_to_be_visible()
    page.locator("#reset").click()
    page.locator("#more").click()
    expect(page.locator("#results button[data-id]")).to_have_count(80)
    page.set_viewport_size({"width": 375, "height": 812})
    page.get_by_role("button", name="How to read this").click()
    page.locator("#french").click()
    expect(page.locator("#choice button")).to_have_count(2)
    page.locator("#choice").get_by_role("button", name="Mesdames et Messieurs (0)", exact=True).click()
    expect(phrase).to_have_text("Mesdames et Messieurs")
    expect(page.locator("#summary")).to_contain_text("0 hits")
    language.select_option("yue")
    expect(phrase).to_have_text("冇理由")
    expect(page.locator("#summary")).to_contain_text("255 videos or clips")
    expect(page.locator("#bars")).to_contain_text("Forum posts")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    assert not requests, requests


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            check(browser.new_page(offline=True), Path(sys.argv[1]))
        finally:
            browser.close()
    print("Offline explorer passed for 12 languages, case collisions, zero counts and export.")
