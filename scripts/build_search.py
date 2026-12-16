"""以 Pagefind 為全站建站內全文搜尋索引，輸出到 pagefind/<區>/。

分三區（全集／年譜／日記）各建一份索引，搜尋頁依選取的區才載入對應索引，
避免單一巨大索引；輸出只留搜尋所需的 JS／WASM／索引，不留 Pagefind 內建 UI。

用法：python3 scripts/build_search.py      （先執行 scripts/build.py）
需要 Node.js；pagefind 版本固定，以 npx 取用。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "1.6.0"
AREAS = {"works": "works", "nianpu": "nianpu", "diary": "diary", "shuzhang": "shuzhang", "people": "people", "xiaozhuan": "xiaozhuan"}
DROP = ("pagefind-ui.js", "pagefind-ui.css", "pagefind-modular-ui.js", "pagefind-modular-ui.css",
        "pagefind-component-ui.js", "pagefind-component-ui.css", "pagefind-highlight.js")


def main():
    out_root = os.path.join(ROOT, "pagefind")
    shutil.rmtree(out_root, ignore_errors=True)
    for area in AREAS:
        out = os.path.join(out_root, area)
        cmd = ["npx", "--yes", f"pagefind@{VERSION}", "--site", ROOT, "--glob", f"{area}/**/*.html",
               "--output-path", out, "--quiet"]
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode:
            sys.exit(f"pagefind 建索引失敗：{area}")
        for f in DROP:
            p = os.path.join(out, f)
            if os.path.exists(p):
                os.remove(p)
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(out_root) for f in fs)
    print(f"搜尋索引完成：{size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
