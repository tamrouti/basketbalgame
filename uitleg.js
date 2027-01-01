"use strict";
// Eén bron voor alle uitleg: de kaartjes bij aanwijzen of aantikken én de woordenlijst op de uitlegpagina.
const WOORDEN = {
  "Cijfers van een speler": {
    cijfer: ["Cijfer", "Hoe goed een speler nu is. Het telt mee wat hij aanvallend en verdedigend toevoegt. 67 is gemiddeld in de NBA, vanaf 80 is iemand een ster. Bij de start haalden 17 spelers dat."],
    kan: ["Kan worden", "Het cijfer dat een speler onder de 26 op zijn top kan halen, volgens je scouts. Hoe beter je hem kent, hoe smaller de marge. Er blijft altijd toeval over."],
    pos: ["Pos", "Positie: G is guard, F is forward, C is center. Bij twee letters kan hij beide spelen; de eerste is zijn vaste plek."],
    lft: ["Lft", "Leeftijd. Spelers zijn gemiddeld rond hun 27e op hun best. Daarna worden ze langzaam minder, vanaf 30 sneller."],
    fris: ["Fris", "100 is uitgerust. Veel minuten maken moe, rustdagen helpen. Onder de 45 speelt iemand duidelijk minder en raakt hij eerder geblesseerd."],
    aanval: ["Aanval", "Punten per 100 aanvallen die hij aanvallend toevoegt, vergeleken met een gemiddelde speler. Plus is beter."],
    verdediging: ["Verdediging", "Punten per 100 aanvallen die hij verdedigend scheelt, vergeleken met een gemiddelde speler. Plus is beter."],
    eigenschap: ["Eigenschappen", "Van 1 tot 20. 11 is gemiddeld in de NBA, vanaf 15 is het een echt wapen."],
    bekend: ["Bekend", "Hoe goed je scouts deze speler kennen: nauwelijks, weinig, redelijk of goed. Meer scouten maakt de schattingen scherper."],
    nu: ["Nu", "Hoe goed een draftspeler nu ongeveer is. Ook dat is een schatting, want hij speelde nog niet in de NBA."],
  },
  "Statistieken": {
    wed: ["GP", "Games played: gespeelde wedstrijden."], min: ["MIN", "Minuten per wedstrijd. Een wedstrijd duurt er 48."], ptn: ["PTS", "Punten per wedstrijd."],
    reb: ["REB", "Rebounds: de bal pakken na een gemist schot, bij beide baskets samen."], ast: ["AST", "Assists: passes waar meteen een score uit volgt."],
    stl: ["STL", "Steals: ballen afgepakt van de tegenstander."], blk: ["BLK", "Blocks: geblokte schoten."], balv: ["TO", "Turnovers, balverlies: de bal kwijtgeraakt zonder schot. Minder is beter."],
    schot: ["FG", "Field goals: schoten uit het veld, twee- en driepunters samen: raak van geschoten, of het percentage raak. Vrije worpen tellen niet mee."],
    driep: ["3P", "Driepunters: raak van geschoten, of het percentage raak. Rond 36% is gemiddeld."], vrij: ["FT", "Free throws, vrije worpen: raak van genomen, of het percentage raak."],
    pm: ["+/–", "Het scoreverschil in de minuten dat hij op het veld stond. +8 betekent dat zijn team toen 8 punten meer maakte."],
    wv: ["W–L", "Wins en losses: gewonnen en verloren wedstrijden in het reguliere seizoen."], saldo: ["Saldo", "Gemiddeld puntenverschil per wedstrijd. Dit voorspelt vaak beter hoe sterk een team is dan de zeges."],
    reeks: ["Streak", "W3 betekent drie keer op rij gewonnen, L2 twee keer op rij verloren."],
    zaad: ["Plaats", "Plaats van het team in East of West na het reguliere seizoen. Nummer 1 begint tegen nummer 8."], mvp: ["MVP", "De waardevolste speler van het seizoen."],
  },
  "Speelplan": {
    past: ["Past", "Hoe goed dit systeem bij je spelers past, vergeleken met de andere systemen. Het verandert als je roster of opstelling verandert."],
    kennis: ["Ingeslepen", "Hoe goed je team dit systeem beheerst, van 10 tot 100. Het groeit elke week dat je het speelt en zakt als je stopt. Nieuwe spelers brengen het omlaag."],
    hoofd: ["Hoofdsysteem", "Het systeem waar je team op bouwt. Tegenstanders stemmen hun keuze hierop af."],
    tweede: ["Tweede systeem", "Je assistent kiest per tegenstander welk van je twee systemen beter werkt. Beide slijten wel langzamer in dan één systeem."],
    tempo: ["Tempo", "Snel geeft meer aanvallen per wedstrijd, voor allebei de teams. Rustig geeft er minder."],
    rebound: ["Na een schot", "Vol op de rebound levert extra kansen op, maar de ander kan makkelijker rennen. Snel terug doet het omgekeerde."],
    rotatie: ["Rotatie", "Hoeveel spelers er per wedstrijd meedoen. Klein: je besten spelen meer en het samenspel groeit sneller, maar ze worden moe. Groot: iedereen blijft fris."],
    minuten: ["Wie krijgt de minuten", "Ook jong talent geeft spelers onder de 25 met groeikansen meer speeltijd. Dat helpt later en kost nu wedstrijden. In de play-offs spelen altijd de besten."],
    spil: ["De aanval draait om", "Deze speler krijgt vaker de bal en neemt meer schoten."],
  },
  "Training en staf": {
    sfeer: ["Tevreden", "Van 0 tot 100, iedereen begint op 60. Te weinig minuten en veel verliezen maken ontevreden, winnen en persoonlijke begeleiding helpen. Een tevreden speler groeit iets sneller en vraagt minder salaris. Onder de 25 tekent hij niet bij."],
    hoofden: ["Hoofd van je staf", "Elke tak van je staf heeft een hoofd met een sterke en een zwakke kant. Dat komt boven op de punten die je verdeelt. Eén keer per jaar mag je iemand vervangen: in de zomer of voor de eerste wedstrijd."],
    punten: ["Punten verdelen", "Meer van het een is minder van het ander. Je keuze gaat pas in als alle punten verdeeld zijn."],
    routine: ["Routine", "Een vaste gewoonte die langzaam groeit. Na een seizoen of twee werkt hij volledig. Stop je, dan is hij veel sneller weg."],
    begeleiding: ["Persoonlijke begeleiding", "Een trainer werkt met deze speler aan één onderdeel. Hij groeit daardoor sneller, vooral als hij jong is."],
    werkt: ["Werkt aan", "Kies waar een trainer met deze speler aan werkt. Zijn groei gaat dan vooral naar dat onderdeel."],
    scout: ["Scoutopdracht", "Je scout bekijkt elke week dezelfde groep. Een enkel team leer je het snelst kennen, een grote groep langzamer."],
  },
  "Geld en contracten": {
    salaris: ["Salaris", "Miljoen dollar per seizoen. De bedragen zijn verzonnen: betere spelers kosten meer."],
    jaren: ["Jaren", "Hoeveel seizoenen het contract nog loopt, dit seizoen meegeteld. Bij 1 loopt het deze zomer af."],
    loonsom: ["Payroll", "Alle salarissen samen, ook van spelers die je wegstuurde en die nog geld krijgen."],
    plafond: ["Salary cap", "Tot dit bedrag haal je zonder beperking free agents. Erboven mag je alleen eigen spelers en spelers voor het minimumsalaris vastleggen. De cap stijgt elk jaar 4%."],
    hard: ["Hard cap", "De bovenste grens, ongeveer 27% boven de salary cap. Je team en je afspraak met het bestuur maken hem iets hoger of lager. Je mag er niets meer bij doen, ook niet voor eigen spelers. Alleen aanvullen tot 13 spelers voor het minimumsalaris mag nog."],
    vraagt: ["Vraagt per seizoen", "Wat hij wil verdienen. Hij vraagt minder van een team dat veel wint. Een andere looptijd dan hij wil, kost extra."],
    keuze: ["Draft pick", "Het recht om in een bepaald jaar een nieuwe speler te kiezen. Een pick van een zwak team is meer waard, want dat team kiest eerder."],
    zeges: ["Verschil in zeges", "Hoeveel wedstrijden deze trade je ongeveer scheelt over een heel seizoen. Het is een schatting voor dit jaar en telt groei niet mee."],
  },
  "Competitie": {
    eer: ["Eregalerij", "Voor spelers die in deze competitie MVP werden of jarenlang tot de top hoorden. Ze komen erin als ze stoppen."],
    live: ["Live NBA", "Elke dag komt er nieuws uit de echte NBA. Je spel volgt de cijfers, en op de datum in je spel ook de echte blessures en trades van die dag. Speel je verder dan vandaag, dan neemt de simulatie het over. Salarissen en draft picks van echte trades zijn niet bekend en tellen niet mee. Het werkt alleen in het seizoen dat ook echt gespeeld wordt."],
  },
  "Bestuur": {
    vertrouwen: ["Vertrouwen", "Hoe tevreden het bestuur is, van 0 tot 100. Het verandert rond Kerst, voor de trade deadline en na de play-offs. Boven 75 mag je iets vragen, onder 40 krijg je een ultimatum. Ontslag volgt alleen onder 25 en na een gemist ultimatum."],
    reputatie: ["Reputatie", "Jouw naam als manager, van 0 tot 100. Ze stijgt als je meer haalt dan een gemiddelde manager met je team. Teams met een aanzien tot ongeveer je reputatie willen je hebben."],
    eigenaar: ["Eigenaar", "Elk team heeft een eigenaar met een eigen karakter. Dat bepaalt je budget, je doel of hoe snel het vertrouwen verandert."],
    opdracht: ["Opdracht voor drie jaar", "Haal je hem, dan krijg je 15 punten voor je managerscore, 15 vertrouwen en 5 reputatie. Lukt het niet binnen drie jaar, dan verlies je 15 vertrouwen en 5 reputatie. Na drie jaar volgt een nieuwe."],
    aanzien: ["Aanzien", "Hoe aantrekkelijk een team is: de grootte van de markt en de resultaten. Een grote markt geeft een iets hogere hard cap en goedkopere spelers, maar het bestuur vraagt ook meer."],
    gunst: ["Iets vragen", "Kan boven 75 vertrouwen, een keer per jaar."],
    par: ["Gemiddeld", "De zeges die een gemiddelde manager met dit team zou halen. Wat je erfde telt elk jaar minder mee; vanaf je vierde jaar is het voor iedereen 41."],
    doel: ["Doel", "Het aantal zeges dat het bestuur verwacht. Het volgt uit je roster en je afspraak. Na je eerste jaar vraagt het bestuur ook vooruitgang. Haal je tijdens het seizoen versterking, dan gaat het doel omhoog."],
    score: ["Managerscore", "30 punten per seizoen als je precies haalt wat een gemiddelde manager met je team haalt, en een punt erbij of eraf per zege verschil. Daar komen punten bij voor je divisie, de play-offs en de titel. Alle seizoenen tellen op."],
    koers: ["Afspraak", "Hoe hoger je inzet, hoe meer middelen je krijgt. De afspraak ligt vast vanaf de eerste wedstrijd."],
  },
};
const UITLEG = Object.assign({}, ...Object.values(WOORDEN));
// opschriften van kolommen en eigenschappen die naar een uitleg wijzen
const KOLOM = {"Cijfer": "cijfer", "Kan worden": "kan", "Kan": "kan", "Pos": "pos", "Lft": "lft", "Fris": "fris", "Tevreden": "sfeer", "MIN": "min", "PTS": "ptn", "Punten": "ptn", "REB": "reb", "Rebounds": "reb", "AST": "ast", "Assists": "ast",
  "STL": "stl", "Steals": "stl", "BLK": "blk", "Blocks": "blk", "TO": "balv", "FG": "schot", "3P": "driep", "FT": "vrij", "+/–": "pm", "GP": "wed", "W–L": "wv", "Saldo": "saldo", "Streak": "reeks", "MVP": "mvp",
  "Salaris": "salaris", "Jaren": "jaren", "Vraagt per seizoen": "vraagt", "Bekend": "bekend", "Nu": "nu", "Werkt aan": "werkt", "Doel": "doel", "Score": "score", "Dit seizoen": "k:Dit seizoen", "Achter": "k:Achter", "Onderling": "k:Onderling", "Titels": "k:Titels", "Plek": "k:Plek", "Vertrouwen": "vertrouwen", "Driepunters": "k:Driepunters", "W": "k:W", "L": "k:L", "Mag het?": "k:Cap", "Volgorde": "k:Volgorde", "OT": "k:OT"};
