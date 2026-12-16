// 寒星闇故園：頁面互動
(function () {
  "use strict";

  // 年譜頁：從作品頁跳來時，高亮該篇（#w-xxx）
  function highlight() {
    document.querySelectorAll(".is-target").forEach(function (el) { el.classList.remove("is-target"); });
    var id = decodeURIComponent(location.hash.slice(1));
    if (!id) return;
    var el = document.getElementById(id);
    if (!el) return;
    el.classList.add("is-target");
    el.scrollIntoView({ block: "center" });
  }
  window.addEventListener("hashchange", highlight);
  document.addEventListener("DOMContentLoaded", highlight);

  // 鍵盤左右鍵切換上一年／下一年
  document.addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey || /input|textarea/i.test(e.target.tagName)) return;
    var rel = e.key === "ArrowLeft" ? "prev" : e.key === "ArrowRight" ? "next" : null;
    if (!rel) return;
    var a = document.querySelector('.year-nav a[rel="' + rel + '"]');
    if (a) location.href = a.href;
  });
})();

// 年譜總表：Safari 等不支援 tr 作定位容器時，點整行任何位置亦可跳轉
document.addEventListener('click', function (e) {
  var tr = e.target.closest && e.target.closest('.year-table tbody tr');
  if (!tr || tr.classList.contains('month-row')) return;
  var a = tr.querySelector('a.row-link');
  if (!a) return;
  if (tr.classList.contains('has-months') && (!e.target.closest('a') || e.target.closest('a.row-link'))) {
    // 有日記的年份：點行展開／收合該年十二個月；年譜頁以展開列內的連結進入
    e.preventDefault();
    var mr = document.getElementById('mr-' + tr.getAttribute('data-y'));
    var open = mr.hasAttribute('hidden');
    if (open) mr.removeAttribute('hidden'); else mr.setAttribute('hidden', '');
    tr.classList.toggle('open', open);
    var first = tr.querySelector('a[aria-expanded]');
    if (first) first.setAttribute('aria-expanded', open ? 'true' : 'false');
    return;
  }
  if (e.target.closest('a')) return;
  location.href = a.href;
});

// 簡繁切換：記住選擇（localStorage "luxun-script"：s＝簡體、t＝繁體），並保留搜尋字串與錨點
document.addEventListener("click", function (e) {
  var a = e.target.closest && e.target.closest("a.script-toggle");
  if (!a) return;
  try { localStorage.setItem("luxun-script", a.getAttribute("data-script")); } catch (err) {}
  a.href = a.getAttribute("href") + location.search + location.hash;
});

// 舊網址 diary/YYYY.html#m-N／#d-YYYY-MM-DD → 新的月份頁 diary/YYYY/MM.html／每日頁 diary/YYYY/MM-DD.html
(function () {
  var p = location.pathname.match(/diary\/(\d{4})\.html$/);
  if (!p) return;
  var base = location.pathname.replace(/\.html$/, '/');
  if (!document.querySelector('.month-grid')) return;
  var m = location.hash.match(/^#m-(\d{1,2})$/), d = location.hash.match(/^#d-\d{4}-(\d\d-\d\d)$/);
  if (m) location.replace(p[1] + '/' + ('0' + m[1]).slice(-2) + '.html');
  else if (d) location.replace(p[1] + '/' + d[1] + '.html');
})();

// 年譜首頁年份選擇：點有日記的年份，在其下方展開該年十二個月（不換頁）；年譜頁由展開列內連結進入
document.addEventListener('click', function (e) {
  var a = e.target.closest && e.target.closest('.timeline a[data-tlm]');
  if (!a) return;
  e.preventDefault();
  var id = 'tlm-' + a.getAttribute('data-tlm'), cur = document.getElementById(id);
  var open = cur.hasAttribute('hidden');
  document.querySelectorAll('.tl-months').forEach(function (p) { p.setAttribute('hidden', ''); });
  document.querySelectorAll('.timeline a[data-tlm]').forEach(function (x) { x.setAttribute('aria-expanded', 'false'); x.classList.remove('open'); });
  if (open) { cur.removeAttribute('hidden'); a.setAttribute('aria-expanded', 'true'); a.classList.add('open'); }
});

// 日記首頁：點年份彈出月份選單（四行三欄）；點外面、再點年份或按 Esc 關閉；年頁由彈窗內連結進入
(function () {
  function closeAll(focusBack) {
    document.querySelectorAll('.ym-pop').forEach(function (x) { x.setAttribute('hidden', ''); x.style.left = ''; });
    document.querySelectorAll('.diary-years a[data-ym]').forEach(function (x) {
      if (focusBack && x.classList.contains('open')) x.focus();
      x.setAttribute('aria-expanded', 'false'); x.classList.remove('open');
    });
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('.diary-years a[data-ym]');
    if (!a) { if (!(e.target.closest && e.target.closest('.ym-pop'))) closeAll(false); return; }
    e.preventDefault();
    var pop = document.getElementById('ym-' + a.getAttribute('data-ym'));
    var open = pop.hasAttribute('hidden');
    closeAll(false);
    if (!open) return;
    pop.removeAttribute('hidden'); a.setAttribute('aria-expanded', 'true'); a.classList.add('open');
    var li = a.parentNode.getBoundingClientRect(), w = pop.offsetWidth, vw = document.documentElement.clientWidth;
    var left = Math.max(8 - li.left, Math.min(0, vw - 8 - w - li.left));
    pop.style.left = left + 'px';
    var first = pop.querySelector('.ym-grid a'); if (first) first.focus({ preventScroll: true });
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeAll(true); });
})();
