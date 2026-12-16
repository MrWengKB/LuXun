// 寒星闇故園：站內搜尋（Pagefind，分全集／年譜／日記三份索引，選到哪區才載入哪區）
(function () {
  "use strict";
  var AREAS = [
    { id: "works", label: "全集" },
    { id: "nianpu", label: "年譜" },
    { id: "diary", label: "日記" },
    { id: "shuzhang", label: "書帳" },
    { id: "people", label: "人物" },
    { id: "xiaozhuan", label: "小傳" }
  ];
  var PAGE = 10;
  var base = new URL(".", document.currentScript ? document.currentScript.src : location.href);
  var root = new URL("../", base); // js/ 的上一層即站台根
  var $ = function (id) { return document.getElementById(id); };
  var SIMP = document.documentElement.getAttribute("data-script") === "s";
  var FOLD = window.LX_FOLD || { T2S: {}, R: {} };
  var linkRoot = SIMP ? new URL("s/", root) : root; // 簡體版連到 s/ 之下的簡體頁
  var CAP = 24; // 一次查詢最多展開成幾個繁體寫法

  // 簡體版下，動態文字（摘要、篇名、狀態）以字表逐字轉簡體（頁面本身已由建置時 OpenCC 詞級轉換）
  function cv(t) {
    if (!SIMP || !t) return t;
    var o = "";
    for (var ch of String(t)) o += FOLD.T2S[ch] || ch;
    return o;
  }

  // 簡繁通檢：索引存的是繁體正文。詞中每個字展開成「自身＋本站出現過、可化為該字的繁體字」，
  // 各種寫法分別查，結果合併去重（輸入繁體字只查該字，輸入簡體字連同對應各繁體字一併查）。
  // 回傳：每個以空格隔開的詞 → 該詞的各種寫法（已加引號）。
  function expand(q) {
    var words = q.replace(/["“”「」]/g, " ").split(/\s+/).filter(Boolean);
    return words.map(function (w) {
      var slots = Array.from(w).map(function (ch) {
        var alts = FOLD.R[ch] ? Array.from(FOLD.R[ch]) : [ch];
        if (alts.indexOf(ch) < 0) alts.unshift(ch);
        return alts;
      });
      function size() { return slots.reduce(function (n, a) { return n * a.length; }, 1); }
      while (size() > CAP) { // 太多組合時，從候選最多的字開始只留前面的
        var best = -1;
        slots.forEach(function (a, i) { if (a.length > 1 && (best < 0 || a.length > slots[best].length)) best = i; });
        if (best < 0) break;
        slots[best] = slots[best].slice(0, slots[best].length - 1);
      }
      var out = [""];
      slots.forEach(function (a) {
        var next = [];
        out.forEach(function (x) { a.forEach(function (c) { next.push(x + c); }); });
        out = next;
      });
      // 引號 → Pagefind 做整詞連續匹配（否則 CJK 會拆成單字、各字散在頁面任何處即算符合）
      return out.map(function (x) { return '"' + x + '"'; });
    });
  }

  // 多個詞時，Pagefind 的多組引號並用不可靠，故每個詞分別查，再於前端取交集（須同時出現）。
  // 若引號（整詞）查詢在某些環境回傳 0 筆，退回不加引號查詢，再以摘要中是否含連續的詞來過濾。
  function plain(html) { return new DOMParser().parseFromString(String(html || "").replace(/<\/?mark>/g, ""), "text/html").body.textContent; }
  function merge(rs) {
    var seen = {}, all = [];
    rs.forEach(function (r) { r.results.forEach(function (x) { if (!seen[x.id]) { seen[x.id] = x; all.push(x); } }); });
    all.sort(function (a, b) { return (b.score || 0) - (a.score || 0); });
    return all;
  }
  // 逐一查詢（不並發），失敗重試：GitHub Pages 在短時間大量請求時會回 503
  function seq(items, fn) {
    var out = [];
    return items.reduce(function (p, it) {
      return p.then(function () { return retry(function () { return fn(it); }); }).then(function (r) { out.push(r); });
    }, Promise.resolve()).then(function () { return out; });
  }
  function retry(f, n) {
    n = n == null ? 3 : n;
    return f().catch(function (e) {
      if (n <= 0) throw e;
      return new Promise(function (ok) { setTimeout(ok, 600); }).then(function () { return retry(f, n - 1); });
    });
  }
  function pool(items, n, fn) { // 最多 n 個並發
    var out = new Array(items.length), i = 0;
    function worker() {
      if (i >= items.length) return Promise.resolve();
      var k = i++;
      return fn(items[k]).then(function (r) { out[k] = r; }).then(worker);
    }
    var ws = [];
    for (var j = 0; j < n; j++) ws.push(worker());
    return Promise.all(ws).then(function () { return out; });
  }
  function searchWord(pf, variants) {
    return seq(variants, function (v) { return pf.search(v); }).then(function (rs) {
      var all = merge(rs);
      if (!all.length) { // 偶發空結果（如索引分片 503）：稍等再試一次
        return new Promise(function (ok) { setTimeout(ok, 800); }).then(function () {
          return seq(variants, function (v) { return pf.search(v); });
        }).then(function (rs1) { return finish(merge(rs1)); });
      }
      return finish(all);
    });
    function finish(all) {
      var words = variants.map(function (v) { return v.replace(/"/g, ""); });
      if (all.length || words[0].length < 2) return all;
      return seq(words, function (v) { return pf.search(v); }).then(function (rs2) {
        var cand = merge(rs2).slice(0, 120);
        return pool(cand, 4, function (x) { return retry(function () { return x.data(); }); }).then(function (ds) {
          return cand.filter(function (x, i) {
            var d = ds[i], texts = [d.excerpt].concat((d.sub_results || []).map(function (s) { return s.excerpt; }));
            return texts.some(function (t) { var tx = plain(t); return words.some(function (w) { return tx.indexOf(w) >= 0; }); });
          });
        });
      });
    }
  }

  function searchAll(pf, q) {
    return seq(expand(q), function (v) { return searchWord(pf, v); }).then(function (lists) {
      if (!lists.length) return { results: [] };
      if (lists.length === 1) return { results: lists[0] };
      // 以第一個詞的結果順序與摘要為準，只留其他詞也命中的頁面
      var keep = lists[0].map(function (x) { return x.id; });
      lists.slice(1).forEach(function (l) {
        var m = {};
        l.forEach(function (x) { m[x.id] = 1; });
        keep = keep.filter(function (i) { return m[i]; });
      });
      var ok = {};
      keep.forEach(function (i) { ok[i] = 1; });
      return { results: lists[0].filter(function (x) { return ok[x.id]; }) };
    });
  }

  var loaded = {}, state = { q: "", area: "works", results: {}, shown: 0, token: 0 };

  function load(area) {
    if (!loaded[area]) {
      loaded[area] = import(new URL("pagefind/" + area + "/pagefind.js", root).href).then(function (pf) {
        return pf.init ? pf.init().then(function () { return pf; }) : pf;
      });
    }
    return loaded[area];
  }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = cv(text);
    return e;
  }

  function termsRe() {
    var set = {};
    expand(state.q).forEach(function (vs) { vs.forEach(function (v) { set[v.replace(/"/g, "")] = 1; }); });
    var ts = Object.keys(set).filter(Boolean).sort(function (a, b) { return b.length - a.length; });
    return ts.length ? new RegExp("(" + ts.map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }).join("|") + ")") : null;
  }

  // Pagefind 的摘要只含 <mark>，其餘已跳脫；在此只保留 <mark>。
  function excerptNode(html) {
    var p = el("p", "excerpt");
    var re = termsRe();
    var text = String(html || "").replace(/<\/?mark>/g, "");
    var plainText = new DOMParser().parseFromString(text, "text/html").body.textContent;
    if (re && re.test(plainText)) { // 以查詢詞自行標記（連續整詞），避免 Pagefind 逐字標記
      plainText.split(re).forEach(function (seg, i) {
        if (!seg) return;
        if (i % 2) p.appendChild(el("mark", null, seg)); else p.appendChild(document.createTextNode(cv(seg)));
      });
      return p;
    }
    String(html || "").split(/(<mark>|<\/mark>)/).reduce(function (inMark, part) {
      if (part === "<mark>") return true;
      if (part === "</mark>") return false;
      var t = cv(new DOMParser().parseFromString(part, "text/html").body.textContent);
      if (inMark) { p.appendChild(el("mark", null, t)); } else if (t) { p.appendChild(document.createTextNode(t)); }
      return inMark;
    }, false);
    return p;
  }

  function renderTabs() {
    var box = $("search-tabs");
    box.hidden = false;
    box.textContent = "";
    AREAS.forEach(function (a) {
      var n = state.results[a.id];
      var b = el("button", "tab", a.label + (n ? "（" + n.results.length + (n.results.length >= 1000 ? "+" : "") + "）" : n === undefined ? "" : "（0）"));
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", String(a.id === state.area));
      b.addEventListener("click", function () { state.area = a.id; state.shown = 0; renderTabs(); renderResults(true); });
      box.appendChild(b);
    });
  }

  function renderResults(reset) {
    var list = $("search-results"), more = $("search-more");
    var r = state.results[state.area];
    if (reset) { list.textContent = ""; state.shown = 0; }
    if (!r) { more.hidden = true; return; }
    var token = state.token;
    var slice = r.results.slice(state.shown, state.shown + PAGE);
    state.shown += slice.length;
    Promise.all(slice.map(function (x) { return x.data(); })).then(function (datas) {
      if (token !== state.token) return;
      datas.forEach(function (d) {
        var li = el("li", "hit");
        var sub = d.sub_results && d.sub_results.length ? d.sub_results[0] : null;
        var url = (sub && sub.url) || d.url;
        var a = el("a", "hit-title", (d.meta && d.meta.title) || d.url);
        a.href = url.replace(/^\//, "") ? new URL(url.replace(/^\//, ""), linkRoot).href : url;
        li.appendChild(a);
        if (d.meta && d.meta.coll) li.appendChild(el("span", "hit-coll", " " + d.meta.coll));
        var subs = (d.sub_results || []).filter(function (s) { return /#d-\d{4}-\d\d-\d\d$/.test(s.url); }).slice(0, 3);
        if (subs.length) {
          subs.forEach(function (s) {
            var m = s.url.match(/#d-(\d{4})-(\d\d)-(\d\d)$/);
            var row = el("div", "sub-hit");
            var sa = el("a", null, m[1] + " 年 " + +m[2] + " 月 " + +m[3] + " 日");
            sa.href = new URL(s.url.replace(/^\//, ""), linkRoot).href;
            row.appendChild(sa);
            row.appendChild(excerptNode(s.excerpt));
            li.appendChild(row);
          });
          a.removeAttribute("href"); a.href = new URL(d.url.replace(/^\//, ""), linkRoot).href;
        } else {
          li.appendChild(excerptNode(sub && sub.excerpt ? sub.excerpt : d.excerpt));
        }
        list.appendChild(li);
      });
      more.hidden = state.shown >= r.results.length;
      if (!r.results.length && reset) list.appendChild(el("li", "empty", "此區沒有符合的結果。"));
    });
  }

  function run(q, area) {
    var status = $("search-status");
    q = q.trim();
    var token = ++state.token;
    state.q = q;
    if (area) state.area = area;
    if (!q) { status.textContent = cv("請輸入要搜尋的字詞。"); return; }
    status.textContent = cv("搜尋中…");
    state.results = {};
    // 先搜目前區，其餘區並行，結果到了就更新頁籤
    var order = [state.area].concat(AREAS.map(function (a) { return a.id; }).filter(function (i) { return i !== state.area; }));
    var pending = order.reduce(function (p, id) {
      return p.then(function () {
        if (token !== state.token) return;
        return load(id).then(function (pf) { return retry(function () { return searchAll(pf, q); }); }).then(function (res) {
          if (token !== state.token) return;
          state.results[id] = res;
          renderTabs();
          if (id === state.area) renderResults(true);
        });
      });
    }, Promise.resolve());
    pending.then(function () {
      if (token !== state.token) return;
      var total = AREAS.reduce(function (s, a) { return s + (state.results[a.id] ? state.results[a.id].results.length : 0); }, 0);
      status.textContent = cv(total ? "「" + q + "」共 " + total + " 筆結果。" : "找不到「" + q + "」。可試試較短的詞。");
      if (total && !state.results[state.area].results.length) {
        var first = AREAS.filter(function (a) { return state.results[a.id].results.length; })[0];
        state.area = first.id; renderTabs(); renderResults(true);
      }
    }).catch(function (e) { status.textContent = cv("搜尋索引載入失敗：") + e.message; });
  }

  function init() {
    var params = new URLSearchParams(location.search);
    var q = params.get("q") || "", area = params.get("in");
    $("q").value = q;
    $("search-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var v = $("q").value;
      history.replaceState(null, "", "?q=" + encodeURIComponent(v.trim()));
      run(v);
    });
    $("search-more").addEventListener("click", function () { renderResults(false); });
    if (q) run(q, AREAS.some(function (a) { return a.id === area; }) ? area : null);
  }
  init();
})();
