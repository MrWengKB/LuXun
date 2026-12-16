# 寒星闇故園：魯迅全集及年譜

站名取自〈自題小像〉：「靈臺無計逃神矢，**風雨如磐闇故園**。**寄意寒星荃不察**，我以我血薦軒轅。」（站名取自粗體二句；「闇」字源於魯迅手書，通行排印本作「暗」）

繁體中文靜態網站（另有簡體版，見下）：魯迅全集（一九三八年版二十卷結構＋補遺）、魯迅年譜（1881–1936 每年一頁）、魯迅日記。

## 結構

- `data/`：內容資料（`years.json` 年譜、`collections.json` 集、`works.json` 篇目與繫年、`texts/` 正文、`diary/` 日記）
- `templates/`：Jinja2 版型（站內「凡例」頁為 `templates/fanli.html`，舊網址 `about.html` 留跳轉）
- `scripts/`：`lxcal.py` 紀年、干支、農曆換算；`gen_years.py` 產生年份資料；`build.py` 建置與驗證
- `tests/`：單元測試
- 產出：`index.html`、`nianpu/`、`works/`、`diary/`（由建置腳本產生，直接提交，GitHub Pages 由 main 根目錄發布）

## 建置

```sh
pip install -r requirements.txt
python3 -m unittest discover -s tests
python3 scripts/gen_years.py   # 只在年份欄位規則改動時需要
python3 scripts/build.py          # 同時產生簡體頁 s/ 與 js/fold.js
python3 scripts/build_search.py   # 需要 Node.js；重建 pagefind/ 搜尋索引（須與 HTML 一併提交）
python3 scripts/peoplelib.py --review   # 人物待確認清單 data/review/people.json；只在別名表或日記改動時需要
python3 scripts/diary_links.py    # 日記篇名連結清單；只在日記或作品篇目改動時需要
```

建置時會驗證：每篇作品都有 1881–1936 的繫年、id 唯一、年譜頁的作品錨點與作品頁互通，否則失敗。

## 簡繁切換與簡繁通檢

- **預設繁體**，頁首右側「简／繁」切換；選擇記在 `localStorage["luxun-script"]`（`s`／`t`），之後各頁自動導向對應版本，並保留搜尋字串與錨點。簡體頁位於 `s/`，路徑與繁體完全對應（`works/a/b.html` ↔ `s/works/a/b.html`），所以錨點、頁內連結都不變。
- **簡體版由建置預先產生**：`scripts/build.py` 渲染每頁繁體 HTML 後，由 `scripts/scriptconv.py` 以 OpenCC `t2s`（詞級轉換，處理髮／發、後／后、幹／乾等一對多）轉文字節點與 alt／title／content 屬性；id、href、data-*、`<script>`／`<style>` 不動。專名若 OpenCC 轉錯，加到 `data/s_overrides.json`（`{"繁體詞": "簡體詞"}`）。不採前端即時轉換：1200 多頁與日記體量下，前端要帶詞典（OpenCC-js 約數百 KB）、逐頁走 DOM、轉換前會閃繁體；預產生零執行成本、結果可審、無一對多誤轉。代價是倉庫多約 19 MB HTML。
- **簡體頁不進 Pagefind 索引**（`build_search.py` 的 glob 只含 `works/`、`nianpu/`、`diary/`），索引體積不變，仍分全集、年譜、日記三區。
- **通檢在查詢端做**：`js/fold.js`（建置時由全站實際出現的字產生，約 64 KB）有簡→繁展開表 `R`。查詢的每個字展開成「自身＋本站出現過、可化為該字的繁體字」（如「发」→發、髮），各寫法分別查詢後合併去重，組合數上限 24。輸入繁體字只查該字本身；簡體頁的搜尋結果連到 `s/` 簡體頁，摘要與篇名以 `T2S` 單字表轉簡體顯示。
- **底本字形**：頁尾（作品頁、日記年頁）註明來源與字形。作品由 `works.json` 的 `source.name` 推定（`build.py` 的 `SCRIPT_BY_SOURCE`）：Commons 掃描＝一九三八年版繁體原貌；虛閣網、馬克思主義文庫＝簡體來源（一九八一年版系統）轉繁體；維基文庫＝繁體錄入稿，其中簡體頁已轉繁體（資料未記逐篇是否為簡體頁，故不逐篇斷言）。個別作品可在 `source.script` 填 `orig`／`s2t`／`ws` 覆寫。簡體頁另註明簡體字形由繁體經 OpenCC t2s 轉換，非原書字形。
- **「著」「着」各自獨立**：魯迅用字中兩字有別。簡繁轉換（t2s、入庫時的 s2t）一律不動這兩字，搜尋展開表也不把它們互通（簡體輸入「着」只找「着」，「著」只找「著」）；`scriptconv.PROTECT` 與 `scripts/ingest/extract.s2t`、`xg_lib.conv` 有明文保護，`tests/test_scriptconv.py` 有測試。
- 已知限制：搜尋摘要為逐字轉換，個別一對多字（如「乾」）可能與整頁詞級轉換不同。

