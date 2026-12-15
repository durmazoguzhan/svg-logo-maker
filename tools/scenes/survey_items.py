#!/usr/bin/env python3
"""Maintainer tool: check every mockups-design.com item in psd-items.json and record its download facts.

For each mockups-design.com item it fetches the item page (the page must answer 200 and carry the site's download button), follows the site's own download steps only as far as the redirect that
names the zip, and asks the zip's size with a HEAD request. Nothing is downloaded. Results go back into the item:
`download_id`, `zip`, `size_mb`, `checked_on`.

    python3 tools/scenes/survey_items.py               # every item missing a size
    python3 tools/scenes/survey_items.py --all         # recheck everything
    python3 tools/scenes/survey_items.py --ids a,b

Waits a second between items so the site sees a person-paced client (six on mrmockup.com, as its countdown asks).
mrmockup.com and psdsuckers.com items are sized with a one-byte Range request; a psdsuckers download that
redirects to another site is recorded as an error, because that file is another site's.
"""
import argparse
import datetime as dt
import http.cookiejar
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ITEMS = Path(__file__).resolve().parents[2] / "skills" / "svg-logo-maker" / "assets" / "scenes" / "psd-items.json"
UA = "Mozilla/5.0 (svg-logo-maker mockup survey)"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def opener(jar, follow=True):
    handlers = [urllib.request.HTTPCookieProcessor(jar)]
    if not follow:
        handlers.append(NoRedirect())
    return urllib.request.build_opener(*handlers)


def get(url, jar, referer=None, follow=True, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, **({"Referer": referer} if referer
                                                                                     else {})})
    try:
        r = opener(jar, follow).open(req, timeout=60)
        return r.status, r.headers, (r.read() if method == "GET" else b"")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, b""


def _range_size(url, jar, referer):
    """Ask for the first byte only: the Content-Range total is the zip size, and nothing else is fetched."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer, "Range": "bytes=0-0"})
    try:
        r = opener(jar, follow=False).open(req, timeout=60)
    except urllib.error.HTTPError as e:
        return None, f"answered {e.code} {e.headers.get('Location', '')}"
    if r.status not in (200, 206) or "zip" not in r.headers.get("Content-Type", ""):
        return None, f"answered {r.status} {r.headers.get('Content-Type')}"
    total = r.headers.get("Content-Range", "").rsplit("/", 1)[-1]
    return (round(int(total) / 1e6) if total.isdigit() else None), None


def survey_mrmockup(item):
    jar = http.cookiejar.CookieJar()
    st, _, body = get(item["page"], jar)
    if st != 200:
        return {"error": f"page answered {st}"}
    m = re.search(r'href="(https://mrmockup\.com/download/(\d+)/[^"]{0,300})"', body.decode("utf-8", "replace"))
    if not m:
        return {"error": "no download link on the page"}
    st, _, body = get(m.group(1).replace("&#038;", "&").replace("&amp;", "&"), jar, item["page"])
    n = re.search(r'(https://mrmockup\.com/download/\d+/?\?[^"\'\s<>]{0,200}mm_go=1[^"\'\s<>]{0,200})',
                  body.decode("utf-8", "replace"))
    if not n:
        return {"download_id": int(m.group(2)), "error": "waiting page has no file link"}
    time.sleep(6)  # the site's own countdown
    size, err = _range_size(n.group(1).replace("&#038;", "&").replace("&amp;", "&"), jar, m.group(1))
    out = {"download_id": int(m.group(2)), "size_mb": size}
    return {**out, "error": err} if err else out


def survey_psdsuckers(item):
    jar = http.cookiejar.CookieJar()
    st, _, _ = get(item["page"], jar)
    if st != 200:
        return {"error": f"page answered {st}"}
    slug = item["page"].rstrip("/").rsplit("/", 1)[-1]
    size, err = _range_size(f"https://www.psdsuckers.com/download/{slug}/", jar, item["page"])
    return {"error": err} if err else {"size_mb": size}


def survey(item):
    if item.get("source") == "mrmockup":
        return survey_mrmockup(item)
    if item.get("source") == "psdsuckers":
        return survey_psdsuckers(item)
    jar = http.cookiejar.CookieJar()
    st, _, body = get(item["page"], jar)
    if st != 200:
        return {"error": f"page answered {st}"}
    page = body.decode("utf-8", "replace")
    m = re.search(r'href="(https://mockups-design\.com/download/(\d+)/[^"]{0,300})"', page)
    if not m:
        return {"error": "no download link on the page"}
    out = {"download_id": int(m.group(2))}
    dl = m.group(1).replace("&#038;", "&").replace("&amp;", "&")
    st, _, body = get(dl, jar, item["page"])
    k = re.search(r'href="(https://mockups-design\.com/download/\d+/\?[^"]{0,300}dlm-dp-dl-nonce=[^"]{1,100})"',
                  body.decode("utf-8", "replace"))
    if not k:
        return {**out, "error": "download step 2 link not found"}
    st, headers, _ = get(k.group(1).replace("&#038;", "&").replace("&amp;", "&"), jar, dl, follow=False)
    loc = headers.get("Location", "") if headers else ""
    if not loc.endswith(".zip"):
        return {**out, "error": f"step 3 answered {st} without a zip"}
    st, headers, _ = get(loc, jar, method="HEAD")
    out["zip"] = loc.rsplit("/", 1)[-1]
    out["size_mb"] = round(int(headers.get("Content-Length", 0)) / 1e6)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--ids")
    a = ap.parse_args()
    data = json.loads(ITEMS.read_text())
    want = set(a.ids.split(",")) if a.ids else None
    bad = 0
    for it in data["items"]:
        if want and it["id"] not in want:
            continue
        if not (a.all or want) and it.get("size_mb"):
            continue
        res = survey(it)
        if "error" in res:
            bad += 1
        it.update({k: v for k, v in res.items() if v is not None and k != "error"})
        it["checked_on"] = dt.date.today().isoformat()
        if "error" in res:
            it["survey_error"] = res["error"]
        else:
            it.pop("survey_error", None)
        print(f"{it['id']:34} {res}", flush=True)
        ITEMS.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
        time.sleep(1.0)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
