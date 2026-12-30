"use strict";
// Zelf getekende clubemblemen. Bewust geen bewerkingen van officiële logo's: elk beeld is een eigen, eenvoudig ontwerp.
// Vlakken krijgen de tweede clubkleur; class l = lijn, class g = uitsparing in de kleur van het schild.
const BEELD = {
  BOS: `<g class="l"><circle cx="24" cy="19" r="6"/><circle cx="19" cy="27" r="6"/><circle cx="29" cy="27" r="6"/></g>`,
  BKN: `<g class="l"><path d="M13 16h22M16 16l4 17h8l4-17M22 16l5 17M26 16l-5 17M18 24h12"/></g>`,
  NY: `<path d="M12 35V24h5v11zM18 35V18h5v17zM24 35V11l3-3 3 3v24zM31 35V21h5v14z"/>`,
  PHI: `<path d="M24 11c7 0 7 9 9 16l2 4H13l2-4c2-7 2-16 9-16z"/><circle cx="24" cy="34" r="3"/><path class="g" d="M25 21l-2 4 3 2-2 4h1.500l2.500-5-3-2 1.500-3z"/>`,
  TOR: `<path d="M24 37c-4 0-6-3-5-6l5-7 5 7c1 3-1 6-5 6zM24 22l-3-6 3-7 3 7zM17 27l-5-3-1-7 6 4zM31 27l5-3 1-7-6 4z"/>`,
  CHI: `<path d="M11 13c0 7 4 9 8 9h10c4 0 8-2 8-9 3 7 0 13-6 14l-3 8h-8l-3-8c-6-1-9-7-6-14z"/><path class="g" d="M20 26l3 1.500-3 1zM28 26l-3 1.500 3 1z"/>`,
  CLE: `<path d="M10 30c5-3 23-3 28 0-4 5-24 5-28 0zM17 27l1-9h12l1 9c-4-1-10-1-14 0z"/><path class="l" d="M19 18c3-6 10-8 17-6-3 5-6 6-9 6"/>`,
  DET: `<path d="M15 11h18v13H15zM21 24h6v8h-6z"/><circle cx="24" cy="34" r="4"/><path class="g" d="M15 14h18v1.800H15zM15 18h18v1.800H15z"/><circle class="g" cx="24" cy="34" r="1.600"/>`,
  IND: `<circle class="l" cx="24" cy="26" r="10"/><path d="M21 9h6v4h-6z"/><path class="l" d="M24 26l5-5M33 15l2 2"/>`,
  MIL: `<path class="l" d="M22 35c0-7-9-6-9-14v-7M13 21l-3-4M17 27v-9M26 35c0-7 9-6 9-14v-7M35 21l3-4M31 27v-9"/>`,
  ATL: `<path d="M9 14c10 0 17 3 20 9l9-1c-3 9-10 13-19 12l5-4c-6 0-9-2-11-5h6c-6-2-9-6-10-11z"/>`,
  CHA: `<path d="M24 10l6 3.500v7L24 24l-6-3.500v-7zM16.500 24l6 3.500v7l-6 3.500-6-3.500v-7zM31.500 24l6 3.500v7l-6 3.500-6-3.500v-7z"/>`,
  MIA: `<path d="M25 9c1 6 9 9 9 18 0 6-4 10-10 10s-10-4-10-10c0-4 2-6 4-8 0 3 1 4 3 5 0-6 0-10 4-15z"/><path class="g" d="M24 25c1 3 4 4 4 7s-2 4-4 4-4-1-4-4 3-4 4-7z"/>`,
  ORL: `<path class="l" d="M13 36l13-14"/><path d="M29 9l2 6 6 0-5 4 2 6-5-4-5 4 2-6-5-4h6zM14 14l1 3 3 1-3 1-1 3-1-3-3-1 3-1z"/>`,
  WSH: `<path d="M25 9l8 22H15zM10 33c7-3 21-3 28 0-5 4-23 4-28 0z"/><path class="g" d="M24 19l1 2.500 2.500.5-2 1.500.5 2.500-2-1.300-2 1.300.5-2.500-2-1.500 2.500-.5z"/>`,
  DEN: `<path class="l" d="M15 36l15-19"/><path d="M15 13c9-3 18 3 21 14l-3-1c-3-6-9-10-18-11z"/><path d="M29 33l3-3 4 1 2 4-4 3-4-1z"/>`,
  MIN: `<path d="M20 13l7 10h-4l6 8h-7v5h-4v-5h-7l6-8h-4z"/><path d="M32 10a6 6 0 1 0 6 8 5 5 0 0 1-6-8z"/>`,
  OKC: `<path d="M27 9L14 27h8l-3 12 15-18h-9z"/>`,
  POR: `<circle class="l" cx="24" cy="24" r="13"/><path d="M31 17l-4 10-10 4 4-10z"/><circle class="g" cx="24" cy="24" r="2"/>`,
  UTAH: `<path d="M10 22h20c3 0 5-3 8-6v17c-3-3-5-6-8-6H10z"/><path class="l" d="M16 27v5h10v-5M18 22v-5M22 22v-5M26 22v-5"/>`,
  GS: `<path d="M13 25c0-9 5-14 11-14s11 5 11 14v11h-7V27h4c0-3-3-4-6-4v11h-4V23c-3 0-6 1-6 4h4v9h-7z"/>`,
  LAC: `<path d="M23 9v19H12c5-5 9-11 11-19zM26 13c2 5 6 11 10 15H26zM10 31h28l-5 6H15z"/>`,
  LAL: `<path d="M11 24l8-12 5 7 4-5 9 10z"/><path class="l" d="M11 29q3.200-3 6.500 0t6.500 0 6.500 0 6.500 0M14 35q2.500-3 5 0t5 0 5 0 5 0"/>`,
  PHX: `<path d="M15 31a9 9 0 0 1 18 0z"/><path class="l" d="M10 35h28M24 17v-6M14.500 21l-4-4M33.500 21l4-4"/>`,
  SAC: `<path d="M22.500 8h3v3h3v3h-3v3h-3v-3h-3v-3h3zM16 20c4-3 12-3 16 0l-4 11h-8zM15 33h18v5H15z"/>`,
  DAL: `<path class="l" style="stroke-width:5" d="M16 34c-3-5-4-10-3-14 2-9 20-9 22 0 1 4 0 9-3 14"/><path d="M12 34h7v4h-7zM29 34h7v4h-7z"/>`,
  HOU: `<path d="M24 8c5 4 7 10 6 18H18c-1-8 1-14 6-18zM16 22v10l-5 3c0-6 1-10 5-13zM32 22v10l5 3c0-6-1-10-5-13zM20 29h8l-4 10z"/><circle class="g" cx="24" cy="18" r="2.600"/>`,
  MEM: `<ellipse cx="24" cy="30" rx="8" ry="6.500"/><ellipse cx="13.500" cy="22" rx="3" ry="4"/><ellipse cx="20" cy="16" rx="3" ry="4.500"/><ellipse cx="28" cy="16" rx="3" ry="4.500"/><ellipse cx="34.500" cy="22" rx="3" ry="4"/>`,
  NO: `<path d="M20 10c5 0 7 4 6 8-1 5 4 5 8 9-2 7-8 10-16 9 2-2 2-3 1-5-3-5 1-9 0-13l-9 9c-1-6 3-16 10-17z"/><circle class="g" cx="20.500" cy="14.500" r="1.300"/>`,
  SA: `<path class="l" d="M10 13c0 10 5 13 12 13"/><path d="M29 15l2 6 6-3-3 6 6 2-6 2 3 6-6-3-2 6-2-6-6 3 3-6-6-2 6-2-3-6 6 3z"/><circle class="g" cx="29" cy="26" r="2.200"/>`,
};
const SCHILD = [`<circle cx="24" cy="24" r="22"/>`, `<path d="M24 2l19 5v18c0 11-9 17-19 21C14 42 5 36 5 25V7z"/>`, `<path d="M24 2l20 11v22L24 46 4 35V13z"/>`, `<rect x="3" y="3" width="42" height="42" rx="11"/>`];
const contrast = (a, b) => { const [x, y] = [helder(a), helder(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); };
function embleem(t) {
  const a = T(t).kleur, b = T(t).kleur2, ink = contrast(a, b) >= 2.6 ? b : helder(a) > .3 ? "#111111" : "#ffffff";
  const vorm = SCHILD[Object.keys(V.teams).indexOf(t) % 4];
  return `<svg class="embleem" viewBox="0 0 48 48" aria-hidden="true" style="--a:${esc(a)};--b:${esc(ink)}"><g class="rand">${vorm}</g><g class="beeld">${BEELD[t] || `<text x="24" y="29" text-anchor="middle" font-size="14" font-weight="800">${esc(t)}</text>`}</g></svg>`;
}
