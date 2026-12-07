// Theme and language for the hub pages, remembered per browser.
// The page lists its languages on <html data-langs="fr en ar" data-rtl="ar">; every text exists once per
// language as <span class="l-xx">, and the stylesheet build.py writes shows one of them.
(function () {
  var root = document.documentElement;
  var langs = (root.getAttribute("data-langs") || "en").split(/\s+/).filter(Boolean);
  var rtl = (root.getAttribute("data-rtl") || "").split(/\s+/).filter(Boolean);
  function store(key, value) { try { localStorage.setItem(key, value); } catch (e) {} }

  function setLang(lang) {
    if (langs.indexOf(lang) < 0) lang = langs[0];
    root.setAttribute("data-lang", lang);
    root.setAttribute("lang", lang);
    root.setAttribute("dir", rtl.indexOf(lang) >= 0 ? "rtl" : "ltr");
    var title = document.querySelector('meta[name="title-' + lang + '"]');
    if (title) document.title = title.content;
    document.querySelectorAll("[data-act=lang]").forEach(function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-to") === lang ? "true" : "false");
    });
    // Captions follow the page language when the film has a track in it.
    document.querySelectorAll("video track").forEach(function (t) {
      t.track && (t.track.mode = t.srclang === lang ? "showing" : "disabled");
    });
    store("hub-lang", lang);
  }
  function setTheme(theme) {
    root.setAttribute("data-theme", theme);
    store("hub-theme", theme);
  }

  document.addEventListener("click", function (event) {
    var el = event.target.closest("[data-act]");
    if (!el) return;
    if (el.dataset.act === "lang") setLang(el.getAttribute("data-to"));
    if (el.dataset.act === "theme") setTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark");
  });

  // Only one film or bumper plays at a time.
  document.addEventListener("play", function (event) {
    document.querySelectorAll("video[controls]").forEach(function (v) {
      if (v !== event.target && !v.paused) v.pause();
    });
  }, true);

  // Pictures enlarge in the page (no new tab, no file link).
  var box = null;
  function zoom(src, alt) {
    if (!box) {
      box = document.createElement("dialog");
      box.className = "zoom";
      box.innerHTML = '<button class="zoom-x" type="button" aria-label="Close">&times;</button><img alt="" draggable="false">';
      document.body.appendChild(box);
      box.addEventListener("click", function (event) {
        if (event.target === box || event.target.closest(".zoom-x")) box.close();
      });
      box.addEventListener("close", function () { box.querySelector("img").removeAttribute("src"); });
    }
    var img = box.querySelector("img");
    img.alt = alt || "";
    img.src = src;
    box.showModal();
  }
  document.addEventListener("click", function (event) {
    var el = event.target.closest("[data-zoom]");
    if (!el) return;
    var shown = el.querySelector("img:not([hidden])");
    zoom(el.dataset.zoom, shown ? shown.alt : "");
  });

  // Sign-in pages: carry ?next= into the form and show the error state.
  var next = document.getElementById("next");
  if (next) {
    var q = new URLSearchParams(location.search);
    var to = q.get("next") || next.value;
    if (to.charAt(0) !== "/" || to.slice(0, 2) === "//" || to.slice(0, 6) === "/_gate") to = next.value;
    next.value = to;
    if (q.get("e")) document.getElementById("panel").classList.add("has-error");
  }

  setLang(root.getAttribute("data-lang") || langs[0]);
})();
