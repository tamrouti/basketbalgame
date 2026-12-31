"use strict";
// Een loopbaan die je alleen speelt meenemen naar een ander apparaat. De stand staat dan ook in een kamer voor één manager.
// Elk apparaat houdt een eigen kopie en haalt bij het openen de nieuwste op; de versie van de kamer voorkomt dat je iets kwijtraakt.
const MEE = (() => {
  const {kamer, pak, pakUit, kopieer} = SAMEN.hulp, WACHT = 9000;
  const lijst = () => { try { return JSON.parse(localStorage.getItem("mee") || "[]"); } catch { return []; } };
  const zet = l => { try { localStorage.setItem("mee", JSON.stringify(l)); } catch { throw new Error("Je browser kan niets bewaren, dus overzetten lukt hier niet."); } };
  const van = i => lijst().find(x => x.id === i), pas = (code, x) => zet(lijst().map(y => y.code === code ? {...y, ...x} : y)), los = code => zet(lijst().filter(x => x.code !== code));
  const tekst = i => DEEL("kamer_tekst", {id: i}), nieuwId = () => Date.now().toString(16);
  let slot = Promise.resolve(), klok, verstuurd = {};
  const beurt = f => { const p = slot.then(f); slot = p.catch(() => {}); return p; };
  const weg = f => f.status === 403 || f.status === 404;
  const NIEUWER = "Je speelde verder op een ander apparaat. Dat is nu de stand.", APART = "Je speelde op twee apparaten tegelijk verder. Beide loopbanen zijn bewaard; dit is die van je andere apparaat.";

  async function haalStand(e, na) { const r = await kamer(`/${e.code}?na=${na}`, null, e.sleutel, WACHT); return {versie: r.versie, tekst: r.data ? await pakUit(r.data) : ""}; }
  // stuurt de stand van dit apparaat op; geeft een melding terug als de andere stand is overgenomen
  async function stuur(code) {
    clearTimeout(klok);
    for (let n = 0; n < 3; n++) {
      const e = lijst().find(x => x.code === code); if (!e) return "";
      const t = await tekst(e.id), al = e.vuil;
      try {
        pas(code, {vuil: true}); const vorig = verstuurd[code]; verstuurd[code] = t;
        try { const r = await kamer(`/${code}/zet`, {versie: e.versie, data: await pak(t)}, e.sleutel, WACHT); pas(code, {versie: r.versie, vuil: false}); return ""; }
        catch (f) {
          if (f.status !== 409) throw f;
          const r = await haalStand(e, 0);
          if (r.tekst === t) { pas(code, {versie: r.versie, vuil: false}); return ""; }
          if (al && r.tekst === vorig) { pas(code, {versie: r.versie}); continue; }     // onze vorige zet kwam wel aan, alleen het antwoord niet
          const i = al ? nieuwId() : e.id; await DEEL("inlezen", {id: i, tekst: r.tekst}); pas(code, {id: i, versie: r.versie, vuil: false}); return al ? APART : NIEUWER;
        }
      } catch (f) { if (weg(f)) { los(code); return ""; } klok = setTimeout(() => beurt(() => stuur(code)).then(m => m && toon(code, m)).catch(() => {}), 20000); return ""; }
    }
    return "";
  }
  async function toon(code, m) { const e = lijst().find(x => x.code === code); if (!S || SAMEN.aan || !e) return; id = e.id; history.replaceState(null, "", "#" + id); S = await api("spel?id=" + id); venster.close(); concept = {}; zk.uit = null; tab = "vandaag"; laatst = {}; teken(); meld(m); }
  // de nieuwste stand ophalen; geeft het nummer van het spel op dit apparaat
  const haal = i => beurt(async () => {
    const e = van(i); if (!e) return {id: i, m: ""};
    if (e.vuil) { const m = await stuur(e.code); return {id: lijst().find(x => x.code === e.code)?.id || i, m}; }
    try { const r = await haalStand(e, e.versie); if (r.tekst) { await DEEL("inlezen", {id: i, tekst: r.tekst}); pas(e.code, {versie: r.versie}); return {id: i, m: NIEUWER}; } }
    catch (f) { if (weg(f)) los(e.code); else return {id: i, m: "Geen verbinding. Je ziet de laatste stand van dit apparaat."}; }
    return {id: i, m: ""};
  });
  const doe = (p, b) => p === "peil" || p === "zoek" ? api(p, b) : beurt(async () => {
    const e = van(b.id), r = await api(p, b); if (!e) return r;
    if (e.vuil) { beurt(() => stuur(e.code)).then(m => m && toon(e.code, m)).catch(() => {}); return r; }           // geen verbinding: niet elke keer laten wachten
    const m = await stuur(e.code); if (m) { await toon(e.code, m); throw new Error(m); } return r;
  });
  const link = e => location.origin + location.pathname + `#solo=${e.code}.${e.sleutel}`;
  async function maak(i) {
    let e = van(i); if (e) { await beurt(() => stuur(e.code)); e = van(i); if (e && !e.vuil) return e; if (e) throw new Error("Geen verbinding. Probeer het zo nog eens."); }
    return beurt(async () => { const t = await tekst(i), k = await kamer("", {naam: "Solo", solo: true}, "", WACHT), r = await kamer(`/${k.code}/zet`, {versie: 1, data: await pak(t)}, k.sleutel, WACHT);
      e = {id: i, code: k.code, sleutel: k.sleutel, versie: r.versie, vuil: false}; zet([e, ...lijst()]); return e; });
  }
  const blad = (l, solo) => { const tik = navigator.share && matchMedia("(pointer:coarse)").matches; dialoogLink = l;
    venster.innerHTML = `<div class="rij"><h2>Verder op een ander apparaat</h2><button data-doe="sluit">Sluiten</button></div><p>Scan de code met de camera van je andere apparaat, of stuur de link naar jezelf.</p><div class="qr">${qr(l)}</div><p class="link">${esc(l)}</p><div class="knoppen"><button class="hoofd" data-doe="verderoplink">${tik ? "Stuur de link" : "Kopieer de link"}</button></div><p class="zacht klein" style="margin-top:12px">${solo ? "Je stand wordt vanaf nu ook online bewaard, tot je een half jaar niet speelt. Open je het spel, dan krijg je altijd de nieuwste stand. " : ""}Deel deze link met niemand: wie hem heeft, speelt als jou.</p>`;
    venster.open || venster.showModal(); };
  let dialoogLink = "";
  Object.assign(acties, {
    verderop: async i => { if (!i && SAMEN.aan) return blad(SAMEN.eigen(), false); blad(link(await maak(i || id)), true); },
    verderoplink: () => kopieer(dialoogLink, "De link is gekopieerd."),
  });
  document.addEventListener("visibilitychange", async () => { if (document.hidden || !S || SAMEN.aan) return; const e = van(id); if (!e) return; const r = await haal(e.id); if (r.m === NIEUWER || r.m === APART) await toon(e.code, r.m); });
  addEventListener("hashchange", () => { if (location.hash.startsWith("#solo=")) location.reload(); });

  // QR-code, versie 5 met foutcorrectie L: past tot 106 tekens
  function qr(s) {
    const N = 37, data = [...new TextEncoder().encode(s)]; if (data.length > 106) return "";
    const bits = []; const duw = (w, n) => { for (let i = n - 1; i >= 0; i--) bits.push(w >> i & 1); };
    duw(4, 4); duw(data.length, 8); data.forEach(b => duw(b, 8)); duw(0, Math.min(4, 864 - bits.length)); while (bits.length % 8) bits.push(0);
    const w = []; for (let i = 0; i < bits.length; i += 8) w.push(parseInt(bits.slice(i, i + 8).join(""), 2)); for (let i = 0; w.length < 108; i++) w.push(i % 2 ? 17 : 236);
    const exp = [], log = []; for (let i = 0, x = 1; i < 255; i++) { exp[i] = x; log[x] = i; x <<= 1; if (x > 255) x ^= 285; }
    const maal = (a, b) => a && b ? exp[(log[a] + log[b]) % 255] : 0;
    let g = [1]; for (let i = 0; i < 26; i++) { const n = Array(g.length + 1).fill(0); g.forEach((c, j) => { n[j] ^= c; n[j + 1] ^= maal(c, exp[i]); }); g = n; }
    const rest = [...w, ...Array(26).fill(0)]; for (let i = 0; i < 108; i++) { const f = rest[i]; g.forEach((c, j) => { rest[i + j] ^= maal(c, f); }); }
    const alles = [...w, ...rest.slice(108)].flatMap(b => [7, 6, 5, 4, 3, 2, 1, 0].map(i => b >> i & 1));
    const m = Array.from({length: N}, () => Array(N).fill(null)), stip = (r, c, v) => { if (r >= 0 && c >= 0 && r < N && c < N) m[r][c] = v ? 1 : 0; };
    for (const [r, c] of [[0, 0], [0, N - 7], [N - 7, 0]]) for (let i = -1; i < 8; i++) for (let j = -1; j < 8; j++) { const d = Math.max(Math.abs(i - 3), Math.abs(j - 3)); stip(r + i, c + j, d !== 2 && d < 4); }
    for (let i = -2; i < 3; i++) for (let j = -2; j < 3; j++) stip(30 + i, 30 + j, Math.max(Math.abs(i), Math.abs(j)) !== 1);
    for (let i = 8; i < N - 8; i++) { stip(6, i, i % 2 === 0); stip(i, 6, i % 2 === 0); }
    [..."111011111000100"].forEach((x, i) => { const v = +x; i < 6 ? stip(8, i, v) : i === 6 ? stip(8, 7, v) : i === 7 ? stip(8, 8, v) : i === 8 ? stip(7, 8, v) : stip(14 - i, 8, v); i < 7 ? stip(N - 1 - i, 8, v) : stip(8, N - 15 + i, v); });
    stip(N - 8, 8, 1);
    let n = 0; for (let c = N - 1, op = true; c > 0; c -= 2, op = !op) { if (c === 6) c = 5; for (let i = 0; i < N; i++) for (const k of [c, c - 1]) { const r = op ? N - 1 - i : i; if (m[r][k] === null) stip(r, k, (alles[n++] || 0) ^ ((r + k) % 2 === 0)); } }
    return `<svg viewBox="-4 -4 ${N + 8} ${N + 8}" role="img" aria-label="QR-code met je persoonlijke link" shape-rendering="crispEdges"><rect x="-4" y="-4" width="${N + 8}" height="${N + 8}" fill="#fff"/><path fill="#000" d="${m.flatMap((r, y) => r.map((v, x) => v ? `M${x} ${y}h1v1h-1z` : "")).join("")}"/></svg>`;
  }
  return {
    // ook de kopie online; lukt dat niet, dan blijft alles staan
    wis: i => beurt(async () => { const e = van(i); if (!e) return; clearTimeout(klok); try { await kamer(`/${e.code}/verwijder`, {}, e.sleutel, WACHT); } catch (f) { if (!weg(f)) throw f; } los(e.code); }),
    heeft: i => !!van(i), haal, doe, qr,
    begin: async h => {
      const [code, sleutel] = h.split("."); if (!SAMEN.beschikbaar || !/^[a-z2-9]{12}$/.test(code) || !/^[a-z2-9]{24}$/.test(sleutel || "")) { meld("Deze link klopt niet."); return ""; }
      const al = lijst().find(x => x.code === code); if (al) { const r = await haal(al.id); if (r.m) meld(r.m); return r.id; }
      try { const r = await haalStand({code, sleutel}, 0), i = nieuwId(); if (!r.tekst) throw new Error("Deze loopbaan bestaat niet meer."); await DEEL("inlezen", {id: i, tekst: r.tekst}); zet([{id: i, code, sleutel, versie: r.versie, vuil: false}, ...lijst()]); meld("Je loopbaan staat nu ook op dit apparaat."); return i; }
      catch (f) { meld(weg(f) ? "Deze loopbaan bestaat niet meer." : f.message, "", true); return ""; }
    },
    knop: i => SAMEN.beschikbaar ? `<button data-doe="verderop" data-i="${i ? esc(i) : ""}">${i ? "Ander apparaat" : "Verder op een ander apparaat"}</button>` : "",
    kaart: () => !SAMEN.beschikbaar || !S ? "" : `<section><h2>Verder op een ander apparaat</h2><p>Neem je manager mee naar je telefoon of een andere computer.</p><div class="knoppen">${MEE.knop()}</div></section>`,
  };
})();
window.MEE = MEE;
