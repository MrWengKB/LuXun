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

  // 時間軸：把目前年份捲到可見處
  document.addEventListener("DOMContentLoaded", function () {
    var cur = document.querySelector(".timeline [aria-current]");
    if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: "nearest", inline: "center" });
  });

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
  if (!tr || e.target.closest('a')) return;
  var a = tr.querySelector('a.row-link');
  if (a) location.href = a.href;
});

// 簡繁切換：記住選擇（localStorage "luxun-script"：s＝簡體、t＝繁體），並保留搜尋字串與錨點
document.addEventListener("click", function (e) {
  var a = e.target.closest && e.target.closest("a.script-toggle");
  if (!a) return;
  try { localStorage.setItem("luxun-script", a.getAttribute("data-script")); } catch (err) {}
  a.href = a.getAttribute("href") + location.search + location.hash;
});

// 舊網址 diary/YYYY.html#d-YYYY-MM-DD → 新的每日頁 diary/YYYY/MM-DD.html（年頁每日列保留原錨點 id）
(function () {
  var h = location.hash.match(/^#d-(\d{4})-(\d\d)-(\d\d)$/);
  if (!h || !/diary\/\d{4}\.html$/.test(location.pathname)) return;
  document.addEventListener("DOMContentLoaded", function () {
    var li = document.getElementById(h[0].slice(1));
    var a = li && li.querySelector("a.dl-date");
    if (a) location.replace(a.href);
  });
})();
