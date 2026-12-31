"""Assemble the static Vercel demo in demo/public/. Run: python demo/build_demo.py"""
import json
import shutil
from pathlib import Path

DEMO = Path(__file__).resolve().parent
FRONTEND = DEMO.parent / "frontend"
PUBLIC = DEMO / "public"
APP_TAG = '<script src="/static/js/app.js"></script>'
BANNER = (
    '<div role="note" style="background:#F5C518;color:#111;padding:8px 12px;font-size:16px;'
    'text-align:center"><b>Recorded demo.</b> Sample patients only. Outputs were generated '
    "earlier by Gemma 4 and MedGemma on a laptop, not live. Prototype, not medical advice."
    "</div>"
)


def inject(html: str) -> str:
    """Add the banner and load demo.js after app.js."""
    if APP_TAG not in html or "<body" not in html:
        raise ValueError("index.html no longer matches what the demo build expects")
    body_end = html.index(">", html.index("<body")) + 1
    html = html[:body_end] + BANNER + html[body_end:]
    return html.replace(APP_TAG, APP_TAG + '\n<script src="/demo.js"></script>')


def main() -> None:
    recordings = DEMO / "recordings"
    if not (recordings / "recordings.json").exists():
        raise SystemExit("No recordings yet: run demo/record.py first")
    shutil.rmtree(PUBLIC, ignore_errors=True)
    shutil.copytree(FRONTEND / "static", PUBLIC / "static",
                    ignore=shutil.ignore_patterns("sw.js"))
    shutil.copytree(recordings, PUBLIC / "recordings")
    shutil.copy(FRONTEND / "static" / "manifest.json", PUBLIC / "manifest.json")
    shutil.copy(DEMO / "demo.js", PUBLIC / "demo.js")
    html = (FRONTEND / "templates" / "index.html").read_text(encoding="utf-8")
    (PUBLIC / "index.html").write_text(inject(html), encoding="utf-8")
    (PUBLIC / "vercel.json").write_text(json.dumps({"rewrites": [
        {"source": "/api/export/pdf/:id", "destination": "/recordings/pdf/:id.pdf"},
        {"source": "/api/export/excel/:id", "destination": "/recordings/shift.xlsx"},
    ]}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