const LOS = {
  "k:Driepunters": "Rake driepunters per wedstrijd.", "k:Dit seizoen": "Punten voor de managerscore die je dit seizoen haalde.", "k:Achter": "Zoveel punten achter de nummer 1.", "k:Onderling": "Winst en verlies tegen de andere managers, dit seizoen.", "k:Titels": "Hoe vaak je kampioen werd.", "k:Plek": "Je plaats op managerscore tussen de deelnemers.", "k:W": "Gewonnen wedstrijden.", "k:L": "Verloren wedstrijden.", "k:Cap": "Mag dit contract nu? Groen past onder je salary cap. Geel mag alleen omdat hij voor het minimumsalaris tekent. Rood mag niet.", "k:OT": "Overtime, verlenging: vijf extra minuten bij gelijke stand.",
  "k:Volgorde": "De bovenste vijf beginnen. Hoe hoger iemand staat, hoe meer minuten hij krijgt.",
  "e:Scoren": "Hoeveel hij schiet en vrije worpen verdient. Het zegt niets over hoe vaak het raak is.", "e:Driepunter": "Hoe vaak zijn driepunters raak zijn.", "e:Afmaken": "Hoe vaak zijn tweepunters raak zijn.", "e:Vrije worpen": "Hoe vaak zijn vrije worpen raak zijn.",
  "e:Passen": "Hoeveel assists hij geeft.", "e:Balvastheid": "Hoe weinig hij de bal verliest. Hoger is beter.", "e:Aanvallende rebound": "Rebounds na een gemist schot van zijn eigen team. Dat geeft een nieuwe kans.",
  "e:Verdedigende rebound": "Rebounds na een gemist schot van de tegenstander.", "e:Verdedigen": "Hoeveel punten hij de tegenstander scheelt.", "e:Stelen": "Hoe vaak hij de bal afpakt.", "e:Blokken": "Hoe vaak hij schoten blokt.",
};
const KNOP = {
  "klaar:": "Laat weten dat je klaar bent. De competitie gaat verder zodra iedereen klaar is.", "nietklaar:": "Trek je klaar in, zodat je nog iets kunt veranderen.", "nietwachten:": "Ga verder zonder wie nog niet klaar is. Hun staf neemt waar.",
  "speel:verder": "Speelt door tot er iets te beslissen valt, zoals een zware blessure of een oordeel van het bestuur.", "speel:duel": "Speelt tot en met je eerstvolgende wedstrijd en laat de cijfers zien.", "speel:einde": "Speelt alles achter elkaar, zonder te stoppen.",
  "naarzomer:": "Sluit het seizoen af. Het bestuur geeft zijn oordeel en de draft begint.", "draftstart:": "De teams kiezen om de beurt. Het stopt als jij mag kiezen.", "draftstaf:": "Je staf kiest al je spelers, op basis van wat je scouts weten.",
  "zomer:": "Andere teams halen nu free agents. Daarna dalen de prijzen.", "begin:": "Sluit de zomer af. Eigen spelers zonder nieuw contract vertrekken dan.",
  "ik:": "Al je spellen, scores en instellingen.", "groep:board": "Je afspraak met het bestuur, je doelen en de voortgang van je loopbaan.", "groep:vandaag": "Je wedstrijden en het laatste nieuws.", "groep:team": "Roster, speelplan en training.", "groep:transfers": "Trades, contracten, scouting en in de zomer de draft.", "groep:competitie": "De play-offs, de stand, topspelers en de kampioenen.",
  "tab:vandaag": "Je wedstrijden en het laatste nieuws.", "tab:selectie": "Je spelers, hun cijfers en de opstelling.", "tab:plan": "Hoe je team aanvalt en verdedigt, en hoeveel spelers meedoen.", "tab:training": "Waar je team aan werkt en wie er extra begeleiding krijgt.",
  "tab:scouting": "Waar je scouts kijken, je staf en de nieuwe draft class.", "tab:ruilen": "Zoek een betere speler en kijk wat hij kost.", "tab:markt": "Je payroll, free agents en lopende contracten.", "tab:stand": "De ranglijst van East en West.",
  "tab:spelers": "De beste spelers per statistiek.", "tab:kampioenen": "Kampioenen, prijzen, records en de eregalerij.", "tab:series": "Het schema van de play-offs.", "tab:draft": "Kies nieuwe spelers.", "tab:uitleg": "Hoe het spel werkt, met alle woorden op een rij.",
};