## 階段二：正文抓取與繫年

- 正文來源：維基文庫（`index.php?action=render`，API 會被限流）；維基文庫缺的《集外集拾遺補編》改用中文馬克思主義文庫，**只取正文，不取注釋**。簡體頁以 OpenCC `s2t` 逐段轉換（偵測為簡體者才轉），並刪除 1981 年版注釋標記〔n〕。
- 繫年依 §10.4：文末署名 → 集內年份標題 → 篇首／注釋所記發表日期 → 依編次估定（`estimated`，頁面標「估」）。疑點與缺篇、重複篇目清單見 `data/review/stage2.json`。
- 抓取與整理腳本在 `scripts/ingest/`（暫存路徑為 `/tmp`，依 `fetchall.py → mk2.py → mk3.py → mk4.py → mk5.py → write.py → fulu.py` 順序執行）。

## 階段五：日記

- 來源：維基文庫《魯迅日記》二十個子頁（1912–1931）。簡體頁逐頁以 OpenCC s2t 轉換，刪除注釋模板與注釋區塊（只取日記正文）。
- 日期處理：原頁部分日期標記缺漏或有誤（含缺月標題），解析時依日序推定，頁面標「※」；無法安置或重複的條目列於 `data/review/diary.json`。
- 缺口：1913 年（原頁空白）、1922 年 2 月起、1932–1936 年（維基文庫尚無）、1916 年 4 月 13–30 日等。日記頁已為這些年份建好說明頁。
- 日記條目與作品寫作日期（精確到日者）互相連結：作品頁連到當日日記，日記條下列出當日寫成的作品。

## 題字與圖示（手書集字）

- 來源：魯迅 1931 年手書〈自題小像〉（`assets/src/zitiixiaoxiang-1931.jpg`）。
- `python3 scripts/make_calligraphy.py`（需 pillow、numpy、scipy、potracer）重新產出：
  - `assets/hanxing-angu-yuan.svg`：「寒星闇故園」左起橫排題字，向量描摹，`fill=currentColor`；以 `<img>` 引用顯示黑字，內嵌 `<svg>` 時可隨文字色變化。另有透明底 `assets/hanxing-angu-yuan.png` 與白底 `assets/hanxing-angu-yuan-white.png`。首頁 hero 即用此圖。
  - `favicon.svg`、`favicon.ico`、`favicon-32/192/512.png`、`apple-touch-icon.png`（180×180）：取自落款「魯」字，黑底白字。
- 全站配色：白底黑字（`style.css` 頂部變數），不再隨系統切換深色。

## 書帳

