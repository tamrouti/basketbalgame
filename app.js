"use strict";
const $ = s => document.querySelector(s), main = $("#blad"), venster = $("#venster");
const esc = x => String(x ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
let V, S, id, tab = "vandaag", bezig = false, ruil = {ander: "", geef: new Set(), krijg: new Set(), pgeef: new Set(), pkrijg: new Set()}, zk = {weg: "", pos: "", let_op: "cijfer", uit: null, laadt: false}, termijn = {}, sorteer = "pts", tops = {conf: "", team: ""}, tikker;
const T = t => V.teams[t], P = i => S.sp[i] || S.lichting[i];
const naam = t => `<span class="blok" style="background:${esc(T(t).kleur)}"></span>${esc(T(t).naam)}`;
const kl = c => c >= 80 ? "c1" : c >= 70 ? "c2" : "";
const cijfer = i => { const c = P(i).c; return Array.isArray(c) ? `<span class="cijfer">${c[0] === c[1] ? c[0] : `${c[0]}–${c[1]}`}</span>` : `<span class="cijfer ${kl(c)}">${c}</span>`; };
const groei = i => { const k = P(i).kan; return k ? (k[0] === k[1] ? k[0] : `${k[0]}–${k[1]}`) : "–"; };
const u = (k, tekst) => `<span class="u" tabindex="0" data-u="${k}">${tekst}</span>`;
const mln = x => x ? x.toFixed(1).replace(".", ",") + " mln" : "–";
const pos = {G: "Guard", F: "Forward", C: "Center"};
const plek = i => [...P(i).pos].join("/");
const conf = t => T(t).conf === "Oost" ? "East" : "West";
const vol = i => Array.isArray(P(i).c) ? (P(i).c[0] + P(i).c[1]) / 2 : P(i).c;
const speler = i => `<button class="tekst" data-doe="speler" data-i="${esc(i)}">${esc(P(i).naam)}</button>`;
const letsel = i => S.blessure[i] ? ` <span class="fout klein">geblesseerd (${S.blessure[i]})</span>` : "";
// een speeldag is niet altijd een kalenderdag: het seizoen loopt tot half april, en in de play-offs zit er steeds een rustdag tussen
const kalender = d => !S.zeven ? d : d <= S.dagen ? Math.round(d * 174 / S.dagen) : 178 + (d - S.dagen) * 2;
const datum = d => new Date(new Date(S.start + "T12:00").getTime() + kalender(d) * 864e5).toLocaleDateString("nl-NL", {day: "numeric", month: "short"});
const gem = (i, k) => { const s = S.stat[i]; return s && s.w ? (s[k] / s.w).toFixed(1) : "–"; };
const perc = (i, a, b) => { const s = S.stat[i]; return s && s[b] ? Math.round(100 * s[a] / s[b]) + "%" : "–"; };

// een melding of nieuwsregel brengt je naar de pagina waar je er iets mee kunt
const SOORT = {training: "training", contract: "markt", ruil: "selectie", blessure: "selectie", voorstel: "vandaag", serie: "series", stand: "stand", topspelers: "spelers", draft: "draft", bestuur: "board", loopbaan: "kampioenen", record: "kampioenen", sfeer: "selectie", staf: "scouting", live: "selectie"};
function bestemming(tekst, soort) {
  const t = SOORT[soort] || (/ontwikkel/i.test(tekst) ? "training" : /geblesseerd/.test(tekst) ? "selectie" : /ruilperiode|trade deadline/.test(tekst) ? "ruilen" : /ronde is klaar|^Serie|kampioen!/.test(tekst) ? "series" : /speelplan/.test(tekst) ? "plan" : "");
  return t === "series" && !S?.series.length ? "kampioenen" : t === "draft" && S?.fase !== "draft" ? "selectie" : t;
}
function meld(t, naar = "", fout = false) {
  const m = $("#melding"), kan = naar && naar !== tab;
  m.innerHTML = kan ? `<button data-doe="tab" data-i="${naar}">${esc(t)} <u>Bekijk</u></button>` : fout ? `<span class="teken" aria-hidden="true">✕</span><span>${esc(t)}</span>` : esc(t);
  m.classList.toggle("knop", !!kan); m.classList.toggle("nietgoed", fout); m.classList.add("toon"); clearTimeout(meld.t); meld.t = setTimeout(() => m.classList.remove("toon"), fout ? 10000 : kan ? 9000 : 3500);
}
async function api(p, b) {
  if (window.DEEL) return DEEL(p, b);
  const r = await fetch("/api/" + p, b ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(b)} : {});
  const j = await r.json(); if (!r.ok) throw new Error(j.fout || "Er ging iets mis."); return j;
}
const doe = async (p, b = {}) => { const j = await (window.SAMEN?.aan ? SAMEN.doe : window.MEE?.heeft(id) ? MEE.doe : api)(p, {id, team: S.team, ...b}); if (j.spel) { S = j.spel; zk.uit = null; } return j; };

async function start() {
  V = await api("vast");
  id = location.hash.slice(1);
  if (id.startsWith("samen=")) { const h = id.slice(6); id = ""; if (window.SAMEN && await SAMEN.begin(h)) return; }
  if (id.startsWith("solo=")) { const h = id.slice(5); id = window.MEE ? await MEE.begin(h) : ""; history.replaceState(null, "", "#" + id); }
  else if (id && window.MEE) { const r = await MEE.haal(id); if (r.id !== id) history.replaceState(null, "", "#" + r.id); id = r.id; if (r.m) meld(r.m); }
  if (id) try { S = await api("spel?id=" + encodeURIComponent(id)); } catch { id = ""; }
  id ? teken() : kiezen();
}

async function kiezen() {
  window.SAMEN?.sluit(); S = null; const l = await api("lijst");
  $("#menu").innerHTML = ""; kleur("#0a4f7a", "#f2b632");
  $("#kop").innerHTML = `<div class="kop"><div><h1>Basketbalgame</h1><p>Kies een team en bouw jaren door.</p></div></div>`; topbalk(); voet();
  const rij = V.startteams, later = Object.keys(V.teams).filter(t => !rij.includes(t)).sort((a, b) => V.aanzien[a] - V.aanzien[b]);
  main.innerHTML = (l.length ? `<section><h2>Verder spelen</h2><ul>${l.map(x => `<li class="rij"><span>${naam(x.team)} <span class="zacht">${x.jaar}-${String(x.jaar + 1).slice(2)}, ${x.w}–${x.v}${x.titels ? `, ${x.titels}× kampioen` : ""}</span></span><span class="knoppen"><button class="klein" data-doe="wis" data-i="solo:${esc(x.id)}">Verwijder</button>${window.MEE?.knop(x.id) || ""}<button data-doe="open" data-i="${esc(x.id)}">Openen</button></span></li>`).join("")}</ul></section>` : "") + (window.SAMEN?.kaart() || "") +
    `<section><h2>${window.SAMEN?.beschikbaar ? "Alleen spelen" : "Nieuwe loopbaan"}</h2><p class="zacht">Je begint op 20 oktober 2026 met de echte rosters en leeftijden. De cijfers van spelers lopen tot en met ${new Date(V.tot + "T12:00").toLocaleDateString("nl-NL", {day: "numeric", month: "long", year: "numeric"})}. Salarissen en toekomstige draftspelers zijn verzonnen.${V.fictief ? " De namen van spelers en clubs zijn licht aangepast." : ""} Als nieuwe manager begin je bij een klein team. Bouw een naam op, dan willen grotere teams je hebben.</p>
    <div class="teams">${rij.map(t => teamkeuze("nieuw", t, `Aanzien ${V.aanzien[t]} · markt ${ster(V.grootte[t])}`)).join("")}</div><details class="meerregels"><summary>Teams die je later kunt verdienen</summary><div class="teams">${later.map(t => teamkeuze("", t, `Aanzien ${V.aanzien[t]} · markt ${ster(V.grootte[t])}`, "disabled")).join("")}</div></details></div></section>`;
  window.SAMEN?.ververs?.().catch(() => {});            // met wie, welk team en hoe het ervoor staat
}

const THEMAS = {club: ["Clubkleuren", "In de twee kleuren van je team"], buitenveld: ["Buitenveld", "Blauw en wit, zoals een veld op straat"], scorebord: ["Scorebord", "Zwart met gele cijfers"], retro: ["Retro pc", "Blauw en geel, zoals managergames van toen"]};
function themas() {
  const nu = document.documentElement.dataset.thema;
  venster.innerHTML = `<div class="rij" style="margin-bottom:14px"><h2 style="margin:0">Kies een thema</h2><button data-doe="sluit">Sluiten</button></div><div class="themas">${Object.entries(THEMAS).map(([k, [n, u]]) => `<button data-thema="${k}" data-doe="kiesthema" data-i="${k}" aria-pressed="${k === nu}"><b>${n}</b><span class="klein zacht">${u}</span><span class="staal"><span>Speler</span><span class="cijfer c1">86</span><span class="cijfer c2">74</span><span class="goed">+3</span></span></button>`).join("")}</div>
    <p class="zacht klein" style="margin:14px 0 0">Je keuze blijft bewaard op dit apparaat. Buitenveld en Clubkleuren volgen de lichte of donkere stand van je apparaat.</p>`;
  venster.open || venster.showModal();
}
function kleur(a, b) {
  const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)), st = document.documentElement.style;
  const licht = c => c.map(x => x / 255).map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4).reduce((n, x, i) => n + x * [.2126, .7152, .0722][i], 0);
  // lichte teamkleuren donkerder maken tot witte tekst goed leesbaar is; op de tweede kleur zwart of wit, wat het best leest
  let k = rgb(a); while (licht(k) > .18) k = k.map(x => x * .97);
  st.setProperty("--team", `rgb(${k.map(Math.floor)})`); st.setProperty("--team2", b); st.setProperty("--opteam2", licht(rgb(b)) > .179 ? "#000000" : "#ffffff");
}