function uitlegBlad() {
  const sys = g => `<div class="rol"><table class="lees"><thead><tr><th class="l">Systeem</th><th class="l">Wat het is en vraagt</th></tr></thead><tbody>${Object.values(V[g]).map(([n, t]) => `<tr><td class="l"><b>${n}</b></td><td class="l">${t}</td></tr>`).join("")}</tbody></table></div>`;
  const vak = x => `<td class="${x >= .5 ? "goed" : x <= -.5 ? "fout" : "zacht"}">${x > 0 ? "+" : x < 0 ? "−" : ""}${Math.abs(x).toFixed(1).replace(".", ",")}</td>`;
  const tegen = `<div class="rol"><table><thead><tr><th class="l">Aanval</th>${Object.values(V.verd).map(([n]) => `<th>${n}</th>`).join("")}</tr></thead><tbody>${Object.entries(V.aanval).map(([a, [n]]) => `<tr><td class="l"><b>${n}</b></td>${Object.keys(V.verd).map(v => vak(V.tegen[a][v])).join("")}</tr>`).join("")}</tbody></table></div>`;
  const lijst = r => `<ul class="punten">${r.map(x => `<li>${x}</li>`).join("")}</ul>`;
  const d = [
    ["Zo speel je", `<p>Je bent manager van één team, jaren achter elkaar. Je beslist vooraf; tijdens een wedstrijd stuur je niet bij.</p><ol class="punten"><li><b>Kies je speelplan.</b> Neem bij <i>Team</i>, <i>Speelplan</i> een aanval en een verdediging die bij je spelers passen.</li><li><b>Zet je training klaar.</b> Verdeel de punten, kies twee routines en geef jonge spelers begeleiding.</li><li><b>Stuur je scouts op pad.</b> Naar de draft, free agents of een team waar je mee wilt traden.</li><li><b>Druk op <i>Verder</i>.</b> Het spel stopt zodra er iets te beslissen valt.</li><li><b>Bouw in de zomer verder.</b> Na de play-offs volgen de draft, contracten en free agents.</li></ol><p>Wil je weinig regelen? Je assistent bepaalt de opstelling, en de rest blijft staan zoals je het achterliet.</p>`],
    ["Wat wint wedstrijden", lijst(["<b>Je spelers</b> tellen het zwaarst, vooral wie de meeste minuten krijgt.", "<b>Je speelplan</b> telt op drie manieren: past het bij je spelers, is het ingeslepen en wat speelt de tegenstander?", "<b>Frisheid</b>: vermoeide spelers presteren minder.", "<b>Thuis spelen</b> geeft een klein voordeel.", "<b>Geluk</b>: elke wedstrijd wordt aanval voor aanval uitgerekend. Eén avond kan alles gebeuren, over een seizoen wint kwaliteit."])],
    ["Speelplan", `<p>Een systeem heeft tijd nodig. Elk jaar een ander plan kiezen werkt meestal slechter dan een passend plan jaren volhouden.</p><h3>Aanval</h3>${sys("aanval")}<h3>Verdediging</h3>${sys("verd")}<h3>Wat werkt waartegen</h3><p>Voordeel voor de aanval, in punten per 100 aanvallen. Ongeveer zoveel aanvallen heeft een team per wedstrijd.</p>${tegen}`],
    ["Spelers beter maken", lijst(["Jonge spelers groeien, oudere worden minder. De top ligt gemiddeld rond 27 jaar.", "Speeltijd helpt: wie veel speelt, groeit sneller.", "Individueel trainen, goede trainers, routines en persoonlijke begeleiding versnellen de groei.", "Individueel trainen kost iets: vanaf drie punten worden je spelers sneller moe. En met minder dan drie punten op aanval of verdediging komt een systeem nooit verder dan 80, 60 of 40% ingeslepen.", "Tijdens het seizoen krijg je vijf keer een ontwikkelverslag. De grootste stap komt in de zomer.", "Tevreden spelers groeien iets sneller. Bij <i>Roster</i> zie je wie meer wil spelen of vaker wil winnen.", "Er zit toeval in. Een talent kan mislukken en een onbekende kan doorbreken."])],
    ["Scouten en de draft", lijst(["Cijfer, leeftijd en lengte zie je van iedere NBA-speler. Hoe ver iemand groeit en welk systeem hem ligt, is een schatting.", "Een marge als 72–84 betekent dat je scouts het nog niet weten. Meer kijken maakt hem smaller.", "Elke zomer komen er zestig nieuwe spelers, in twee rondes. Bij de teams zonder play-offs beslist een loting wie de eerste vier keuzes krijgt; zwakke teams hebben daarin meer kans.", "Een speler uit de eerste ronde ligt vier jaar vast voor weinig geld, een speler uit de tweede ronde twee jaar."])],
    ["Trades", lijst([`Begin bij wat je wilt verbeteren: een positie of een speler. Je staf zoekt wie haalbaar is en wat hij kost.`, "Een topteam wil spelers die nu helpen. Een zwak team wil jeugd en draft picks.", "Computerteams ruilen ook onderling en doen jou soms een voorstel. Dat staat bij <i>Overzicht</i> en blijft ongeveer twee weken geldig. Je kunt het aannemen, aanpassen of afwijzen.", "Drie gewone spelers leveren je geen ster op: het beste stuk moet van jouw kant komen, of je betaalt flink bij."]) +
      `<h3>Wat mag niet</h3>` + lijst(["Traden na de trade deadline, tot de play-offs voorbij zijn.", "Meer dan vier spelers of vier draft picks per kant.", "Tijdens het seizoen minder dan 13 of meer dan 15 spelers overhouden. In de zomer is 18 het maximum.", "Te veel salaris terugkrijgen. Daarvoor gelden deze grenzen, voor allebei de teams:"]) +
      `<div class="rol"><table class="lees"><thead><tr><th class="l">Je payroll na de trade</th><th class="l">Zoveel salaris mag er terugkomen</th></tr></thead><tbody><tr><td class="l">Onder de salary cap</td><td class="l">Zoveel als je wilt</td></tr><tr><td class="l">Boven de salary cap</td><td class="l">Wat je weggeeft, plus een kwart, plus 1 miljoen</td></tr><tr><td class="l">Boven de hard cap</td><td class="l">Nooit meer dan je weggeeft</td></tr></tbody></table></div><p>Voorbeeld: je zit boven de salary cap en geeft 20 miljoen weg. Dan mag er hooguit 26 miljoen terugkomen: 20, plus 5, plus 1. Zou je daarmee boven de hard cap komen, dan ligt de grens lager.</p>`],
    ["Contracten en salary cap", `<p>De salary cap is nu ${S ? mln(S.plafond) : "165,0 mln"} en de hard cap ${S ? mln(S.hard) : "209,6 mln"}. Allebei stijgen ze elk jaar 4%.</p><div class="rol"><table class="lees"><thead><tr><th class="l">Wie wil je vastleggen?</th><th class="l">Tot welke grens?</th></tr></thead><tbody><tr><td class="l">Free agent</td><td class="l">Je payroll moet onder de salary cap blijven</td></tr><tr><td class="l">Free agent voor het minimum</td><td class="l">Mag ook boven de salary cap, tot de hard cap</td></tr><tr><td class="l">Eigen speler</td><td class="l">Mag ook boven de salary cap, tot de hard cap</td></tr><tr><td class="l">Je hebt nog geen 13 spelers</td><td class="l">Voor het minimumsalaris mag je altijd aanvullen, zelfs boven de hard cap</td></tr></tbody></table></div>` + lijst(["In de zomer bieden andere teams op je eigen spelers zonder contract. Evenaar het bod in dezelfde ronde, anders vertrekt hij.", "Je roster heeft 13 tot 15 spelers als het seizoen begint. In de zomer mogen het er tijdelijk 18 zijn.", "Contracten zijn gegarandeerd. Stuur je iemand weg, dan blijft zijn salaris meetellen tot zijn contract afloopt. Alleen spelers rond het minimumsalaris tellen dan niet meer mee.", "Een speler met een duur contract raak je dus alleen kwijt met een trade.", "De zomer heeft drie rondes. De prijzen dalen, maar andere teams kopen ook.", "Beslis over je eigen spelers voor je het seizoen begint, anders vertrekken ze.", "Tijdens het seizoen zijn free agents een kwart goedkoper. Ze tekenen dan voor één jaar.", "In de play-offs en tijdens de draft kun je geen contracten sluiten."])],
    ["Het bestuur", `<p>Voor elk seizoen maak je een afspraak. Zet je hoger in, dan krijg je meer middelen.</p><div class="rol"><table class="lees"><thead><tr><th class="l">Afspraak</th><th class="l">Doel</th><th class="l">Wat je krijgt</th></tr></thead><tbody><tr><td class="l">Nu winnen</td><td class="l">5 zeges hoger, en de tweede ronde</td><td class="l">Hard cap 6% hoger, 2 stafpunten erbij</td></tr><tr><td class="l">Meedoen</td><td class="l">Wat het bestuur verwacht</td><td class="l">Gewoon budget</td></tr><tr><td class="l">Opbouwen</td><td class="l">7 zeges lager, maar jeugd moet spelen</td><td class="l">Hard cap 6% lager, 1 scout erbij</td></tr></tbody></table></div>` + lijst(["De afspraak ligt vast vanaf de eerste wedstrijd. Haal je daarna een betere speler, dan gaat je doel mee omhoog. Word je zwakker, dan blijft het staan.", "Na je eerste jaar wil het bestuur vooruitgang zien, bij een groot team meer dan bij een klein.", "<b>Drie oordelen per jaar</b>: rond Kerst, vlak voor de trade deadline en na de play-offs.", "<b>Boven 75 vertrouwen</b>: je mag één keer per jaar extra budget, een stafpunt of geduld vragen. Dat kost 12 vertrouwen.", "<b>Onder 40</b>: een ultimatum, bijvoorbeeld 9 zeges uit 20 wedstrijden. Haal je het, dan krijg je weer ruimte.", "<b>Ontslag</b>: alleen in de zomer, als je een ultimatum miste en onder de 25 staat.", "<b>De eigenaar</b> van je team is ambitieus, zuinig, geduldig of ongeduldig. Hij geeft je een opdracht voor drie jaar, die 15 punten waard is."])],
    ["Klein beginnen, groter worden", lijst(["Je begint bij een van de twaalf teams met het laagste aanzien.", "Aanzien is de grootte van de markt plus de resultaten. De marktgrootte is een grove schatting.", "Doe je het beter dan een gemiddelde manager, dan groeit je reputatie. In de zomer kunnen grotere teams je dan vragen. Je mag altijd blijven.", "Word je ontslagen, dan bepaalt je reputatie welke teams je nog willen."])],
    ["Managerscore", `<p>De score meet wat jij toevoegt, niet hoe sterk je team al was.</p>` + lijst(["<b>Basis</b>: 30 punten als je haalt wat een gemiddelde manager met je team haalt. Elke zege meer of minder is een punt.", "<b>Een sterk team</b> levert minder extra op: de play-offs worden daar verwacht.", "<b>Divisie</b>: 5 punten als je hem wint.", "<b>Play-offs</b>: 5 punten als je ze haalt en 10 voor elke ronde verder. De titel geeft nog 30 extra.", ...(window.SAMEN?.beschikbaar ? ["<b>Medespelers</b>: tot 12 punten per seizoen, gelijk verdeeld over je medespelers. Win je drie van de vier duels tegen iemand, dan krijg je driekwart van zijn deel. Hoe vaak jullie elkaar treffen, maakt dus niet uit."] : []), "<b>Opdracht van de eigenaar</b>: 15 punten als je hem haalt.", "Een seizoen telt nooit onder nul. Alle seizoenen tellen op, ook als je van team wisselt."])],
    ...(window.SAMEN?.beschikbaar ? [["Samen spelen", lijst(["Begin een competitie en stuur je vrienden de link. Iedereen kiest een team; daarna start de maker.", "Wil er later nog iemand meedoen? Dan zet de maker de competitie open bij <i>Mijn pagina</i>. De nieuwkomer neemt een team van de computer over, in het seizoen of in de zomer. Zijn score begint bij 0.", "Druk op <i>Klaar</i> als je niets meer wilt veranderen. Zodra iedereen klaar is, gaat de competitie verder: ongeveer twee weken in het seizoen, een ronde in de play-offs of de zomer.", "Je hoeft niet tegelijk online te zijn. Duurt het te lang, dan kan de maker in het menu linksboven doorgaan zonder te wachten. De staf van de afwezige neemt dan waar.", "Een competitie weg doen? Kies <i>Verwijder</i> op het beginscherm of bij <i>Mijn pagina</i>. Bij de maker verdwijnt hij voor iedereen, bij een medespeler alleen van zijn lijst.", "Stel bij Trades een ruil voor aan een andere manager. Die beslist zelf.", "In de draft kiest iedereen op zijn beurt, of laat zijn staf kiezen.", "Speel je ook op een ander apparaat? Kies in het menu linksboven <i>Verder op een ander apparaat</i> en open die link daar. Deel die niet: wie hem heeft, bestuurt jouw team.", "Wil je een melding als iedereen klaar is? Kies <i>Geef me een seintje</i>. Je browser vraagt dan of het mag. Op een iPhone zet je de game eerst op je beginscherm: tik in Safari op de deelknop en kies <i>Zet op beginscherm</i>. Kopieer vooraf je persoonlijke link en plak die in de nieuwe app."])]] : []),
    ["Wat is echt?", lijst([`Nagemaakt: de namen van spelers, clubs en zalen zijn licht aangepast.`, `Echt: de rosters en de statistieken tot en met ${new Date(V.tot + "T12:00").toLocaleDateString("nl-NL", {day: "numeric", month: "long", year: "numeric"})}. De cijfers zijn daaruit berekend.`, "Live cijfers: zolang je spel in het seizoen zit dat nu echt gespeeld wordt, veranderen spelers mee met hun echte cijfers. Je zet dat aan of uit bij <i>Mijn pagina</i>. Rosters, trades en blessures volgen de echte NBA niet.", "Geschat: tweede posities, groeikansen en welk systeem iemand ligt.", "Verzonnen: salarissen, contracten, nieuwe draftspelers en alles wat er in je spel gebeurt.", "Je spel staat alleen in deze browser. Wis je de browsergegevens, dan is het weg."])],
    ["Over deze game", lijst([window.DEEL ? "Een spel dat je alleen speelt, wordt na elke stap bewaard in deze browser, op dit apparaat. Kies in het menu linksboven <i>Verder op een ander apparaat</i> om het mee te nemen. Dan staat het ook online, tot je een half jaar niet speelt." : "Je spel wordt na elke stap bewaard op de NAS.", ...(window.SAMEN?.beschikbaar ? ["Een gezamenlijke competitie wordt online bewaard, tot er een half jaar niemand speelt.", "Samen spelen bouwt voort op Mordaunted, met toestemming van de maker."] : []), `Statistieken: ${esc(V.bron)}${V.fictief ? ", met aangepaste namen" : ". Zalen: Wikidata, CC0"}.`, "Emblemen en arena zijn zelf getekend.", "Deze game is niet verbonden aan de NBA, clubs of spelers."])],
    ["Woordenlijst", Object.entries(WOORDEN).map(([k, w]) => `<h3>${k}</h3><dl>${Object.values(w).map(([n, t]) => `<div><dt>${n}</dt><dd>${t}</dd></div>`).join("")}</dl>`).join("") + `<h3>Eigenschappen, 1 tot 20</h3><dl>${Object.entries(LOS).filter(([k]) => k[0] === "e").map(([k, t]) => `<div><dt>${k.slice(2)}</dt><dd>${t}</dd></div>`).join("")}</dl>`],
  ];
  return `<section class="uitleg"><h2>Uitleg</h2><p>In het hele spel kun je woorden met een stippellijn aanwijzen of aantikken voor een korte uitleg.</p><div class="knoppen">${d.map(([n], k) => `<button class="klein" data-doe="spring" data-i="uitleg${k}">${n}</button>`).join("")}</div></section>` +
    d.map(([n, t], k) => `<section class="uitleg" id="uitleg${k}" tabindex="-1"><h2>${n}</h2>${t}</section>`).join("");
}