- 來源：用戶提供的各年書帳全文（簡體），原樣存 `data/shuzhang/raw/YYYY.txt`；`python3 scripts/shuzhang.py [年]` 切欄、簡→繁後寫 `data/shuzhang/YYYY.json`，疑點與無日記頁的日期寫入 `data/review/shuzhang.json`。解析規則與結構見 `scripts/shuzhang.py` 檔頭。
- **新增年份**：貼入該年全文存為 `data/shuzhang/raw/YYYY.txt`（含「YYYY年书帐及附录」「鲁迅」標題行），依序執行 `python3 scripts/shuzhang.py`、`python3 scripts/build.py`、`python3 scripts/build_search.py`，再 `python3 -m unittest discover -s tests`。總目、導覽（書帳）、日記互連、搜尋（書帳區）、年譜與日記年頁的入口都隨資料自動生成，不需改模板。
- 輸出 `shuzhang/index.html`、`shuzhang/YYYY.html`（及 `s/` 簡體頁）；日期連到 `diary/YYYY/MM-DD.html`（該日有日記頁才連），日記當日頁反向連回 `shuzhang/YYYY.html#d-YYYY-MM-DD`；建置驗證兩個方向。
- 只切欄、不改字：書名、價錢、日期、備註各欄相加與原行逐字相同（`tests/test_shuzhang.py`）；方括號校注與排印疑點一律保留。

## 階段三補：蔡譜補註

- `scripts/cai_notes.py`：蔡輝振簡譜的事實，由本站自行改寫（不含原文，蔡譜存檔不入 repo），每條標月日與互校／待考說明；蔡譜已知錯字已更正。
- `scripts/apply_cai.py`：把上述補註寫入 `data/years.json`（`src: "蔡譜"` 標記，可重跑），並依蔡譜修正「估」篇目繫年、補作品寫作／發表資料與譯作譯成年；結果與待考清單見 `data/review/cai.json`。
- 蔡譜月日未標曆法，一律依通行年譜體例視為公曆；與許譜（民國前原注為陰曆）換算後不合者，在年譜頁標「待考」。

## 階段三補：簡表補註

- `data/nianpu/jianbiao_1981.txt`：1981年版全集所附〈魯迅生平著譯簡表〉原文（簡體，逐字存檔）。
- `scripts/jianbiao_notes.py`＋`scripts/apply_jianbiao.py`：簡表有而年譜無的事蹟補註（`src: "簡表"`，可重跑；須在 `apply_cai.py` 之後）。核對結果與待決項見 `data/review/jianbiao-check.md`。

## 站內搜尋與日記篇名連結

- **搜尋**：Pagefind 1.6.0（固定版本）。`scripts/build_search.py` 分全集、年譜、日記三份索引輸出到 `pagefind/<區>/`（共約 14 MB），搜尋頁 `search.html` 與 `js/search.js` 依選取的區才載入對應索引。日記以每日的 `<h3 id="d-日期">` 作錨點，結果可直接跳到當天。索引內容由模板上的 `data-pagefind-*` 屬性決定；同一機器重建結果相同，但不同機器上檔名可能不同，所以 CI 只驗證索引可建置、不比對索引檔；改動 HTML 後請在本機重跑 `build_search.py` 並一併提交。頁首導覽有「搜尋」，首頁有搜尋框。
- **日記篇名連結**：日記裡的《…》若與集名、譯作書目或單篇篇名完全相同，由 `scripts/diary_links.py` 產生 `data/review/diary-links.json`。高信心者（`auto`：集名；譯本書名；四字以上且年份相近的單篇）建置時直接加連結；同名多篇、書名過泛（如《故鄉》《小引》《後記》）或年份對不上者為 `pending`，不加連結。人工把 `pending` 改成 `confirmed`（加連結）或 `rejected`，多個候選時把要用的放第一位，再執行 `build.py`；重跑 `diary_links.py` 會保留人工決定。沒有篇名的「作文一篇」不在清單內。

## 階段六：據 1938 年版掃描頁補錄缺篇

- `scripts/ingest/supplement.py`：維基文庫沒有的篇目，改用 Commons《魯迅全集NN (1948).pdf》掃描頁，經 ocr.wmcloud.org（Google engine，zh-Hant）辨識，清洗頁碼、版心後寫入 `data/texts`，並登記 `works.json`。
- 已補：《唐宋傳奇集》48 篇（卷十 p.199–476）、《會稽郡故書雜集》7 種、《古小說鉤沈》6 種、《兩地書》第三集、〈無禮與非禮〉、〈現代電影與有產階級〉。
- OCR 限制：原書標點全部遺失；直排段落分界未還原；會稽與鉤沈各種注文密排，只保留辨識成句的長行。每篇頁首標「OCR 初稿，待校」，每頁以〔掃描頁N〕標明原圖位置。保留 1938 年版舊式用字。
- 仍缺：見 `data/review/stage2.json` 的 `missing`（《小說舊聞鈔》英烈傳、華光天王傳正文過短，補遺古籍序跋兩篇，補遺譯文序跋多篇）。

