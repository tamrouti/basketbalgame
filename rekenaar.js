"use strict";
// Draait op de achtergrond: Python in de browser (Pyodide, MPL-2.0) met dezelfde spelregels als de versie met een server.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const REGELS = ["basis.py", "plannen.py", "motor.py", "ontwikkel.py", "bestuur.py", "jaren.py", "spel.py", "zoeker.py", "mensen.py", "archief.py", "handel.py", "live.py", "api.py", "spelers.json"];
let py, vraag, vers = 0;
// De nieuwste echte spelerscijfers staan op de tak "live" van dezelfde GitHub-pagina. Zonder verbinding speel je door met de vorige.
const LIVE = location.hostname.endsWith(".github.io") ? `https://raw.githubusercontent.com/${location.hostname.split(".")[0]}/${location.pathname.split("/")[1]}/live/echt.json` : "echt.json";
async function cijfers() {
  if (Date.now() - vers < 4 * 36e5) return;
  vers = Date.now();
  try { const r = await fetch(LIVE, {signal: AbortSignal.timeout(6000)}); if (r.ok) vraag("cijfers", await r.text()); } catch {}
}
const sync = lezen => new Promise((ja, nee) => py.FS.syncfs(lezen, f => f ? nee(f) : ja()));
const klaar = (async () => {
  const {loadPyodide} = await import(PYODIDE + "pyodide.mjs");
  py = await loadPyodide({indexURL: PYODIDE});
  postMessage({stand: "De competitie wordt klaargezet."});
  py.FS.mkdirTree("/regels"); py.FS.mkdirTree("/loopbanen"); py.FS.mount(py.FS.filesystems.IDBFS, {}, "/loopbanen"); await sync(true);
  await Promise.all(REGELS.map(async f => { const r = await fetch("regels/" + f); if (!r.ok) throw new Error(f); py.FS.writeFile("/regels/" + f, new Uint8Array(await r.arrayBuffer())); }));
  vraag = py.runPython(`
import sys, os, json
os.environ["SPELLEN"] = "/loopbanen"
sys.path.insert(0, "/regels")
import api
from basis import Fout
from urllib.parse import parse_qsl
def vraag(p, b):
    try:
        naam, _, q = p.partition("?")
        d = json.loads(b) if b else {}
        if naam == "kamer_open":
            api.kamer_open(d["id"], d["tekst"]); uit = {}
        elif naam == "cijfers":
            api.live.zet(d); uit = {}
        elif naam == "kamer_nieuw":
            api.kamer_nieuw(d["id"], d["managers"]); uit = {"tekst": api.kamer_tekst(d["id"])}
        elif naam == "inlezen":
            api.inlezen(d["id"], d["tekst"]); uit = {}
        elif naam == "kamer_tekst":
            uit = api.kamer_tekst(d["id"])
        else:
            uit = api.doe(naam, d) if b else api.lees(naam, dict(parse_qsl(q)))
        return json.dumps({"uit": uit}, ensure_ascii=False)
    except Fout as e:
        return json.dumps({"fout": str(e)}, ensure_ascii=False)
vraag`);
  await cijfers();
})();
klaar.catch(() => {});
let rij = Promise.resolve();
onmessage = ({data: {nr, p, b}}) => { rij = rij.then(async () => {
  try {
    await klaar; if (b) await cijfers(); const r = JSON.parse(vraag(p, b || ""));
    if (r.fout) return postMessage({nr, fout: r.fout});
    if (b && p !== "peil" && p !== "zoek" && !p.startsWith("kamer_") && !b.includes('"samen":1')) await sync(false);
    postMessage({nr, uit: JSON.stringify(r.uit)});
  } catch (f) { console.error(f); postMessage({nr, fout: py && vraag ? "Er ging iets mis in het spel." : "Het spel kon niet laden. Controleer je internetverbinding en ververs de pagina."}); }
}); };