// ---- kaartjes ----
const kaart = document.createElement("div"); kaart.id = "tip"; kaart.setAttribute("role", "tooltip"); kaart.popover = "manual"; document.body.append(kaart);
const systeem = k => { const g = V.aanval[k] ? "aanval" : "verd"; return [V[g][k][0], V[g][k][1]]; };
function spelerTip(i) {
  const p = S && P(i); if (!p) return null; const s = S.stat[i], c = Array.isArray(p.c) ? p.c.join("–") : p.c, t = Object.keys(S.selectie).find(t => S.selectie[t].includes(i));
  return [p.naam, `${t ? T(t).naam : S.lichting[i] ? "Draft" : "Free agent"}, ${plek(i)}, ${p.lt} jaar, cijfer ${c}.` + (s && s.w ? ` Dit seizoen ${gem(i, "pts")} punten, ${((s.orb + s.drb) / s.w).toFixed(1)} rebounds en ${gem(i, "ast")} assists.` : "") + (p.loon ? ` ${mln(p.loon)}, nog ${p.jaren} jaar.` : "") + (S.blessure[i] ? ` Geblesseerd, nog ${S.blessure[i]} speeldagen.` : "")];
}
function tipVan(el) {
  const u = el.dataset.u;
  if (u) return u.startsWith("sys:") ? systeem(u.slice(4)) : UITLEG[u] || (LOS[u] && [u === "k:Cap" ? "Mag het?" : u.slice(2), LOS[u]]);
  if (el.dataset.doe === "speler") return spelerTip(el.dataset.i);
  const k = KNOP[`${el.dataset.doe}:${el.dataset.i || ""}`]; return k && [el.textContent, k];
}
const TIPS = "[data-u],[data-doe]";
let tipEl = null, tipKlok;
function toonTip(el) {
  const t = tipVan(el); if (!t) return; sluitTip();
  kaart.innerHTML = `<b>${esc(t[0])}</b><span>${esc(t[1])}</span>`; kaart.showPopover(); tipEl = el; el.setAttribute("aria-describedby", "tip");
  const r = el.getBoundingClientRect(), k = kaart.getBoundingClientRect(), b = document.documentElement.clientWidth;
  const onder = r.bottom + 8 + k.height <= innerHeight || r.top < k.height + 8;
  kaart.style.left = Math.max(8, Math.min(b - k.width - 8, r.left + r.width / 2 - k.width / 2)) + "px"; kaart.style.top = (onder ? r.bottom + 8 : r.top - k.height - 8) + "px";
}
function sluitTip() { clearTimeout(tipKlok); if (tipEl) { tipEl.removeAttribute("aria-describedby"); tipEl = null; } if (kaart.matches(":popover-open")) kaart.hidePopover(); }
let soortWijzer = "mouse";
document.addEventListener("pointerdown", e => { soortWijzer = e.pointerType; }, true);
document.addEventListener("pointerover", e => {
  if (e.pointerType !== "mouse") return; const el = e.target.closest?.(TIPS); if (el === tipEl && el) return;
  sluitTip(); if (el) tipKlok = setTimeout(() => el.isConnected && toonTip(el), 300);
});
document.addEventListener("focusin", e => { if (e.target.matches(TIPS) && e.target.matches(":focus-visible")) toonTip(e.target); });
document.addEventListener("focusout", sluitTip);
document.addEventListener("scroll", sluitTip, true);
document.addEventListener("keydown", e => { if (e.key === "Escape" && tipEl) { e.preventDefault(); sluitTip(); } }, true);
// aantikken: alleen bij woorden met een stippellijn, want een knop moet gewoon zijn werk doen
document.addEventListener("click", e => {
  const el = e.target.closest?.("[data-u]"), was = tipEl;
  if (!el || el.closest("[data-doe]")) return sluitTip();
  e.preventDefault(); if (soortWijzer !== "mouse" && was === el) sluitTip(); else toonTip(el);
}, true);
// kolomkoppen en eigenschappen krijgen hun uitleg vanzelf, op elk scherm
function merk() {
  document.querySelectorAll("th:not([data-m])").forEach(h => { h.dataset.m = 1; const k = KOLOM[h.textContent]; if (k) h.innerHTML = `<span class="u" tabindex="0" data-u="${k}">${h.innerHTML}</span>`; });
}
new MutationObserver(merk).observe(document.body, {childList: true, subtree: true});

