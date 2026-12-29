/* Știri live – aplicația. Citește datele din data/*.json (actualizate din oră în oră de GitHub). */
"use strict";

const TABS = ["Toate", "Semnale", "Bursă", "Război", "Petrol", "Companii AI", "SUA", "România", "Favorite"];
const LUNI = ["ian.", "feb.", "mar.", "apr.", "mai", "iun.", "iul.", "aug.", "sept.", "oct.", "nov.", "dec."];
const PAS = 60;
const TFS = [["swing", "3–4 zile"], ["zi", "Zilnic"], ["h1", "H1"], ["m30", "30M"]];
const S = { tab: "Toate", tf: "swing", piata: null, stiri: [], sem: null, cacheTf: {}, deschis: {}, limita: PAS, cauta: "" };

// ---------------------------------------------------------------- utilitare
const $ = (s) => document.querySelector(s);
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const nr = (x, z = 2) => x == null ? "–" : new Intl.NumberFormat("ro-RO", { minimumFractionDigits: z, maximumFractionDigits: z }).format(x);
const pc = (x, z = 2) => x == null ? "–" : (x > 0 ? "+" : x < 0 ? "−" : "") + nr(Math.abs(x), z) + "%";
const de = (n) => (n % 100 >= 20 || (n && n % 100 === 0)) ? `${n} de` : `${n}`;
const semn = (x) => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x);
const zi = (iso) => { const d = new Date(iso.length <= 10 ? iso + "T12:00:00" : iso); return `${d.getDate()} ${LUNI[d.getMonth()]}`; };
const ziAn = (iso) => { const d = new Date(iso + "T12:00:00"); return `${d.getDate()} ${LUNI[d.getMonth()].replace(".", "")}. ${d.getFullYear()}`; };
const azi = () => new Date().toISOString().slice(0, 10);
const hm = (d) => `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
const cand = (iso) => iso.includes("T") ? `${zi(iso)}, ${hm(new Date(iso))}` : zi(iso);
const candAn = (iso) => iso.includes("T") ? `${zi(iso)} ${hm(new Date(iso))}` : ziAn(iso);
function deCand(iso) {
  const m = (Date.now() - new Date(iso).getTime()) / 60000;
  if (m < 1) return "acum";
  if (m < 60) return `acum ${Math.round(m)} min`;
  if (m < 24 * 60) return `acum ${Math.round(m / 60)} h`;
  const d = new Date(iso);
  return `${zi(iso)}, ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}
const ls = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* stocare indisponibilă */ } },
};
let FAV = ls.get("fav", {});   // id -> știrea salvată

// ---------------------------------------------------------------- date
async function ia(f) {
  const r = await fetch(`data/${f}?t=${Date.now()}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${f}: ${r.status}`);
  return r.json();
}
async function incarca() {
  try {
    const [p, s, m] = await Promise.all([ia("piata.json"), ia("stiri.json"), ia(`semnale_${S.tf}.json`).catch(() => ({}))]);
    const vechi = S.cacheTf[S.tf];
    S.piata = p; S.stiri = s.stiri || []; S.sem = m; S.cacheTf[S.tf] = m;
    alerte(vechi);
    deseneaza();
  } catch (e) {
    if (!S.piata) $("#main").innerHTML = `<div class="empty">Nu am putut încărca datele (${esc(e.message)}). Verifică conexiunea și reîncarcă pagina.</div>`;
  }
}

// ---------------------------------------------------------------- antet și bandă
function antet() {
  const v = S.piata?.verificat;
  if (v) { const d = new Date(v); $("#ver").textContent = `Verificat la ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}` + (v.slice(0, 10) !== azi() ? `, ${zi(v)}` : ""); }
  const b = (S.piata?.banda || []).filter((x) => x.ticker);
  $("#banda").innerHTML = b.map((x) => {
    const cls = x.ch > 0 ? "up" : x.ch < 0 ? "dn" : "";
    const sag = x.ch > 0 ? "▲" : x.ch < 0 ? "▼" : "";
    const data = x.data !== azi() ? `, ${zi(x.data)}` : "";
    return `<div class="it"><div class="n">${esc(x.nume)}${data}</div><div class="v">${nr(x.pret, Math.min(x.zec, 4))}${esc(x.suf)} <span class="${cls}">${sag} ${nr(Math.abs(x.ch), 2)}%</span></div></div>`;
  }).join("");
}

