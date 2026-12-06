"""Check the published Pages HTML, assets and case manifest."""
import json
import os
import time
from html.parser import HTMLParser
from urllib.parse import urljoin
from urllib.request import Request, urlopen


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts, self.styles = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script" and a.get("src"):
            self.scripts.append(a["src"])
        if tag == "link" and a.get("rel") == "stylesheet":
            self.styles.append(a["href"])


def fetch(url):
    with urlopen(Request(url, headers={"Cache-Control": "no-cache", "User-Agent": "MRI-Pages-check"}), timeout=30) as response:
        return response.read(), response.headers.get_content_type()


base = os.environ["PAGE_URL"].rstrip("/") + "/"
revision = os.environ["GITHUB_SHA"]
for attempt in range(8):
    try:
        html, _ = fetch(base + "?build=" + revision)
        if revision.encode() not in html:
            raise ValueError("Latest build is not yet being served")
        assets = Assets()
        assets.feed(html.decode())
        if not assets.scripts or not assets.styles:
            raise ValueError("Built assets missing from HTML")
        for path in assets.scripts + assets.styles:
            if "/src/" in path:
                raise ValueError(f"Unbuilt source reference: {path}")
            url = urljoin(base, path)
            if not url.startswith(base):
                raise ValueError(f"Asset outside project path: {url}")
            content, mime = fetch(url)
            if not content or ("text/html" == mime):
                raise ValueError(f"Asset returned HTML or empty data: {url}")
            print(f"OK {url}", flush=True)
        cases = json.loads(fetch(urljoin(base, "demo/cases.json"))[0])
        if len(cases) != 3:
            raise ValueError("Expected three public MRI cases")
        print("Published build, assets and case manifest verified", flush=True)
        break
    except Exception as exc:
        print(f"Attempt {attempt+1}: {exc}", flush=True)
        if attempt == 7:
            raise
        time.sleep(10)
