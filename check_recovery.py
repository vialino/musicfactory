"""Optional browser regression. Install Playwright and its Chromium, then run this file."""
import json
import os
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from server import Handler, ThreadingHTTPServer


def check(page, url):
    page.goto(url)
    page.wait_for_selector('#addTrack')
    for _ in range(5):
        page.click('#addTrack')
        page.click('#confirmTrack')
    assert page.is_disabled('#addTrack')
    page.evaluate("""() => {
        const input = document.querySelector('#title')
        input.value = 'Ten tracks'
        input.dispatchEvent(new Event('input'))
        window.dispatchEvent(new Event('pagehide'))
    }""")
    page.reload()
    page.wait_for_selector('#addTrack')
    assert page.evaluate("song.title === 'Ten tracks' && song.tracks.length === 10")
    page.evaluate("""() => {
        song.tracks[0].notes = [[0,60,1,80]]
        song.tracks[0].studioQuality = true
        changed()
        flushSave()
    }""")
    expect(page.locator('#saved')).to_have_text(page.evaluate("tr('· Saved here')"))
    expected = page.evaluate('project()')
    page.route('**/render', lambda route: route.fulfill(status=400, json={'error':'Missing samples'}))
    for _ in range(2):
        page.reload()
        page.wait_for_selector('#recover')
        expect(page.locator('#saved')).to_have_text(page.evaluate("tr('· Use Save project')"))
        with page.expect_download() as download:
            page.click('#recover')
        assert json.loads(download.value.path().read_bytes()) == expected


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as http, sync_playwright() as pw:
        Thread(target=http.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
            check(browser.new_page(), f'http://127.0.0.1:{http.server_port}/')
            browser.close()
            print('Ten-track restore and repeated rescue passed.')
        finally:
            http.shutdown()
