"use strict";
// Samen spelen: een lobby, daarna een gezamenlijke competitie. De kamer bewaart de stand; de regels draaien in de browser.
// Het onlinedeel bouwt voort op Mordaunted, met toestemming van de maker.
const SAMEN = (() => {
  const SERVER = ["localhost", "127.0.0.1"].includes(location.hostname) ? "http://localhost:8792" : "https://basketbalgame.sheed.workers.dev", aan = /^https?:/.test(SERVER);
  let k = null, versie = 0, info = null, tekst = "", klok, slot = Promise.resolve(), fouten = 0, gemist = false;
  const MAKER = ` <span class="rol-label">Maker</span>`;
  const lijst = () => { try { return JSON.parse(localStorage.getItem("kamers") || "[]"); } catch { return []; } };
  const bewaarLijst = l => { try { localStorage.setItem("kamers", JSON.stringify(l)); } catch { meld("Je browser kan niets bewaren. Kopieer je persoonlijke link."); } };
  const onthoud = x => bewaarLijst([{...lijst().find(y => y.code === x.code), ...x}, ...lijst().filter(y => y.code !== x.code)].slice(0, 20));
  const metWie = r => r.spelers.filter(s => s.nr !== r.nr).map(s => s.naam).join(", ");
  const sinds = t => t ? `, begonnen ${new Date(t).toLocaleString("nl-NL", {day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"})}` : "";
  const sid = () => "s" + k.code;
  async function kamer(pad, b, sleutel = k?.sleutel, wacht = 25000) {
    let r; try { r = await fetch(SERVER + "/kamers" + pad, {method: b ? "POST" : "GET", headers: {...(b ? {"Content-Type": "application/json"} : {}), ...(sleutel ? {Authorization: "Bearer " + sleutel} : {})}, body: b ? JSON.stringify(b) : undefined, signal: AbortSignal.timeout?.(wacht)}); }
    catch { throw new Error("Geen verbinding met de competitie. Probeer het zo nog eens."); }
    const j = await r.json(); if (!r.ok) throw Object.assign(new Error(j.fout || "Er ging iets mis."), {status: r.status}); return j;
  }
  // de stand gaat ingepakt heen en weer
  const pak = async s => { const b = new Uint8Array(await new Response(new Blob([s]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer()); let t = ""; for (let i = 0; i < b.length; i += 8192) t += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(t); };
  const pakUit = async s => new Response(new Blob([Uint8Array.from(atob(s), c => c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
  const beurt = f => { const p = slot.then(f); slot = p.catch(() => {}); return p; };
  const spelNu = () => api(`spel?id=${sid()}&nr_manager=${k.nr}`);
  async function haal() {
    const r = await kamer(`/${k.code}?na=${versie}`); info = r; const met = metWie(r); if (lijst().find(x => x.code === k.code)?.met !== met) onthoud({...k, met, sinds: r.gemaakt});
    if (r.data && r.versie !== versie) { tekst = await pakUit(r.data); await DEEL("kamer_open", {id: sid(), tekst}); }
    const nieuw = r.versie !== versie; versie = r.versie; return nieuw;
  }
  const doeSamen = (p, b) => beurt(async () => {
    const lezen = p === "peil" || p === "zoek";
    for (let n = 0; n < 6; n++) {
      let r; try { r = await DEEL(p, {...b, id: sid(), samen: 1}); } catch (f) { if (!lezen) await DEEL("kamer_open", {id: sid(), tekst}); throw f; }
      if (lezen) return r;
      const t = await DEEL("kamer_tekst", {id: sid()});
      try { versie = (await kamer(`/${k.code}/zet`, {versie, data: await pak(t), verder: !!r.spel && !!S && r.spel.moment !== S.moment})).versie; tekst = t; return r; }
      catch (f) { if (f.status !== 409) { await DEEL("kamer_open", {id: sid(), tekst}); throw f; } versie = 0; await haal(); }        // iemand was net eerder: haal zijn zet op en doe de mijne erachteraan
    }
    throw new Error("Het is erg druk in de competitie. Probeer het nog eens.");
  });
  async function kijk() {
    clearTimeout(klok); if (!k) return; const code = k.code;
    if (!document.hidden || !info) try {            // de eerste keer ook als het tabblad nog op de achtergrond staat
      const eerst = info?.begonnen, nieuw = await beurt(haal) || gemist; fouten = 0; gemist = nieuw && bezig && !!S && info.begonnen; if (k?.code !== code) return;
      if (nieuw && document.activeElement?.closest("#blad input[data-ikke]")) gemist = true;             // niet hertekenen terwijl iemand zijn naam typt
      else if (nieuw || JSON.stringify(info.spelers) !== kijk.vorig) {
        kijk.vorig = JSON.stringify(info.spelers);
        if (zonderTeam()) { S = null; await instap(); }
        else if (!info.begonnen) { if (!document.activeElement?.closest("#blad input")) lobby(); }
        else if (nieuw && !(bezig && S)) { const oud = S?.moment, top = scrollY, voor = S?.voorstel.length || 0; S = await spelNu(); id = sid(); zk.uit = null;
          if (!eerst) { tab = "vandaag"; laatst = {}; } teken(); scrollTo(0, eerst ? top : 0);
          if (oud && oud !== S.moment) meld("De competitie is verder gegaan.", tab === "vandaag" ? "" : "vandaag"); else if (S.voorstel.length > voor) meld("Je hebt een voorstel voor een trade.", "vandaag"); }
      }
    } catch (f) { if (f.status === 403 || f.status === 404) { meld(f.message); bewaarLijst(lijst().filter(x => x.code !== code)); sluit(); return kiezen(); } if (++fouten === 3) meld(f.message); }
    if (k?.code === code) klok = setTimeout(kijk, info?.begonnen ? 5000 : 3000);
  }
  document.addEventListener("visibilitychange", () => { if (!document.hidden && k) kijk(); });
  addEventListener("hashchange", () => { if (location.hash.startsWith("#samen=")) location.reload(); });       // een uitnodiging geopend terwijl het spel al open stond
  const sluit = () => { clearTimeout(klok); k = null; info = null; versie = 0; gemist = false; tekst = ""; kijk.vorig = ""; };
  async function open(x) { sluit(); S = null; id = ""; k = x; onthoud(x); history.replaceState(null, "", "#samen=" + x.code); main.innerHTML = `<section><p role="status">De competitie wordt opgehaald.</p></section>`; await kijk(); if (k && !info) main.innerHTML = `<section><h2>Geen verbinding</h2><p>Zodra je weer verbinding hebt, gaat de competitie vanzelf open.</p><div class="knoppen"><button data-doe="weg">Naar het begin</button></div></section>`; }
  const link = (c, x = "") => location.origin + location.pathname + "#samen=" + c + x, eigen = x => link(x.code, `.${x.nr}.${x.sleutel}`);
  const kop = (h, p) => { $("#menu").innerHTML = ""; kleur("#0a4f7a", "#f2b632"); $("#kop").innerHTML = `<div class="kop"><div><h1>${h}</h1><p>${p}</p></div></div>`; topbalk(); voet(); };
  // de competitie loopt al en ik heb nog geen team: neem er een over van de computer
  async function instap() {
    kop("Samen spelen", "De competitie is al bezig. Je neemt een team over."); const x = await api(`instap?id=${sid()}`), anderen = info.spelers.filter(s => s.team).map(s => esc(s.naam)).join(", ");
    main.innerHTML = `<section><h2>${x.open ? "Kies je team" : "Nog even wachten"}</h2><p>${x.open ? `Je stapt in bij seizoen ${x.seizoen} en speelt tegen ${anderen}. Je krijgt het roster en de stand van dat team. Je score begint bij 0 en telt vanaf nu.` : "Tijdens de play-offs en de draft kan er niemand instappen. Zodra de zomer begint, kies je hier je team. Dit scherm ververst vanzelf."}</p>${x.open ? `<div class="teams">${x.teams.map(t => `<button data-doe="kamerinstap" data-i="${t.team}">${embleem(t.team)}<span>${esc(T(t.team).stad)} ${esc(T(t.team).naam)}</span><span class="zacht klein">${t.w}–${t.v} · aanzien ${t.aanzien}</span></button>`).join("")}</div>` : ""}</section>`;
  }
  const zonderTeam = () => info.begonnen && !info.spelers.find(s => s.nr === info.nr)?.team;
  const naamveld = (doe, knop, i = "") => { let n = ""; try { n = localStorage.getItem("naam") || ""; } catch {} return `<div class="keus" style="margin:12px 0 0"><label>Je naam<input id="mijnnaam" maxlength="24" autocomplete="nickname" value="${esc(n)}"></label><button class="hoofd" data-doe="${doe}" data-i="${i}">${knop}</button></div>`; };
  const mijnNaam = () => { const n = $("#mijnnaam").value.trim(); if (!n) { $("#mijnnaam").focus(); throw new Error("Vul eerst je naam in."); } try { localStorage.setItem("naam", n); } catch {} return n; };
  function lobby() {
    kop("Samen spelen", "Iedereen kiest een team. Daarna begint de competitie."); const ik = info.spelers.find(s => s.nr === info.nr), gast = info.spelers[0], wie = Object.fromEntries(info.spelers.filter(s => s.team).map(s => [s.team, s]));
    const wacht = info.spelers.filter(s => !s.team), rij = V.startteams;
    main.innerHTML = `<div class="twee"><section><h2>Wie doet er mee?</h2><ul>${info.spelers.map(s => `<li class="rij"><span class="deelnemer">${s.team ? embleem(s.team) : ""}<span><b>${esc(s.naam)}</b>${s.nr === info.nr ? " (jij)" : ""}${s.nr ? "" : MAKER}<br><span class="zacht klein">${s.team ? esc(T(s.team).stad + " " + T(s.team).naam) : "Kiest nog een team"}${s.hier ? "" : ", nu niet online"}</span></span></span>${info.nr === 0 && s.nr ? `<button class="klein" data-doe="kamerweg" data-i="${s.nr}">Verwijder</button>` : ""}</li>`).join("")}</ul></section>
      <section><h2>Nodig vrienden uit</h2><p>Stuur deze link. Wie hem opent, kan meedoen tot de competitie begint.</p><p class="link">${esc(link(k.code))}</p><div class="knoppen"><button class="hoofd" data-doe="kamerdeel">Deel de link</button></div></section></div>
      <section><h2>${info.nr === 0 ? "Klaar voor de start?" : "Wachten op de start"}</h2><p>${info.spelers.length < 2 ? "Er moet nog minstens één manager bij." : wacht.length ? `${esc(wacht.map(s => s.naam).join(" en "))} ${wacht.length > 1 ? "kiezen" : "kiest"} nog een team.` : info.nr === 0 ? "Iedereen heeft een team. Wil er later nog iemand bij? Dat kun je na de start toestaan bij <i>Mijn pagina</i>." : `${esc(gast.naam)} kan de competitie nu starten.`}</p>${info.nr === 0 ? `<div class="knoppen"><button class="hoofd" data-doe="kamerstart" ${info.spelers.length < 2 || wacht.length ? "disabled" : ""}>Start de competitie</button></div>` : ""}</section>
      <section><h2>${ik.team ? "Je team" : "Kies je team"}</h2><p class="zacht">Iedereen begint bij een klein team. Je kunt wisselen tot de start.</p><div class="teams">${rij.map(t => { const s = wie[t]; return `<button data-doe="kamerteam" data-i="${t}" aria-pressed="${ik.team === t}" ${s && s !== ik ? "disabled" : ""}>${embleem(t)}<span>${esc(T(t).stad)} ${esc(T(t).naam)}</span><span class="zacht klein">${s ? esc(s === ik ? "Jouw team" : "Van " + s.naam) : `Aanzien ${V.aanzien[t]} · markt ${ster(V.grootte[t])}`}</span></button>`; }).join("")}</div></section>`;
  }
  async function kopieer(t, tekst) { try { if (navigator.share && matchMedia("(pointer:coarse)").matches) await navigator.share({title: "Basketbalgame", url: t}); else { await navigator.clipboard.writeText(t); meld(tekst); } } catch (f) { if (f.name !== "AbortError") prompt("Kopieer deze link:", t); } }
  const mag = () => info.spelers.filter(s => !S.klaar.includes(Object.keys(S.managers).find(t => S.managers[t].nr === s.nr)));
  Object.assign(acties, {
    kamernieuw: async () => { const naam = mijnNaam(), r = await kamer("", {naam}, ""); await open({...r, naam}); },
    kamermee: async code => { const naam = mijnNaam(), r = await kamer(`/${code}/mee`, {naam}, ""); await open({...r, naam}); },
    kameropen: code => open(lijst().find(x => x.code === code)),
    kamerteam: async t => { await beurt(async () => { info = await kamer(`/${k.code}/team`, {team: t}); versie = info.versie; }); lobby(); },
    kamerweg: async nr => { await beurt(async () => { info = await kamer(`/${k.code}/weg`, {nr: +nr}); versie = info.versie; }); lobby(); },
    kamerdeel: () => kopieer(link(k.code), "De link is gekopieerd."),
    kamersleutel: async nr => { const s = info.spelers.find(s => s.nr === +nr); if (!confirm(`Een nieuwe link voor ${s.naam} maken? De oude toegang werkt dan niet meer.`)) return; const r = await kamer(`/${k.code}/sleutel`, {nr: +nr}); await kopieer(eigen(r), `De nieuwe link voor ${s.naam} is gekopieerd.`); },
    kamerstart: async () => { await beurt(async () => {
      await haal(); if (info.spelers.length < 2 || info.spelers.some(s => !s.team)) throw new Error("Iedereen moet eerst een team kiezen.");
      const t = (await DEEL("kamer_nieuw", {id: sid(), managers: Object.fromEntries(info.spelers.map(s => [s.team, {naam: s.naam, nr: s.nr}]))})).tekst;
      versie = (await kamer(`/${k.code}/zet`, {versie, data: await pak(t)})).versie; tekst = t; info.begonnen = true; });
      S = await spelNu(); id = sid(); tab = "vandaag"; laatst = {}; teken(); scrollTo(0, 0); },
    kamerinstap: async t => {
      const naam = info.spelers.find(s => s.nr === info.nr).naam;
      await beurt(async () => { await haal(); await DEEL("instap", {id: sid(), team: t, naam, nr: k.nr, samen: 1}); const n = await DEEL("kamer_tekst", {id: sid()});
        try { versie = (await kamer(`/${k.code}/zet`, {versie, data: await pak(n), team: t})).versie; tekst = n; info.spelers.find(s => s.nr === info.nr).team = t; }
        catch (f) { await DEEL("kamer_open", {id: sid(), tekst}); throw f; } });
      S = await spelNu(); id = sid(); tab = "vandaag"; laatst = {}; teken(); scrollTo(0, 0); },
    kameropenzet: async i => { await beurt(async () => { info = await kamer(`/${k.code}/open`, {aan: i === "1"}); }); teken(); meld(i === "1" ? "Nieuwe managers kunnen nu instappen. Stuur ze de link." : "Er kan niemand meer bij."); },
    kameruit: async nr => { await beurt(async () => { info = await kamer(`/${k.code}/weg`, {nr: +nr}); }); teken(); },
    klaar: async () => { const r = await doe("verder", {moment: S.moment}); if (r.reden) meld(r.reden, bestemming(r.reden)); if (!["seizoen", "playoffs"].includes(S.fase)) tab = "vandaag"; teken(); },
    nietklaar: async () => { await doe("nietklaar"); teken(); },
    nietwachten: async () => { if (!confirm("Doorgaan zonder te wachten? De staf van wie nog niet klaar is, neemt waar.")) return; const r = await doe("nietwachten"); teken(); if (r.reden) meld(r.reden, bestemming(r.reden)); },
  });
  // een seintje op dit apparaat als iedereen klaar is
  const kanBel = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window, appel = /iPhone|iPad/.test(navigator.userAgent), belAan = () => !!lijst().find(x => x.code === k?.code)?.bel && Notification.permission === "granted";
  const bytes = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));
  async function zetBel(aanzetten) {
    if (!kanBel) throw new Error(appel ? "Zet de game eerst op je beginscherm. Bij Uitleg, Samen spelen, staat hoe." : "Deze browser kan geen seintje geven.");
    if (aanzetten && await Notification.requestPermission() !== "granted") throw new Error("Je browser houdt meldingen tegen. Sta ze toe bij de instellingen van deze site.");
    const reg = await navigator.serviceWorker.register("bel.js"); await navigator.serviceWorker.ready;
    let a = await reg.pushManager.getSubscription(); if (!aanzetten && !a) return onthoud({...k, bel: false});
    if (!a) { const r = await fetch(SERVER + "/bel").then(x => x.json()); try { a = await reg.pushManager.subscribe({userVisibleOnly: true, applicationServerKey: bytes(r.sleutel)}); } catch { throw new Error("Meldingen aanzetten lukt niet in deze browser."); } }
    await kamer(`/${k.code}/bel`, {adres: a.endpoint, aan: aanzetten}); onthoud({...k, bel: aanzetten}); try { await (await caches.open("bel")).put("laatste", new Response(k.code)); } catch {}
  }
  acties.bel = async i => { const aanzetten = i === "1"; await zetBel(aanzetten); teken(); meld(aanzetten ? "Je krijgt een seintje als iedereen klaar is." : "Je krijgt geen seintje meer."); };
  acties.plaklink = async () => { const m = $("#plaklink").value.match(/#(samen|solo)=[a-z0-9.]+/); if (!m) throw new Error("Dit is geen link van deze game."); location.hash = m[0]; };
  const manager = t => S.managers[t]?.naam;
  // alle competities van dit apparaat, met de laatste stand; alleen wat veranderde wordt opnieuw uitgepakt
  async function overzicht() {
    return Promise.all(lijst().map(async x => {
      const basis = {code: x.code, maker: x.nr === 0};
      try {
        const r = await kamer(`/${x.code}?na=${x.v || 0}`, null, x.sleutel), met = metWie(r); basis.sinds = r.gemaakt; if (r.gemaakt !== x.sinds || met !== x.met) bewaarLijst(lijst().map(y => y.code === x.code ? {...y, met, sinds: r.gemaakt} : y));
        if (!r.begonnen || !r.spelers.find(s => s.nr === r.nr).team) return {...basis, met, team: r.spelers.find(s => s.nr === r.nr).team};
        let kort = x.kort;
        if (r.data) { const i = "s" + x.code; const t = await pakUit(r.data); if (x.code !== k?.code) await DEEL("kamer_open", {id: i, tekst: t}); const b = await api(`spel?id=${i}&nr_manager=${r.nr}`), m = b.tussenstand.find(y => y.nr === r.nr), nu = b.fase === "draft" && b.draft.find(d => !d.wie);
          kort = {team: b.team, w: m.w, v: m.v, titels: m.titels, score: m.score, plek: m.plek, van: b.tussenstand.length, seizoenen: m.seizoenen, seizoen: b.seizoen, fase: b.fase, zet: !!b.ontslag || (nu ? nu.team === b.team : !b.klaar.includes(b.team))};
          bewaarLijst(lijst().map(y => y.code === x.code ? {...y, v: r.versie, kort} : y)); }
        return {...basis, met, ...kort};
      } catch (f) { return {...basis, met: x.met, sinds: x.sinds, ...x.kort, zet: false, fout: f.status ? "Bestaat niet meer" : "Geen verbinding"}; }
    }));
  }
  // Weg voor iedereen als je de maker bent; anders alleen van dit apparaat.
  async function wis(code) {
    const x = lijst().find(y => y.code === code); if (!x) return;
    const los = () => { if (k?.code === code) sluit(); bewaarLijst(lijst().filter(y => y.code !== code)); };
    if (x.nr === 0) { try { await kamer(`/${code}/verwijder`, {}, x.sleutel); } catch (f) { if (f.status !== 403 && f.status !== 404) throw f; } }
    else if (x.bel) { try { const a = await (await navigator.serviceWorker.getRegistration())?.pushManager.getSubscription(); if (a) await kamer(`/${code}/bel`, {adres: a.endpoint, aan: false}, x.sleutel); } catch {} }
    los();
  }
  async function wisInfo(code) {
    const x = lijst().find(y => y.code === code); let met = x.met, begin = x.sinds, bestaat = true;
    try { const r = await kamer(`/${code}?na=999999999`, null, x.sleutel); met = metWie(r); begin = r.gemaakt; } catch (f) { if (f.status === 403 || f.status === 404) bestaat = false; }
    return {titel: `${x.kort ? T(x.kort.team).naam + ", " + x.kort.seizoen : "Competitie"} ${met ? "met " + met : ""}${sinds(begin)}`, maker: x.nr === 0, bestaat, met};
  }
  const kamerRijen = () => lijst().map(x => `<li class="rij"><span>${x.kort ? `${naam(x.kort.team)} <span class="zacht">${x.kort.seizoen}, plek ${x.kort.plek} van ${x.kort.van}</span>` : `Competitie ${esc(x.code.slice(0, 4))}`}${x.nr === 0 ? MAKER : ""}${x.met != null ? `<br><span class="zacht klein">Met ${esc(x.met || "nog niemand")}${sinds(x.sinds)}</span>` : ""}</span><span class="knoppen"><button class="klein" data-doe="wis" data-i="samen:${esc(x.code)}">Verwijder</button><button data-doe="kameropen" data-i="${esc(x.code)}">Openen</button></span></li>`).join("");
  return {
    ververs: async () => { if (!lijst().length) return; await overzicht(); const u = $("#kamerlijst"); if (u && !k && !u.contains(document.activeElement)) u.innerHTML = kamerRijen(); }, wis, wisInfo, sinds, hulp: {kamer, pak, pakUit, kopieer}, eigen: () => eigen(k),
    beschikbaar: aan, get aan() { return !!k; }, get code() { return k?.code; }, maker: () => k?.nr === 0, overzicht, doe: doeSamen, sluit,
    vraag: () => k ? `&nr_manager=${k.nr}` : "",
    kaart: () => !aan ? "" : `<section><h2>Samen spelen</h2><p>Speel met vrienden in dezelfde competitie, ieder met een eigen team. Je hoeft niet tegelijk online te zijn.</p>${lijst().length ? `<ul id="kamerlijst">${kamerRijen()}</ul>` : ""}${naamveld("kamernieuw", "Begin een competitie")}</section>` + (navigator.standalone ? `<section><h2>Heb je al een link?</h2><p>Plak je persoonlijke link om hier verder te spelen.</p><div class="keus" style="margin:0"><label>Link<input id="plaklink" autocomplete="off"></label><button class="hoofd" data-doe="plaklink">Open</button></div></section>` : ""),
    // een uitnodiging, je eigen link of een competitie waar je al in zit
    begin: async h => {
      const [code, nr, sleutel] = h.split("."); if (!aan || !/^[a-z2-9]{12}$/.test(code)) return false;
      const al = lijst().find(x => x.code === code);
      if (sleutel) { const r = {code, nr: +nr, sleutel, naam: al?.naam || ""}, i = await kamer(`/${code}?na=0`, null, sleutel).catch(f => { meld(f.message); }); if (i) { r.naam = i.spelers.find(s => s.nr === i.nr).naam; r.nr = i.nr; await open(r); return true; } }
      if (al) { await open(al); return true; }
      let u; try { u = await kamer(`/${code}/uitnodiging`, null, ""); } catch (f) { meld(f.message); return false; }
      kop("Samen spelen", "Je bent uitgenodigd."); const dicht = (u.begonnen && !u.open) || u.vol;
      main.innerHTML = `<section><h2>${esc(u.gastheer)} nodigt je uit</h2><p>${dicht ? (u.begonnen && !u.open ? "Deze competitie is al begonnen. De maker kan haar openzetten voor nieuwe managers." : "Deze competitie is vol.") : `Doe mee aan een basketbalcompetitie, ieder met een eigen team. ${u.begonnen ? "De competitie loopt al; je neemt een team over van de computer. " : ""}${u.namen.length > 1 ? "Nu doen mee: " + esc(u.namen.join(", ")) + "." : ""}`}</p>${dicht ? `<p>Speelde je al mee op een ander apparaat? Dan kun je er weer in. Open de game in de browser waarin je begon, of open je persoonlijke link. Lukt dat niet, vraag ${esc(u.gastheer)} dan om een nieuwe link: die maakt de maker op <i>Mijn pagina</i>, bij <i>Beheer van deze competitie</i>.</p>` : naamveld("kamermee", "Doe mee", code)}</section>`; return true;
    },
    knoppen: () => {
      if (S.ontslag) return "";
      if (S.fase === "draft") { const nu = S.draft.find(d => !d.wie); return (S.draft[0].wie || nu.team === S.team ? "" : `<button class="hoofd" data-doe="draftstart">Begin de draft</button>`) + (S.staf_draft ? "" : `<button data-doe="draftstaf">Laat je staf kiezen</button>`); }
      const ik = S.klaar.includes(S.team);
      return ik ? `<button data-doe="nietklaar">Toch nog niet klaar</button>` : `<button class="hoofd tweeregels" data-doe="klaar"><span>${{klaar: "Klaar voor de zomer", zomer: S.ronde < 4 ? "Klaar met deze ronde" : "Klaar voor het seizoen"}[S.fase] || "Klaar om te spelen"}</span><small>${straks(S.fase === "zomer" ? (S.ronde < 4 ? "ronde" : "begin") : "verder")}</small></button>`;
    },
    meer: () => (k.nr === 0 && !S.ontslag ? `<button data-doe="nietwachten">Niet langer wachten</button>` : "") + `<button data-doe="verderop">Verder op een ander apparaat</button>`,
    // de rij met deelnemers: links jouw knop, daarnaast wie waar staat; op Overzicht de volledige tussenstand
    balk: () => {
      const nu = S.fase === "draft" && S.draft.find(d => !d.wie), l = S.tussenstand, rest = l.filter(x => !S.klaar.includes(x.team) && x.team !== S.team).map(x => x.naam), en = rest.join(" en "), draft = S.fase === "draft";
      const zin = nu ? (nu.team === S.team ? "Jij bent aan de beurt in de draft." : manager(nu.team) && S.draft[0].wie ? `${manager(nu.team)} is aan de beurt in de draft.` : "De draft kan beginnen.") : S.klaar.includes(S.team) ? `Je bent klaar. Wachten op ${en}.` : rest.length ? "Zodra iedereen klaar is, gaat de competitie verder." : "De anderen zijn klaar en wachten op jou.";
      const status = x => draft ? "" : S.klaar.includes(x.team) ? `<span class="goed">Klaar ✓</span>` : `<span class="zacht">Bezig</span>`, wie = x => `<b>${esc(x.naam)}</b>${x.nr === S.nr ? " (jij)" : ""}${x.nr ? "" : MAKER}`, top = l[0].score;
      return `<section class="samen" aria-label="Managers"><div class="zet"><div class="knoppen">${SAMEN.knoppen()}</div><p>${esc(zin)}</p>${S.klaar.includes(S.team) && !belAan() && (kanBel || appel) ? `<div class="knoppen" style="margin-top:8px"><button class="klein" data-doe="bel" data-i="1">Geef me een seintje</button></div>` : ""}</div>${tab === "vandaag" ? `<div class="rol"><table><thead><tr><th class="l">Tussenstand</th><th>W–L</th><th class="breed">Dit seizoen</th><th>Score</th><th class="breed">Achter</th><th class="breed">Titels</th><th class="breed">Onderling</th><th class="l breed">${draft ? "" : "Status"}</th></tr></thead><tbody>${l.map(x => `<tr class="${x.nr === S.nr ? "ik" : ""}"><td class="l"><span class="deelnemer"><span class="plek">${x.plek}</span>${embleem(x.team)}<span>${wie(x)}<br><span class="klein zacht">${esc(T(x.team).naam)}<span class="smal">${status(x)}</span></span></span></span></td><td>${x.w}–${x.v}</td><td class="breed">${x.seizoen}</td><td><b class="score">${x.score}</b></td><td class="breed">${top - x.score || "–"}</td><td class="breed">${x.titels}</td><td class="breed">${x.onderling.join("–")}${x.rivaal ? ` <span class="klein goed">+${Math.round(x.rivaal)}</span>` : ""}</td><td class="l breed">${status(x)}</td></tr>`).join("")}</tbody></table></div>`
        : `<div class="wie">${l.map(x => `<span class="deelnemer"><span class="plek">${x.plek}</span>${embleem(x.team)}<span>${wie(x)}<br><span class="klein"><b>${x.score}</b> punten ${status(x)}</span></span></span>`).join("")}</div>`}</section>`;
    },
    toegang: () => `<section><h2>Seintje</h2><p>${belAan() ? "Dit apparaat krijgt een melding als iedereen klaar is en de competitie verdergaat." : "Krijg een melding als iedereen klaar is en de competitie verdergaat, ook als de game dicht is."}</p><div class="knoppen"><button data-doe="bel" data-i="${belAan() ? 0 : 1}">${belAan() ? "Zet uit" : "Geef me een seintje"}</button></div></section>` + (k.nr !== 0 ? "" : `<section><h2>Nieuwe managers</h2><p>${info.open ? "Open: wie deze link heeft, kan instappen en een team van de computer overnemen." : "Dicht: er kan niemand meer bij. Zet de competitie open als een vriend later wil instappen."}</p>${info.open ? `<p class="link">${esc(link(k.code))}</p>` : ""}<div class="knoppen">${info.open ? `<button class="hoofd" data-doe="kamerdeel">Deel de link</button>` : ""}<button data-doe="kameropenzet" data-i="${info.open ? 0 : 1}">${info.open ? "Zet dicht" : "Zet open"}</button></div>${info.spelers.filter(s => s.nr && !s.team).map(s => `<p class="rij" style="margin:12px 0 0"><span>${esc(s.naam)} koos nog geen team.</span><button class="klein" data-doe="kameruit" data-i="${s.nr}">Verwijder</button></p>`).join("")}</section><section><h2>Beheer van deze competitie</h2><p>Jij bent de maker. Alleen jij kunt doorgaan zonder te wachten (in het menu linksboven) en medespelers een nieuwe link geven.</p><p class="zacht">Is iemand zijn toegang kwijt, bijvoorbeeld door een nieuwe telefoon? Maak dan een nieuwe link.</p><div class="knoppen">${info.spelers.filter(s => s.nr).map(s => `<button class="klein" data-doe="kamersleutel" data-i="${s.nr}">Nieuwe link voor ${esc(s.naam)}</button>`).join("")}</div></section>`),
  };
})();
window.SAMEN = SAMEN;
