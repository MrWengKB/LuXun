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