// de korte uitleg voor een nieuwe speler: komt bij elk bezoek terug tot je op de knop drukt
function kennismaken() {
  try { if (localStorage.getItem("speluitleg")) return; } catch {}
  if (venster.open) return;
  const samen = window.SAMEN?.beschikbaar;
  venster.innerHTML = `<h2 tabindex="-1" autofocus style="outline:0">Zo werkt het</h2><p>Je bent manager van een basketbalteam, jaren achter elkaar. Jij kiest de koers; de wedstrijden spelen zichzelf.</p><ol class="punten stappen">
    <li><b>Spreek een doel af.</b> Bij <i>Board</i> kies je hoe hoog je inzet. Dat bepaalt ook je budget.</li>
    <li><b>Kies hoe je speelt en traint.</b> Bij <i>Team</i> staan je speelplan en je training.</li>
    <li><b>Maak je team beter.</b> Bij <i>Front office</i> doe je trades, contracten en scouting.</li>
    <li><b>Druk op <i>Verder</i>.</b> Op de knop staat tot welk moment je speelt.${samen ? " Speel je samen, dan heet de knop <i>Klaar</i>: de competitie gaat verder zodra iedereen klaar is." : ""}</li>
    <li><b>Bouw in de zomer.</b> Dan zijn de draft en de contracten, en hoor je wat het bestuur vindt.</li></ol>
    <p>Weinig tijd? Je assistent bepaalt de opstelling, dus je kunt meteen beginnen. Meer lees je bij <i>Uitleg</i>, in het menu linksboven.</p>
    <div class="knoppen"><button class="hoofd" data-doe="begrepen">Aan de slag</button></div>`;
  venster.showModal(); venster.querySelector("h2").focus({preventScroll: true}); venster.scrollTop = 0;
}