function numara() {
  const n = { Toate: S.stiri.length, Favorite: Object.keys(FAV).length };
  for (const t of TABS) if (!(t in n) && t !== "Semnale") n[t] = S.stiri.filter((x) => x.c.includes(t)).length;
  n.Semnale = (S.sem?.instrumente || []).filter((x) => x.status === "Cumpărare" || x.status === "Vânzare").length;
  return n;
}
function filele() {
  const n = numara();
  $("#tabs").innerHTML = TABS.map((t) => `<button data-t="${esc(t)}" class="${t === S.tab ? "act" : ""}">${esc(t)}<span class="c">${n[t] ?? 0}</span></button>`).join("");
  $("#tabs").querySelectorAll("button").forEach((b) => b.onclick = () => { S.tab = b.dataset.t; S.limita = PAS; ls.set("tab", S.tab); deseneaza(); window.scrollTo({ top: 0 }); });
}

// ---------------------------------------------------------------- știri
function stiriTab() {
  let lista = S.tab === "Toate" ? S.stiri : S.tab === "Favorite" ? Object.values(FAV).sort((a, b) => b.d.localeCompare(a.d)) : S.stiri.filter((x) => x.c.includes(S.tab));
  const q = S.cauta.trim().toLowerCase();
  if (q) lista = lista.filter((x) => x.t.toLowerCase().includes(q) || x.s.toLowerCase().includes(q));
  const nume = Object.fromEntries((S.sem?.instrumente || []).map((x) => [x.id, x.nume]));
  (S.piata?.banda || []).forEach((x) => { nume[x.id] = nume[x.id] || x.nume; });
  const items = lista.slice(0, S.limita).map((x) => {
    const instr = Object.entries(x.i || {}).slice(0, 4).map(([id, t]) => `<span class="chip ${t > 0 ? "up" : t < 0 ? "dn" : ""}">${t > 0 ? "▲ " : t < 0 ? "▼ " : ""}${esc(nume[id] || id)}</span>`).join("");
    const cats = x.c.filter((c) => c !== S.tab).map((c) => `<span class="chip">${esc(c)}</span>`).join("");
    return `<div class="stire"><div class="tx"><a href="${esc(x.u)}" target="_blank" rel="noopener">${esc(x.t)}</a>
      <div class="meta"><span>${esc(x.s)}</span><span>· ${deCand(x.d)}</span>${cats}${instr}</div></div>
      <button class="star ${FAV[x.id] ? "on" : ""}" data-id="${esc(x.id)}" title="Favorite">${FAV[x.id] ? "★" : "☆"}</button></div>`;
  }).join("");
  const gol = S.tab === "Favorite" ? "Nicio știre la Favorite. Apasă ☆ lângă o știre ca s-o salvezi aici." : "Nicio știre aici deocamdată.";
  $("#main").innerHTML = `<div class="tools"><input id="cauta" type="search" placeholder="Caută în știri…" value="${esc(S.cauta)}"></div>
    <div class="card">${items || `<div class="empty">${gol}</div>`}</div>
    ${lista.length > S.limita ? `<button class="more" id="more">Mai multe (${lista.length - S.limita})</button>` : ""}
    ${S.tab === "Toate" ? calendar() + surse() : ""}`;
  const c = $("#cauta");
  c.oninput = () => { S.cauta = c.value; S.limita = PAS; const p = c.selectionStart; stiriTab(); const n = $("#cauta"); n.focus(); n.setSelectionRange(p, p); };
  $("#more") && ($("#more").onclick = () => { S.limita += PAS; stiriTab(); });
  document.querySelectorAll(".star").forEach((b) => b.onclick = () => {
    const id = b.dataset.id;
    if (FAV[id]) delete FAV[id]; else FAV[id] = S.stiri.find((x) => x.id === id) || FAV[id];
    ls.set("fav", FAV); filele(); stiriTab();
  });
}

