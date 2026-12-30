/* KAAN web app — shell: navigation, routing, top bar, search, popovers, the demo panel and the refresh loop. */
"use strict";

/* ------------------------------------------------------------------ navigation */
const NAV = [
  ["g_operate", ["overview", "tour", "motors", "alerts", "floor"]],
  ["g_prove", ["savings", "fan1", "reports", "opportunities"]],
  ["g_setup", ["install", "devices", { href: "/labels", ico: "qr", label: "Motor labels" }, { href: "/floor", ico: "monitor", label: "Wall screen" }]],
  ["g_system", ["notifications", "integrations", "evidence", "settings"]],
];
const GROUP_OF = {};
NAV.forEach(([g, items]) => items.forEach((k) => { if (typeof k === "string") GROUP_OF[k] = g; }));
const openCount = () => (S.ov ? S.ov.kpi.open_cards : 0);

function renderNav() {
  const cur = S.route.page, n = ["tour","fan1"].includes(cur) ? 0 : openCount();
  put("#nav", NAV.map(([g, items]) => `<h6>${esc(t(g))}</h6>` + items.map((k) => {
    if (typeof k !== "string") return `<a href="${k.href}" target="_blank" rel="noopener">${icon(k.ico)}<span>${esc(k.label)}</span>${icon("ext", "i ext")}</a>`;
    const P = PAGES[k];
    return `<a href="#/${k}" ${cur === k ? 'aria-current="page"' : ""}>${icon(P.ico)}<span>${esc(t(k))}</span>${k === "alerts" && n ? `<span class="count">${n}</span>` : ""}</a>`;
  }).join("")).join(""));
  const B = [["overview", "home"], ["motors", "motor"], ["alerts", "bell"], ["savings", "shield", "savings_s"]];
  if (S.lang === "ta") B[0][2] = "homeShort";
  put("#bottom", B.map(([k, ic, lbl]) => `<a href="#/${k}" ${cur === k ? 'aria-current="page"' : ""}>${icon(ic)}<span>${esc(t(lbl || k))}</span>${k === "alerts" && n ? `<span class="count">${n}</span>` : ""}</a>`).join("") +
    `<button type="button" data-drawer ${!B.some(([k]) => k === cur) ? 'aria-current="page"' : ""}>${icon("menu")}<span>${esc(t("menu"))}</span></button>`);
}
function renderCrumbs() {
  const r = S.route, g = GROUP_OF[r.page];
  put("#crumbs", r.arg && r.page !== "tour"
    ? `<span class="path"><a href="#/${r.page}">${esc(t(r.page))}</a></span><span class="path">${icon("chev").replace('class="i"', 'class="i" style="width:14px;height:14px"')}</span><b>${esc(r.arg)}</b>`
    : `<span class="path">${esc(t(g || ""))}</span><span class="path">${icon("chev").replace('class="i"', 'class="i" style="width:14px;height:14px"')}</span><b>${esc(t(r.page))}</b>`);
}
const narrow = matchMedia("(max-width:1023px)");
function drawer(on) {
  const side = $("#side");
  const wasOpen = side.classList.contains("open");
  side.classList.toggle("open", on);
  side.inert = narrow.matches && !on;
  $("#scrim").classList.toggle("on", on);
  $("#burger").setAttribute("aria-expanded", String(on));
  $(".main").inert = $("#bottom").inert = on;
  if (on) ($("#nav [aria-current]") || $("#nav a")).focus();
  else if (wasOpen && narrow.matches) $("#burger").focus({preventScroll:true});
}
narrow.addEventListener("change", () => drawer(false));