const TABS = {vandaag: "Overzicht", selectie: "Roster", plan: "Speelplan", training: "Training", scouting: "Scouting", ruilen: "Trades", markt: "Contracten", stand: "Stand", spelers: "Topspelers", kampioenen: "Geschiedenis", board: "Board", uitleg: "Uitleg", ik: "Mijn pagina"};
const GROEPEN = {vandaag: ["Overzicht", ["vandaag"]], team: ["Team", ["selectie", "plan", "training"]], transfers: ["Front office", ["draft", "ruilen", "markt", "scouting"]], competitie: ["Competitie", ["series", "stand", "spelers", "kampioenen"]], board: ["Board", ["board"]]};
let laatst = {};
// de smalle balk bovenaan elke pagina: links het menu, rechts jouw naam
const ikNaam = () => { if (S && window.SAMEN?.aan) return S.managers[S.team].naam; try { return localStorage.getItem("naam") || V.manager; } catch { return V.manager; } };
function topbalk() {
  const k = (doe, n, i = "") => `<button data-doe="${doe}" data-i="${i}">${n}</button>`, stap = !S || S.ontslag ? "" : window.SAMEN?.aan ? SAMEN.meer() : S.fase === "seizoen" ? k("speel", "Speel tot de play-offs", "einde") : S.fase === "playoffs" ? k("speel", "Speel tot de finale klaar is", "einde") : "";
  $("#top").innerHTML = `<div><details class="meer"><summary aria-label="Menu" title="Menu"><i></i></summary><div>${stap}${S && window.MEE && !SAMEN.aan ? MEE.knop() : ""}${k("weg", S ? "Andere spellen" : "Naar het begin")}${k("ik", "Mijn pagina")}${k("uitleg", "Uitleg")}${k("thema", "Thema")}${k("versies", "Wat is nieuw")}</div></details><span class="merk">Basketbalgame</span><button class="ikke" data-doe="ik">${window.SAMEN?.maker() ? `<span class="rol-label">Maker</span>` : ""}<span>${esc(ikNaam())}</span></button></div>`;
}
const RONDE = ["", "eerste ronde", "tweede ronde", "conferentiefinale", "finale"];
// wat er gebeurt als je drukt: staat als tweede regel op de knop
const duels = n => `${n} ${n === 1 ? "wedstrijd" : "wedstrijden"}`;
function straks(wat) {
  const x = S.komend[0], n = S.selectie[S.team].length, weg = Object.keys(S.eigen).length;
  if (wat === "duel") { const thuis = x.thuis === S.team, wie = esc(T(thuis ? x.uit : x.thuis).naam); return `${datum(x.dag)}, ${thuis ? "thuis tegen" : "uit bij"} ${wie}`; }
  if (S.fase === "seizoen") return `Tot ${datum(S.halte.dag)}, ${duels(S.halte.duels)}: ${S.halte.waarom}`;
  if (S.fase === "playoffs") return S.komend.length ? `Speelt de ${RONDE[S.ronde]} uit` : S.series.at(-1).some(x => Object.keys(S.managers).some(t => [x.a, x.b].includes(t))) ? `${RONDE[S.ronde][0].toUpperCase() + RONDE[S.ronde].slice(1)} zonder jou` : "Speelt de play-offs uit";
  if (S.fase === "klaar") return "Oordeel van het bestuur, dan de draft";
  const bod = Object.keys(S.bod).length;
  if (wat === "ronde" && bod) return `Let op: ${bod === 1 ? "1 speler met een bod vertrekt" : `${bod} spelers met een bod vertrekken`}`;
  if (wat === "ronde") return S.ronde < 3 ? "Andere teams tekenen spelers, prijzen dalen" : "Laatste ronde: daarna sluit de markt";
  if (n > 15) return `Kan nog niet: ${n} spelers, maximaal 15`;
  if (n < 13) return `Kan nog niet: ${n} spelers, minimaal 13`;
  return weg ? `Let op: ${weg} eigen ${weg === 1 ? "speler vertrekt" : "spelers vertrekken"}` : S.ronde < 4 ? "Slaat de rest van de zomer over" : "Je roster is klaar";
}
function knoppen() {
  const k = (doe, i, n, h, uitleg) => `<button class="${h ? "hoofd " : ""}${uitleg ? "tweeregels" : ""}" data-doe="${doe}" data-i="${i}">${uitleg ? `<span>${n}</span><small>${uitleg}</small>` : n}</button>`;
  if (window.SAMEN?.aan) return "";                     // die staan in de rij met deelnemers
  if (S.ontslag) return "";
  if (S.fase === "seizoen" || S.fase === "playoffs") return k("speel", "verder", "Verder", 1, straks("verder")) + (S.komend.length ? k("speel", "duel", "Volgende wedstrijd", 0, straks("duel")) : "");
  if (S.fase === "klaar") return k("naarzomer", "", "Naar de zomer", 1, straks("verder"));
  if (S.fase === "draft") return (S.draft[0].wie ? "" : k("draftstart", "", "Begin de draft", 1, "Stopt als jij mag kiezen")) + k("draftstaf", "", "Laat je staf kiezen", 0, "Dan is de draft meteen klaar");
  return (S.ronde < 4 ? k("zomer", "", "Volgende ronde", 1, straks("ronde")) : "") + k("begin", "", "Start seizoen", S.ronde >= 4, straks("begin"));
}
function teken() {
  const t = S.team, s = S.stand[t]; kleur(T(t).kleur, T(t).kleur2);
  const plek = S[T(t).conf.toLowerCase()].indexOf(t) + 1;
  const fase = {seizoen: () => `${s.w}–${s.v}, plaats ${plek} in ${conf(t)}. ${datum(S.dag)}`, playoffs: () => `${s.w}–${s.v}. Play-offs, ${RONDE[S.ronde]}`, klaar: () => `${s.w}–${s.v}. Seizoen afgelopen`,
    draft: () => `Draft ${S.jaar + 1}`, zomer: () => S.ronde < 4 ? `Zomer ${S.jaar + 1}, ronde ${S.ronde} van 3` : `Zomer ${S.jaar + 1}, de markt is gesloten`}[S.fase]();
  $("#kop").innerHTML = `<div class="kop">${embleem(t)}<div><h1>${esc(T(t).stad)} ${esc(T(t).naam)}</h1><p>${S.seizoen}. ${fase}</p></div><div class="knoppen">${knoppen()}</div></div>`;
  const tabs = {...TABS, ...(S.series.length ? {series: "Play-offs"} : {}), ...(S.fase === "draft" ? {draft: "Draft"} : {})}; if (!tabs[tab]) tab = "vandaag";
  const groep = Object.keys(GROEPEN).find(k => GROEPEN[k][1].includes(tab)), sub = groep ? GROEPEN[groep][1].filter(k => tabs[k]) : []; if (groep) laatst[groep] = tab;
  $("#menu").innerHTML = `<div>${Object.entries(GROEPEN).map(([k, [n]]) => `<button data-doe="groep" data-i="${k}" ${k === groep ? 'aria-current="true"' : ""}>${n}</button>`).join("")}</div>` +
    (sub.length > 1 ? `<div class="sub">${sub.map(k => `<button data-doe="tab" data-i="${k}" ${k === tab ? 'aria-current="page"' : ""}>${tabs[k]}</button>`).join("")}</div>` : "");
  topbalk(); voet();
  main.innerHTML = (window.SAMEN?.aan && tab !== "ik" ? SAMEN.balk() : "") + (S.ontslag && tab !== "ik" ? ontslag() : ({vandaag, selectie, plan, training, scouting, ruilen, markt, stand, spelers, series, kampioenen, board, draft, ik: ikBlad, uitleg: uitlegBlad}[tab])());
  if (bezig) document.querySelectorAll("header button").forEach(b => b.disabled = true);
}
// een voorstel voor een trade, van een andere manager of van een computerteam
const wieTeam = t => S.managers[t] ? esc(S.managers[t].naam) : `de ${esc(T(t).naam)}`;
function voorstellen() {
  return S.voorstel.map(v => { const mij = v.aan === S.team, ander = mij ? v.van : v.aan, [kr, ge, pk, pg] = mij ? [v.geef, v.krijg, v.pgeef, v.pkrijg] : [v.krijg, v.geef, v.pkrijg, v.pgeef], som = r => r.reduce((a, i) => a + P(i).loon, 0);
    const wat = (r, p) => `<ul>${r.map(i => `<li class="rij"><span>${speler(i)} <span class="zacht klein">${plek(i)}, ${P(i).lt} jaar, ${mln(P(i).loon)}, nog ${P(i).jaren} jaar</span></span>${cijfer(i)}</li>`).join("")}${p.map(x => `<li>${u("keuze", "Draft pick")}: ${esc(pickNaam(x))}</li>`).join("")}</ul>`, w = wieTeam(ander);
    return `<section class="voorstel"><h2>${mij ? `${w[0].toUpperCase() + w.slice(1)} ${S.managers[ander] ? "stelt" : "stellen"} een trade voor` : `Je voorstel aan ${w}`}</h2>${v.echt ? `<p class="zacht klein">Deze trade is in de echte NBA gedaan. Hier beslis jij.</p>` : ""}<div class="twee" style="gap:18px"><div><h3>Jij krijgt</h3>${wat(kr, pk)}</div><div><h3>Jij geeft</h3>${wat(ge, pg)}</div></div>
      ${v.fout ? `<ul class="regels">${regel(0, esc(v.fout))}</ul>` : `<p class="klein">${mij ? zeges(v.zeges) + ". " : ""}<span class="zacht">Salaris: jij geeft ${mln(som(ge))} en krijgt ${mln(som(kr))}.${v.tot && S.fase === "seizoen" ? ` Geldig tot ${datum(v.tot)}.` : ""}</span></p>`}
      <div class="knoppen">${mij ? `<button class="hoofd" ${v.fout ? "disabled" : ""} data-doe="antwoord" data-i="${v.id}:1">Aannemen</button><button data-doe="tegenbod" data-i="${v.id}">Pas het aan</button><button data-doe="antwoord" data-i="${v.id}:0">Afwijzen</button>` : `<button data-doe="antwoord" data-i="${v.id}:0">Trek in</button>`}</div></section>`; }).join("");
}
const ontslag = () => `<section><h2>Je bent ontslagen</h2><p>Je miste het ultimatum en het vertrouwen is op. Met een reputatie van ${S.reputatie} willen deze teams met je verder. Je score gaat mee.</p><div class="teams">${S.ontslag.keus.map(t => teamkeuze("baan", t, `${S.stand[t].w}–${S.stand[t].v} · aanzien ${Math.round(S.aanzien[t])}`)).join("")}</div></section>`;

const uitslag = r => { const w = r.s[0] > r.s[1]; return `<li class="rij"><span>${w ? "<b>" : ""}${naam(r.thuis)} ${r.s[0]}${w ? "</b>" : ""} – ${w ? "" : "<b>"}${r.s[1]} ${naam(r.uit)}${w ? "" : "</b>"}</span>${r.nr ? `<button class="klein" data-doe="duel" data-i="${r.nr}">Bekijk</button>` : ""}</li>`; };
const balk = (n, tekst) => `<div class="balk" role="img" aria-label="${tekst || Math.round(n) + " van 100"}"><i style="width:${Math.max(2, Math.min(100, n))}%"></i></div>`;
// de laatste vijf en de volgende vijf wedstrijden onder elkaar
function wedstrijden() {
  const t = S.team, waar = h => `<td class="l">${h ? "Home" : "Away"}</td>`;
  const oud = S.gespeeld.filter(d => [d.thuis, d.uit].includes(t)).slice(0, 5).reverse().map(d => { const h = d.thuis === t, [a, b] = h ? d.s : [d.s[1], d.s[0]];
    return `<tr><td class="l">${datum(d.dag)}</td>${waar(h)}<td class="l">${naam(h ? d.uit : d.thuis)}</td><td><button class="tekst" data-doe="duel" data-i="${d.nr}" aria-label="${a > b ? "Gewonnen" : "Verloren"}, ${a}–${b}. Bekijk de wedstrijd"><span class="${a > b ? "goed" : "fout"}">${a > b ? "W" : "L"}</span> ${a}–${b}</button></td></tr>`; });
  const straks = S.komend.slice(0, 5).map((d, n) => { const h = d.thuis === t, o = h ? d.uit : d.thuis;
    return `<tr class="${n ? "" : "volgende"}"><td class="l">${datum(d.dag)}</td>${waar(h)}<td class="l">${naam(o)} <span class="zacht klein">${S.stand[o].w}–${S.stand[o].v}</span></td><td>${n ? d.nodig === false ? `<span class="zacht klein">zo nodig</span>` : "–" : `<span class="next">Next game</span>`}</td></tr>`; });
  return `<section><h2>Wedstrijden</h2>${oud.length + straks.length ? `<table class="komend"><thead><tr><th class="l">Datum</th><th class="l">Waar</th><th class="l">Tegen</th><th>Uitslag</th></tr></thead><tbody>${[...oud, ...straks].join("")}</tbody></table>` : `<p class="zacht">Er staan geen wedstrijden op het programma.</p>`}</section>`;
}
// in de draft en de zomer: hoe je ervoor staat met je contracten, in plaats van oude wedstrijden
function zomerblad() {
  const n = S.selectie[S.team].length, eig = Object.keys(S.eigen).sort((a, b) => P(b).c - P(a).c), af = S.selectie[S.team].filter(i => P(i).jaren <= 1).sort((a, b) => P(b).c - P(a).c), l = S.fase === "zomer" ? eig : af;
  return `<section><h2>Je contracten</h2>${capbalk()}<p>Je hebt ${n} spelers. Bij de start moeten dat er 13 tot 15 zijn.</p>${l.length ? `<h3>${S.fase === "zomer" ? "Wachten op een contract" : "Hun contract loopt af"}</h3><ul>${l.slice(0, 6).map(i => `<li class="rij"><span>${speler(i)} <span class="zacht klein">${plek(i)}, ${P(i).lt} jaar</span></span><span>${cijfer(i)}${S.eigen[i] ? ` <span class="klein ${S.bod[i] ? "bod" : ""}">${S.bod[i] ? "Bod " : ""}${mln(Math.min(...Object.values(S.eigen[i])))}</span>` : ""}</span></li>`).join("")}</ul>${l.length > 6 ? `<p class="zacht klein">En nog ${l.length - 6}.</p>` : ""}` : ""}<div class="knoppen" style="margin-top:12px"><button data-doe="tab" data-i="markt">Naar Contracten</button></div></section>`;
}
// tien regels; nieuws van andere clubs krijgt er hooguit zes zolang er genoeg over je eigen team is
function nieuws() {
  const max = Math.max(6, 10 - S.nieuws.filter(n => !n.liga).length); let l = 0;
  return `<section><h2>Laatste nieuws</h2><ul class="nieuws">${S.nieuws.filter(n => !n.liga || ++l <= max).slice(0, 10).map(n => { const b = bestemming(n.tekst, n.soort), nu = n.jaar === S.jaar && n.dag;
    const groot = /kampioen!$|ontslagen|^Ultimatum|voor de titel/.test(n.tekst);
    return `<li class="${n.liga || n.soort === "manager" ? "" : "eigen"} ${groot ? "groot" : n.soort === "blessure" ? "stil" : ""}"><span class="zacht klein">${nu ? datum(n.dag) : ""}</span><span>${b && b !== tab ? `<button class="tekst" data-doe="tab" data-i="${b}">${esc(n.tekst)}</button>` : esc(n.tekst)}</span></li>`; }).join("")}</ul><p class="zacht klein" style="margin:10px 0 0">Met een streep: over jouw team.</p></section>`;
}
function vandaag() {
  const t = S.team, k = S.komend[0]; let kop = "", tegen = "";
  if (S.kampioen && S.fase === "klaar") kop = `<section class="kampioen"><h1>${S.kampioen === t ? "Je bent kampioen!" : "De " + esc(T(S.kampioen).naam) + " zijn kampioen"}</h1><p>Ga naar de zomer om aan volgend seizoen te bouwen.</p></section>`;
  else if (S.fase === "draft") kop = `<section><h2>De draft</h2><p>Zestig nieuwe spelers, twee rondes. ${S.draft.filter(d => d.team === t && !d.wie).length ? "Jij kiest als nummer " + S.draft.filter(d => d.team === t && !d.wie).map(d => d.nr).join(" en ") + "." : "Je hebt geen keuzes meer."} Hoe beter je scouts keken, hoe smaller de marges.</p></section>`;
  else if (S.fase === "zomer") kop = `<section><h2>${S.ronde < 4 ? "De markt is open" : "De markt is gesloten"}</h2><p>${S.ronde < 4 ? "Leg eigen spelers vast en haal free agents bij Contracten. Elke ronde dalen de prijzen, maar andere teams kopen ook." : "Je kunt nog spelers voor een lager bedrag halen. Begin daarna het seizoen."}</p></section>`;
  else if (k) { const o = k.thuis === t ? k.uit : k.thuis, [a, v] = S.plannen[o]; tegen = `<section><h2>Next game: ${k.thuis === t ? "thuis tegen" : "uit bij"} de ${esc(T(o).naam)}</h2><p>Ze spelen ${u("sys:" + a, V.aanval[a][0])} en verdedigen met ${u("sys:" + v, V.verd[v][0])}, met een ${u("rotatie", "rotatie")} van ${S.rotaties[o]} man.${T(k.thuis).zaal ? ` De wedstrijd is in ${esc(T(k.thuis).zaal)}.` : ""}</p><p class="klein" style="margin:0">Beste spelers: ${S.selectie[o].filter(i => !S.blessure[i]).sort((a, b) => P(b).c - P(a).c).slice(0, 3).map(i => speler(i) + " " + cijfer(i)).join(", ")}</p></section>`; }
  return voorstellen() + (S.fase === "seizoen" ? ultimatum(1) : "") + (S.aanbod.length ? `<section><h2>Een ander team wil je hebben</h2><p>${S.aanbod.map(naam).join(" en ")} ${S.aanbod.length > 1 ? "willen" : "wil"} je als manager.</p><div class="knoppen"><button data-doe="tab" data-i="board">Bekijk het aanbod</button></div></section>` : "") + kop + `<div class="twee">${["draft", "zomer"].includes(S.fase) ? zomerblad() : wedstrijden()}${nieuws()}</div>` + tegen;
}

