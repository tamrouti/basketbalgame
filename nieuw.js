"use strict";
// Releases, nieuwste bovenaan. Ze staan onder "Wat is nieuw".
const RELEASES = [
  window.SAMEN?.beschikbaar ? {nr: "6.1", datum: "2026-12-31", kort: "Neem je manager mee naar je telefoon of een andere computer.", punten: ["Verder op een ander apparaat: in het menu linksboven, op Mijn pagina en naast je spellen op het beginscherm.", "Scan de code of open de link. Je krijgt daarna op elk apparaat de nieuwste stand.", "Het werkt voor een spel dat je alleen speelt en voor een gezamenlijke competitie."]}
    : {nr: "6.1", datum: "2026-12-31", kort: "Kleine verbeteringen in de deelversie. Op de NAS staan je spellen al op elk apparaat in huis klaar.", punten: []},
  {nr: "6.0", datum: "2026-12-30", kort: "Een bestuur met gevolgen, en een loopbaan die klein begint.", punten: ["Board: kies een afspraak. Hoger inzetten geeft meer budget, lager inzetten geeft tijd.", "Het bestuur oordeelt drie keer per jaar. Gaat het slecht, dan krijg je een ultimatum. Ontslag kan alleen in de zomer.", "Bij veel vertrouwen mag je iets vragen: budget, een stafpunt of geduld.", "Teams hebben een grootte en aanzien. Je begint bij een klein team en verdient met je reputatie een groter team.", "De managerscore meet nu wat jij toevoegt. Oude seizoenen zijn opnieuw geteld.", "Divisies: een eigen stand, en 5 punten voor de winnaar.", ...(window.SAMEN?.beschikbaar ? ["Samen spelen: punten als je van een medespeler wint."] : [])]},
  {nr: "5.3", datum: "2026-12-30", kort: "Op de knoppen bovenaan staat nu wat er gebeurt als je drukt.", punten: ["Verder: tot welke dag, hoeveel wedstrijden en waarom het spel daar stopt.", "Volgende wedstrijd: datum en tegenstander.", "Start seizoen: een waarschuwing als er nog eigen spelers vertrekken of je roster niet klopt."]},
  {nr: "5.2", datum: "2026-12-30", kort: "Trades en salary cap: je ziet meteen wat mag, wat niet mag en waarom.", punten: ["Trades: een rekening voor beide teams, met hoeveel salaris er hooguit terug mag komen.", "Contracten: een balk met je payroll, de salary cap en de hard cap, en wat je nu mag.", "Mag iets niet, dan staat de reden erbij.", "Een rustiger lettertype met minder vette tekst."]},
  {nr: "5.1", datum: "2026-12-30", kort: "Een Board, een managerscore en je eigen pagina.", punten: ["Overzicht: je laatste vijf en volgende vijf wedstrijden, met ernaast nieuws uit de hele competitie.", "Board: je doelstellingen, je koers en de voortgang van je loopbaan.", "Topspelers: filter op East, West of een team.", "Mijn pagina: al je spellen, scores en instellingen. Klik op je naam rechtsboven.", ...(window.SAMEN?.beschikbaar ? ["Samen spelen: een tussenstand met de managerscore. Je ziet ook wie de maker is."] : []), "Het menu zit nu linksboven, onder de drie streepjes."]},
  ...(window.SAMEN?.beschikbaar ? [{nr: "5.0", datum: "2026-12-30", kort: "Samen spelen: met vrienden in dezelfde competitie.", punten: ["Nodig vrienden uit met een link. Iedereen kiest een team voordat de competitie begint.", "De competitie gaat verder zodra iedereen klaar is. Je hoeft niet tegelijk online te zijn.", "Stel elkaar trades voor, en kies om de beurt in de draft."]}] : []),
  {nr: "4.1", datum: "2026-12-30", kort: "Elke club heeft een eigen embleem.", punten: ["De emblemen zijn zelf getekend, in de kleuren van de club."]},
  {nr: "4.0", datum: "2026-12-30", kort: "Zie welke spelers onder je salary cap passen, met een compacte bovenbalk, je clubshirt en je arena.", punten: ["De tabbladen zijn verdeeld over groepen: Overzicht, Team, Front office en Competitie.", "Bij Contracten zie je in kleur welke spelers onder je salary cap passen.", "Belangrijke termen zijn nu Amerikaans, zoals payroll, roster en free agents.", "Knoppen die je minder vaak gebruikt, staan onder Meer.", "Elke club heeft een shirt in de eigen kleuren, en je ziet in welke zaal je speelt.", "Onderaan staat welke versie je speelt en wat er nieuw is."]},
  {nr: "3.3", datum: "2026-12-30", kort: "Uitleg bij woorden, spelers en knoppen, en een uitlegpagina.", punten: []},
  {nr: "3.2", datum: "2026-12-30", kort: "Vier kleurenthema's en je komende zeven wedstrijden op het overzicht.", punten: []},
  {nr: "3.1", datum: "2026-12-30", kort: "Het volledige schema van de play-offs.", punten: []},
  {nr: "3.0", datum: "2026-12-30", kort: "Traden vanuit een positie of speler, tweede posities, rotatie en vermoeidheid.", punten: []},
  {nr: "2.0", datum: "2026-12-30", kort: "Meerdere seizoenen, met speelplannen, training, scouts, contracten en de draft.", punten: []},
  {nr: "1.0", datum: "2026-12-30", kort: "De eerste versie: één seizoen met één team.", punten: []},
];
const dagTekst = d => new Date(d + "T12:00").toLocaleDateString("nl-NL", {day: "numeric", month: "long", year: "numeric"});
function voet() {
  const r = RELEASES[0], k = (doe, n) => `<button class="tekst" data-doe="${doe}">${n}</button>`;
  $("#voet").innerHTML = `<div><nav aria-label="Voettekst">${k("uitleg", "Uitleg")}${k("versies", "Wat is nieuw")}${k("thema", "Thema")}${k("ik", "Mijn pagina")}</nav><p class="klein zacht">Basketbalgame ${r.nr} · Statistieken: ${esc(V.bron)} · Niet verbonden aan de NBA</p></div>`;
}
function versies() {
  venster.innerHTML = `<div class="rij"><h2>Wat is er nieuw?</h2><button data-doe="sluit">Sluiten</button></div>` + RELEASES.map(r => `<h3 style="margin-top:16px">Versie ${r.nr} <span class="zacht klein">${dagTekst(r.datum)}</span></h3><p style="margin:4px 0">${r.kort}</p>${r.punten.length ? `<ul class="punten">${r.punten.map(x => `<li>${x}</li>`).join("")}</ul>` : ""}`).join("");
  venster.open || venster.showModal();
}
const helder = c => { const [r, g, b] = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255).map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
