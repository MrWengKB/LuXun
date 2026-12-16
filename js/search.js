// 寒星闇故園：站內搜尋（Pagefind，分全集／年譜／日記三份索引，選到哪區才載入哪區）
(function () {
  "use strict";
  var AREAS = [
    { id: "works", label: "全集" },
    { id: "nianpu", label: "年譜" },
    { id: "diary", label: "日記" }
  ];
  var PAGE = 10;
  var base = new URL(".", document.currentScript ? document.currentScript.src : location.href);
  var root = new URL("../", base); // js/ 的上一層即站台根
  var $ = function (id) { return document.getElementById(id); };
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
    if (text != null) e.textContent = text;
    return e;
  }

  // Pagefind 的摘要只含 <mark>，其餘已跳脫；在此只保留 <mark>。
  function excerptNode(html) {
    var p = el("p", "excerpt");
    String(html || "").split(/(<mark>|<\/mark>)/).reduce(function (inMark, part) {
      if (part === "<mark>") return true;
      if (part === "</mark>") return false;
      var t = new DOMParser().parseFromString(part, "text/html").body.textContent;
      if (inMark) { var m = el("mark", null, t); p.appendChild(m); } else if (t) { p.appendChild(document.createTextNode(t)); }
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
        a.href = url.replace(/^\//, "") ? new URL(url.replace(/^\//, ""), root).href : url;
        li.appendChild(a);
        if (d.meta && d.meta.coll) li.appendChild(el("span", "hit-coll", " " + d.meta.coll));
        var subs = (d.sub_results || []).filter(function (s) { return /#d-\d{4}-\d\d-\d\d$/.test(s.url); }).slice(0, 3);
        if (subs.length) {
          subs.forEach(function (s) {
            var m = s.url.match(/#d-(\d{4})-(\d\d)-(\d\d)$/);
            var row = el("div", "sub-hit");
            var sa = el("a", null, m[1] + " 年 " + +m[2] + " 月 " + +m[3] + " 日");
            sa.href = new URL(s.url.replace(/^\//, ""), root).href;
            row.appendChild(sa);
            row.appendChild(excerptNode(s.excerpt));
            li.appendChild(row);
          });
          a.removeAttribute("href"); a.href = new URL(d.url.replace(/^\//, ""), root).href;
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
    if (!q) { status.textContent = "請輸入要搜尋的字詞。"; return; }
    status.textContent = "搜尋中…";
    state.results = {};
    // 先搜目前區，其餘區並行，結果到了就更新頁籤
    var order = [state.area].concat(AREAS.map(function (a) { return a.id; }).filter(function (i) { return i !== state.area; }));
    var pending = order.map(function (id) {
      return load(id).then(function (pf) { return pf.search(q); }).then(function (res) {
        if (token !== state.token) return;
        state.results[id] = res;
        renderTabs();
        if (id === state.area) renderResults(true);
      });
    });
    Promise.all(pending).then(function () {
      if (token !== state.token) return;
      var total = AREAS.reduce(function (s, a) { return s + (state.results[a.id] ? state.results[a.id].results.length : 0); }, 0);
      status.textContent = total ? "「" + q + "」共 " + total + " 筆結果。" : "找不到「" + q + "」。可試試較短的詞，或改用繁體字形。";
      if (total && !state.results[state.area].results.length) {
        var first = AREAS.filter(function (a) { return state.results[a.id].results.length; })[0];
        state.area = first.id; renderTabs(); renderResults(true);
      }
    }).catch(function (e) { status.textContent = "搜尋索引載入失敗：" + e.message; });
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