const tegels = r => `<dl class="tegels">${r.map(([n, x]) => `<div><dt>${n}</dt><dd>${x}</dd></div>`).join("")}</dl>`;
const ster = n => `<span class="sterren" role="img" aria-label="markt ${n} van 5">${"●".repeat(n)}<i>${"●".repeat(5 - n)}</i></span>`;
const teamkeuze = (doe, t, onder, uit) => `<button data-doe="${doe}" data-i="${t}" ${uit || ""}>${embleem(t)}<span>${esc(T(t).stad)} ${esc(T(t).naam)}</span><span class="zacht klein">${onder}</span></button>`;
function ultimatum(kort) {
  const b = S.bestuur, x = b?.ultimatum, s = S.stand[S.team]; if (!x) return "";
  const w = s.w - x.w, n = s.w + s.v - x.van, rest = x.duels - n, nog = x.zeges - w;
  return `<section class="ultimatum"><h2>Ultimatum van het bestuur</h2><p>Win ${x.zeges} van ${x.duels} wedstrijden. Nu: ${w} zeges uit ${n}. ${nog <= 0 ? "Gehaald." : nog > rest ? "Dat lukt niet meer." : `Nog ${nog} nodig uit ${duels(rest)}.`}</p>${balk(100 * w / x.zeges, `${w} van ${x.zeges} zeges`)}<p class="zacht klein" style="margin:10px 0 0">Mis je het en sta je na het seizoen onder de 25 vertrouwen, dan word je ontslagen.</p>${kort ? `<div class="knoppen"><button data-doe="tab" data-i="board">Naar Board</button></div>` : ""}</section>`;
}
function board() {
  const b = S.bestuur, s = S.stand[S.team], n = s.w + s.v, rust = ["zomer", "draft"].includes(S.fase), ronde = S.series.filter(r => r.some(x => [x.a, x.b].includes(S.team))).length;
  const vrij = S.koers_vrij, ik = S.tussenstand.find(x => x.nr === S.nr), l = S.loopbaan, som = k => l.reduce((a, x) => a + x[k], 0);
  const doel = (h, stand, p, tekst) => `<div class="doel"><div class="rij"><b>${h}</b><span>${stand}</span></div>${balk(p, tekst || h + ": " + stand.replace(/<[^>]+>/g, ""))}</div>`;
  const tempo = Math.round(82 * s.w / Math.max(1, n)), v = b.vertrouwen, zone = v > 75 ? ["Sterk", "Je mag het bestuur een keer per jaar iets vragen."] : v >= 40 ? ["Normaal", "Het bestuur laat je je werk doen."] : v >= 25 ? ["Zorgen", "Onder de 40 krijg je een ultimatum."] : ["Gevaar", b.gemist ? "Sta je hier na het seizoen nog, dan word je ontslagen." : "Ontslag volgt alleen na een gemist ultimatum."];
  const kaart = k => { const d = V.koers_doel[k], uit = {winnen: ["Minstens de tweede ronde", "2 stafpunten erbij"], meedoen: ["Geen extra eis", "Gewoon budget"], opbouwen: ["38% van de minuten voor spelers tot 25 jaar", "1 scout erbij"]}[k], op = k === "opbouwen" && b.opbouw >= 3;
    return `<button class="koers" data-doe="koers" data-i="${k}" aria-pressed="${b.koers === k}" ${!vrij || op ? "disabled" : ""}><b>${V.koers[k]}</b><span>${S.fase === "seizoen" && S.dag === 0 ? `Doel: ${Math.max(10, Math.min(66, b.verwacht + d - (b.gunst === "geduld" ? 5 : 0)))} zeges` : d ? `Doel: ${Math.abs(d)} zeges ${d > 0 ? "hoger" : "lager"}` : "Doel: wat het bestuur verwacht"}</span><span>${uit[0]}</span><span>Hard cap ${mln(S.hard_koers[k])}</span><span>${uit[1]}</span>${op ? `<span class="fout">Mag hooguit drie jaar op rij</span>` : ""}</button>`; };
  return ultimatum() + (S.aanbod.length ? `<section><h2>Een ander team wil je hebben</h2><p>Stap je over, dan begin je daar met 60 vertrouwen. Je reputatie en score gaan mee. Beslis voordat de draft begint.</p><div class="teams">${S.aanbod.map(t => teamkeuze("overstap", t, `${S.stand[t].w}–${S.stand[t].v} · aanzien ${Math.round(S.aanzien[t])}`)).join("")}</div></section>` : "") +
    `<section><h2>${u("koers", "Afspraak met het bestuur")}</h2><p class="zacht">${vrij ? "Kies hoe hoog je inzet. Vanaf de eerste wedstrijd ligt de afspraak vast." : "De afspraak ligt vast tot de zomer."}</p><div class="koersen">${["winnen", "meedoen", "opbouwen"].map(kaart).join("")}</div></section>${S.eigenaar ? `<section><h2>${u("eigenaar", `Eigenaar: ${V.eigenaar[S.eigenaar][0].toLowerCase()}`)}</h2><p>${V.eigenaar[S.eigenaar][1]}</p>${S.opdracht ? `<h3>${u("opdracht", "Opdracht voor drie jaar")}</h3><p>${S.opdracht.tekst} ${S.opdracht.klaar ? `<b class="goed">Gehaald.</b> Je volgende opdracht komt in de zomer van ${S.opdracht.tot + 1}.</p>` : `Je hebt tot en met ${S.opdracht.tot}-${String(S.opdracht.tot + 1).slice(2)}.${S.opdracht.nodig > 1 ? ` Gelukt: ${S.opdracht.tel} van ${S.opdracht.nodig}.` : ""}</p>`}` : `<p class="zacht">Bij de start van het seizoen krijg je een opdracht voor drie jaar.</p>`}</section>` : ""}
    <div class="twee"><section><h2>Doelstellingen ${S.seizoen}</h2>${rust ? `<p>Het nieuwe doel volgt bij de start van het seizoen.</p>` : doel(u("doel", `${b.zeges} zeges`), `${s.w} van ${b.zeges}`, 100 * s.w / b.zeges, `${s.w} van ${b.zeges} zeges`) + `<p class="klein ${n > 9 ? tempo >= b.zeges ? "goed" : "fout" : "zacht"}">${n === 82 ? s.w >= b.zeges ? "Doel gehaald." : "Doel niet gehaald." : n > 9 ? `Op dit tempo kom je uit op ${tempo} zeges.` : "Na tien wedstrijden zie je hier of je op schema ligt."}</p>` +
      (b.verwacht > b.roster && b.roster ? `<p class="klein zacht">Bij je roster passen ${b.roster} zeges. Het bestuur wil vooruitgang en vraagt er ${b.verwacht}.</p>` : "") + (b.plus >= 1 ? `<p class="klein zacht">Je versterkte je roster tijdens het seizoen. Daarom ging het doel ${Math.round(b.plus)} omhoog.</p>` : "") +
      (b.koers === "winnen" ? doel("Minstens de tweede ronde", ronde > 1 ? "Gehaald" : S.fase === "seizoen" ? "Nog te spelen" : ronde ? "In de eerste ronde" : "Niet gehaald", ronde * 50) : b.koers === "opbouwen" ? doel("Minuten voor spelers tot 25 jaar", `${S.jong}%, nodig is 38%`, S.jong / .38) : "") +
      `<p class="klein">Divisie: ${S.divisie.indexOf(S.team) + 1}e van 5. ${n && S.divisie[0] === S.team ? "De winnaar krijgt 5 punten." : "Winnen levert 5 punten op."}</p>`}</section>
    <section><h2>${u("vertrouwen", "Vertrouwen")}</h2>${doel(zone[0], `${v} van 100`, v, `Vertrouwen ${v} van 100`)}<p>${zone[1]}</p><p class="zacht klein">Het bestuur oordeelt rond Kerst, vlak voor de trade deadline en na de play-offs. Ontslag kan alleen in de zomer.</p>
      ${b.gunst ? `<p class="klein">Dit jaar gevraagd: ${V.gunst[b.gunst][0].toLowerCase()}.</p>` : v > 75 && !["playoffs", "klaar"].includes(S.fase) ? `<h3>${u("gunst", "Vraag iets aan het bestuur")}</h3><p class="klein zacht">Eén keer per jaar. Het kost ${V.gunstprijs} vertrouwen.</p><div class="vragen">${Object.entries(V.gunst).filter(([k]) => k === "budget" || (k === "staf" ? S.staf_open : S.fase !== "seizoen" || S.dag < 101)).map(([k, [n, x]]) => `<button data-doe="gunst" data-i="${k}"><b>${n}</b><span class="klein">${x}</span></button>`).join("")}</div>` : ""}</section></div>
    <section><h2>Voortgang van je loopbaan</h2>${tegels([[u("score", "Managerscore"), ik.score], [u("reputatie", "Reputatie"), S.reputatie], ["Dit seizoen", ik.seizoen], ["Zeges", som("w") + (rust ? 0 : s.w)], ["Play-offs gehaald", l.filter(x => x.uitslag !== "Geen play-offs").length + (!rust && ronde ? 1 : 0)], ["Titels", ik.titels]])}
    <p class="klein">${naam(S.team)}: ${u("aanzien", "aanzien")} ${Math.round(S.aanzien[S.team])}, markt ${ster(V.grootte[S.team])}. ${rust ? "" : `${u("par", "Gemiddeld")} haalt een manager hier ${Math.round(S.par)} zeges. Alles daarboven telt extra voor je score.`}</p>
    ${l.length ? `<div class="rol"><table><thead><tr><th class="l">Seizoen</th><th class="l">Team</th><th>W–L</th><th>Doel</th><th class="l">Resultaat</th><th>Vertrouwen</th><th>Score</th></tr></thead><tbody>${[...l].reverse().map(x => `<tr><td class="l">${x.jaar}-${String(x.jaar + 1).slice(2)}</td><td class="l">${naam(x.team)}</td><td>${x.w}–${x.v}</td><td>${x.doel}</td><td class="l">${x.uitslag}${x.divisie ? ", divisiewinnaar" : ""}${x.opdracht ? ", opdracht gehaald" : ""}</td><td>${x.vertrouwen}</td><td><b>${x.score}</b></td></tr>`).join("")}</tbody></table></div>` : `<p class="zacht">Na je eerste seizoen staat hier per jaar hoe het ging.</p>`}</section>`;
}
// de geschiedenis van deze competitie: prijzen per seizoen, records en de eregalerij
function kampioenen() {
  const a = S.archief, jr = j => `${j}-${String(j + 1).slice(2)}`, wie = x => x ? `${esc(x[0])} <span class="zacht klein">${esc(T(x[1]).naam)}${x[2] == null ? "" : ` (${String(x[2]).replace(".", ",")})`}</span>` : "–", r = Object.entries(V.records).filter(([k]) => a.records[k]);
  return `<section><h2>Prijzen</h2>${S.historie.length ? `<div class="rol"><table><thead><tr><th class="l">Seizoen</th><th class="l">Kampioen</th><th class="l">MVP</th><th class="l">Topscorer</th><th class="l">Beste verdediger</th><th class="l">Beste nieuwkomer</th><th class="l">Grootste sprong</th></tr></thead><tbody>${[...S.historie].reverse().map(x => `<tr><td class="l">${jr(x.jaar)}</td><td class="l">${naam(x.kampioen)}</td><td class="l">${wie(x.mvp)}</td><td class="l">${wie(x.scorer)}</td><td class="l">${wie(x.verdediger)}</td><td class="l">${wie(x.talent)}</td><td class="l">${wie(x.sprong && [x.sprong[0], x.sprong[1], "+" + x.sprong[2]])}</td></tr>`).join("")}</tbody></table></div>` : `<p class="zacht">Na het eerste seizoen staan hier de kampioen en de beste spelers.</p>`}</section>
    <div class="twee"><section><h2>Records</h2>${r.length ? `<ul>${r.map(([k, n]) => { const x = a.records[k]; return `<li class="rij"><span>${n}<br><span class="zacht klein">${x.wie ? esc(x.wie) + ", " : ""}${esc(T(x.team).naam)}, ${jr(x.jaar)}</span></span><b class="score">${String(x.x).replace(".", ",")}</b></li>`; }).join("")}</ul>` : ""}<p class="zacht klein">${r.length ? `Bijgehouden vanaf ${a.sinds[1] ? "het lopende" : "het begin van"} seizoen ${jr(a.sinds[0])}.` : "De records komen vanaf de volgende wedstrijd."}</p></section>
    <section><h2>${u("eer", "Eregalerij")}</h2>${a.eer.length ? `<ul>${[...a.eer].reverse().map(x => `<li><b>${esc(x.naam)}</b> <span class="zacht klein">gestopt na ${jr(x.jaar)}</span><br><span class="klein">${x.teams.map(t => esc(T(t).naam)).join(", ")}. Hoogste cijfer ${x.top}, tot ${String(x.punten).replace(".", ",")} punten per wedstrijd${x.mvp ? `, ${x.mvp}× MVP` : ""}.</span></li>`).join("")}</ul>` : `<p class="zacht">Grote spelers krijgen hier een plek als ze stoppen.</p>`}</section></div>`;
}

// jouw pagina: alle spellen, scores en instellingen op dit apparaat
let mijn = null;
function liveKaart() {
  const l = S.live, mag = !window.SAMEN?.aan || SAMEN.maker(), dag = d => new Date(d + "T12:00").toLocaleDateString("nl-NL", {day: "numeric", month: "long"});
  const jul = window.SAMEN?.aan ? "jullie" : "je", x = l.zelfde || !l.nu;
  return `<section><h2>${u("live", "Live NBA")} voor de ${esc(T(S.team).naam)}</h2><p>${l.aan ? `Aan. ${x ? `${jul === "je" ? "Je" : "Jullie"} spel volgt de echte NBA${l.nu ? ` tot en met ${dag(l.nu)}` : ""}.` : "Maar je spel zit in een ander seizoen dan de echte NBA. Nu gebeurt er dus niets."}` : "Uit. Er telt alleen wat er in het spel gebeurt."}</p>
    ${x ? `<ul class="klein"><li><b>Cijfers</b>: speelt iemand in het echt beter of slechter, dan hier ook.</li><li><b>Blessures</b>: wie er in het echt niet bij is, mist ook hier wedstrijden.</li><li><b>Trades</b>: computerteams doen de echte trades op de echte dag. ${jul === "je" ? "Gaat het om je eigen team, dan beslis je zelf." : "Gaat het om een team van een van jullie, dan beslist die manager zelf."}</li></ul><p class="zacht klein">${l.aan && l.nu && S.fase === "seizoen" && !l.volgt ? "Je speelt nu voorbij de laatste echte wedstrijddag. Blessures en trades komen daarom uit de simulatie, tot de echte NBA je inhaalt." : "Speel je verder dan de laatste echte wedstrijddag, dan neemt de simulatie blessures en trades over."}</p>` : ""}${mag ? `<div class="knoppen"><button data-doe="live" data-i="${l.aan ? 0 : 1}">${l.aan ? "Zet uit" : "Zet aan"}</button></div>` : `<p class="zacht klein">Alleen de maker kan dit veranderen.</p>`}</section>`;
}
const FASE = {seizoen: "Regulier seizoen", playoffs: "Play-offs", klaar: "Seizoen afgelopen", draft: "Draft", zomer: "Zomer"};
function ikBlad() {
  let n = ""; try { n = localStorage.getItem("naam") || ""; } catch {}
  const alle = mijn ? [...mijn.samen.map(x => ({...x, samen: 1})), ...mijn.solo] : [], met = alle.filter(x => x.team && x.score != null), som = k => met.reduce((a, x) => a + (x[k] || 0), 0);
  const rij = x => `<tr class="${x.samen ? x.code === window.SAMEN?.code ? "ik" : "" : x.id === id ? "ik" : ""}"><td class="l">${x.team ? naam(x.team) : "Nog geen team"}${x.samen ? ` <span class="rol-label ${x.maker ? "" : "stil"}">${x.maker ? "Maker" : "Deelnemer"}</span>` : ""}<br><span class="zacht klein">${x.samen ? `Met ${esc(x.met || "nog niemand")}${SAMEN.sinds(x.sinds)}` : "Alleen"}</span><span class="smal klein"><br>${x.zet ? "<b>Jij bent aan zet</b>" : x.fase ? `${x.seizoen}, ${FASE[x.fase].toLowerCase()}` : "Wacht op de start"}</span></td><td class="l breed">${x.fout ? esc(x.fout) : x.fase ? `${x.seizoen}<br><span class="zacht klein">${FASE[x.fase]}</span>` : "Wacht op de start"}${x.zet ? `<br><b class="klein">Jij bent aan zet</b>` : ""}</td><td class="breed">${x.w == null ? "–" : `${x.w}–${x.v}`}</td><td class="breed">${x.titels ?? "–"}</td><td><b>${x.score ?? "–"}</b></td><td class="breed">${x.plek ? `${x.plek} van ${x.van}` : "–"}</td><td><button class="klein" data-doe="${x.samen ? "kameropen" : "open"}" data-i="${esc(x.samen ? x.code : x.id)}">Openen</button> <button class="klein" data-doe="wis" data-i="${x.samen ? "samen" : "solo"}:${esc(x.samen ? x.code : x.id)}">Verwijder</button></td></tr>`;
  return `<section id="mijnpagina"><h2>${esc(ikNaam())}</h2>${mijn ? tegels([["Spellen", alle.length], ["Seizoenen", som("seizoenen")], ["Titels", som("titels")], ["Score, alles samen", som("score")]]) : `<p role="status">Je spellen worden opgehaald.</p>`}</section>
    ${mijn ? `<section><h2>Je spellen</h2>${alle.length ? `<div class="rol"><table><thead><tr><th class="l">Team</th><th class="l breed">Seizoen</th><th class="breed">W–L</th><th class="breed">Titels</th><th>Score</th><th class="breed">Plek</th><th></th></tr></thead><tbody>${alle.map(rij).join("")}</tbody></table></div>` : `<p>Je hebt nog geen spellen.</p>`}<div class="knoppen" style="margin-top:14px"><button data-doe="weg">Nieuw spel</button></div></section>` : ""}
    ${window.MEE?.kaart() || ""}${S && window.SAMEN?.aan ? SAMEN.toegang() : ""}
    ${S ? liveKaart() : ""}
    <section><h2>Instellingen</h2><div class="keus" style="margin:0"><label>Je naam<input data-ikke maxlength="24" autocomplete="nickname" value="${esc(n)}" placeholder="${esc(V.manager)}"></label><label>Thema<button data-doe="thema" style="text-align:left">${THEMAS[document.documentElement.dataset.thema]?.[0] || "Kies een thema"}</button></label></div><p class="zacht klein" style="margin:12px 0 0">${window.SAMEN?.beschikbaar ? "Een nieuwe naam geldt voor competities waar je hierna aan begint. " : ""}Naam en thema worden op dit apparaat bewaard.</p></section>`;
}