/* ------------------------------------------------------------------ routing */
function parseHash() {
  const [p, a] = location.hash.replace(/^#\/?/, "").split("/");
  let arg = null;
  try { if (a) arg = decodeURIComponent(a); } catch { /* malformed deep link */ }
  return { page: Object.hasOwn(PAGES, p) ? p : null, arg };
}
let tick = 0;
function mount() {
  const r = parseHash();
  if (!r.page) { location.replace("#/" + ((ROLES[S.role] || {}).home || "overview")); return; }
  S.route = r; S.html = {}; CHARTS.clear(); S.ui.mdData = null;
  if (demoOpen) demoToggle();
  document.body.dataset.page = r.page;
  tourReturn(r.page);
  S.ui.pageFailed = false;
  const P = PAGES[r.page];
  $("#content").innerHTML = P.mount(r.arg);
  renderNav(); renderCrumbs(); drawer(false); closePop();
  window.scrollTo(0, 0);
  if (r.page === "tour") $("#tour-title").focus({ preventScroll:true });
  document.title = (openCount() ? `(${openCount()}) ` : "") + (r.page === "tour" ? t("tour") : r.arg || t(r.page)) + " · KAAN";
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
    $("#content").animate([{opacity:.5, transform:"translateY(5px)"}, {opacity:1, transform:"none"}], {duration:190,easing:"ease-out"});
  tick = 0; chrome(); refresh();
}
let updateId = 0;
async function refresh(n = 0) {
  const id = ++updateId, route = S.route, P = PAGES[route.page];
  try {
    if (P?.update) await P.update(route.arg, n);
    if (id === updateId) S.ui.pageFailed = false;
  } catch (e) {
    if (id === updateId) S.ui.pageFailed = true;
    console.debug(e);
  } finally {
    for (const key of CHARTS.keys()) if (!$(`[data-chart="${key}"]`)) CHARTS.delete(key);
    showStatus();
  }
}
function showStatus() {
  const msg = $("#stale"), offline = !S.online && !["tour","fan1"].includes(S.route.page);
  msg.hidden = !(offline || S.ui.pageFailed);
  if (!msg.hidden) msg.textContent = (offline ? (S.ov ? "Gateway offline." : "Connecting to gateway…") : "Page update failed.") +
    (S.ov || S.ui.pageFailed ? " Readings may be stale. Retrying…" : "");
  document.body.classList.toggle("stale", !msg.hidden);
  $$("[data-ack]").forEach(b => {
    if (!msg.hidden && !b.disabled) { b.disabled = true; b.dataset.stale = "1"; }
    if (msg.hidden && b.dataset.stale) { b.disabled = false; delete b.dataset.stale; }
  });
}
window.addEventListener("hashchange", mount);

/* ------------------------------------------------------------------ top bar and side */
function chrome() {
  const o = S.ov;
  const r = ROLES[S.role];
  put("#me", `<span class="avatar">${esc(initials(S.who || (r ? r.label : "KAAN")))}</span><span>${esc(S.who || (r ? r.label : "Workspace"))}<small>${esc(r ? (S.who ? r.label : "Set name") : "Choose role")}</small></span>`);
  $("#conn-dot").classList.toggle("off", !S.online);
  $("#conn-txt").textContent = S.online ? "Gateway connected" : "Gateway unavailable";
  showStatus();
  demoChrome();
  if (!o) return;
  put("#site-pick", `<b>${esc(o.site.name)}</b><span>${esc(o.site.cluster)} · ${o.site.n_assets} motors</span>`);
  const tm = o.time, live = tm.phase === "live";
  put("#phase", live ? `<i></i>Week ${tm.week} · day ${tm.day}` : `<i></i>Baseline · day ${Math.min(tm.day, tm.baseline_days)} of ${tm.baseline_days}`);
  $("#phase").className = "phase hide-sm " + (live ? "live" : "base");
  const n = ["tour","fan1"].includes(S.route.page) ? 0 : openCount();
  put("#bell", icon("bell") + (n ? `<span class="dotc">${n}</span>` : ""));
  renderNav();
  document.title = (n ? `(${n}) ` : "") + (S.route.page === "tour" ? t("tour") : S.route.arg || t(S.route.page)) + " · KAAN";
  const la = o.latest_alert;                  // tell whoever has the app open that something new came in
  if (la && S.lastAlert != null && la.id > S.lastAlert && !["alerts", "fan1", "tour"].includes(S.route.page)) {
    toast("New alert: " + la.title, la.severity === "critical" ? "bad" : "info");
    if (navigator.vibrate && navigator.userActivation && navigator.userActivation.hasBeenActive && la.severity !== "info") navigator.vibrate(120);
  }
  S.lastAlert = la ? la.id : 0;
}

/* ------------------------------------------------------------------ popovers */
let popEl = null;
function closePop() { if (popEl) { popEl.remove(); popEl = null; } }
function popover(anchor, html) {
  closePop();
  const r = anchor.getBoundingClientRect();
  popEl = document.createElement("div");
  popEl.className = "pop"; popEl.innerHTML = html;
  document.body.appendChild(popEl);
  const w = popEl.offsetWidth;
  popEl.style.top = r.bottom + 8 + "px";
  popEl.style.left = clamp(r.right - w, 12, window.innerWidth - w - 12) + "px";
}
async function bellPop(anchor) {
  popover(anchor, `<h5>Open alerts</h5><div style="padding:10px 14px">${sk(60)}</div>`);
  const panel = popEl;
  const d = await get("/api/alerts").catch(() => null); if (panel !== popEl) return;
  if (!d) { panel.innerHTML = "<h5>Could not load alerts. Try again.</h5>"; return; }
  popEl.innerHTML = `<h5>Open cards · ${d.cards.length}</h5>${d.cards.length ? d.cards.slice(0, 6).map((a) => `<a class="mi" href="#/alerts/${a.id}" style="align-items:flex-start"><span class="sev ${esc(a.severity)}">${icon(a.group === "health" ? "activity" : "zap")}</span><span style="min-width:0"><b style="display:block;font-weight:600;line-height:1.3">${esc(a.title)}</b><span class="note">${esc(a.when)}</span></span></a>`).join("")
    : `<div class="mi" style="color:var(--text-3)">${icon("checkc")}Nothing needs doing right now</div>`}<hr><a class="mi" href="#/alerts">${icon("bell")}All alerts<small>${icon("chev")}</small></a>`;
  popEl.style.width = "360px";
}
function mePop(anchor) {
  const r = ROLES[S.role], th = store.get("theme", "system") || "system";
  popover(anchor, `<div style="padding:14px;display:flex;gap:12px;align-items:center"><span class="avatar" style="width:40px;height:40px">${esc(initials(S.who || "?"))}</span><div><b>${esc(S.who || "No name set")}</b><div class="note">${esc(r ? r.label : "No workspace chosen")}</div></div></div><hr>
    <button class="mi" data-who>${icon("user")}${S.who ? "Change name" : "Set your name"}</button>
    <button class="mi" data-role-pick>${icon("users")}Switch workspace<small>${esc(r ? r.label : "")}</small></button><hr>
    <h5>Language</h5><div class="seg">${Object.entries(LANGS).map(([k, l]) => `<button data-lang="${k}" aria-pressed="${S.lang === k}">${l}</button>`).join("")}</div>
    <h5>Theme</h5><div class="seg">${[["light", "sun"], ["dark", "moon"], ["system", "monitor"]].map(([k, ic]) => `<button data-theme-set="${k}" aria-pressed="${th === k}" aria-label="${k}">${icon(ic)}</button>`).join("")}</div><hr>
    <a class="mi" href="#/settings">${icon("cog")}${esc(t("settings"))}</a>`);
}

/* ------------------------------------------------------------------ search (Ctrl+K) */
let cmdSel = 0, cmdItems = [];
function cmdBuild(q) {
  q = q.trim().toLowerCase();
  const pages = Object.values(PAGES).map((P) => ({ g: "Pages", ico: P.ico, label: t(P.key), sub: t(GROUP_OF[P.key] || ""), href: "#/" + P.key }));
  const motors = (S.ov ? S.ov.assets : []).map((m) => ({ g: "Motors", ico: "motor", label: `${m.id} · ${m.name}`, sub: m.location || m.panel, href: "#/motors/" + m.id }));
  const alerts = ((S.ui.aData && S.ui.aData.open) || []).map((a) => ({ g: "Open alerts", ico: "bell", label: a.title, sub: a.asset_id, href: "#/alerts/" + a.id }));
  const acts = [
    { g: "Actions", ico: "share", label: "Share this week's summary", act: "share" },
    { g: "Actions", ico: S.theme === "dark" ? "sun" : "moon", label: S.theme === "dark" ? "Switch to light theme" : "Switch to dark theme", act: "theme" },
    { g: "Actions", ico: "users", label: "Switch workspace", act: "role" },
    { g: "Actions", ico: "monitor", label: "Open the wall screen", href: "/floor", ext: 1 },
    { g: "Actions", ico: "qr", label: "Print motor labels", href: "/labels", ext: 1 },
    { g: "Actions", ico: "file", label: "Open the verification report", href: "/report", ext: 1 },
    { g: "Actions", ico: "down", label: "Download the savings ledger (CSV)", href: "/api/ledger.csv", ext: 1 },
  ];
  const all = [...pages, ...motors, ...alerts, ...acts];
  cmdItems = (q ? all.filter(x => [x.label, x.sub, x.g].some(raw => raw && [raw, kaanTranslate(raw)].some(s => s.toLowerCase().includes(q)))) : [...pages.slice(0, 6), ...motors.slice(0, 5), ...acts.slice(0, 3)]).slice(0, 40);
  cmdSel = clamp(cmdSel, 0, Math.max(cmdItems.length - 1, 0));
  let g = "", h = "";
  cmdItems.forEach((x, i) => {
    if (x.g !== g) { g = x.g; h += `<h5>${esc(g)}</h5>`; }
    h += `<a role="option" data-cmd="${i}" href="${x.href || "#"}" ${x.ext ? 'target="_blank" rel="noopener"' : ""} aria-selected="${i === cmdSel}">${icon(x.ico)}<span>${esc(x.label)}</span>${x.sub ? `<small>${esc(x.sub)}</small>` : ""}</a>`;
  });
  $("#cmdk-list").innerHTML = h || `<div class="empty" style="padding:24px">No results for “${esc(q)}”</div>`;
  const sel = $("#cmdk-list [aria-selected=true]"); if (sel) sel.scrollIntoView({ block: "nearest" });
}
async function cmdOpen() {
  closePop(); const d = $("#cmdk"); $("#cmdk-ico").innerHTML = icon("search"); $("#cmdk-q").value = ""; cmdSel = 0; cmdBuild(""); if (!d.open) d.showModal(); $("#cmdk-q").focus();
  try {
    S.ui.aData = await get("/api/alerts");
    if (d.open) cmdBuild($("#cmdk-q").value);
  } catch { if (d.open) $("#cmdk-list").insertAdjacentHTML("afterbegin", "<h5>Could not refresh alerts</h5>"); }
}
async function cmdRun(i) {
  const x = cmdItems[i]; if (!x) return;
  $("#cmdk").close();
  if (x.act === "share") return shareWeek().catch(() => toast("Could not load this week.", "bad"));
  if (x.act === "theme") return setTheme(S.theme === "dark" ? "light" : "dark");
  if (x.act === "role") return pickRole();
  if (x.ext) return window.open(x.href.startsWith("/api/") ? x.href : x.href + "?lang=" + S.lang, "_blank", "noopener");
  location.hash = x.href;
}
$("#cmdk-q").addEventListener("input", (e) => { cmdSel = 0; cmdBuild(e.target.value); });
$("#cmdk-q").addEventListener("keydown", (e) => {
  if (e.key === "ArrowDown") { cmdSel = Math.min(cmdSel + 1, cmdItems.length - 1); cmdBuild(e.target.value); e.preventDefault(); }
  else if (e.key === "ArrowUp") { cmdSel = Math.max(cmdSel - 1, 0); cmdBuild(e.target.value); e.preventDefault(); }
  else if (e.key === "Enter") { e.preventDefault(); cmdRun(cmdSel); }
});
$("#cmdk").addEventListener("click", (e) => { if (e.target.id === "cmdk") return $("#cmdk").close(); const a = e.target.closest("[data-cmd]"); if (a) { e.preventDefault(); cmdRun(Number(a.dataset.cmd)); } });

/* ------------------------------------------------------------------ preferences */
function setTheme(v) {
  if (v === "system") { store.set("theme", ""); v = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"; } else store.set("theme", v);
  S.theme = v; document.documentElement.dataset.theme = v === "dark" ? "dark" : "";
  if (v !== "dark") delete document.documentElement.dataset.theme;
  S.html = {}; CHARTS.clear(); refresh(); chrome(); if (popEl) closePop();
}
function setLang(v) {
  if (!Object.hasOwn(LANGS, v)) return;
  S.lang = v; store.set("lang", v); document.documentElement.lang = v;
  const url = new URL(location.href);
  url.searchParams.set("lang", v);
  history.replaceState(null, "", url);
  S.ui.aData = null;
  closePop(); mount(); kaanLocalize(document.body);
}
async function pickRole(first = false, go = first) {
  const r = await askRole(first);
  if (!r) return;
  S.role = r; store.set("role", r); chrome();
  toast(`Workspace: ${kaanTranslate(ROLES[r].label)}. KAAN will open on ${t(ROLES[r].home)}.`, "ok");
  if (!first || go) location.hash = "#/" + ROLES[r].home;
  S.html = {}; chrome(); refresh();
}

/* ------------------------------------------------------------------ demo panel (the simulator, not part of KAAN) */
let demoOpen = false;
function demoChrome() {
  const sim = S.ov && S.ov.sim, root = $("#demo-root");
  root.hidden = !sim || ["tour","fan1"].includes(S.route.page);
  if (!sim) { demoOpen = false; if (root.innerHTML) root.innerHTML = ""; return; }
  if (!$("#demo-fab")) root.innerHTML = `<button class="demo-fab" id="demo-fab" aria-expanded="false" aria-controls="demo-panel">${icon("flask")}<span>Simulation</span><b id="demo-clock"></b>${icon("chev")}</button><div class="demo-panel" id="demo-panel" hidden></div>`;
  const tm = S.ov.time;
  $("#demo-clock").textContent = `${sim.jumping ? "Advancing" : sim.paused ? "Paused" : tm.hhmm}`;
  if (!demoOpen) return;
  const jump = $('[data-jump="15"]');
  jump.disabled = tm.day >= 15 || sim.jumping;
  jump.textContent = tm.day >= 15 ? "Baseline complete" : "Go to day 15";
  const sp = sim.paused ? 0 : sim.speed;
  put("#demo-speed", [[0, "Pause"], [1, "1 min/s"], [60, "1 h/s"], [360, "6 h/s"], [720, "12 h/s"]].map(([v, l]) => `<button class="d" data-speed="${v}" aria-pressed="${v === sp}">${l}</button>`).join(""));
  if (document.activeElement !== $("#demo-adopt")) { $("#demo-adopt").value = Math.round(sim.adoption * 100); $("#demo-adopt-v").textContent = Math.round(sim.adoption * 100); }
  if (sim.error && !S.ui.simErr) { S.ui.simErr = 1; toast("Simulator stopped: " + sim.error.split("\n")[0], "bad"); }
}
function demoToggle() {
  demoOpen = !demoOpen;
  const p = $("#demo-panel"); p.hidden = !demoOpen; $("#demo-fab").setAttribute("aria-expanded", String(demoOpen));
  if (!demoOpen) return;
  delete S.html["#demo-speed"];
  p.innerHTML = `<header><b>Demo factory</b><p>A simulator stands in for the motors and the people. It is not part of KAAN, and a real gateway has no such panel.</p></header>
    <section><h6>Speed</h6><div class="db" id="demo-speed"></div></section>
    <section><h6>Jump ahead</h6><div class="db"><button class="d" data-jump="15">Go to day 15</button><button class="d" data-jump="week">+1 week</button></div></section>
    <section><h6>Staff act on <span id="demo-adopt-v">75</span>% of alerts</h6><input type="range" id="demo-adopt" min="0" max="100" step="5" aria-label="Share of alerts the simulated staff act on"></section>
    <section><h6>Seed a motor fault</h6><div class="db"><button class="d" data-inj="bearing" data-a="W1">Bearing wear on W1</button><button class="d" data-inj="drawing_more" data-a="G1">G1 draws 12% more</button></div></section>
    <section><h6>Seed an install mistake</h6><div class="db">
      <button class="d" data-inj="ct_reversed" data-a="C1">C1 CT backwards</button><button class="d" data-inj="ct_wrong_phase" data-a="P1">P1 CT wrong phase</button>
      <button class="d" data-inj="ct_swap" data-a="W1" data-b="W2">W1 and W2 cables swapped</button><button class="d" data-inj="no_voltage" data-a="P2">PN-C fuse missing</button>
      <button class="d" data-inj="node_loose" data-a="W1">W1 node loose</button><button class="d" data-inj="node_far" data-a="C1">C1 node out of range</button>
      <button class="d" data-fix>Electrician fixes them</button></div></section>`;
  demoChrome();
}
async function demoClick(b) {
  if (b.id === "demo-fab" || b.closest("#demo-fab")) { demoToggle(); return true; }
  if (b.dataset.speed != null) { const v = Number(b.dataset.speed); await post("/sim/speed", { speed: v || 60, paused: v === 0 }); return true; }
  if (b.dataset.jump === "15") { await post("/sim/jump", { day: 15, minute: 420 }); toast("Running the two-week baseline. This takes about half a minute."); return true; }
  if (b.dataset.jump === "week") { await post("/sim/jump", { day: S.ov.time.day + 7, minute: S.ov.time.t % 1440 }); toast("Jumping a week ahead."); return true; }
  if (b.dataset.inj) {
    const body = { kind: b.dataset.inj, asset_id: b.dataset.a };
    if (b.dataset.b) body.other = b.dataset.b;
    if (b.dataset.inj === "drawing_more") body.factor = 1.12;
    const r = await post("/sim/inject", body);
    toast(r.ok ? `Seeded: ${b.textContent}. It shows up within a few simulated minutes${b.dataset.inj.startsWith("ct") || b.dataset.inj.startsWith("node") || b.dataset.inj === "no_voltage" ? " on the installation page" : ""}.` : r.error, r.ok ? "ok" : "bad");
    return true;
  }
  if (b.dataset.fix != null) { await post("/sim/fix_install", {}); toast("CTs turned round and moved to the right phase, fuse fitted, nodes re-mounted. Swapped cables stay: fix them with the switch test.", "ok"); return true; }
  return false;
}

const pending = new Set();
document.addEventListener("click", async (e) => {
  if (demoOpen && !e.target.closest("#demo-root")) demoToggle();
  if (popEl && !e.target.closest(".pop") && !e.target.closest("#bell, #me")) closePop();
  const stateLink = e.target.closest("#ov-fleet a[href='#/motors']");
  if (stateLink) Object.assign(S.ui.m, { f: stateLink.dataset.state || "all", q: "" });
  const row = e.target.closest("tr[data-href]");
  if (row && !e.target.closest("a, button")) { location.hash = row.dataset.href; return; }
  const b = e.target.closest("button, a"); if (!b) return;
  if (b.id === "burger" || b.dataset.drawer != null) return drawer(!$("#side").classList.contains("open"));
  if (b.closest("#side") && b.hash === location.hash) drawer(false);
  if (b.id === "search-btn") return cmdOpen();
  if (b.id === "bell") return popEl ? closePop() : bellPop(b);
  if (b.id === "me") return popEl ? closePop() : mePop(b);
  try {
    if (await demoClick(b) || await installClick(b)) return;
    if (b.dataset.ack) {
      if (!S.online || S.ui.pageFailed) return toast("Wait for fresh readings before confirming.", "bad");
      if (!S.who && !(await askWho())) return;
      const id = Number(b.dataset.ack);
      if (pending.has(id)) return;
      pending.add(id);
      b.disabled = true;
      try {
        if (S.ov.sim) await post("/sim/act", { alert_id: id, by: S.who });
        else await post("/api/ack", { id, by: S.who });
        toast("Action recorded. Credit depends on subsequent meter checks.", "ok");
        await refresh();
      } finally { pending.delete(id); b.disabled = false; showStatus(); }
      return;
    }
  } catch (err) {
    toast("Could not confirm. " + (err.name === "AbortError" ? "Gateway timed out. Check status before retrying." : kaanTranslate(err.message)), "bad");
    return;
  }
  if (b.dataset.hours) {
    S.ui.powerHours = Number(b.dataset.hours);
    refresh();
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
      $("#ov-power").animate([{opacity:.45,transform:"scaleY(.94)"},{opacity:1,transform:"scaleY(1)"}], {duration:220,easing:"ease-out"});
    $(`[data-hours="${S.ui.powerHours}"]`).focus({ preventScroll: true });
    return;
  }
  if (b.dataset.share != null) { closePop(); return shareWeek().catch(() => toast("Could not build the summary.", "bad")); }
  if (b.dataset.rolePick != null) { closePop(); return pickRole(); }
  if (b.dataset.who != null) { closePop(); await askWho(); chrome(); S.html = {}; return refresh(); }
  if (b.dataset.lang) return setLang(b.dataset.lang);
  if (b.dataset.themeSet) return setTheme(b.dataset.themeSet);
  if (b.dataset.reset != null) { ["lang", "role", "who", "theme", "mview"].forEach((k) => store.set(k, ""));
    const fresh = new URL(location.href);
    fresh.searchParams.delete("lang");
    history.replaceState(null, "", fresh);
    location.reload(); return; }
  if (b.dataset.mf) { S.ui.m.f = b.dataset.mf; return motorsList(); }
  if (b.dataset.mv) { S.ui.m.view = b.dataset.mv; store.set("mview", b.dataset.mv); return motorsList(); }
  if (b.dataset.av) { S.ui.a.view = b.dataset.av; return S.ui.aData && renderAlerts(S.ui.aData); }
  if (b.dataset.ag) { S.ui.a.grp = b.dataset.ag; return S.ui.aData && renderAlerts(S.ui.aData); }
  if (b.dataset.mdtab) { S.ui.mdTab = b.dataset.mdtab; CHARTS.clear(); return S.ui.mdData && renderMotorDetail(S.ui.mdData); }
  if (b.dataset.week) { S.ui.week = Number(b.dataset.week); return refresh(); }
  if (b.dataset.itab) { S.ui.intTab = b.dataset.itab; return refresh(); }
  if (b.dataset.lall != null) { S.ui.lall = !S.ui.lall; return S.ui.lData && renderLedger(S.ui.lData); }
});
document.addEventListener("input", (e) => {
  if (e.target.id === "m-q") { S.ui.m.q = e.target.value; motorsList(); }
  else if (e.target.id === "l-q") { S.ui.lq = e.target.value; if (S.ui.lData) renderLedger(S.ui.lData); }
  else if (e.target.id === "demo-adopt") $("#demo-adopt-v").textContent = e.target.value;
});
document.addEventListener("change", (e) => { if (e.target.id === "demo-adopt") post("/sim/adoption", { adoption: Number(e.target.value) / 100 }).catch(e => toast(e.message, "bad")); });
document.addEventListener("toggle", (e) => { const d = e.target; if (d.dataset && d.dataset.det) (d.open ? S.open.add(Number(d.dataset.det)) : S.open.delete(Number(d.dataset.det))); }, true);
document.addEventListener("keydown", (e) => {
  const typing = e.target.closest && e.target.closest("input, textarea, select, [contenteditable]");
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); cmdOpen(); }
  else if (e.key === "/" && !typing) { e.preventDefault(); cmdOpen(); }
  else if (e.key === "Escape") { closePop(); drawer(false); if (demoOpen) demoToggle(); }
});
$("#scrim").addEventListener("click", () => drawer(false));
window.addEventListener("resize", closePop);
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (!store.get("theme")) setTheme("system"); });

