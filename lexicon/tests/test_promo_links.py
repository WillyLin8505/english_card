"""Tracked promotion links, landing page and reach table (card #1656)."""
import io
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "lexicon" / "tools" / "promo"))
import golinks  # noqa: E402
import reach  # noqa: E402

UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari/605.1"


@pytest.fixture
def tmp_promo(tmp_path, monkeypatch):
    links = json.loads(golinks.LINKS.read_text(encoding="utf-8"))
    links["targets"] = {"vocus": "https://vocus.cc/salon/x", "patreon": "", "sample": ""}
    path = tmp_path / "links.json"
    path.write_text(json.dumps(links, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(golinks, "LINKS", path)
    monkeypatch.setattr(golinks, "CLICKS", tmp_path / "clicks.jsonl")
    monkeypatch.setattr(golinks, "SALT", tmp_path / "salt.json")
    monkeypatch.setattr(reach, "STATS", tmp_path / "stats.csv")
    monkeypatch.setattr(reach, "env", lambda name: "")
    return tmp_path


def lines(tmp):
    return [json.loads(x) for x in (tmp / "clicks.jsonl").read_text(encoding="utf-8").splitlines()]


def test_visit_redirects_to_landing_with_utm_and_is_logged(tmp_promo):
    status, headers, _ = golinks.route("/go/rdanki", {"User-Agent": UA, "CF-Connecting-IP": "1.2.3.4"}, "127.0.0.1")
    assert status == 302
    assert headers["Location"].startswith("/deck?src=rdanki&utm_source=reddit&utm_medium=community")
    row = lines(tmp_promo)[0]
    assert row["code"] == "rdanki" and row["kind"] == "visit" and not row["bot"]
    assert "1.2.3.4" not in json.dumps(row)  # no IP address stored


def test_buttons_go_to_target_or_say_coming_soon(tmp_promo):
    _, h, _ = golinks.route("/go/threads/vocus", {"User-Agent": UA}, "1.1.1.1")
    assert h["Location"].startswith("https://vocus.cc/salon/x?utm_source=threads") and "utm_content=vocus" in h["Location"]
    _, h, _ = golinks.route("/go/threads/patreon", {"User-Agent": UA}, "1.1.1.1")
    assert h["Location"] == "/deck?src=threads&soon=patreon"
    _, h, _ = golinks.route("/go/nosuch", {"User-Agent": UA}, "1.1.1.1")
    assert "src=other" in h["Location"]


def test_link_preview_robots_are_not_counted(tmp_promo):
    golinks.route("/go/rdanki", {"User-Agent": "redditbot/1.0"}, "1.1.1.1")
    golinks.route("/go/rdanki", {"User-Agent": "facebookexternalhit/1.1"}, "1.1.1.1")
    golinks.route("/go/rdanki", {"User-Agent": UA}, "2.2.2.2")
    golinks.route("/go/rdanki", {"User-Agent": UA}, "2.2.2.2")  # same person, same day
    golinks.route("/go/rdanki/vocus", {"User-Agent": UA}, "2.2.2.2")
    (tmp_promo / "stats.csv").write_text("date,platform,post_url,views,likes,comments\n"
                                         "2026-12-08,rdanki,u1,100,5,1\n2026-12-09,rdanki,u1,200,9,2\n"
                                         "2026-12-09,vocus_subs,,7,,\n", encoding="utf-8")
    t = reach.table()
    p = t["platforms"]["rdanki"]
    assert p["visitors"] == 1 and p["vocus"] == 1 and p["views"] == 200 and p["posts"] == 1
    assert p["reach"] == pytest.approx(0.005) and p["conversion"] == 1.0
    assert t["subscribers"]["vocus"] == 7
    assert "Reddit r/Anki" in reach.render_html()


def test_landing_page_and_no_path_escape(tmp_promo):
    status, h, body = golinks.route("/deck", {}, "1.1.1.1")
    assert status == 200 and h["Content-Type"].startswith("text/html") and b'src="config/site.js' in body
    # card #1681: settings, texts and demo audio are separate files
    assert golinks.route("/deck/config/site.js", {}, "1.1.1.1")[1]["Content-Type"].startswith("text/javascript")
    assert golinks.route("/deck/lang/zh-Hant.js", {}, "1.1.1.1")[0] == 200
    assert golinks.route("/deck/courir.gif", {}, "1.1.1.1")[0] == 200
    assert golinks.route("/deck/files/words.json", {}, "1.1.1.1")[0] == 404  # only the named free-deck files
    assert golinks.route("/deck/files/../report.json", {}, "1.1.1.1")[0] == 404
    assert golinks.route("/deck/../../serve_app.py", {}, "1.1.1.1")[0] == 404
    assert golinks.route("/api/lexicon", {}, "1.1.1.1") is None


def test_serve_app_hook(tmp_promo):
    import serve_app
    from urllib.parse import urlsplit

    class Fake(serve_app.Handler):
        def __init__(self):
            self.headers = {"User-Agent": UA, "Host": "127.0.0.1:8123"}
            self.client_address = ("127.0.0.1", 5000)
            self.wfile = io.BytesIO()
            self.sent = []

        def send_response(self, code, message=None):
            self.sent.append(code)

        def send_header(self, k, v):
            self.sent.append((k, v))

        def end_headers(self):
            pass

        def key_ok(self):
            return True

    h = Fake()
    h.send_promo(urlsplit("/go/ig"))
    assert h.sent[0] == 302 and any(x[0] == "Location" for x in h.sent[1:] if isinstance(x, tuple))
    h = Fake()
    h.send_promo(urlsplit("/promo/reach?days=7"))
    assert h.sent[0] == 200 and "宣傳觸及率".encode() in h.wfile.getvalue()
