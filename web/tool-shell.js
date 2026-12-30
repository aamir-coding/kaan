/* Shared by the gateway's standalone tools. Keep display strings out of stored evidence. */
"use strict";
window.aux = (() => {
  const root = document.documentElement;
  const valid = x => ["en","hi","ta"].includes(x);
  const q = new URLSearchParams(location.search);
  let saved;
  try { saved = localStorage.getItem("kaan.lang"); } catch {}
  const lang = valid(q.get("lang")) ? q.get("lang") : valid(saved) ? saved : "en";
  root.lang = lang;
  function link(path) {
    const url = new URL(path, location.href);
    if (url.origin !== location.origin) return "/";
    url.searchParams.set("lang", lang);
    return url.pathname + url.search + url.hash;
  }
  function change(next) {
    if (!valid(next)) return;
    try { localStorage.setItem("kaan.lang", next); } catch {}
    const url = new URL(location.href);
    url.searchParams.set("lang", next);
    location.replace(url);
  }
  const t = (en, hi, ta) => ({en, hi, ta})[lang] || en;
  const labels = new Map();
  function add(list) {
    for (const [en,hi,ta] of list) labels.set(en,t(en,hi,ta));
  }
  function text(s) {
    if (!s || lang === "en") return s;
    s=s.replace("KAAN 15 kW screening bands",t(null,"KAAN 15 kW जाँच सीमाएँ","KAAN 15 kW சோதனை வரம்புகள்"));
    if (/[\u0900-\u0bff]/.test(s)) s=s.replace(/\bDone\b/g,t(null,"हो गया","முடிந்தது"));
    return labels.get(s) || window.kaanTranslate?.(s,lang) || s;
  }
  function localize(node) {
    if (!node) return;
    for (const a of node.querySelectorAll("a[href^='/']")) {
      if (!a.pathname.startsWith("/api/") && !a.pathname.startsWith("/results/"))
        a.href = link(a.href);
    }
    if (lang === "en") return;
    const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode())) {
      if (n.parentElement.closest("style,script,code,svg:not(.chart),[translate=no],textarea,[data-lang]")) continue;
      const key = n.data.trim();
      const value = text(key);
      if (key && value !== key) n.data = n.data.replace(key, () => value);
    }
    for (const att of ["title","placeholder","aria-label","alt"]) {
      for (const el of node.querySelectorAll("[" + att + "]")) {
        const value = el.getAttribute(att);
        el.setAttribute(att, text(value));
      }
    }
  }
  add([
    ["Back to the dashboard","डैशबोर्ड पर लौटें","முகப்புக்குத் திரும்பு"],
    ["Back to the install check","स्थापना जाँच पर लौटें","நிறுவல் சோதனைக்குத் திரும்பு"],
    ["Print or save as PDF","प्रिंट करें या PDF सहेजें","அச்சிடு அல்லது PDF ஆகச் சேமி"],
    ["Print","प्रिंट करें","அச்சிடு"],["Loading.","लोड हो रहा है…","ஏற்றுகிறது…"],
    ["Input","इनपुट","உள்ளீடு"],["Motor","मोटर","மோட்டார்"],
    ["Node","नोड","முனையம்"],["Health nodes","स्वास्थ्य नोड","நிலை கண்காணிப்பு முனையங்கள்"],
    ["Result","नतीजा","முடிவு"],["Close","बंद करें","மூடு"],
    ["Language","भाषा","மொழி"],["Name","नाम","பெயர்"],
    ["Battery","बैटरी","மின்கலம்"],["Captures","रीडिंग","பதிவுகள்"],
    ["Angle","कोण","கோணம்"],["Waiting","प्रतीक्षा","காத்திருக்கிறது"],
    ["Not used","उपयोग में नहीं","பயன்பாட்டில் இல்லை"],
    ["Pass","सफल","தேர்ச்சி"],["Not tested","जाँच बाकी","சோதிக்கவில்லை"],
    ["Pass, with a note","शर्त सहित सफल","குறிப்புடன் தேர்ச்சி"],
    ["Fault","दोष","கோளாறு"]
  ]);
  function chrome() {
    if (!document.body.hasAttribute("data-tool")) return;
    const title = document.title.replace(/^KAAN /,"");
    document.title = "KAAN · " + text(title);
    const bar = document.createElement("header");
    bar.className = "tool-head";
    bar.innerHTML = '<a href="/" class="tool-brand"><img src="/icon.svg" width="30" height="30" alt="">KAAN</a><span></span><select aria-label="Language"><option value="en">English</option><option value="hi">हिन्दी</option><option value="ta">தமிழ்</option></select>';
    bar.querySelector("span").textContent = text(title);
    const select = bar.querySelector("select");
    select.value = lang;
    select.onchange = () => change(select.value);
    document.body.prepend(bar);
    localize(document.body);
  }
  addEventListener("DOMContentLoaded",chrome);
  function unavailable(target) {
    document.querySelectorAll(".bar button, #download").forEach(item => item.hidden = true);
    target.innerHTML = '<p role="alert" class="bad">'+t("Gateway unavailable. Reconnect and reload this page.","गेटवे से कनेक्शन नहीं है। दोबारा जुड़कर पेज खोलें।","நுழைவாயில் கிடைக்கவில்லை. மீண்டும் இணைத்து பக்கத்தைப் புதுப்பிக்கவும்.")+'</p>';
  }
  return {lang, link, change, t, text, add, localize, unavailable};
})();