## 階段七：書信（《書信》集）

- 1938 年版全集除《兩地書》外**沒有書信卷**（卷九、十為《嵇康集》《中國小說史略》《小說舊聞鈔》《唐宋傳奇集》《漢文學史綱要》）；維基文庫、中文馬克思主義文庫亦無分封書信。故《書信》集（`shuxin`）為補遺性質，來源是虛閣網所載《魯迅全集》（1981 年版）書信正文，共約 1445 封。
- 只取信件正文：`scripts/ingest/shuxin_parse.py`（解析已抓取頁面，刪注釋段與注號〔n〕）→ `shuxin_import.py <起年> <迄年>`（OpenCC s2t 轉繁，寫入 `data/texts/shuxin/`、`works.json`；可分年份重跑）。抓取時每秒一頁。
- 繫年：以信末日期（1912 年前原署夏曆，1981 年版已折公曆）逐封繫年；同日數封依 1981 年版次序加（1）（2）。
- **信 ⇄ 日記**：`scripts/shuxin_links.py` 依日記「寄／復某某信」配對，結果在 `data/review/shuxin-diary-links.json`（auto／confirmed 建置時雙向連結；pending 待人工；none 無對應記載）。日記括號序號的顯示見下條：渲染時信件句內的純序號一律略去（`shuxin_links.py --serials` 為早期把序號去入資料的做法，原文存於 `raw` 欄位）。
- 《兩地書》第三集（第一一四至一三五信，共 22 信）原為整篇 OCR 初稿；已改用虛閣網原書正文（`scripts/ingest/liangdishu3.py`），逐信分節並繫日，配對寫入 `data/review/letter-diary-links.json`（人工核對五封）。《兩地書》第一至一一三信（集一 1–35、集二 36–113）也已據同一來源補齊，全書第一至一三五信逐信分節，日期與信號對照原書（`data/review/liangdishu-letters.json`，`scripts/ingest/liangdishu_all.py` 產生）。
- 日記已全部錄入（1912–1936）後，`shuxin_links.py` 重跑涵蓋 1934–1936 年的書信；仍無配對者（`none`）多因日記未記該信（或記法不同），可在 `data/review/shuxin-diary-links.json` 人工補 `confirmed`。

## 人物

- 來源：`data/people/people.json`（手編）。`cat`：`kin` 親人（目前只收朱安、許廣平、周海嬰、周作人、周建人，使用者指定）、`fr` 朋友、`pending` 待確認（有統計、不立頁）。朋友收錄標準為 1912–1936 日記中人名出現次數 ≥ 30（`scripts/peoplelib.py` 的 `THRESHOLD`）。
- 別名表：日記多用字、號、別稱（季巿＝許壽裳、二弟＝周作人、三弟＝周建人、景宋＝許廣平等）。別名可帶 `from`／`to` 日期範圍與 `neg` 後接排除（如「景宋本」不算許廣平；「三弟婦」1927 年前歸羽太芳子、之後歸王蘊如，待核）。較長別名優先匹配，已遮蔽內山書店、丸善、《母親》。
- 人物頁 `people/<id>.html`：生卒（有把握者才寫）、與魯迅關係、日記出現次數與逐年分布、首末次日期、相關日記（連當日錨點）、書信（《書信》集收信人對應；許廣平另連《兩地書》）、年譜提及（許譜附句，蔡譜只連不引）。`people/index.html` 分親人與朋友。不寫無來源的傳記；寫不出的留空。
- 日記正文中，只為明確無歧義的別名加連結（`peoplelib.NOLINK` 與「待查」人物不連）。待確認清單見 `data/review/people.json`。
- 搜尋新增「人物」區（Pagefind `people/`）。
## 階段七：虛閣網補篇