/* ------------------------------------------------------------------ loop */
let busy = false;
async function loop() {
  if (busy) return; busy = true;
  try {
    S.ov = await get("/api/overview"); S.online = true;
    chrome();
    const P = PAGES[S.route.page];
    if (P && (tick % P.every === 0 || S.ui.pageFailed)) await refresh(tick);
    tick++;
  } catch (e) {
    S.online = false;
    showStatus();
    $("#conn-dot").classList.add("off");
    $("#conn-txt").textContent = "Gateway unavailable";
    console.debug(e);
  } finally { busy = false; }
}

/* ------------------------------------------------------------------ start */
(function boot() {
  $("#burger").innerHTML = icon("menu");
  $("#search-btn").innerHTML = `${icon("search")}<span class="lbl">Search</span><kbd>Ctrl K</kbd>`;
  // links from the first dashboard and from printed labels:  /?tab=motors&asset=W1   /?tab=alerts&lang=ta   /?open=fix
  const Q = new URLSearchParams(location.search);
  if (Object.hasOwn(LANGS,Q.get("lang"))) { S.lang = Q.get("lang"); store.set("lang", S.lang); }
  if (!Object.hasOwn(LANGS,S.lang)) S.lang = "en";
  if (Q.get("open") === "fix") S.ui.openAll = true;
  const legacy = { today: "overview", motors: "motors", alerts: "alerts", savings: "savings", more: "devices" }[Q.get("tab")];
  if (legacy) history.replaceState(null, "", "/" + "#/" + legacy + (Q.get("asset") ? "/" + encodeURIComponent(Q.get("asset")) : ""));
  document.documentElement.lang = S.lang;
  observeKaanLanguage();
  mount();
  loop();
  setInterval(loop, 1000);
})();