const sfeerKleur = i => { const x = S.sfeer[i]?.[0] ?? 60; return x < 35 ? "fout" : x >= 70 ? "goed" : ""; };
function selectie() {
  const boos = S.selectie[S.team].filter(i => S.sfeer[i]?.[0] < 45 && S.sfeer[i][1]);
  const pl = S.plan, fit = S.volgorde.filter(i => !S.blessure[i]);
  return `<section><div class="rij"><h2>Roster</h2><span>${S.selectie[S.team].length} spelers, ${mln(S.loonsom)}</span></div>
    <label class="vink"><input type="checkbox" data-auto ${pl.auto ? "checked" : ""}> Je assistent bepaalt de opstelling</label>
    <div class="rol"><table><thead><tr>${pl.auto ? "" : `<th class="l">Volgorde</th>`}<th class="l">Speler</th><th>Pos</th><th>Lft</th><th>Cijfer</th><th>Kan worden</th><th>Fris</th>${S.acht ? "<th>Tevreden</th>" : ""}<th>MIN</th><th>PTS</th><th>REB</th><th>AST</th><th>Salaris</th><th>Jaren</th></tr></thead><tbody>${S.volgorde.map((i, n) => { const r = S.stat[i], f = fit.indexOf(i), p = P(i);
      return `<tr class="${n === 5 ? "grens" : ""}">${pl.auto ? "" : `<td class="l"><button class="klein" data-doe="op" data-i="${n}" aria-label="${esc(p.naam)} omhoog" ${n ? "" : "disabled"}>↑</button> <button class="klein" data-doe="neer" data-i="${n}" aria-label="${esc(p.naam)} omlaag" ${n < S.volgorde.length - 1 ? "" : "disabled"}>↓</button></td>`}<td class="l">${speler(i)}${letsel(i)}</td><td>${plek(i)}</td><td>${p.lt}</td><td>${cijfer(i)}</td><td>${groei(i)}</td><td class="${S.moe[i] > 55 ? "fout" : ""}">${Math.round(100 - S.moe[i])}</td>${S.acht ? `<td class="${sfeerKleur(i)}">${S.sfeer[i]?.[0] ?? "–"}</td>` : ""}<td>${r ? gem(i, "min") : f < 0 ? "–" : S.minuten[f] || 0}</td><td>${gem(i, "pts")}</td><td>${r ? ((r.orb + r.drb) / r.w).toFixed(1) : "–"}</td><td>${gem(i, "ast")}</td><td>${mln(p.loon)}</td><td>${p.jaren}</td></tr>`; }).join("")}</tbody></table></div>${boos.length ? `<h3 style="margin-top:16px">${u("sfeer", "Niet tevreden")}</h3><ul>${boos.map(i => `<li>${speler(i)} ${S.sfeer[i][1]}.</li>`).join("")}</ul>` : ""}</section>`;
}

// op een smal scherm wordt een tabel die niet past een lijst, met de kolomkop voor elk getal
const smal = () => matchMedia("(max-width:600px)").matches;
function pasTabellen() {
  document.querySelectorAll(".rol>table:not(.rekening):not(.lees)").forEach(t => {
    t.classList.remove("lijst"); if (!smal() || t.scrollWidth <= t.parentElement.clientWidth + 1) return;
    const k = [...t.querySelectorAll("thead th")].map(x => x.textContent.trim()); t.classList.add("lijst");
    t.querySelectorAll("tbody tr").forEach(r => [...r.children].forEach((c, n) => { const s = ["Speler", "Seizoen", "Tussenstand", ""].includes(k[n]); c.dataset.l = s || c.querySelector("select,button:not(.tekst)") ? "" : k[n]; c.classList.toggle("naamcel", ["Speler", "Seizoen", "Tussenstand"].includes(k[n])); }));
  });
}
new MutationObserver(pasTabellen).observe(document.body, {childList: true, subtree: true});
addEventListener("resize", pasTabellen);
const heel = new Set();                                 // lange lijsten waarvan je op je telefoon alles wilt zien
const kort = (naam, l, n = 10) => !smal() || heel.has(naam) || l.length <= n + 2 ? [l, ""] : [l.slice(0, n), `<div class="knoppen" style="margin-top:12px"><button data-doe="allemaal" data-i="${naam}">Toon alle ${l.length}</button></div>`];
const vouw = (titel, inhoud) => smal() ? `<section class="vouw"><details><summary><h2>${titel}</h2></summary>${inhoud}</details></section>` : `<section><h2>${titel}</h2>${inhoud}</section>`;

