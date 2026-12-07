// View-only guard, loaded on the hub pages and on the website copy served under /website/.
// It removes the casual ways to save a picture or a video from the page: the context menu, drag-out,
// and the download entry in the native video controls. The real lock is the edge function: the files
// themselves are served from /downloads/ only, behind the download code.
(function () {
  function isMedia(el) {
    return !!(el && el.closest && el.closest("img, picture, video, canvas, [data-zoom], .player, .pages, .zoom"));
  }
  document.addEventListener("contextmenu", function (e) { if (isMedia(e.target)) e.preventDefault(); });
  document.addEventListener("dragstart", function (e) { if (isMedia(e.target)) e.preventDefault(); });

  function lock(v) {
    if (v.dataset.locked) return;
    v.dataset.locked = "1";
    v.setAttribute("controlslist", "nodownload noremoteplayback");
    v.setAttribute("disableremoteplayback", "");
  }
  function lockAll() { document.querySelectorAll("video").forEach(lock); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", lockAll); else lockAll();
  document.addEventListener("play", function (e) { if (e.target && e.target.tagName === "VIDEO") lock(e.target); }, true);
})();
