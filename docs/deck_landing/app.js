/* Deck landing page logic (board card #1681). Reads config/site.js (SITE_CONFIG), lang/<code>.js (SITE_LANG)
 * and samples/cards.js (DECK_SAMPLES). Nothing about the mascot, the languages or the decks is written here. */
(function () {
  "use strict";
  var C = window.SITE_CONFIG;
  var LANGS = C.ui.languages;
  var lang = null;           // current UI language code
  var L = null;              // its strings
  var demoWord = null;
  var demoSide = "front";
  var player = new Audio();
  var queue = [];
  var playingBtn = null;
  var q = new URLSearchParams(location.search);
  var onDeckRoute = /^\/deck(\/|$)/.test(location.pathname);   // served by serve_app → buttons are counted via /go/

  // ---------- language ----------
  function chooseLang() {
    var want = [q.get("lang"), safeGet("deck-lang")].concat(navigator.languages || [navigator.language]);
    for (var i = 0; i < want.length; i++) {
      var w = (want[i] || "").toLowerCase();
      if (!w) continue;
      for (var j = 0; j < LANGS.length; j++) {
        var l = LANGS[j];
        if (l.code.toLowerCase() === w) return l.code;
        for (var k = 0; k < l.match.length; k++) {
          var m = l.match[k].toLowerCase();
          if (w === m || w.indexOf(m + "-") === 0) return l.code;
        }
      }
    }
    return C.ui.default;
  }
  function safeGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function safeSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } }

  function loadLang(code, done) {
    window.SITE_LANG = window.SITE_LANG || {};
    if (window.SITE_LANG[code]) return done();
    var info = LANGS.filter(function (l) { return l.code === code; })[0];
    var s = document.createElement("script");
    s.src = info.file;
    s.onload = done;
    s.onerror = function () { if (code !== C.ui.default) loadLang(C.ui.default, function () { lang = C.ui.default; done(); }); };
    document.head.appendChild(s);
  }

  // ---------- text ----------
  function pick(obj) {   // value for the current language from {en: …, "zh-Hant": …}
    if (obj == null || typeof obj === "string") return obj || "";
    return obj[lang] != null ? obj[lang] : obj[C.ui.default] != null ? obj[C.ui.default] : "";
  }
  function deckVars(deck) {
    deck = deck || C.decks.available[0];
    return {
      mascot: pick(C.mascot.name), words: deck.words, animations: deck.animations,
      examples: deck.examplesPerWord, sample: deck.sampleWords
    };
  }
  function fill(str, vars) {
    vars = vars || deckVars();
    return String(str).replace(/\{(\w+)\}/g, function (all, k) { return vars[k] != null ? vars[k] : all; });
  }
  function get(path) {
    return path.split(".").reduce(function (o, k) { return o == null ? o : o[k]; }, L);
  }
  function t(path, vars) { var v = get(path); return v == null ? "" : fill(v, vars); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  // Deck fields are our own HTML; still drop anything that could run.
  function safeHtml(html) {
    var doc = new DOMParser().parseFromString("<div>" + html + "</div>", "text/html");
    doc.querySelectorAll("script,style,iframe,object,embed,link,meta").forEach(function (n) { n.remove(); });
    doc.querySelectorAll("*").forEach(function (n) {
      Array.prototype.slice.call(n.attributes).forEach(function (a) {
        if (a.name !== "class" && a.name !== "style" && a.name !== "open") n.removeAttribute(a.name);
      });
    });
    return doc.body.firstChild.innerHTML;
  }

  // ---------- render ----------
  function render() {
    var vars = deckVars();
    document.documentElement.lang = L.htmlLang || lang;
    var brand = fill(pick(C.mascot.brand), vars);
    document.title = brand + " · " + t("hero.eyebrow");
    setMeta('meta[name="description"]', t("metaDescription"));
    setMeta('meta[property="og:title"]', document.title);
    setMeta('meta[property="og:description"]', t("metaDescription"));
    setMeta('meta[property="og:image"]', C.social.ogImage);

    document.querySelectorAll("[data-t]").forEach(function (el) { el.textContent = t(el.getAttribute("data-t")); });
    document.querySelectorAll("[data-t-html]").forEach(function (el) { el.innerHTML = t(el.getAttribute("data-t-html")); });
    document.querySelectorAll("[data-brand]").forEach(function (el) { el.textContent = brand; });
    document.querySelectorAll("[data-mascot-pic]").forEach(function (el) { el.src = C.mascot.hero.file; });

    var hero = document.querySelector("[data-hero]");
    hero.src = C.mascot.hero.file;
    hero.alt = C.mascot.hero.word;
    document.querySelector("[data-hero-word]").textContent = C.mascot.hero.word;
    var heroAnim = C.mascot.animations.filter(function (a) { return a.word === C.mascot.hero.word; })[0];
    document.querySelector("[data-hero-gloss]").textContent = heroAnim ? pick(heroAnim.gloss) : "";

    document.getElementById("stats").innerHTML = get("hero.stats").map(function (s) {
      return "<div><dt>" + esc(fill(s[0], vars)) + "</dt><dd>" + esc(fill(s[1], vars)) + "</dd></div>";
    }).join("");

    renderFeatures();
    renderDemoTabs();
    renderDemo();
    renderPickers();
    renderGallery();
    renderStores();
    document.getElementById("faq-list").innerHTML = get("faq.items").map(function (f) {
      return "<details><summary>" + esc(fill(f[0])) + "</summary><p>" + esc(fill(f[1])) + "</p></details>";
    }).join("");
    wireStoreLinks();
  }
  function setMeta(sel, v) { var m = document.querySelector(sel); if (m) m.setAttribute("content", v); }

  var ICONS = {
    audio: '<path d="M4 9v6h4l5 4V5L8 9H4Z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a7.5 7.5 0 0 1 0 11"/>',
    examples: '<path d="M5 5h14M5 10h14M5 15h9"/><circle cx="18" cy="18" r="3"/><path d="m17.3 16.8 2 1.2-2 1.2Z"/>',
    tree: '<circle cx="12" cy="5" r="2"/><circle cx="5" cy="19" r="2"/><circle cx="12" cy="19" r="2"/><circle cx="19" cy="19" r="2"/><path d="M12 7v10M12 12H5v5M12 12h7v5"/>',
    mascot: '<circle cx="12" cy="13" r="7"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="6.5" r="2.5"/><path d="M9.5 12h.01M14.5 12h.01M10.5 15.5c.8.7 2.2.7 3 0"/>',
    update: '<path d="M20 12a8 8 0 1 1-2.3-5.7"/><path d="M20 4v4h-4"/>'
  };
  function renderFeatures() {
    document.getElementById("feature-list").innerHTML = get("features.items").map(function (f) {
      return '<article class="feature"><div class="ico"><svg viewBox="0 0 24 24">' + (ICONS[f.icon] || "") + "</svg></div><h3>" +
        esc(fill(f.title)) + "</h3><p>" + esc(fill(f.body)) + "</p></article>";
    }).join("");
  }

  // ---------- demo card ----------
  function samples() {
    var deck = C.decks.available[0];
    var all = window.DECK_SAMPLES || [];
    return deck.demoWords.map(function (w) { return all.filter(function (c) { return c.word === w; })[0]; }).filter(Boolean);
  }
  function renderDemoTabs() {
    var list = samples();
    if (!demoWord && list.length) demoWord = list[0].word;
    document.getElementById("demo-tabs").innerHTML = list.map(function (c) {
      return '<button class="tab" role="tab" type="button" data-word="' + esc(c.word) + '" aria-selected="' + (c.word === demoWord) + '">' + esc(c.word) + "</button>";
    }).join("");
  }
  function animFor(word) { return C.mascot.animations.filter(function (a) { return a.word === word; })[0]; }

  function renderDemo() {
    stopAudio();
    var c = samples().filter(function (x) { return x.word === demoWord; })[0];
    var box = document.getElementById("demo-card");
    document.querySelectorAll(".side").forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-side") === demoSide); });
    if (!c) { box.innerHTML = ""; return; }
    var recs = c.audio.map(function (src, i) {
      return '<button class="rec" type="button" data-play="' + esc(src) + '">▶ ' + esc(t("demo.rec")) + " " + (i + 1) + "</button>";
    }).join("");
    if (c.audio.length > 1) recs += '<button class="rec" type="button" data-play="' + esc(c.audio.join("|")) + '">▶▶ ' + esc(t("demo.playBoth")) + "</button>";
    var front = '<div class="w"><span class="art">' + esc(c.article) + "</span> " + esc(c.word) + '</div><div class="ipa">' + esc(c.ipa) +
      '</div><div class="recs">' + recs + "</div>";
    if (demoSide === "front") {
      box.className = "card";
      box.innerHTML = front + '<div class="x2">' + esc(t("demo.autoNote")) + '</div><div class="hint">' + esc(t("demo.tapHint")) + "</div>";
      return;
    }
    box.className = "card back-side";
    var a = animFor(c.word);
    var ex = c.examples.map(function (e) {
      return '<div class="ex"><div class="fr">' + safeHtml(e.fr) + (e.audio ? ' <button class="play" type="button" data-play="' + esc(e.audio) + '" aria-label="play">▶</button>' : "") +
        '</div><div class="tr">' + safeHtml(e.tr) + "</div></div>";
    });
    var exHtml = ex.slice(0, 3).join("") + (ex.length > 3 ? '<details class="more"><summary>' + esc(t("demo.moreExamples", { n: ex.length - 3 })) + "</summary>" + ex.slice(3).join("") + "</details>" : "");
    function sec(title, body, cls, fold) {
      if (!body) return "";
      return fold ? '<details class="sec ' + (cls || "") + '"><summary>' + title + "</summary>" + safeHtml(body) + "</details>"
                  : '<div class="sec ' + (cls || "") + '"><h4>' + title + "</h4>" + body + "</div>";
    }
    box.innerHTML = front + "<hr>" +
      (a ? '<div class="anim"><img src="' + esc(a.file) + '" alt="' + esc(c.word) + '"><span class="aib">AI</span></div>' : "") +
      '<div class="pos">' + esc(c.pos) + "</div>" +
      sec("Définitions (français)", c.french && safeHtml(c.french), "frs") +
      sec("English", (c.meaning ? '<div class="meaning">' + safeHtml(c.meaning) + "</div>" : "") + safeHtml(c.english), "en") +
      sec("Exemples", exHtml, "exs") +
      sec("Conjugaison", c.conjugation && safeHtml(c.conjugation)) +
      sec("Synonymes", c.synonyms && safeHtml(c.synonyms), "rel") +
      sec("Antonymes", c.antonyms && safeHtml(c.antonyms), "rel") +
      sec("Homophones", c.homophones && safeHtml(c.homophones), "rel") +
      sec("Mots dérivés", c.derived, "rel", true) +
      sec("Étymologie", c.etymology, "", true) +
      '<div class="src">#' + esc(c.rank) + " · Wiktionary (CC BY-SA) · Tatoeba (CC BY) · Wikimedia Commons</div>";
  }

  function playList(list, btn) {
    stopAudio();
    queue = list.slice();
    playingBtn = btn;
    if (btn) { btn.classList.add("on"); }
    next();
  }
  function next() {
    var src = queue.shift();
    if (!src) return stopAudio();
    player.src = src;
    var p = player.play();
    if (p && p.catch) p.catch(stopAudio);
  }
  function stopAudio() {
    queue = [];
    player.pause();
    if (playingBtn) playingBtn.classList.remove("on");
    playingBtn = null;
  }
  player.addEventListener("ended", next);

  // ---------- decks ----------
  var pickLearn = null, pickNative = null;
  function deckFor(learn, native) {
    return C.decks.available.filter(function (d) { return d.learn === learn && d.native === native; })[0];
  }
  function renderPickers() {
    pickLearn = pickLearn || C.decks.start.learn;
    pickNative = pickNative || C.decks.start.native;
    var names = get("langNames");
    var sl = document.getElementById("pick-learn"), sn = document.getElementById("pick-native");
    sl.innerHTML = C.decks.learn.map(function (c) { return '<option value="' + c + '">' + esc(names[c] || c) + "</option>"; }).join("");
    sn.innerHTML = C.decks.native.map(function (c) { return '<option value="' + c + '">' + esc(names[c] || c) + "</option>"; }).join("");
    sl.value = pickLearn; sn.value = pickNative;
    renderDeckResult();
    var th = "<tr><th></th>" + C.decks.native.map(function (n) { return "<th>" + esc(names[n] || n) + "</th>"; }).join("") + "</tr>";
    var rows = C.decks.learn.map(function (l) {
      return "<tr><th>" + esc(names[l] || l) + "</th>" + C.decks.native.map(function (n) {
        if (l === n) return '<td class="no">—</td>';
        var d = deckFor(l, n);
        return d ? '<td class="yes" data-learn="' + l + '" data-native="' + n + '">✓ ' + esc(t("decks.available")) + "</td>"
                 : '<td class="no">' + esc(t("decks.soon")) + "</td>";
      }).join("") + "</tr>";
    }).join("");
    document.getElementById("matrix").innerHTML = "<thead>" + th + "</thead><tbody>" + rows + "</tbody>";
  }
  function renderDeckResult() {
    var names = get("langNames");
    var box = document.getElementById("deck-result");
    var d = deckFor(pickLearn, pickNative);
    var vars = deckVars(d);
    vars.learn = names[pickLearn] || pickLearn;
    vars.native = names[pickNative] || pickNative;
    vars.words = d ? d.words : 1000;
    if (pickLearn === pickNative) d = null;
    box.classList.toggle("is-soon", !d);
    if (!d) {
      box.innerHTML = '<div><span class="badge soon">' + esc(t("decks.soon")) + "</span><h3>" + esc(t("decks.soonName", vars)) +
        "</h3><p>" + esc(t("decks.soonBody")) + "</p></div>";
      return;
    }
    box.innerHTML = '<div><span class="badge">' + esc(t("decks.available")) + "</span><h3>" + esc(t("decks.deckName", vars)) + "</h3><ul>" +
      get("decks.facts").map(function (f) { return "<li>" + esc(fill(f, vars)) + "</li>"; }).join("") +
      '</ul></div><a class="btn primary" href="#pricing">' + esc(t("decks.get")) + "</a>";
  }

  // ---------- gallery ----------
  function renderGallery() {
    document.getElementById("gallery").innerHTML = C.mascot.animations.map(function (a) {
      return '<figure><img loading="lazy" src="' + esc(a.file) + '" alt="' + esc(a.word) + '"><figcaption><b>' + esc(a.word) + "</b><span>" + esc(pick(a.gloss)) + "</span></figcaption></figure>";
    }).join("");
  }

  // ---------- stores ----------
  function renderStores() {
    var deck = C.decks.available[0];
    document.getElementById("stores").innerHTML = deck.stores.map(function (id) {
      var s = C.stores[id] || {};
      return '<article class="store' + (s.primary ? " primary" : "") + '"><h3>' + esc(t("pricing.stores." + id + ".name")) + '</h3><div class="price">' +
        esc(pick(s.price)) + "</div><p>" + esc(t("pricing.stores." + id + ".body")) + '</p><a class="btn ' + (s.primary ? "primary" : "ghost") +
        '" data-store="' + id + '">' + esc(t("pricing.stores." + id + ".cta")) + "</a></article>";
    }).join("");
  }
  function wireStoreLinks() {
    // /go/<src> brought the visitor here; buttons go back through /go/<src>/<store> so each click is counted per platform.
    var src = (q.get("src") || "direct").replace(/[^a-z0-9]/gi, "").slice(0, 20) || "direct";
    document.querySelectorAll("[data-store]").forEach(function (a) {
      var id = a.getAttribute("data-store");
      var direct = (C.directLinks || {})[id];
      if (onDeckRoute) a.href = "/go/" + src + "/" + id;
      else if (direct) a.href = direct;
      else { a.href = "#pricing"; a.setAttribute("data-soon", "1"); }
    });
  }

  // ---------- events ----------
  document.addEventListener("click", function (e) {
    var el = e.target.closest("[data-play]");
    if (el) { e.preventDefault(); e.stopPropagation(); if (playingBtn === el) return stopAudio(); return playList(el.getAttribute("data-play").split("|"), el); }
    var tab = e.target.closest(".tab");
    if (tab) { demoWord = tab.getAttribute("data-word"); demoSide = "front"; renderDemoTabs(); return renderDemo(); }
    var side = e.target.closest(".side");
    if (side) { demoSide = side.getAttribute("data-side"); return renderDemo(); }
    if (e.target.closest("#demo-card") && demoSide === "front" && !e.target.closest("button")) { demoSide = "back"; return renderDemo(); }
    var cell = e.target.closest("td.yes");
    if (cell) { pickLearn = cell.getAttribute("data-learn"); pickNative = cell.getAttribute("data-native"); return renderPickers(); }
    var soon = e.target.closest("[data-soon]");
    if (soon) { document.getElementById("soon").hidden = false; }
  });
  document.getElementById("pick-learn").addEventListener("change", function (e) { pickLearn = e.target.value; renderDeckResult(); });
  document.getElementById("pick-native").addEventListener("change", function (e) { pickNative = e.target.value; renderDeckResult(); });

  var sel = document.getElementById("lang");
  sel.innerHTML = LANGS.map(function (l) { return '<option value="' + l.code + '">' + esc(l.label) + "</option>"; }).join("");
  sel.addEventListener("change", function () { setLang(sel.value, true); });

  function setLang(code, remember) {
    loadLang(code, function () {
      lang = window.SITE_LANG[code] ? code : C.ui.default;
      L = window.SITE_LANG[lang];
      sel.value = lang;
      if (remember) {
        safeSet("deck-lang", lang);
        var u = new URL(location.href); u.searchParams.set("lang", lang); history.replaceState(null, "", u);
      }
      render();
    });
  }
  if (q.get("soon")) document.getElementById("soon").hidden = false;
  setLang(chooseLang(), false);
})();
