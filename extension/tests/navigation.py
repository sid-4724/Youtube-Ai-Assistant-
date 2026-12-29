"""Run with Python Playwright and Chromium installed. No YouTube or model access needed."""
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=which("chromium"))
    page = browser.new_page()
    page.set_default_timeout(3000)
    page.route("https://www.youtube.com/**", lambda route: route.fulfill(
        content_type="text/html", body="<body></body>"))
    page.goto("https://www.youtube.com/watch?v=abcdefghijk")
    page.evaluate("""() => {
      window.chrome = window.chrome || {};
      chrome.storage = {local: {get: (_, callback) => callback({})}};
      chrome.runtime = {
        getURL: () => 'data:text/css,',
        sendMessage: ({path, body}, callback) => {
          if (path.endsWith('/ask')) window.reply = callback;
          else callback({ok:true, data:{status:'ready', session_id:body.video_id}});
        }
      };
    }""")
    for script in ["video-state.js", "content.js"]:
        page.add_script_tag(path=root / "content" / script)
    page.click(".launcher")
    page.fill("#yta-question", "What happened?")
    page.click(".send")
    page.wait_for_function("!!window.reply")
    for video in ["lmnopqrstuv", "abcdefghijk"]:
        page.evaluate("""id => {
          history.pushState({}, '', '/watch?v=' + id);
          dispatchEvent(new Event('yt-navigate-finish'));
        }""", video)
        page.wait_for_selector(".send:enabled")
    page.evaluate("reply({ok:true, data:{answer:'Stale answer'}})")
    assert page.locator(".message").count() == 0
    assert page.locator(".copy-answer").is_disabled()
    browser.close()