function calendar() {
  const ev = (S.piata?.calendar || []).slice(0, 14);
  if (!ev.length) return "";
  const rows = ev.map((e) => { const d = new Date(e.ora); const o = `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
    return `<div>${e.impact === "High" ? "🔴" : "🟠"} ${e.ora.slice(0, 10) === azi() ? "azi" : zi(e.ora)} ${o} · <b>${esc(e.moneda)}</b> ${esc(e.titlu)}${e.prognoza ? ` <span class="sub">(prog. ${esc(e.prognoza)}, ant. ${esc(e.anterior)})</span>` : ""}</div>`; }).join("");
  return `<details open><summary>Calendar economic (ora României)</summary><div class="cal card" style="padding:10px 14px;margin-top:8px">${rows}
    <div class="small" style="margin-top:6px">Fără intrări noi cu 30 de minute înainte și 15 minute după știrile 🔴.</div></div></details>`;
}
function surse() {
  const s = S.piata?.surse || [];
  const ok = s.filter((x) => x.ok).length;
  return `<details><summary>Surse: ${ok} din ${s.length} funcționează</summary><div class="small" style="margin-top:6px">${s.map((x) => `${x.ok ? "✅" : "❌"} ${esc(x.nume)}`).join("<br>")}
   <br><br>Prețuri: Yahoo Finance (rezervă stooq.com). Calendar: Forex Factory.</div></details>`;
}

// ---------------------------------------------------------------- semnale
function badge(st) {
  const m = { "Cumpărare": ["b-buy", "▲ Cumpărare"], "Vânzare": ["b-sell", "▼ Vânzare"], "Așteaptă": ["b-wait", "⏸ Așteaptă"] }[st] || ["b-none", "Fără semnal"];
  return `<span class="badge ${m[0]}">${m[1]}</span>`;
}
function semnaleTab() {
  const L = S.sem?.instrumente || [];
  const a = S.sem?.agregat;
  let intro = "";
  if (a && a.cump_n && a.baza_n) {
    intro = `<p class="intro"><b>Nu te baza doar pe ele.</b> Verificate pe istoricul disponibil, ${esc(S.sem.dupa)} de la cumpărare prețul era mai sus în ${nr(a.cump_ok / a.cump_n * 100, 1)}% din cazuri, față de ${nr(a.baza_sus / a.baza_n * 100, 1)}% ${S.sem?.demo === "intraday" ? "într-un moment oarecare" : "într-o zi oarecare"}.` +
      (a.vanz_n ? ` După vânzare era mai jos în ${nr(a.vanz_ok / a.vanz_n * 100, 1)}%, față de ${nr(a.baza_jos / a.baza_n * 100, 1)}%.` : "") +
      ` Efectul știrilor nu a putut fi verificat pe trecut.</p>`;
  }
  const ord = (x) => -Math.abs(x.final);
  const grupuri = [["Cumpărare", L.filter((x) => x.status === "Cumpărare")], ["Vânzare", L.filter((x) => x.status === "Vânzare")],
    ["Așteaptă", L.filter((x) => x.status === "Așteaptă")], ["Fără semnal", L.filter((x) => x.status === "Fără semnal")]];
  const sel = `<div class="seg">${TFS.map(([t, n]) => `<button data-tf="${t}" class="${t === S.tf ? "act" : ""}">${n}</button>`).join("")}</div>`;
  let html = `<h2>Semnale de cumpărare și vânzare</h2>${sel}${intro}`;
  if (!L.length) html += `<div class="card empty">Încă nu sunt date pentru intervalul ${esc(TFS.find((x) => x[0] === S.tf)[1])}. Apar după următoarea actualizare.</div>`;
  for (const [nume, g] of grupuri) {
    if (!g.length) continue;
    g.sort((x, y) => ord(x) - ord(y));
    const rows = g.map(rand).join("");
    if (nume === "Fără semnal") html += `<details><summary class="grp" style="display:inline">${nume} <span class="c">${g.length}</span></summary><div class="card" style="margin-top:8px">${rows}</div></details>`;
    else html += `<div class="grp">${nume} <span class="c">${g.length}</span></div><div class="card">${rows}</div>`;
  }
  const m = S.sem || {}, ma = m.ma || [50, 200], u = m.unit || "zile";
  const intra = m.demo === "intraday";
  html += `<details><summary>Cum se calculează</summary><div class="small" style="margin-top:6px">
   <p>Interval: <b>${esc(m.nume || "")}</b>. Scorul tehnic merge de la −100 la 100 și folosește doar lumânări încheiate: tendința față de mediile de ${de(ma[0])} și ${de(ma[1])} ${esc(u)} (40 de puncte), ieșirea peste maximul sau sub minimul ultimelor ${de(m.rng || 20)} ${esc(u)} (20), MACD (20) și RSI (20: impuls între 55 și 70 sau între 30 și 45).</p>
   <p>Semnalul pornește la 60 de puncte și ține până când scorul coboară sub 40. La vânzare e la fel, cu minus.</p>
   <p>„Semnal nou” înseamnă că a apărut în ultimele ${de(m.nou || 5)} lumânări. Lângă el vezi momentul și cât s-a mișcat prețul de atunci. Verificarea pe trecut compară prețul ${esc(m.dupa || "")} de la semnal cu o lumânare oarecare.</p>
   <p>Știrile din ultimele 72 de ore schimbă scorul final cu cel mult 30 de puncte. Dacă tonul lor e clar contrar, semnalul trece la „Așteaptă”. Știrile singure nu pot crea un semnal.</p>
   <p>Pentru contul DEMO (${esc(m.demo || "")}): stop la 1,5 × mișcarea medie (ATR 14) și țintă la 3 × ATR, pe lumânările acestui interval.${intra ? " Pozițiile intraday se închid până la 22:45." : ""} În xStation aplici distanțele pe prețul XTB.</p>
   <p>Istoric: până la 10 ani pe zilnic și 3–4 zile, 1 an pe H1, 60 de zile pe 30M. Intervalele scurte se actualizează la fiecare 30 de minute, deci un semnal poate avea până la ~30–60 de minute întârziere.</p>
   <p>Prețurile vin de la Yahoo Finance și pot diferi puțin de cele din xStation. Semnalele sunt calcule automate, nu recomandări personalizate.</p></div></details>` + surse();
  $("#main").innerHTML = html;
  document.querySelectorAll(".seg button").forEach((b) => b.onclick = () => schimbaTf(b.dataset.tf));
  document.querySelectorAll(".row").forEach((r) => r.onclick = () => { S.deschis[r.dataset.id] = !S.deschis[r.dataset.id]; semnaleTab(); });
}
function rand(x) {
  const pret = x.pret_acum ?? x.pret, data = x.data_acum ?? x.data;
  const scor = `<div><b>Scor ${semn(x.final)}</b><div class="sub">tehnic ${semn(x.tehnic)}, știri ${semn(x.stiri?.scor || 0)}</div></div>`;
  let din = "<div></div>";
  if (x.din) din = `<div>${x.din.nou ? "<b>Semnal nou</b>" : ""}<div class="sub">din ${cand(x.din.data)}: ${pc(x.din.schimbare, 1)}</div></div>`;
  const open = !!S.deschis[x.id];
  return `<div class="row ${open ? "open" : ""}" data-id="${esc(x.id)}"><div><div class="nm">${esc(x.nume)}</div><div class="sub">${nr(pret, x.zec)}${esc(x.suf)}, ${cand(data)}</div></div>
   <div>${badge(x.status)}</div>${scor}${din}<div class="chev">⌄</div></div>${open ? detalii(x) : ""}`;
}
function detalii(x) {
  const st = x.stat || {};
  const tab = (x.istoric || []).map((h) => `<tr><td>${candAn(h.d)}</td><td>${h.t > 0 ? '<span class="up">▲</span> cumpărare' : '<span class="dn">▼</span> vânzare'}</td><td>${nr(h.p, x.zec)}${esc(x.suf)}</td><td>${h.f == null ? "încă nu au trecut" : pc(h.f, 1)}</td></tr>`).join("");
  let stat = "";
  if (st.baza_n) {
    stat = `Pe istoricul disponibil (${esc(st.perioada || "")}), ${esc(S.sem?.dupa || "")}: ` +
      (st.cump_n ? `după ${st.cump_n} semnale de cumpărare, prețul era mai sus în ${Math.round(st.cump_ok / st.cump_n * 100)}% din cazuri; ${S.sem?.demo === "intraday" ? "într-un moment oarecare" : "într-o zi oarecare"}, în ${Math.round(st.baza_sus / st.baza_n * 100)}%. ` : "") +
      (st.vanz_n ? `După ${st.vanz_n} semnale de vânzare, era mai jos în ${Math.round(st.vanz_ok / st.vanz_n * 100)}%; ${S.sem?.demo === "intraday" ? "într-un moment oarecare" : "într-o zi oarecare"}, în ${Math.round(st.baza_jos / st.baza_n * 100)}%.` : "");
  }
  const demo = x.sl != null ? `<div class="demo"><b>Pentru DEMO (${esc(S.sem?.demo || "")}):</b> preț de referință ${nr(x.pret, x.zec)}${esc(x.suf)} ·
    SL ${nr(x.sl, x.zec)} (distanță ${nr(Math.abs(x.pret - x.sl), x.zec)}) · TP ${nr(x.tp, x.zec)} (distanță ${nr(Math.abs(x.tp - x.pret), x.zec)}).
    În xStation aplică distanțele pe prețul XTB și volumul din fișa de ordin.</div>` : "";
  return `<div class="det"><ul>${x.motive.map((m) => `<li>${esc(m)}</li>`).join("")}<li>${esc(x.text_stiri || "")}</li></ul>
   ${grafic(x)}<div class="leg"><span><i style="background:#1d2327"></i>Preț</span><span><i style="background:#2f7bd8"></i>Media de ${de((S.sem?.ma || [50])[0])} ${esc(S.sem?.unit || "zile")}</span><span><i style="background:#c8642a"></i>Media de ${de((S.sem?.ma || [0, 200])[1])} ${esc(S.sem?.unit || "zile")}</span><span class="up">▲ cumpărare</span><span class="dn">▼ vânzare</span></div>
   ${tab ? `<table><tr><th>Semnal tehnic</th><th>Moment</th><th>Preț</th><th>Prețul ${esc(S.sem?.dupa || "")}</th></tr>${tab}</table>` : ""}
   <div class="small">Suport (minimul ultimelor ${de(S.sem?.rng || 20)} ${esc(S.sem?.unit || "zile")}): ${nr(x.suport, x.zec)}${esc(x.suf)}. Rezistență (maximul): ${nr(x.rezistenta, x.zec)}${esc(x.suf)}. Mișcarea obișnuită pe o lumânare: ${nr(x.miscare, x.zec)}${esc(x.suf)} (${nr(x.miscare_pct, 2)}%).</div>
   ${demo}<div class="small" style="margin-top:6px">${stat}</div></div>`;
}
function grafic(x) {
  const g = x.grafic; if (!g || !g.p?.length) return "";
  const mic = window.innerWidth < 640; const W = mic ? 420 : 760, H = mic ? 220 : 240, R = mic ? 58 : 62, T = 10, B = 26, n = g.p.length;
  const vals = [...g.p, ...g.m50, ...g.m200].filter((v) => v != null);
  let lo = Math.min(...vals), hi = Math.max(...vals); const pad = (hi - lo) * 0.05 || 1; lo -= pad; hi += pad;
  const X = (i) => (i / (n - 1)) * (W - R), Y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const linie = (arr, col, w) => { let d = "", up = false; arr.forEach((v, i) => { if (v == null) { up = false; return; } d += `${up ? "L" : "M"}${X(i).toFixed(1)},${Y(v).toFixed(1)}`; up = true; }); return `<path d="${d}" fill="none" stroke="${col}" stroke-width="${w}"/>`; };
  let ax = "";
  for (let k = 0; k <= 3; k++) { const v = hi - pad - (k / 3) * (hi - lo - 2 * pad); const y = Y(v);
    ax += `<line x1="0" x2="${W - R}" y1="${y}" y2="${y}" stroke="#e6e9eb"/><text x="${W - R + 6}" y="${y + 4}" font-size="11" fill="#555">${nr(v, x.zec)}</text>`; }
  if (g.d[0].includes("T")) {
    let ziua = "", k = 0; const pas = Math.max(1, Math.ceil(new Set(g.d.map((d) => d.slice(0, 10))).size / 6));
    g.d.forEach((d, i) => { const z = new Date(d).toDateString(); if (z !== ziua) { if (ziua && k++ % pas === 0) ax += `<text x="${X(i)}" y="${H - 6}" font-size="11" fill="#555">${zi(d)}</text>`; ziua = z; } });
  } else {
    let luna = -1; const pas = n > 150 ? 2 : 1;
    g.d.forEach((d, i) => { const m = +d.slice(5, 7) - 1; if (m !== luna) { if (luna !== -1 && m % pas === 0) ax += `<text x="${X(i)}" y="${H - 6}" font-size="11" fill="#555">${n > 150 ? LUNI[m] : zi(d)}</text>`; luna = m; } });
  }
  const idx = Object.fromEntries(g.d.map((d, i) => [d, i]));
  const mk = (x.marcaje || []).filter((m) => m.d in idx).map((m) => { const cx = X(idx[m.d]), cy = Y(m.p);
    return m.t > 0 ? `<path d="M${cx},${cy - 7} l6,10 h-12z" fill="#1e8e4e"/>` : `<path d="M${cx},${cy + 7} l6,-10 h-12z" fill="#d64545"/>`; }).join("");
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Grafic ${esc(x.nume)}">${ax}${linie(g.m200, "#c8642a", 1.6)}${linie(g.m50, "#2f7bd8", 1.6)}${linie(g.p, "#1d2327", 1.4)}${mk}</svg>`;
}

async function schimbaTf(tf) {
  S.tf = tf; ls.set("tf", tf); S.deschis = {};
  if (S.cacheTf[tf]) { S.sem = S.cacheTf[tf]; deseneaza(); }
  try { S.sem = S.cacheTf[tf] = await ia(`semnale_${tf}.json`); } catch (e) { S.sem = S.cacheTf[tf] = {}; }
  deseneaza();
}

// ---------------------------------------------------------------- alerte în aplicație
function butonAlerte() {
  const on = ls.get("alerte", false) && "Notification" in window && Notification.permission === "granted";
  const b = $("#alerte"); b.textContent = on ? "Alerte (pornite)" : "Alerte (oprite)"; b.classList.toggle("on", on);
}
$("#alerte").onclick = async () => {
  if (!("Notification" in window)) { alert("Telefonul sau browserul acesta nu permite alerte din pagină. Notificările din oră în oră vin oricum în aplicația ntfy."); return; }
  if (ls.get("alerte", false)) { ls.set("alerte", false); butonAlerte(); return; }
  const p = await Notification.requestPermission();
  ls.set("alerte", p === "granted"); butonAlerte();
  if (p === "granted") arata("Alerte pornite", "Te anunț aici când apare un semnal nou sau o știre importantă, cât timp aplicația e deschisă.");
};
async function arata(titlu, corp) {
  try { const reg = await navigator.serviceWorker?.getRegistration(); if (reg) return reg.showNotification(titlu, { body: corp, icon: "icons/icon-192.png" }); new Notification(titlu, { body: corp }); } catch (e) { /* ignorat */ }
}
function alerte(vechi) {
  if (!ls.get("alerte", false) || !("Notification" in window) || Notification.permission !== "granted") return;
  const vazute = new Set(ls.get("vazute", []));
  if (!vazute.size) { ls.set("vazute", S.stiri.slice(0, 300).map((x) => x.id)); return; }
  const noi = S.stiri.filter((x) => x.imp >= 6 && !vazute.has(x.id) && Date.now() - new Date(x.d) < 3 * 3600e3).slice(0, 3);
  noi.forEach((x) => arata("Știre importantă", x.t));
  if (vechi) {
    const st = Object.fromEntries((vechi.instrumente || []).map((x) => [x.id, x.status]));
    (S.sem?.instrumente || []).filter((x) => st[x.id] && st[x.id] !== x.status).forEach((x) => arata(`Semnal ${x.nume}`, `${st[x.id]} → ${x.status} (scor ${semn(x.final)})`));
  }
  ls.set("vazute", [...vazute, ...S.stiri.slice(0, 300).map((x) => x.id)].slice(-1500));
}

// ---------------------------------------------------------------- pornire
function deseneaza() { antet(); filele(); if (S.tab === "Semnale") semnaleTab(); else stiriTab(); butonAlerte(); }
S.tab = TABS.includes(ls.get("tab", "Toate")) ? ls.get("tab", "Toate") : "Toate";
S.tf = TFS.some((x) => x[0] === ls.get("tf", "swing")) ? ls.get("tf", "swing") : "swing";
ls.set("vazute", ls.get("vazute", []));
incarca();
setInterval(incarca, 5 * 60 * 1000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) incarca(); });
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