- 來源：[虛閣網魯迅文集](https://www.xuges.com/xdmj/luxun/)（1981 年版正文，簡體、帶注釋）。`scripts/ingest/xuges.py` 抓取（每秒不超過一次，快取於 /tmp/xg，被擋或限流即停）；`xg_lib.py` 簡轉繁（OpenCC s2t，另保護「于」「云」「余」「范」並修正一簡多繁的已知誤轉；標點改「」）、日期抽取、寫入 `works.json`／`data/texts`；`xg_review.py` 列出高風險字上下文供人工核對；`xg_fix.py` 對已補各篇套用誤轉修正表。
- 批次（皆可重跑）：`xg_b1_xsjw.py`《小說舊聞鈔》、`xg_b2_ywx.py`《譯文序跋集》、`xg_b3_misc.py` 補編／集外集通信與《奔流》編校後記／花邊文學／《範子計然》序、`xg_b4_ocr.py` 以站上正文替換《唐宋傳奇集》《古小說鉤沈》OCR 初稿、`xg_b5_fix.py` 其餘殘字篇目。
- 只取正文，刪去「【注釋】」以下與注號；篇目頁「底本」註明「虛閣網（1981 年版正文）」。繫年依文末署、注釋所記首次發表日期，無者標「估」。
- 站上篇名與本庫不同者、集歸屬不同者，整理為建議清單於 `data/review/xuges-supplement.json`，未自行搬動。

## 範圍、來源與授權

- **範圍**：全集（一九三八年版二十卷結構＋補遺，含《書信》集）、年譜（1881–1936 每年一頁）、日記（維基文庫所有，缺口以外部連結補）、人物、站內搜尋、簡體版（`s/`）。
- **來源**：維基文庫（正文、日記）、虛閣網（補篇與書信，只取正文）、中文馬克思主義文庫（互校與《集外集拾遺補編》）、Wikimedia Commons 1948 年版掃描頁（OCR 補缺篇）、許壽裳《魯迅先生年譜》（年譜正文）、蔡輝振簡譜（只取事實並自行改寫，不含原文）、魯迅圖書館（僅外部連結，不抄錄）。
- **授權**：魯迅（1936 年卒）與許壽裳（1948 年卒）著作已入公有領域；維基文庫錄入稿以 CC BY-SA 4.0 授權，轉載須署名並以相同方式分享；本站不收一九八一年版注釋，也不存放蔡輝振簡譜原檔（`*.mht` 已列入 `.gitignore`）。站內程式碼與整理資料以倉庫擁有者另行聲明為準。

## 日記每日頁（改版）

- 日記改為**每日一頁**：`diary/YYYY/MM-DD.html`（簡體 `s/diary/…`）。`diary/YYYY.html` 只列各月日期（日期、天氣、開頭數字）供點入；舊網址 `diary/YYYY.html#d-YYYY-MM-DD` 由 `js/main.js` 導向新日頁（年頁每日列保留 `id="d-…"`）。
- 已繫年的作品與書信（寫作日期精確到日者；首次發表日為繫年依據者亦同）列在該日日頁；本站日記缺該日、但有作品繫於該日者，另生成「無日記條目」日頁。年譜頁不再列本年作品與書信（篇目仍可由全集各集目錄到達；年譜只留許譜、補註與「本年出版」）。
- 日記句內書信連結：`scripts/diary_letters.py` 依 `data/review/shuxin-diary-links.json`、`letter-diary-links.json` 的配對，把連結掛在「寄／復／致／託…信」「得…信」的「信」字上，連結成功者去掉緊接的括號序號（如「（一）」「（14）」），未連結者再由 `strip_serials` 去掉信件句內其餘的純序號（《》書名後的卷期與非純序號括號不動）；整句沒有「信」字者才掛在「…發」詞組。只在渲染時處理，不改 `data/diary`；未連結而被去掉序號者列於 `data/review/diary-serials.json`。
- 搜尋：每日頁各自一筆（`diary/` 區）；年頁不入索引。
