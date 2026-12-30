"use strict";
// Vervangt de server: elke vraag gaat naar de rekenaar op de achtergrond, die de spelregels in de browser uitvoert.
const DEEL = (() => {
  const w = new Worker("rekenaar.js", {type: "module"}), open = new Map(); let nr = 0;
  const faal = t => { open.forEach(([, nee]) => nee(new Error(t))); open.clear(); };
  w.onerror = () => faal("Het spel kon niet starten. Controleer je internetverbinding en ververs de pagina.");
  w.onmessage = e => { const m = e.data; if (m.stand) { const b = document.querySelector("#laden"); if (b) b.textContent = m.stand; return; }
    const p = open.get(m.nr); if (!p) return; open.delete(m.nr); m.fout ? p[1](new Error(m.fout)) : p[0](JSON.parse(m.uit)); };
  addEventListener("DOMContentLoaded", () => { document.querySelector("#blad").innerHTML = `<section><h2>Basketbalgame</h2><p id="laden" role="status">Het spel wordt geladen. De eerste keer duurt dat even.</p></section>`; });
  return (p, b) => new Promise((ja, nee) => { open.set(++nr, [ja, nee]); w.postMessage({nr, p, b: b ? JSON.stringify(b) : null}); });
})();
window.DEEL = DEEL;
