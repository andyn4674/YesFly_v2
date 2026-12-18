"""Check that the basemap style the app loads is up and well formed.

Makes one request to the style URL that web/basemap.js uses and checks that it answers
200 with JSON that has a version, at least one source and at least one layer. It does not
render a map or fetch tiles. The browser tests stub this request, so they cannot notice an
OpenFreeMap outage or a changed style.

Usage:
  python scripts/probe_basemap.py             probe the URL read from web/basemap.js
  python scripts/probe_basemap.py <url>       probe a given URL
Exits 1 and prints each problem when the probe fails.
"""

import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

STYLE_CONSTANT = re.compile(r"""libertyStyle\s*=\s*["']([^"']+)["']""")
APP_SOURCE = Path(__file__).resolve().parents[1] / "web" / "basemap.js"


def style_url_from(source):
    """The style URL declared in basemap.js, or None if the constant is missing."""
    match = STYLE_CONSTANT.search(source)
    return match.group(1) if match else None


def probe(url, timeout=15):
    """Return a list of problems with the style at url. Empty means healthy."""
    request = urllib.request.Request(url, headers={"User-Agent": "yesfly-basemap-probe"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
    except urllib.error.HTTPError as error:
        return [f"{url} answered HTTP {error.code}"]
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return [f"could not reach {url}: {error}"]
    try:
        style = json.loads(body)
    except ValueError:
        return [f"{url} did not return JSON"]
    if not isinstance(style, dict):
        return [f"{url} returned JSON that is not a style object"]
    errors = []
    if not style.get("version"):
        errors.append("style has no version")
    if not style.get("sources"):
        errors.append("style has no sources")
    if not style.get("layers"):
        errors.append("style has no layers")
    return errors


def main(argv):
    url = argv[1] if len(argv) > 1 else style_url_from(APP_SOURCE.read_text(encoding="utf-8"))
    if not url:
        print(f"no style URL found in {APP_SOURCE}")
        return 1
    errors = probe(url)
    for error in errors:
        print(error)
    print(f"basemap probe: {'FAILED' if errors else 'ok'} ({url})")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
