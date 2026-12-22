"""Label a generated development build; do not change source or release files."""
import argparse
import json
import re
from pathlib import Path


def prepare(dist, commit):
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        raise ValueError("Expected a full Git commit")
    html_path = dist / "index.html"
    edition_path = dist / "website/site-edition.mjs"
    html = html_path.read_text(encoding="utf-8")
    edition = edition_path.read_text(encoding="utf-8")
    marker = 'export const edition = "release";'
    title = "<title>TerjeMods Wiki — Player reference</title>"
    header = "</header>\n<main"
    if edition.count(marker) != 1 or html.count(title) != 1 or html.count(header) != 1:
        raise ValueError("Unexpected site template; refusing to create an unlabeled preview")
    banner = (
        '</header>\n<div role="status" style="padding:.65rem 1rem;background:#713f12;'
        'color:#fff;text-align:center;overflow-wrap:anywhere">'
        'DEVELOPMENT BUILD · Experimental features · ' + commit[:12] +
        ' · <a style="color:inherit;text-decoration:underline" '
        'href="https://khthorse.github.io/TerjeModsWiki/">Stable wiki</a></div>\n<main'
    )
    html = html.replace(title, "<title>TerjeMods Wiki — Development</title>\n"
                        '<meta name="robots" content="noindex,nofollow">').replace(header, banner)
    edition_path.write_text(edition.replace(marker, 'export const edition = "development";'), encoding="utf-8")
    html_path.write_text(html, encoding="utf-8")
    (dist / "preview-info.json").write_text(json.dumps({"edition": "development", "commit": commit}) + "\n",
                                           encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--dist", type=Path, default=Path(__file__).resolve().parents[1] / "dist")
    args = parser.parse_args()
    prepare(args.dist, args.commit)
