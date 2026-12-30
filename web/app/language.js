/* Offline string catalogue. The gateway still localizes recommendations and fix cards.
   Translate display text and accessible names only. Keep identifiers and input values intact. */
(() => {
  "use strict";
  const messages = new Map(), patterns = [], cache = new Map();
  window.addKaanMessages = rows => {
    for (const [key, values] of Object.entries(rows)) messages.set(key, values);
    cache.clear();
  };
  window.addKaanPatterns = rows => { patterns.push(...rows); cache.clear(); };

  function translate(raw, lang = document.documentElement.lang) {
    if (!raw || (lang !== "ta" && lang !== "hi")) return raw;
    const key = raw.trim(), slot = lang === "hi" ? 0 : 1;
    if (!/[A-Za-z]/.test(key)) return raw;
    const id = lang + key;
    let value = cache.get(id);
    if (value == null) {
      value = messages.get(key)?.[slot];
      if (value == null) {
        value = key;
        for (const [test, hi, ta] of patterns) {
          if (test.test(key)) { value = key.replace(test, slot ? ta : hi); break; }
        }
      }
      // Names of demo equipment may occur inside already-localized alert sentences.
      value = window.kaanSiteText?.(value, slot) ?? value;
      if (cache.size >= 2500) cache.clear();
      cache.set(id, value);
    }
    return key === value ? raw : raw.replace(key, () => value);
  }
  window.kaanTranslate = translate;
  const prior = new WeakMap();
  function update(node, field, lang) {
    const current = field ? node.getAttribute(field) : node.data;
    if (!current) return;
    let state = prior.get(node);
    const previous = state?.[field];
    if (previous?.value === current && previous.lang === lang) return;
    const source = previous?.value === current ? previous.source : current;
    const value = translate(source, lang);
    if (!state) { state = {}; prior.set(node, state); }
    state[field] = {source, value, lang};
    if (value !== current) {
      if (field) node.setAttribute(field,value);
      else node.data = value;
    }
  }
  const fixed = 'script,style,textarea,code,pre,[translate=no],[data-pick] b,.tour,.fan1,[data-lang]';
  const attributes = ["aria-label","placeholder","title","alt"];
  function localize(node, lang = document.documentElement.lang) {
    if (node.nodeType === Node.TEXT_NODE) {
      if (node.data.trim() && !node.parentElement?.closest(fixed)) update(node,"",lang);
      return;
    }
    if (node.nodeType !== Node.ELEMENT_NODE || node.closest(fixed)) return;
    for (const field of attributes) if (node.hasAttribute(field)) update(node,field,lang);
    if (!node.closest(".seg") && node.matches('a[href^="/"]') && /^\/(floor|report|labels|setup|commission|phone|classic)(?:[?/#]|$)/.test(node.getAttribute("href"))) {
      const href = new URL(node.href);
      if (href.searchParams.get("lang") !== lang && (lang !== "en" || href.searchParams.has("lang"))) {
        href.searchParams.set("lang",lang);
        node.href = href.pathname + href.search + href.hash;
      }
    }
    if (node.matches("img.fig")) translateFigure(node, lang);
    for (const child of node.childNodes) localize(child, lang);
  }
  // Localize the two saved charts in memory, preserving source SVGs, axes and plotted values.
  const figures = new Map();
  async function translateFigure(img, lang) {
    const src = img.dataset.archive || img.getAttribute("src");
    if (!/^\/results\/sim_[ab]\.svg$/.test(src)) return;
    img.dataset.archive = src;
    if (lang === "en") { img.src = src; return; }
    const id = src + lang;
    if (!figures.has(id)) figures.set(id, fetch(src).then(async response => {
      if (!response.ok) throw Error(src);
      const svg = new DOMParser().parseFromString(await response.text(), "image/svg+xml");
      if (svg.documentElement.localName !== "svg") throw Error(src);
      for (const label of svg.querySelectorAll("text")) {
        label.textContent = translate(label.textContent,lang);
      }
      return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(svg));
    }));
    try {
      const data = await figures.get(id);
      if (img.isConnected && document.documentElement.lang === lang) img.src = data;
    } catch { figures.delete(id); } // Keep the original figure when the gateway drops.
  }
  window.kaanLocalize = localize;
  window.observeKaanLanguage = () => {
    localize(document.body);
    new MutationObserver(changes => {
      for (const change of changes) {
        if (change.type === "attributes") update(change.target, change.attributeName, document.documentElement.lang);
        else if (change.type === "characterData") localize(change.target);
        else for (const child of change.addedNodes) if (child.isConnected) localize(child);
      }
    }).observe(document.body,{childList:true, subtree:true, characterData:true, attributes:true, attributeFilter:attributes});
  };
})();