const oordeel = x => x > 1.2 ? ["past heel goed", "goed"] : x > .35 ? ["past goed", "goed"] : x > -.35 ? ["past redelijk", "zacht"] : x > -1.2 ? ["past matig", "fout"] : ["past slecht", "fout"];
function plan() {
  const pl = S.plan, kies = (k, n, o, uitleg) => `<label><span>${u({speeltijd: "minuten"}[k] || k, n)}</span><select data-plan="${k}">${Object.entries(o).map(([w, l]) => `<option value="${esc(w)}" ${String(pl[k] ?? "") === w ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>${uitleg ? `<span class="zacht klein">${uitleg}</span>` : ""}</label>`;
  const blok = (groep, titel, tekst) => `<section><h2>${titel}</h2><p class="zacht">${tekst}</p><div class="systemen">${Object.entries(V[groep]).map(([k, [n, uit]]) => { const plek = pl[groep].indexOf(k), [o, kl] = oordeel(S.past[k]);
    const sterk = groep === "aanval" ? Object.entries(V.tegen[k]).sort((a, b) => b[1] - a[1]) : Object.keys(V.aanval).map(a => [a, -V.tegen[a][k]]).sort((a, b) => b[1] - a[1]), nm = groep === "aanval" ? V.verd : V.aanval;
    const in1 = smal() && plek < 0, kop = in1 ? `<details class="systeem"><summary class="rij"><h3>${n}</h3><span class="klein ${kl}">${o}</span></summary>` : `<div class="systeem ${plek >= 0 ? "ik" : ""}"><div class="rij"><h3>${n}</h3><span class="klein ${kl}">${u("past", o)}</span></div>`;
    return `${kop}<p class="klein">${uit}</p><p class="klein zacht">Sterk tegen ${u("sys:" + sterk[0][0], nm[sterk[0][0]][0])}, zwak tegen ${u("sys:" + sterk.at(-1)[0], nm[sterk.at(-1)[0]][0])}.</p><p class="klein" style="margin-bottom:4px">${u("kennis", "Ingeslepen")}: ${Math.round(S.kennis[k])}</p>${balk(S.kennis[k])}
      <div class="knoppen" style="margin-top:10px"><button class="klein" data-doe="hoofdplan" data-i="${groep}:${k}" ${plek === 0 ? "disabled" : ""}>${plek === 0 ? "Hoofdsysteem" : "Maak hoofdsysteem"}</button>${plek === 0 ? "" : `<button class="klein" data-doe="tweede" data-i="${groep}:${k}">${plek === 1 ? "Haal weg als tweede" : "Als tweede"}</button>`}</div>${in1 ? "</details>" : "</div>"}`; }).join("")}</div></section>`;
  return blok("aanval", "Aanval", `Kies een ${u("hoofd", "hoofdsysteem")} en eventueel een ${u("tweede", "tweede")}. Je assistent kiest per tegenstander welke van de twee je speelt. Twee systemen maken je minder voorspelbaar, maar slijten langzamer in.`) +
    blok("verd", "Verdediging", "Een systeem dat bij je spelers past en jaren meegaat, is op termijn het sterkst. Nieuwe spelers moeten het weer leren.") +
    `<section><h2>Accenten</h2><div class="keus">${kies("tempo", "Tempo", V.tempo)}${kies("rebound", "Na een schot", V.rebound, "Vol op de rebound geeft de ander meer fast breaks.")}${kies("rotatie", "Grootte van de rotatie", V.rotatie, "Klein: je besten spelen meer en je systemen slijten sneller in, maar ze worden moe en raken eerder geblesseerd. Groot: iedereen blijft fris.")}${kies("speeltijd", "Wie krijgt de minuten", V.speeltijd, "Jong talent wordt beter van minuten, maar het kost nu wedstrijden.")}${kies("spil", "De aanval draait om", {"": "Niemand in het bijzonder", ...Object.fromEntries(S.volgorde.slice(0, 8).map(i => [i, P(i).naam]))})}</div></section>`;
}

const punten = (soort, d, w, min, max, tot, vast) => { const over = tot - Object.values(w).reduce((a, b) => a + b, 0);
  return `<p>${over ? `<b>Nog ${over} ${over === 1 ? "punt" : "punten"} te verdelen.</b> Je keuze gaat in als alles verdeeld is.` : `Alle ${tot} punten zijn verdeeld.`}</p>` + Object.entries(d).map(([k, [n, u]]) => `<div class="punt"><div><b>${n}</b><br><span class="zacht klein">${u}</span></div><div class="teller"><button class="klein" data-doe="punt" data-i="${soort}:${k}:-1" aria-label="${n} minder" ${vast || w[k] <= min ? "disabled" : ""}>−</button><b>${w[k]}</b><button class="klein" data-doe="punt" data-i="${soort}:${k}:1" aria-label="${n} meer" ${vast || w[k] >= max || over <= 0 ? "disabled" : ""}>+</button></div></div>`).join(""); };
let concept = {};
function training() {
  const tr = concept.training || S.training, d = S.doelen, n = S.staf.trainers;
  const v = S.nieuws.find(x => x.soort === "training" && x.jaar === S.jaar);
  return (v ? `<section><h2>Laatste ontwikkelverslag</h2><p>${esc(v.tekst.replace("Ontwikkeling. ", ""))} <span class="zacht klein">${datum(v.dag)}</span></p></section>` : "") + `<div class="twee"><section><h2>${u("punten", "Trainingsaccent")}</h2>${punten("training", V.training, tr, 0, 6, 10)}</section>
    <section><h2>${u("routine", "Routines")}</h2><p class="zacht">Kies er twee. Een routine werkt pas echt na een seizoen of twee. Stop je ermee, dan zakt hij snel weg.</p>${Object.entries(V.routines).map(([k, [nm, u]]) => `<label class="routine"><input type="checkbox" data-routine="${k}" ${S.gewoonte.includes(k) ? "checked" : ""}><span><b>${nm}</b><br><span class="zacht klein">${u}</span>${k in S.routine ? balk(S.routine[k]) : ""}</span></label>`).join("")}</section></div>
    <section><h2>${u("begeleiding", "Persoonlijke begeleiding")}</h2><p class="zacht">Je trainers begeleiden hooguit ${n} spelers persoonlijk. Nu ${Object.keys(d).length} van ${n}. Jonge spelers halen er het meest uit.</p><div class="rol"><table><thead><tr><th class="l">Speler</th><th>Lft</th><th>Cijfer</th><th>Kan worden</th><th class="l">Werkt aan</th></tr></thead><tbody>${[...S.selectie[S.team]].sort((a, b) => P(a).lt - P(b).lt || P(b).c - P(a).c).map(i => `<tr class="${d[i] ? "ik" : ""}"><td class="l">${speler(i)}</td><td>${P(i).lt}</td><td>${cijfer(i)}</td><td>${groei(i)}</td><td class="l"><select data-doel="${esc(i)}" aria-label="Doel voor ${esc(P(i).naam)}"><option value="">Gewone training</option>${Object.entries(V.doelen).map(([k, l]) => `<option value="${k}" ${d[i] === k ? "selected" : ""}>${l}</option>`).join("")}</select></td></tr>`).join("")}</tbody></table></div></section>`;
}

const wt = i => { const k = P(i).wt; return k > .8 ? "goed" : k > .5 ? "redelijk" : k > .25 ? "weinig" : "nauwelijks"; };
function scouting() {
  const st = concept.staf || S.staf, o = [["draft", `Draft ${S.jaar + 1}`], ["vrij", "Free agents"], ...Object.keys(V.teams).filter(t => t !== S.team).sort((a, b) => T(a).naam.localeCompare(T(b).naam)).map(t => [t, T(t).stad + " " + T(t).naam])];
  const l = Object.keys(S.lichting).sort((a, b) => mid(b) - mid(a));
  return `<div class="twee"><section><h2>${u("scout", "Scoutopdrachten")}</h2><p class="zacht">Cijfers, leeftijd en lengte van NBA-spelers zijn openbaar. Je scouts zoeken uit hoe ver iemand nog groeit en welke systemen hem liggen.</p>${Array.from({length: S.scoutplek}, (_, n) => `<label style="margin-bottom:12px">Scout ${n + 1}<select data-scout="${n}">${o.map(([k, nm]) => `<option value="${k}" ${(S.scouts[n] || "vrij") === k ? "selected" : ""}>${esc(nm)}</option>`).join("")}</select></label>`).join("")}</section>
    <section><h2>${u("punten", "Staf")}</h2><p class="zacht">${S.staf_open ? "Verdeel je budget voor dit jaar. Na de eerste speeldag ligt het vast." : "Je staf ligt vast tot de zomer."}</p>${punten("staf", V.staf, st, 1, 5, S.stafpunten, !S.staf_open)}</section></div>` + stafblad() +
    (l.length ? `<section><h2>Draft class ${S.jaar + 1}</h2><p class="zacht">Verzonnen spelers. Meer scouten geeft smallere marges.</p>${lichtingTabel(l)}</section>` : "");
}
// de drie hoofden van je staf, en in de zomer wie je kunt aannemen
function stafblad() {
  if (!S.mensen) return ""; const {staf, kandidaten: ka} = S.mensen;
  const kant = (rol, h) => `<p class="klein"><span class="goed">Sterk in ${V.hoofd[rol][1][h.plus][0].toLowerCase()}.</span> ${V.hoofd[rol][1][h.plus][1]}</p><p class="klein"><span class="fout">Zwak in ${V.hoofd[rol][1][h.min][0].toLowerCase()}.</span></p>`;
  return `<section><h2>${u("hoofden", "Wie leidt je staf?")}</h2><p class="zacht">${ka ? "Je mag nu één van de drie vervangen. Daarna kan het pas weer volgend jaar." : S.staf_open ? "Je hebt dit jaar al iemand vervangen. Volgende zomer kan het weer." : "In de zomer mag je één van de drie vervangen."}</p><div class="systemen">${Object.entries(V.hoofd).map(([rol, [nm]]) => `<div class="systeem ik"><p class="klein zacht" style="margin:0">${nm}</p><h3>${esc(staf[rol].naam)}</h3>${kant(rol, staf[rol])}${ka ? `<details class="meerregels"><summary>Kandidaten</summary>${ka[rol].map((h, n) => `<div style="margin-top:12px"><div class="rij"><b>${esc(h.naam)}</b><button class="klein" data-doe="hoofd" data-i="${rol}:${n}">Neem aan</button></div>${kant(rol, h)}</div>`).join("")}</details>` : ""}</div>`).join("")}</div></section>`;
}
const mid = i => { const p = P(i), k = p.kan || p.c; return .65 * (k[0] + k[1]) / 2 + .35 * (p.c[0] + p.c[1]) / 2; };
const lichtingTabel = (alle, kies) => { const [l, meer] = kort("lichting", alle, 12); return `<div class="rol"><table><thead><tr><th class="l">Speler</th><th>Pos</th><th>Lft</th><th>Lengte</th><th>Nu</th><th>Kan worden</th><th class="l">Bekend</th>${kies ? "<th></th>" : ""}</tr></thead><tbody>${l.map(i => `<tr><td class="l">${speler(i)}</td><td>${plek(i)}</td><td>${P(i).lt}</td><td>${P(i).cm}</td><td>${cijfer(i)}</td><td>${groei(i)}</td><td class="l">${wt(i)}</td>${kies ? `<td><button class="klein" data-doe="draftkies" data-i="${esc(i)}">Kies</button></td>` : ""}</tr>`).join("")}</tbody></table></div>${meer}`; };
function draft() {
  const nu = S.draft.find(d => !d.wie), mijn = nu && nu.team === S.team, bezigDraft = !!S.draft[0].wie || mijn;
  return `<section><h2>${mijn ? `Jij bent aan de beurt: nummer ${nu.nr}` : "De draft"}</h2>${bezigDraft ? "" : `<p>Begin de draft bovenaan. Het stopt als ${window.SAMEN?.aan ? "een manager" : "jij"} mag kiezen.</p>`}${lichtingTabel(Object.keys(S.lichting).sort((a, b) => mid(b) - mid(a)), mijn)}</section>
    <section><h2>Volgorde</h2><table><tbody>${S.draft.map(d => `<tr class="${d.team === S.team ? "ik" : ""}"><td class="l">${d.nr}. ${naam(d.team)}${d.van !== d.team ? ` <span class="zacht klein">via ${esc(T(d.van).naam)}</span>` : ""}</td><td class="l">${d.wie ? esc(d.wie) : ""}</td></tr>`).join("")}</tbody></table></section>`;
}

const ruilOpen = () => !(S.fase === "playoffs" || S.fase === "klaar" || (S.fase === "seizoen" && S.dag > S.deadline));
const pickNaam = k => { const [j, r, van] = k.split("-"); return `${r === "1" ? "eerste" : "tweede"} ronde ${j}${van !== S.team ? ` (${esc(T(van).naam)})` : ""}`; };
const zeges = z => Math.abs(z) < .3 ? "Dit seizoen ongeveer even sterk" : `Dit seizoen ${z > 0 ? "sterker" : "zwakker"}: ${z > 0 ? "+" : "−"}${Math.abs(z).toFixed(1).replace(".", ",")} zeges over 82 wedstrijden`;
const maat = x => { const k = zk.uit.maat, u = zk.uit.lat; if (!k || k === "cijfer") return "";
  if (k === "plan") return `<p class="klein">Je speelplan ligt hem ${x > 1 ? "goed" : x > .3 ? "redelijk" : "matig"}, denken je scouts.</p>`;
  return `<p class="klein">${k === "talent" ? `Kan ongeveer ${x} worden` : `${esc(V.let_op[k])}: ${x} van 20${u != null ? `, nu ${u}` : ""}`}</p>`; };
function kandidaat(x) {
  const p = P(x.id), b = x.bod, t = b.ander, som = r => r.reduce((a, i) => a + P(i).loon, 0);
  return `<div class="systeem"><div class="rij"><h3>${speler(x.id)}</h3>${cijfer(x.id)}</div><p class="klein">${naam(t)}, ${plek(x.id)}, ${p.lt} jaar, ${mln(p.loon)}, nog ${p.jaren} jaar${letsel(x.id)}</p>${maat(x.maat)}
    <p class="klein"><b>Jij geeft:</b> ${[...b.geef.map(i => `${esc(P(i).naam)} (${P(i).c})`), ...b.pgeef.map(pickNaam)].join(", ")}</p>${b.krijg.length > 1 ? `<p class="klein"><b>Komt mee:</b> ${b.krijg.slice(1).map(i => `${esc(P(i).naam)} (${P(i).c})`).join(", ")}</p>` : ""}
    <p class="klein zacht">Salaris: ${mln(som(b.geef))} weg, ${mln(som(b.krijg))} terug.</p><p class="klein ${b.zeges >= .3 ? "goed" : b.zeges <= -.3 ? "fout" : "zacht"}">${u("zeges", zeges(b.zeges))}</p><div class="knoppen"><button class="klein" data-doe="bekijkruil" data-i="${esc(x.id)}">Bekijk deze trade</button></div></div>`;
}
function ruilen() {
  if (!ruilOpen()) return `<section><h2>Trades</h2><ul class="regels">${regel(0, S.fase === "seizoen" ? `Traden. De trade deadline was ${datum(S.deadline)}.` : "Traden tijdens de play-offs.")}</ul><p style="margin:0">Na de play-offs kan het weer, vanaf de draft.</p></section>`;
  return ruil.ander ? ruiltafel() : zoeken();
}
function zoeken() {
  const ps = {G: "guard", F: "forward", C: "center"}, u = zk.uit, wie = i => esc(P(i).naam);
  const teams = Object.keys(V.teams).filter(t => t !== S.team).sort((a, b) => T(a).naam.localeCompare(T(b).naam));
  const ref = u && u.weg ? `${wie(u.weg)} (${P(u.weg).c})` : "";
  return `<section><h2>Wat wil je verbeteren?</h2><p class="zacht">Kies een positie of een speler. Je staf zoekt wie beter is en wat hij kost. Alles wat je te zien krijgt, mag volgens de regels.</p>
    <div class="systemen">${Object.entries(ps).map(([k, n]) => `<button class="positie ${zk.pos === k ? "ik" : ""}" data-doe="zoekpos" data-i="${k}" aria-pressed="${zk.pos === k}"><b>${pos[k]}</b><span class="klein ${S.posities[k] <= 10 ? "goed" : S.posities[k] > 20 ? "fout" : "zacht"}">Je basis is nummer ${S.posities[k]} van 30</span></button>`).join("")}</div>
    <div class="keus" style="margin:16px 0 0"><label>Of vervang een speler<select data-zoekweg><option value="">Kies een speler</option>${S.volgorde.map(i => `<option value="${esc(i)}" ${zk.weg === i ? "selected" : ""}>${wie(i)} (${plek(i)}, ${P(i).c})</option>`).join("")}</select></label>
    <label>Waar let je op?<select data-zoeklet>${Object.entries(V.let_op).map(([k, n]) => `<option value="${k}" ${zk.let_op === k ? "selected" : ""}>${n}</option>`).join("")}</select></label></div></section>` +
    (zk.laadt ? `<section><p>Je staf belt rond.</p></section>` : u ? `<section><h2>${u.rij.length ? `Haalbaar${ref ? `, beter dan ${ref}` : ""}` : "Niemand gevonden"}</h2>
      ${u.rij.length ? `<p class="zacht">Dit is het voordeligste bod waar het andere team ja op zegt. Je kunt het nog aanpassen.</p><div class="systemen">${u.rij.map(kandidaat).join("")}</div>` : `<p>Met wat je nu hebt, is er geen trade te maken${ref ? ` voor iemand die beter is dan ${ref}` : ""}. Let op iets anders of kijk bij de free agents.</p>`}
      ${u.nee.length ? `<p class="zacht" style="margin-top:14px">Beter, maar nu niet te krijgen.${[["salaris", "Hun salaris past niet binnen de regels"], ["bod", "Hun team wil meer dan jij kunt bieden"]].map(([k, t]) => { const l = u.nee.filter(x => x.reden === k); return l.length ? `<br>${t}: ${l.map(x => `${speler(x.id)} (${mln(P(x.id).loon)})`).join(", ")}.` : ""; }).join("")}</p>` : ""}</section>` : "") +
    `<section><h2>Zelf een trade maken</h2><div class="keus" style="margin:0"><label>Met welk team?<select data-ander><option value="">Kies een team</option>${teams.map(t => `<option value="${t}">${esc(T(t).stad)} ${esc(T(t).naam)} (${S.managers[t] ? "van " + esc(S.managers[t].naam) : `${S.stand[t].w}–${S.stand[t].v}`})</option>`).join("")}</select></label></div></section>
    <div class="twee"><section><h2>Je salarisruimte</h2>${capbalk()}</section><section><h2>Wat mag er in een trade?</h2>${watMag("ruilen")}</section></div>`;
}
// wat mag je nu? Dezelfde balk en dezelfde regels bij Contracten en bij Trades
const regel = (ok, x) => `<li class="${ok ? "mag" : "magniet"}"><span class="teken" aria-hidden="true">${ok ? "✓" : "✕"}</span><span>${ok ? "" : `<span class="alleenlezer">Mag niet: </span>`}${x}</span></li>`;
function capbalk() {
  const som = S.loonsom, cap = S.plafond, hard = S.hard, max = Math.max(hard, som) * 1.04, soort = som <= cap ? "past" : som <= hard ? "krap" : "duur";
  return `<div class="capbalk cap ${soort}"><p class="capzin"><span class="label">${som <= cap ? `${mln(cap - som)} onder de salary cap` : som <= hard ? `${mln(som - cap)} boven de salary cap` : `${mln(som - hard)} boven de hard cap`}</span></p>
    <div class="meter" role="img" aria-label="Payroll ${mln(som)}, salary cap ${mln(cap)}, hard cap ${mln(hard)}"><i style="width:${100 * som / max}%"></i><s style="left:${100 * cap / max}%"></s><s style="left:${100 * hard / max}%"></s></div>
    <dl class="grenzen"><div><dt>${u("loonsom", "Payroll")}</dt><dd>${mln(som)}</dd></div><div><dt>${u("plafond", "Salary cap")}</dt><dd>${mln(cap)}</dd></div><div><dt>${u("hard", "Hard cap")}</dt><dd>${mln(hard)}</dd></div></dl></div>`;
}
function watMag(waar) {
  const n = S.selectie[S.team].length, over = S.plafond - S.loonsom, tot = S.hard - S.loonsom, r = [], terug = Math.min(26, tot + 20);
  if (waar === "markt") {
    r.push(over > S.minimum ? regel(1, `Free agents tot ${mln(over)} per seizoen.`) : regel(0, `Free agents die meer dan het minimumsalaris vragen. Daarvoor moet je payroll onder de salary cap blijven.`));
    r.push(tot >= S.minimum || n < 13 ? regel(1, `Free agents voor het minimumsalaris van ${mln(S.minimum)}${over > S.minimum ? "" : ", ook boven de salary cap"}.`) : regel(0, "Free agents voor het minimumsalaris: je zit tegen de hard cap aan."));
    if (S.fase === "zomer") r.push(tot > 0 ? regel(1, `Eigen spelers verlengen, ook boven de salary cap, zolang je payroll onder de hard cap blijft. Je hebt nog ${mln(tot)}.`) : regel(0, `Eigen spelers verlengen: je payroll ligt ${mln(-tot) === "–" ? "op" : "boven"} de hard cap.`));
  } else {
    r.push(regel(1, over > 0 ? `Tot ${mln(over)} meer salaris terugkrijgen dan je weggeeft. Kom je daarmee boven de salary cap, dan mag er hooguit een kwart plus 1 mln meer binnenkomen dan er weggaat.` : `Hooguit een kwart plus 1 mln meer salaris terugkrijgen dan je weggeeft. Geef je 20 mln weg, dan mag er nu ${mln(Math.max(20, terug))} terugkomen.`));
    r.push(regel(0, `Met een trade die salaris toevoegt boven de hard cap uitkomen. ${tot > 0 ? `Je hebt nog ${mln(tot)}.` : "Je zit er al aan, dus er mag niets bij."}`));
  }
  r.push(n < S.maximaal ? regel(1, `Nog ${S.maximaal - n} ${S.maximaal - n === 1 ? "speler" : "spelers"} erbij. Je hebt er ${n}, het maximum is nu ${S.maximaal}.`) : regel(0, `Een speler erbij: je roster is vol met ${n} van ${S.maximaal}.${waar === "markt" ? " Stuur eerst iemand weg." : " Geef evenveel spelers weg als je terugkrijgt."}`));
  return `<ul class="regels">${r.join("")}</ul><p class="klein zacht" style="margin:0">${waar === "ruilen" ? `De salarisregels gelden ook voor het andere team. ${S.fase === "seizoen" ? `Traden kan tot en met ${datum(S.deadline)}.` : "Traden kan de hele zomer."} ` : ""}<button class="tekst" data-doe="regels" data-i="${waar === "markt" ? "Contracten en salary cap" : "Trades"}">Alle regels</button></p>`;
}
function ruiltafel() {
  const lijst = (t, soort) => `<div class="rol"><table><thead><tr><th></th><th class="l">Speler</th><th>Salaris</th><th>Jaren</th><th>Cijfer</th><th>Kan</th><th>Pos</th><th>Lft</th></tr></thead><tbody>${[...S.selectie[t]].sort((a, b) => ruil[soort].has(b) - ruil[soort].has(a) || P(b).c - P(a).c).map(i => `<tr class="${ruil[soort].has(i) ? "ik" : ""}"><td class="l"><input type="checkbox" data-ruil="${soort}" value="${esc(i)}" aria-label="${esc(P(i).naam)}" ${ruil[soort].has(i) ? "checked" : ""}></td><td class="l">${speler(i)}${letsel(i)}${soort === "krijg" ? `<span class="klein past" data-past="${esc(i)}"></span>` : ""}</td><td>${mln(P(i).loon)}</td><td>${P(i).jaren}</td><td>${cijfer(i)}</td><td>${groei(i)}</td><td>${plek(i)}</td><td>${P(i).lt}</td></tr>`).join("")}</tbody></table></div>
    <h3 style="margin-top:14px">${u("keuze", "Draft picks")}</h3>${S.picks.filter(p => p[4] === t).map(([k, j, r, van]) => `<label class="vink"><input type="checkbox" data-ruil="p${soort}" value="${k}" ${ruil["p" + soort].has(k) ? "checked" : ""}> ${j}, ${r === 1 ? "eerste" : "tweede"} ronde${van !== t ? ` (van ${esc(T(van).naam)})` : ""}</label>`).join("") || `<p class="zacht">Geen.</p>`}`;
  return `<section><div class="rij"><h2>Trade met de ${esc(T(ruil.ander).naam)}</h2><button class="klein" data-doe="ruilterug">Terug naar zoeken</button></div><div id="uitkomst" aria-live="polite"></div></section>
    <div class="twee"><section><h2>Jij geeft</h2>${lijst(S.team, "geef")}</section><section><h2>Jij krijgt</h2>${lijst(ruil.ander, "krijg")}</section></div>
    <div class="tradebalk"><p id="oordeel"></p><button class="hoofd" data-doe="ruil" id="ruilknop" disabled>${S.managers[ruil.ander] ? "Voorstel sturen" : "Trade sluiten"}</button></div>`;
}
const STAND = {leeg: ["", "Kies wat je geeft en wat je krijgt"], fout: ["duur", "Deze trade mag niet"], nee: ["krap", "Dit mag, maar zij zeggen nee"], ja: ["past", "Dit mag, en zij gaan akkoord"]};
function uitkomst(r) {
  const [kl, kop] = r.stand === "ja" && S.managers[ruil.ander] ? ["past", "Dit mag. Je kunt het voorstellen"] : STAND[r.stand], [a, b] = r.rekening;
  const cel = (x, fout) => `<td class="${fout ? "fout" : ""}">${fout ? "✕ " : ""}${x}</td>`, rij = (n, f) => `<tr><td class="l">${n}</td>${f(a)}${f(b)}</tr>`, waar = x => x.na > x.hard ? "boven hard cap" : x.na > S.plafond ? "boven salary cap" : "onder salary cap";
  $("#uitkomst").innerHTML = `<div class="vonnis cap ${kl}"><p class="kopje">${kop}</p>${r.fout.length ? `<ul class="regels">${r.fout.map(x => regel(0, esc(x))).join("")}</ul>` : r.tekst ? `<p>${esc(r.tekst)}</p>` : ""}${r.stand === "nee" || r.stand === "ja" ? `<p class="klein">${zeges(r.zeges)}.</p>` : ""}</div>
    <div class="rol"><table class="rekening"><thead><tr><th></th><th>Jij</th><th>${esc(T(b.team).naam)}</th></tr></thead><tbody>${rij("Salaris weg", x => cel(mln(x.uit)))}${rij("Mag hooguit terug", x => cel(mln(x.max)))}${rij("Komt terug", x => cel(mln(x.erin), x.loonfout))}${rij("Payroll erna", x => `<td>${mln(x.na)}<br><span class="klein zacht">${waar(x)}</span></td>`)}${rij("Spelers erna", x => `<td class="${x.aantalfout ? "fout" : ""}">${x.aantalfout ? "✕ " : ""}${x.spelers}<br><span class="klein zacht">${x.laagst ? `${x.laagst} tot ${x.top} mag` : `hooguit ${x.top}`}</span></td>`)}</tbody></table></div>
    <details class="meerregels"><summary>Wat mag er in een trade?</summary>${watMag("ruilen")}</details>`;
  const o = $("#oordeel"); o.className = "cap " + kl; o.innerHTML = `<span class="label">${r.stand === "fout" ? a.loonfout || b.loonfout ? "Mag niet: te veel salaris" : a.aantalfout || b.aantalfout ? "Mag niet: aantal spelers" : "Mag niet" : r.stand === "leeg" ? "Kies aan beide kanten" : kop}</span>`;
  $("#ruilknop").disabled = !r.ok;
  // bij elke speler die je nog kunt kiezen: past zijn salaris er nu bij?
  const vrij = a.max - a.erin, begonnen = ruil.geef.size || S.loonsom < S.plafond;
  document.querySelectorAll("[data-past]").forEach(x => { const i = x.dataset.past, te = P(i).loon - vrij; x.className = "klein past" + (te > .05 ? " fout" : ""); x.textContent = !begonnen || ruil.krijg.has(i) ? "" : te > .05 ? `${mln(te)} te veel salaris` : "Salaris past"; x.classList.toggle("zacht", te <= .05); });
}
async function zoek() {
  if (!zk.pos && !zk.weg) return teken();
  zk.uit = null; zk.laadt = true; teken();
  try { zk.uit = await doe("zoek", {weg: zk.weg || null, pos: zk.pos || null, let_op: zk.let_op}); } finally { zk.laadt = false; teken(); }
}
function opTafel(b) { leeg("geef", "krijg", "pgeef", "pkrijg"); ruil.ander = b.ander; for (const k of ["geef", "krijg", "pgeef", "pkrijg"]) (b[k] || []).forEach(x => ruil[k].add(x)); tab = "ruilen"; teken(); peil(); scrollTo(0, 0); }
const bod = () => ({ander: ruil.ander, geef: [...ruil.geef], krijg: [...ruil.krijg], pgeef: [...ruil.pgeef], pkrijg: [...ruil.pkrijg]});
const leeg = (...k) => k.forEach(x => ruil[x].clear());
async function peil() {
  if (!$("#uitkomst")) return; $("#ruilknop").disabled = true; const nr = peil.nr = (peil.nr || 0) + 1;
  try { const r = await doe("peil", bod()); if (nr === peil.nr && $("#uitkomst")) uitkomst(r); }
  catch (e) { if (nr === peil.nr && $("#uitkomst")) $("#uitkomst").innerHTML = `<div class="vonnis cap duur"><p class="kopje">${esc(e.message)}</p></div>`; }
}

let alleenPast = false;
function markt() {
  const open = ["zomer", "seizoen"].includes(S.fase), eig = Object.keys(S.eigen).sort((a, b) => P(b).c - P(a).c), dood = S.dood.reduce((a, b) => a + b[0], 0), n = S.selectie[S.team].length;
  const vol = n >= S.maximaal, krap = S.fase === "seizoen" && n <= S.minimaal;
  const looptijd = (i, pr) => pr[termijn[i]] ? termijn[i] : Object.keys(pr).sort((a, b) => pr[a] - pr[b])[0];
  // zelfde regels als jaren.teken: eigen spelers tot de hard cap, anderen tot de salary cap of voor het minimumsalaris
  const ruimte = (i, pr, eigen) => { const x = pr[looptijd(i, pr)], som = S.loonsom + x - (eigen ? Math.min(...Object.values(pr)) : 0), grens = x <= S.minimum && n < 13 ? Infinity : eigen || x <= S.minimum ? S.hard : S.plafond;
    return som > grens + .05 ? ["duur", grens === S.hard ? "Boven hard cap" : "Boven salary cap", `Je payroll komt dan op ${mln(som)}, ${mln(som - grens)} boven de ${grens === S.hard ? "hard" : "salary"} cap van ${mln(grens)}.${grens === S.hard ? "" : ` Boven de salary cap mag je alleen eigen spelers vastleggen, of spelers voor het minimumsalaris van ${mln(S.minimum)}.`}`] : !eigen && som > S.plafond ? ["krap", "Mag voor het minimum", ""] : ["past", "Past", ""]; };
  const rij = (i, pr, eigen) => { const j = looptijd(i, pr), [k, t, waarom] = ruimte(i, pr, eigen), [kl, tekst] = vol ? ["duur", "Roster vol"] : [k, t];
    return `<tr class="cap ${kl}"><td class="l">${speler(i)}${eigen && S.bod[i] ? `<div class="klein bod">Bod van de ${esc(T(S.bod[i].team).naam)}: ${mln(S.bod[i].loon)}</div>` : ""}</td><td>${plek(i)}</td><td>${P(i).lt}</td><td>${cijfer(i)}</td><td>${groei(i)}</td><td class="l"><select data-termijn="${esc(i)}" aria-label="Contract voor ${esc(P(i).naam)}">${Object.entries(pr).map(([n, x]) => `<option value="${n}" ${n == j ? "selected" : ""}>${n} jaar, ${mln(x)}</option>`).join("")}</select></td><td class="l"><span class="label">${tekst}</span></td><td class="l">${kl === "duur" ? `<button class="klein" data-doe="waarom" data-i="${esc(vol ? `Je roster is vol: ${n} van ${S.maximaal} spelers. Stuur eerst iemand weg.` : waarom)}">Waarom niet?</button>` : `<button class="klein" data-doe="teken" data-i="${esc(i)}:${j}">Vastleggen</button>`}${eigen ? ` <button class="klein" data-doe="ontsla" data-i="${esc(i)}">Laat gaan</button>` : ""}</td></tr>`; };
  const vrij = open ? S.vrij.filter(i => S.prijs[i]) : [], kan = vrij.filter(i => ruimte(i, S.prijs[i])[0] !== "duur");
  const [vrijKort, vrijMeer] = kort("vrij", alleenPast ? vol ? [] : kan : vrij);
  const kop = `<thead><tr><th class="l">Speler</th><th>Pos</th><th>Lft</th><th>Cijfer</th><th>Kan worden</th><th class="l">Vraagt per seizoen</th><th class="l">Mag het?</th><th></th></tr></thead>`;
  const legenda = `<p class="klein legenda"><span class="cap past"><span class="label">Past</span></span> onder je salary cap <span class="cap krap"><span class="label">Minimum</span></span> mag ook boven de cap <span class="cap duur"><span class="label">Boven de cap</span></span> mag niet</p>`;
  return `<div class="twee"><section><h2>Je salarisruimte</h2>${capbalk()}${dood ? `<p class="klein zacht">Van je payroll gaat ${mln(dood)} naar spelers die je wegstuurde.</p>` : ""}</section>${open ? vouw("Wat mag je nu?", watMag("markt")) : `<section><h2>Wat mag je nu?</h2><ul class="regels">${regel(0, `Contracten sluiten. Dat kan weer in de zomer, na de draft.`)}</ul></section>`}</div>` +
    (eig.length ? `<section><h2>Eigen spelers zonder contract</h2><p class="zacht">Beslis voor je het seizoen begint, anders vertrekken ze. Tot die tijd telt hun vraagprijs mee in je payroll.</p>${Object.keys(S.bod).length ? `<p><b>Er is een bod.</b> Leg die spelers deze ronde vast voor minstens het geboden salaris, anders vertrekken ze.</p>` : S.zeven && S.ronde < 4 ? `<p class="zacht">Andere teams kunnen elke ronde een bod doen.</p>` : ""}<div class="rol"><table>${kop}<tbody>${eig.map(i => rij(i, S.eigen[i], 1)).join("")}</tbody></table></div></section>` : "") +
    (open ? `<section><h2>Free agents</h2>${legenda}<div class="rij"><p>${vol ? "Je roster is vol, dus nu kan er niemand bij." : `${kan.length} van deze ${vrij.length} kun je betalen.`}</p><label class="vink"><input type="checkbox" data-alleen ${alleenPast ? "checked" : ""}> Alleen wie mag</label></div><div class="rol"><table>${kop}<tbody>${vrijKort.map(i => rij(i, S.prijs[i])).join("")}</tbody></table></div>${vrijMeer}</section>` : "") +
    vouw("Lopende contracten", `<p class="zacht">${!open ? "Wegsturen kan weer in de zomer." : krap ? `Je hebt ${n} spelers en dat is het minimum tijdens het seizoen. Je kunt nu niemand wegsturen.` : "Contracten zijn gegarandeerd: stuur je iemand weg, dan blijft zijn salaris meetellen in je payroll."}</p><div class="rol"><table><thead><tr><th class="l">Speler</th><th>Lft</th><th>Cijfer</th><th>Salaris</th><th>Jaren</th><th class="l">Als je hem wegstuurt</th><th></th></tr></thead><tbody>${[...S.selectie[S.team]].sort((a, b) => P(b).loon - P(a).loon).map(i => `<tr><td class="l">${speler(i)}</td><td>${P(i).lt}</td><td>${cijfer(i)}</td><td>${mln(P(i).loon)}</td><td>${P(i).jaren}</td><td class="l zacht">${P(i).loon > S.minimum * 1.2 ? `Telt nog ${P(i).jaren} jaar mee` : "Telt niet meer mee"}</td><td><button class="klein" data-doe="ontsla" data-i="${esc(i)}" ${open && !krap ? "" : "disabled"}>Stuur weg</button></td></tr>`).join("")}</tbody></table></div>`);
}

let standsoort = "conf";
function stand() {
  const div = standsoort === "div", rijen = (r, grens) => r.map((t, n) => { const s = S.stand[t], g = s.w + s.v, d = g ? (s.voor - s.tegen) / g : 0; return `<tr class="${t === S.team ? "ik" : ""} ${grens && n === 8 ? "grens" : ""}"><td class="l">${n + 1}. ${naam(t)}</td><td>${s.w}</td><td>${s.v}</td><td class="${d > 0 ? "goed" : d < 0 ? "fout" : ""}">${d > 0 ? "+" : ""}${d.toFixed(1)}</td><td>${s.reeks ? (s.reeks > 0 ? "W" : "L") + Math.abs(s.reeks) : "–"}</td></tr>`; }).join("");
  const tabel = (c, r, grens) => `<table><thead><tr><th class="l">${c}</th><th>W</th><th>L</th><th>Saldo</th><th>Streak</th></tr></thead><tbody>${rijen(r, grens)}</tbody></table>`;
  const kant = (c, k, r) => `<section><h2>${c}</h2>${div ? Object.entries(V.divisies[k]).map(([n, l]) => tabel(n, r.filter(t => l.includes(t)))).join("") : tabel("Team", r, 1)}</section>`;
  return `<div class="knoppen" role="group" aria-label="Stand per">${[["conf", "Per conference"], ["div", "Per divisie"]].map(([k, n]) => `<button data-doe="standsoort" data-i="${k}" aria-pressed="${standsoort === k}">${n}</button>`).join("")}</div><div class="twee">${kant("East", "Oost", S.oost)}${kant("West", "West", S.west)}</div><p class="zacht">${div ? "Je speelt vier keer tegen elk team in je divisie. De divisiewinnaar krijgt 5 punten voor de managerscore." : "De beste acht van elke kant gaan naar de play-offs."}</p>`;
}

function spelers() {
  const wie = i => S.sp[i] ? speler(i) : "Gestopt", kol = {pts: "Punten", reb: "Rebounds", ast: "Assists", stl: "Steals", blk: "Blocks", tpm: "Driepunters"}, waar = {};
  Object.entries(S.selectie).forEach(([t, r]) => r.forEach(i => waar[i] = t));
  const v = (i, k) => { const s = S.stat[i]; return (k === "reb" ? s.orb + s.drb : s[k]) / s.w; }, min = tops.team ? 1 : Math.max(...Object.values(S.stat).map(s => s.w), 0) * .5;
  const l = Object.keys(S.stat).filter(i => S.stat[i].w >= min && (!tops.conf || (waar[i] && conf(waar[i]) === tops.conf)) && (!tops.team || waar[i] === tops.team)).sort((a, b) => v(b, sorteer) - v(a, sorteer)).slice(0, 30);
  const teams = Object.keys(V.teams).filter(t => !tops.conf || conf(t) === tops.conf).sort((a, b) => (b === S.team) - (a === S.team) || T(a).stad.localeCompare(T(b).stad)), opt = (w, n, nu) => `<option value="${w}" ${w === nu ? "selected" : ""}>${esc(n)}</option>`;
  return `<section><h2>Topspelers</h2>${Object.keys(S.stat).length ? `<div class="keus"><label>Conference<select data-topconf>${opt("", "East en West", tops.conf)}${opt("East", "East", tops.conf)}${opt("West", "West", tops.conf)}</select></label><label>Team<select data-topteam>${opt("", "Alle teams", tops.team)}${teams.map(t => opt(t, `${T(t).stad} ${T(t).naam}${t === S.team ? " (jij)" : ""}`, tops.team)).join("")}</select></label><label>Sorteer op<select data-sorteer>${Object.entries(kol).map(([k, n]) => opt(k, n, sorteer)).join("")}</select></label></div>
    <div class="rol"><table><thead><tr><th class="l">Speler</th><th class="l">Team</th><th>GP</th>${Object.entries(kol).map(([k, n]) => `<th class="${k === sorteer ? "" : "breed"}">${n}</th>`).join("")}</tr></thead><tbody>${l.map((i, n) => `<tr class="${waar[i] === S.team && !tops.team ? "ik" : ""}"><td class="l">${n + 1}. ${wie(i)}</td><td class="l">${waar[i] ? naam(waar[i]) : "–"}</td><td>${S.stat[i].w}</td>${Object.keys(kol).map(k => `<td class="${k === sorteer ? "" : "breed"}">${v(i, k).toFixed(1)}</td>`).join("")}</tr>`).join("")}</tbody></table></div><p class="zacht klein" style="margin:12px 0 0">Gemiddeld per wedstrijd.${tops.team ? "" : " Alleen spelers die minstens de helft van de wedstrijden speelden."}</p>` : `<p class="zacht">Er is nog niet gespeeld.</p>`}</section>`;
}

// het schema: serie n van een ronde komt voort uit serie 2n en 2n+1 van de ronde ervoor
function serieVak(k, n) {
  const s = S.series[k]?.[n], door = m => { const v = S.series[k - 1]?.[m]; if (!v) return null; const w = v.w.indexOf(4); return w < 0 ? null : [w ? v.b : v.a, w ? v.sb : v.sa]; };
  const rij = s ? [[s.a, s.sa, s.w[0]], [s.b, s.sb, s.w[1]]] : [door(2 * n), door(2 * n + 1)].map(x => x && [...x, ""]), klaar = s && Math.max(...s.w) === 4;
  return `<div class="vak"><div class="serie ${rij.some(x => x && x[0] === S.team) ? "ik" : ""} ${s && !klaar ? "bezig" : ""}">${rij.map(x => x ? `<div class="ploeg ${klaar ? x[2] === 4 ? "won" : "uit" : ""}"><span class="zaad">${x[1]}</span><span class="blok" style="background:${esc(T(x[0]).kleur)}"></span><span class="lang">${esc(T(x[0]).naam)}</span><abbr class="kort" title="${esc(T(x[0]).naam)}">${x[0]}</abbr><b>${x[2]}</b></div>` : `<div class="ploeg zacht"><span class="nog">Nog open</span></div>`).join("")}</div></div>`;
}
function series() {
  const per = S.series[0].length / 2, oost = S.series[0][0].conf === "Oost" ? 0 : 1;
  const helft = (naam, kant) => `<div class="helft ${naam === "East" ? "oost" : "west"}"><h3>${naam}</h3><div class="kolommen">${["Ronde 1", "Ronde 2", "Conf. finale"].map((t, k) => { const m = per >> k; return `<div class="kolom"><span class="klein zacht">${t}</span><div class="vakken">${Array.from({length: m}, (_, n) => serieVak(k, kant * m + n)).join("")}</div></div>`; }).join("")}</div></div>`;
  const mijn = S.gespeeld.filter(x => x.po && [x.thuis, x.uit].includes(S.team)), k = S.kampioen;
  return `<section><h2>Play-offs ${S.seizoen}</h2><div class="schema">${helft("West", 1 - oost)}<div class="finale"><h3>Finale</h3>${serieVak(3, 0)}${k ? `<p><b>${esc(T(k).naam)} kampioen</b></p>` : ""}</div>${helft("East", oost)}</div>
    <p class="zacht klein" style="margin:14px 0 0">Wie vier wedstrijden wint, gaat door. Het getal voor de naam is de ${u("zaad", "plaats")} in East of West.</p></section>` +
    (mijn.length ? `<section><h2>Jouw play-offwedstrijden</h2><ul>${mijn.map(uitslag).join("")}</ul></section>` : "");
}

async function toonSpeler(i) {
  const p = await api(`speler?id=${id}${window.SAMEN?.vraag() || ""}&speler=${encodeURIComponent(i)}`), s = S.stat[i], t = Object.keys(S.selectie).find(t => S.selectie[t].includes(i)), pros = Array.isArray(p.c);
  const aan = g => Object.entries(V[g]).map(([k, [n]]) => [u("sys:" + k, n), p.aanleg[k]]), goed = [...aan("aanval"), ...aan("verd")].filter(x => x[1] === "ligt hem goed").map(x => x[0]), slecht = [...aan("aanval"), ...aan("verd")].filter(x => x[1] === "ligt hem niet").map(x => x[0]), onb = [...aan("aanval"), ...aan("verd")].filter(x => x[1] === "onbekend").length;
  venster.innerHTML = `<div class="rij"><h2>${esc(p.naam)}</h2><span class="knoppen">${t && ruilOpen() ? t === S.team ? `<button data-doe="beter" data-i="${esc(i)}">Zoek een betere</button>` : `<button data-doe="kost" data-i="${esc(i)}">Wat kost hij?</button>` : ""}<button data-doe="sluit">Sluiten</button></span></div><p>${pos[p.pos[0]]}${p.pos[1] ? `, kan ook als ${pos[p.pos[1]].toLowerCase()} spelen` : ""}, ${p.lt} jaar, ${p.cm} cm. ${pros ? "Draftspeler" : t ? naam(t) : "Free agent"}${p.loon ? `, ${mln(p.loon)} per seizoen, nog ${p.jaren} jaar` : ""}.${letsel(i)}</p>
    <p>${u("cijfer", "Cijfer")} ${cijfer(i)}${p.kan ? `, ${u("kan", "kan worden")} <b>${p.kan[0]}–${p.kan[1]}</b>` : ""}${pros ? "" : `. ${u("aanval", "Aanval")} ${p.off > 0 ? "+" : ""}${p.off.toFixed(1)}, ${u("verdediging", "verdediging")} ${p.def > 0 ? "+" : ""}${p.def.toFixed(1)}`}</p>${S.sfeer[i] ? `<p>${u("sfeer", "Tevreden")}: <b class="${sfeerKleur(i)}">${S.sfeer[i][0]}</b> van 100${S.sfeer[i][1] ? `. Hij ${S.sfeer[i][1]}` : ""}.${S.sfeer[i][0] < 25 ? " Zo tekent hij niet bij." : ""}</p>` : ""}
    <div class="twee" style="gap:18px"><div><h3>${u("eigenschap", "Eigenschappen, 1 tot 20")}</h3><table><tbody>${Object.entries(p.eigenschappen).map(([k, x]) => `<tr><td class="l">${u("e:" + k, k)}</td><td><b>${Array.isArray(x) ? x.join("–") : x}</b></td></tr>`).join("")}</tbody></table></div>
    <div><h3>Speelwijze</h3>${goed.length ? `<p><span class="goed">Ligt hem goed:</span> ${goed.join(", ")}.</p>` : ""}${slecht.length ? `<p><span class="fout">Ligt hem niet:</span> ${slecht.join(", ")}.</p>` : ""}${onb ? `<p class="zacht">Over ${onb} systemen weten je scouts nog te weinig.</p>` : !goed.length && !slecht.length ? "<p>Geen uitgesproken voorkeur.</p>" : ""}</div></div>` +
    (s ? `<h3 style="margin-top:16px">Dit seizoen</h3><div class="rol"><table><thead><tr><th>GP</th><th>MIN</th><th>PTS</th><th>REB</th><th>AST</th><th>STL</th><th>BLK</th><th>TO</th><th>FG</th><th>3P</th><th>FT</th></tr></thead><tbody><tr><td>${s.w}</td><td>${gem(i, "min")}</td><td>${gem(i, "pts")}</td><td>${((s.orb + s.drb) / s.w).toFixed(1)}</td><td>${gem(i, "ast")}</td><td>${gem(i, "stl")}</td><td>${gem(i, "blk")}</td><td>${gem(i, "tov")}</td><td>${perc(i, "fgm", "fga")}</td><td>${perc(i, "tpm", "tpa")}</td><td>${perc(i, "ftm", "fta")}</td></tr></tbody></table></div>` : "") +
    (p.loop.length ? `<h3 style="margin-top:16px">Eerdere seizoenen</h3><div class="rol"><table><thead><tr><th class="l">Seizoen</th><th class="l">Team</th><th>GP</th><th>MIN</th><th>PTS</th><th>REB</th><th>AST</th><th>Cijfer</th></tr></thead><tbody>${[...p.loop].reverse().map(x => `<tr><td class="l">${x[0]}-${String(x[0] + 1).slice(2)}</td><td class="l">${x[1] ? naam(x[1]) : "–"}</td>${x.slice(2).map(y => `<td>${y}</td>`).join("")}</tr>`).join("")}</tbody></table></div>` : "");
  venster.open || venster.showModal();
}
async function toonDuel(nr, live) {
  const d = await api(`duel?id=${id}${window.SAMEN?.vraag() || ""}&nr=${nr}`); clearInterval(tikker); const st = V.stat;
  const box = (t, r) => `<h3 style="margin-top:18px">${naam(t)}</h3><div class="rol"><table><thead><tr><th class="l">Speler</th><th>MIN</th><th>PTS</th><th>REB</th><th>AST</th><th>STL</th><th>BLK</th><th>TO</th><th>FG</th><th>3P</th><th>FT</th><th>+/–</th></tr></thead><tbody>${r.map(x => { const s = Object.fromEntries(st.map((k, n) => [k, x[n + 1]])); return `<tr><td class="l">${esc(d.namen[x[0]] || "?")}</td><td>${Math.round(s.min)}</td><td><b>${s.pts}</b></td><td>${s.orb + s.drb}</td><td>${s.ast}</td><td>${s.stl}</td><td>${s.blk}</td><td>${s.tov}</td><td>${s.fgm}/${s.fga}</td><td>${s.tpm}/${s.tpa}</td><td>${s.ftm}/${s.fta}</td><td>${s.pm > 0 ? "+" : ""}${s.pm}</td></tr>`; }).join("")}</tbody></table></div>`;
  const kwart = `<div class="rol"><table><thead><tr><th class="l">Team</th>${d.kwart[0].map((_, n) => `<th>${n < 4 ? n + 1 : "OT"}</th>`).join("")}<th>Totaal</th></tr></thead><tbody>${[d.thuis, d.uit].map((t, j) => `<tr><td class="l">${naam(t)}</td>${d.kwart[j].map(x => `<td>${x}</td>`).join("")}<td><b>${d.s[j]}</b></td></tr>`).join("")}</tbody></table></div>`;
  const eind = () => { clearInterval(tikker); venster.innerHTML = `<div class="rij"><h2>${d.po ? "Play-offwedstrijd" : "Wedstrijd"}</h2><span class="knoppen">${d.verslag ? `<button data-doe="kijkterug" data-i="${nr}">Kijk terug</button>` : ""}<button data-doe="sluit">Sluiten</button></span></div>` + kwart + (d.plan ? `<p class="zacht" style="margin-top:12px">${[d.thuis, d.uit].map((t, j) => `${esc(T(t).naam)}: ${u("sys:" + d.plan[j][0], V.aanval[d.plan[j][0]][0])}, ${u("sys:" + d.plan[j][1], V.verd[d.plan[j][1]][0])}`).join(". ")}.</p>` : "") + box(d.thuis, d.box[0]) + box(d.uit, d.box[1]); };
  if (live && d.verslag) {
    venster.innerHTML = `<div class="rij"><h2 id="klok">1e kwart</h2><span class="knoppen"><button data-doe="eind" id="eind">Naar de uitslag</button></span></div><div class="stand"><span>${naam(d.thuis)}</span><span><b id="tel">0 – 0</b></span><span>${naam(d.uit)}</span></div><div class="verslag" id="verslag"></div>`;
    $("#eind").onclick = e => { e.stopPropagation(); eind(); };
    let n = 0; const stap = () => {
      if (n >= d.verslag.length || !$("#tel")) return venster.open ? eind() : clearInterval(tikker);
      const [t, j, tekst, a, b] = d.verslag[n++], k = Math.min(3, Math.floor((t - .001) / 12)), rest = t > 48 ? 5 - (t - .001 - 48) % 5 : 12 * (k + 1) - t;
      const klok = `${Math.floor(rest)}:${String(Math.floor(rest % 1 * 60)).padStart(2, "0")}`; $("#klok").textContent = t > 48 ? "Verlenging" : `${k + 1}e kwart`; $("#tel").textContent = `${a} – ${b}`;
      const p = document.createElement("p"); [klok, `${T(j ? d.uit : d.thuis).naam}: ${tekst}`, `${a}–${b}`].forEach(x => { const s = document.createElement("span"); s.textContent = x; p.append(s); }); $("#verslag").prepend(p); };
    tikker = setInterval(stap, 160);
  } else eind();
  venster.open || venster.showModal();
}
venster.addEventListener("close", () => clearInterval(tikker));

const naar = async (p, b, t) => { await doe(p, b); if (t) tab = t; teken(); scrollTo(0, 0); };
async function speel(tot) {
  const voor = S.gespeeld.length, fase = S.fase, r = await doe("speel", {tot}); if (S.fase !== fase && S.fase === "playoffs") tab = "series"; teken();
  if (r.reden) meld(r.reden, bestemming(r.reden));
  if (tot === "duel" && S.gespeeld.length > voor) await toonDuel(S.gespeeld[0].nr, false);
}
const acties = {
  tab: i => { $("#melding").classList.remove("toon"); tab = i; concept = {}; teken(); if (i === "ruilen") peil(); scrollTo(0, 0); }, open: async i => { if (window.MEE) { const r = await MEE.haal(i); i = r.id; if (r.m) meld(r.m); } S = await api("spel?id=" + i); id = i; history.replaceState(null, "", "#" + i); tab = "vandaag"; laatst = {}; teken(); },
  nieuw: async i => { const r = await api("nieuw", {team: i}); await acties.open(r.id); scrollTo(0, 0); }, weg: async () => { id = ""; history.replaceState(null, "", "#"); await kiezen(); scrollTo(0, 0); },
  speel, speler: toonSpeler, duel: i => toonDuel(i, false), kijkterug: i => toonDuel(i, true), sluit: () => venster.close(), begrepen: () => { try { localStorage.setItem("speluitleg", "1"); } catch {} venster.close(); },
  naarzomer: () => naar("naarzomer", {}, "vandaag"), draftstart: () => naar("draft", {}, "draft"), draftstaf: () => naar("draft", {alles: true}, "vandaag"),
  draftkies: async i => { const n = P(i).naam; await naar("draft", {speler: i}, S.fase === "draft" ? "draft" : "vandaag"); if (S.fase !== "draft") { tab = "vandaag"; teken(); } meld(n + " is van jou."); },
  zomer: () => naar("zomer"), begin: () => naar("begin", {}, "vandaag"), baan: i => naar("baan", {nieuw: i}, "vandaag"),
  koers: async i => { if (i === S.bestuur.koers) return; await doe("koers", {koers: i}); teken(); meld(`Afgesproken: ${V.koers[i]}.`); },
  gunst: async i => { await doe("gunst", {wat: i}); teken(); meld(`Het bestuur zegt ja: ${V.gunst[i][0].toLowerCase()}.`); },
  overstap: i => { venster.innerHTML = `<h2>Overstappen naar de ${esc(T(i).naam)}?</h2><p>Je laat je team achter en kunt niet terug.</p><div class="knoppen"><button class="hoofd" data-doe="stapover" data-i="${i}">Stap over</button><button data-doe="sluit">Blijf bij de ${esc(T(S.team).naam)}</button></div>`; venster.showModal(); },
  stapover: async i => { venster.close(); await naar("baan", {nieuw: i}, "vandaag"); },
  antwoord: async i => { const [n, ja] = i.split(":"); await doe("antwoord", {voorstel: +n, ja: ja === "1"}); teken(); meld(ja === "1" ? "Trade gesloten." : "Het voorstel is van tafel.", ja === "1" ? "selectie" : ""); },
  tegenbod: i => { const v = S.voorstel.find(x => x.id === +i); opTafel({ander: v.van, geef: v.krijg, krijg: v.geef, pgeef: v.pkrijg, pkrijg: v.pgeef}); },
  hoofd: async i => { const [rol, n] = i.split(":"), nm = S.mensen.kandidaten[rol][n].naam; await doe("hoofd", {rol, n: +n}); teken(); meld(`${nm} komt bij je werken.`); },
  live: async i => { await doe("live", {aan: i === "1"}); teken(); meld(i === "1" ? "Live NBA staat aan." : "Live NBA staat uit."); },
  standsoort: i => { standsoort = i; teken(); },
  op: i => schuif(+i, -1), neer: i => schuif(+i, 1),
  hoofdplan: async i => { const [g, k] = i.split(":"), o = S.plan[g]; await doe("plan", {plan: {[g]: o.includes(k) ? [k, ...o.filter(x => x !== k)] : [k, ...o.slice(1)]}}); teken(); },
  tweede: async i => { const [g, k] = i.split(":"), o = S.plan[g]; await doe("plan", {plan: {[g]: o[1] === k ? [o[0]] : [o[0], k]}}); teken(); },
  punt: async i => { const [s, k, d] = i.split(":"), w = {...(concept[s] || S[s])}; w[k] += +d; concept[s] = w; const tot = s === "staf" ? S.stafpunten : 10;
    if (Object.values(w).reduce((a, b) => a + b, 0) === tot) { try { await doe("zet", {[s]: w}); meld("Vastgelegd."); } finally { delete concept[s]; } } teken(); },
  allemaal: i => { heel.add(i); const y = scrollY; teken(); scrollTo(0, y); }, versies: () => versies(), groep: i => { const l = GROEPEN[i][1]; return acties.tab(i === "transfers" && S.fase === "draft" ? "draft" : l.includes(laatst[i]) && (laatst[i] !== "series" || S.series.length) && laatst[i] !== "draft" ? laatst[i] : l.find(k => TABS[k] || (k === "series" && S.series.length))); },
  // eerst laten zien welk spel het is en wat er gebeurt, dan pas verwijderen
  wis: async i => {
    const [soort, x] = i.split(":"); let titel, uitleg, knop = "Verwijder definitief";
    if (soort === "samen") { const r = await SAMEN.wisInfo(x); titel = r.titel;
      if (!r.bestaat) { uitleg = "Deze competitie bestaat niet meer. Je haalt hem alleen van je lijst."; knop = "Haal van mijn lijst"; }
      else if (r.maker) uitleg = `Jij bent de maker. De competitie verdwijnt voor iedereen${r.met ? `, ook voor ${r.met}` : ""}. Dit kun je niet terugdraaien.`;
      else { uitleg = "Je haalt de competitie alleen van dit apparaat. Je team blijft meedoen. Zonder je persoonlijke link kun je niet terug; alleen de maker kan je dan een nieuwe geven."; knop = "Haal van mijn lijst"; } }
    else { const r = (await api("lijst")).find(y => y.id === x); if (!r) throw new Error("Dit spel bestaat niet meer."); titel = `${T(r.team).naam}, ${r.seizoen}, ${r.w}–${r.v}`; uitleg = `Je hele loopbaan verdwijnt${window.MEE?.heeft(x) ? ", ook de stand die online staat. Op een ander apparaat blijft een losse kopie staan tot je die daar verwijdert" : ""}. Dit kun je niet terugdraaien.`; }
    venster.innerHTML = `<h2>Dit spel verwijderen?</h2><p><b>${esc(titel)}</b></p><p>${esc(uitleg)}</p><div class="knoppen"><button data-doe="sluit">Annuleren</button><button class="hoofd" data-doe="wisja" data-i="${esc(i)}">${knop}</button></div>`;
    venster.open || venster.showModal();
  },
  wisja: async i => {
    const [soort, x] = i.split(":"), hier = !!S && (soort === "samen" ? window.SAMEN?.code === x : !window.SAMEN?.aan && id === x), blad = S ? tab === "ik" : !!$("#mijnpagina");
    if (soort === "samen") await SAMEN.wis(x); else { await window.MEE?.wis(x); await api("wis", {id: x}); }
    venster.close(); mijn = null; if (hier) await acties.weg(); else if (blad) await acties.ik(); else await kiezen();
    meld("Het spel is verwijderd.");
  },
  ik: async () => { venster.close(); if (S) { tab = "ik"; teken(); } else { window.SAMEN?.sluit(); history.replaceState(null, "", "#"); $("#menu").innerHTML = ""; kleur("#0a4f7a", "#f2b632"); $("#kop").innerHTML = `<div class="kop"><div><h1>Mijn pagina</h1><p>Al je spellen, scores en instellingen.</p></div></div>`; topbalk(); voet(); main.innerHTML = ikBlad(); }
    scrollTo(0, 0); mijn = {solo: await api("lijst"), samen: await window.SAMEN?.overzicht() || []}; if (S ? tab === "ik" : $("#mijnpagina")) main.innerHTML = ikBlad(); },
  uitleg: () => { if (S) return acties.tab("uitleg"); window.SAMEN?.sluit(); history.replaceState(null, "", "#"); main.innerHTML = `<div><button data-doe="weg">Terug naar de teams</button></div>` + uitlegBlad(); scrollTo(0, 0); },
  spring: i => { const x = $("#" + i); x.scrollIntoView({behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth"}); x.focus({preventScroll: true}); },
  thema: themas, kiesthema: i => { document.documentElement.dataset.thema = i; try { localStorage.setItem("thema", i); } catch { meld("Je browser kan de keuze niet bewaren."); } themas(); },
  zoekpos: async i => { zk.pos = i; zk.weg = ""; await zoek(); }, bekijkruil: i => opTafel(zk.uit.rij.find(x => x.id === i).bod),
  ruilterug: () => { ruil.ander = ""; leeg("geef", "krijg", "pgeef", "pkrijg"); teken(); scrollTo(0, 0); },
  beter: async i => { venster.close(); ruil.ander = ""; tab = "ruilen"; zk = {...zk, weg: i, pos: ""}; scrollTo(0, 0); await zoek(); },
  kost: async i => { const t = Object.keys(S.selectie).find(t => S.selectie[t].includes(i)), {bod: b, reden} = (await doe("zoek", {doel: i})).rij[0]; venster.close(); opTafel(b || {ander: t, krijg: [i]}); if (!b) meld(reden === "salaris" ? `Geen trade mogelijk: zijn salaris van ${mln(P(i).loon)} past met jouw spelers niet binnen de regels.` : `Geen trade mogelijk: de ${T(t).naam} willen meer dan jij kunt bieden.`, "", true); },
  ruil: async () => { const r = await doe("ruil", bod()); if (r.ok) { leeg("geef", "krijg", "pgeef", "pkrijg"); ruil.ander = ""; zk = {...zk, weg: "", pos: ""}; teken(); meld(r.ok === "voorstel" ? r.tekst : "Trade gesloten.", "selectie"); } else meld(r.tekst, "", true); },
  waarom: t => meld(t, "", true), regels: async t => { await acties.uitleg(); const h = [...document.querySelectorAll(".uitleg h2")].find(x => x.textContent === t); if (h) acties.spring(h.parentElement.id); },
  teken: async i => { const k = i.lastIndexOf(":"), p = i.slice(0, k); await doe("teken", {speler: p, jaren: +i.slice(k + 1)}); teken(); meld(P(p).naam + " tekent."); },
  ontsla: async i => { const n = P(i).naam; if (S.selectie[S.team].includes(i) && P(i).loon > S.minimum * 1.2 && !confirm(`${n} wegsturen? Zijn ${mln(P(i).loon)} per seizoen blijft nog ${P(i).jaren} jaar meetellen.`)) return; await doe("weg", {speler: i}); teken(); meld(n + " vertrekt."); },
};
async function schuif(n, d) { const v = [...S.volgorde]; [v[n], v[n + d]] = [v[n + d], v[n]]; await doe("plan", {volgorde: v}); teken(); }
document.addEventListener("touchstart", () => {}, {passive: true});
document.addEventListener("click", e => document.querySelectorAll("details.meer[open]").forEach(d => { if (!d.contains(e.target) || e.target.closest("button")) d.open = false; }));
document.addEventListener("keydown", e => { const d = e.key === "Escape" && document.querySelector("details.meer[open]"); if (d) { d.open = false; d.firstChild.focus(); } });
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-doe]"); if (!b || b.disabled || (bezig && b.dataset.doe !== "sluit")) return;
  bezig = true; b.classList.add("druk"); b.setAttribute("aria-busy", "true"); await new Promise(k => setTimeout(k, 110));   // de indruk moet zichtbaar zijn voor het scherm verandert
  try { await acties[b.dataset.doe](b.dataset.i); } catch (f) { meld(f.message, "", true); } finally { bezig = false; b.classList.remove("druk"); b.removeAttribute("aria-busy"); document.querySelectorAll("header button").forEach(x => x.disabled = false); }
});
document.addEventListener("change", async e => {
  const x = e.target, d = x.dataset;
  try {
    if (d.plan) { await doe("plan", {plan: {[d.plan]: d.plan === "rotatie" ? +x.value : x.value || null}}); teken(); }
    else if ("auto" in d) { await doe("plan", {plan: {auto: x.checked}}); teken(); }
    else if (d.routine) { await doe("zet", {routines: x.checked ? [...S.gewoonte, d.routine] : S.gewoonte.filter(k => k !== d.routine)}); teken(); }
    else if (d.doel) { const n = {...S.doelen}; x.value ? n[d.doel] = x.value : delete n[d.doel]; await doe("zet", {doelen: n}); teken(); }
    else if (d.scout) { const n = Array.from({length: S.scoutplek}, (_, k) => S.scouts[k] || "vrij"); n[+d.scout] = x.value; await doe("zet", {scouts: n}); meld("Je scout gaat op pad."); }
    else if (d.termijn) { termijn[d.termijn] = x.value; teken(); }
    else if ("alleen" in d) { alleenPast = x.checked; teken(); }
    else if ("ander" in d) { ruil.ander = x.value; leeg("krijg", "pkrijg"); teken(); peil(); }
    else if ("zoekweg" in d) { zk.weg = x.value; zk.pos = ""; await zoek(); }
    else if ("zoeklet" in d) { zk.let_op = x.value; await zoek(); }
    else if (d.ruil) { x.checked ? ruil[d.ruil].add(x.value) : ruil[d.ruil].delete(x.value); peil(); }
    else if ("sorteer" in d) { sorteer = x.value; teken(); }
    else if ("topconf" in d) { tops = {conf: x.value, team: tops.team && x.value && conf(tops.team) !== x.value ? "" : tops.team}; teken(); }
    else if ("topteam" in d) { tops.team = x.value; if (x.value && tops.conf) tops.conf = conf(x.value); teken(); }
    else if ("ikke" in d) { const n = x.value.trim().slice(0, 24); try { n ? localStorage.setItem("naam", n) : localStorage.removeItem("naam"); meld("Je naam is bewaard."); } catch { meld("Je browser kan je naam niet bewaren."); } topbalk(); }
  } catch (f) { meld(f.message, "", true); if (S) teken(); }
});
window.addEventListener("load", () => start().then(kennismaken).catch(e => { main.textContent = (window.DEEL ? "" : "De server is niet bereikbaar. ") + e.message; }));
