# 魯迅全集及年譜

繁體中文靜態網站：魯迅全集（一九三八年版二十卷結構＋補遺）、魯迅年譜（1881–1936 每年一頁）、魯迅日記。

## 結構

- `data/`：內容資料（`years.json` 年譜、`collections.json` 集、`works.json` 篇目與繫年、`texts/` 正文、`diary/` 日記）
- `templates/`：Jinja2 版型
- `scripts/`：`lxcal.py` 紀年、干支、農曆換算；`gen_years.py` 產生年份資料；`build.py` 建置與驗證
- `tests/`：單元測試
- 產出：`index.html`、`nianpu/`、`works/`、`diary/`（由建置腳本產生，直接提交，GitHub Pages 由 main 根目錄發布）

## 建置

```sh
pip install -r requirements.txt
python3 -m unittest discover -s tests
python3 scripts/gen_years.py   # 只在年份欄位規則改動時需要
python3 scripts/build.py
```

建置時會驗證：每篇作品都有 1881–1936 的繫年、id 唯一、年譜頁的作品錨點與作品頁互通，否則失敗。

## 階段二：正文抓取與繫年

- 正文來源：維基文庫（`index.php?action=render`，API 會被限流）；維基文庫缺的《集外集拾遺補編》改用中文馬克思主義文庫，**只取正文，不取注釋**。簡體頁以 OpenCC `s2t` 逐段轉換（偵測為簡體者才轉），並刪除 1981 年版注釋標記〔n〕。
- 繫年依 §10.4：文末署名 → 集內年份標題 → 篇首／注釋所記發表日期 → 依編次估定（`estimated`，頁面標「估」）。疑點與缺篇、重複篇目清單見 `data/review/stage2.json`。
- 抓取與整理腳本在 `scripts/ingest/`（暫存路徑為 `/tmp`，依 `fetchall.py → mk2.py → mk3.py → mk4.py → mk5.py → write.py → fulu.py` 順序執行）。
