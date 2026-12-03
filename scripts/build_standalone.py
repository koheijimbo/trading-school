#!/usr/bin/env python3
"""index.html とすべてのデータを1つのHTMLファイル（oculus-veritas.html）にまとめる。

使い方: python3 scripts/build_standalone.py

できたファイルはサーバーなしでダブルクリックで開ける。号・構造・地図・動画の一覧を
<script id="ov-data" type="application/json"> に埋め込み、ページはそれを優先して読む。
フォントと動画だけはインターネットから読み込む（オフラインでは標準フォントで表示）。
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "oculus-veritas.html"


def load(rel):
    path = ROOT / rel
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def main() -> int:
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    data = {}
    for rel in ("data/index.json", "data/structure.json", "data/videos.json", "assets/world.json", "data/market/market.json"):
        doc = load(rel)
        if doc is not None:
            data[rel] = doc
    for path in sorted((ROOT / "data" / "tech").glob("*.json")):
        data[f"data/tech/{path.name}"] = json.loads(path.read_text(encoding="utf-8"))
    for path in sorted((ROOT / "data" / "briefings").glob("*.json")):
        data[f"data/briefings/{path.name}"] = json.loads(path.read_text(encoding="utf-8"))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    marker = "<script>\n(function(){"
    if html.count(marker) != 1:
        print("NG: index.html の本体スクリプトの位置が見つかりません", file=sys.stderr)
        return 1
    block = f'<script id="ov-data" type="application/json">{payload}</script>\n'
    OUT.write_text(html.replace(marker, block + marker), encoding="utf-8")
    n = sum(1 for k in data if k.startswith("data/briefings/"))
    print(f"OK: {OUT.name} を書きました（{n} 号、{OUT.stat().st_size // 1024} KB）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
