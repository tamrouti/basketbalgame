"""Het bestuur: de afspraak voor het seizoen, vertrouwen, ultimatum, ontslag, en de naam die je als manager opbouwt."""
from basis import D, MINUTEN, TEAMS, Fout, cijfer, is_manager, leeftijd, meld, waarde, zeven
import random

# koers: naam, zeges boven of onder wat bij je roster past, salarisgrens, stafpunten erbij, scouts erbij
KOERS = {"winnen": ("Nu winnen", 5, 1.06, 2, 0), "meedoen": ("Meedoen", 0, 1, 0, 0), "opbouwen": ("Opbouwen", -7, .94, 0, 1)}
STAFPUNTEN = 9
# hoe groot de markt van een team is, 1 tot 5; een grove indeling, geen officiële cijfers
GROOTTE = {**dict.fromkeys(("NY", "LAL", "GS"), 5), **dict.fromkeys(("BOS", "CHI", "BKN", "LAC", "PHI", "DAL", "MIA", "HOU", "TOR"), 4),
           **dict.fromkeys(("ATL", "PHX", "WSH", "DEN", "MIN", "DET", "CLE"), 3), **dict.fromkeys(("ORL", "MIL", "POR", "SAC", "IND", "SA", "CHA", "UTAH"), 2),
           **dict.fromkeys(("MEM", "NO", "OKC"), 1)}
BUDGET = {1: .97, 2: .985, 3: 1, 4: 1.015, 5: 1.03}
GUNST = {"budget": ("Extra budget", "Je hard cap gaat 5% omhoog tot het volgende oordeel."),
         "staf": ("Een extra stafpunt", "Je krijgt er een stafpunt bij tot het volgende oordeel."),
         "geduld": ("Een jaar geduld", "Je doel gaat 5 zeges omlaag. Je managerscore verandert daar niet door.")}
# eigenaar: naam, wat hij is, hard cap, zeges erbij, hoe hard vertrouwen stijgt en daalt, en zijn opdracht voor drie jaar
EIGENAAR = {"ambitieus": ("Ambitieus", "Geeft meer uit en verwacht meer.", 1.02, 2, 1, 1, "Haal binnen drie jaar de tweede ronde van de play-offs."),
            "zuinig": ("Zuinig", "Let op het geld en verwacht minder.", .98, -2, 1, 1, "Haal binnen drie jaar 46 zeges met een payroll onder de salary cap."),
            "geduldig": ("Geduldig", "Een slecht jaar kost je minder vertrouwen, een goed jaar levert minder op.", 1, 0, .8, .7, "Breng binnen drie jaar twee spelers onder de 25 naar cijfer 75."),
            "ongeduldig": ("Ongeduldig", "Vertrouwen stijgt en daalt snel.", 1, 0, 1.25, 1.25, "Haal in drie jaar twee keer de play-offs.")}
OPDRACHT = {"jaren": 3, "score": 15, "vertrouwen": 15, "reputatie": 5}
EIS = 22                                         # na het eerste jaar wil het bestuur vooruitgang, bij een groot team meer dan bij een klein
PRIJS = 12                                       # zoveel vertrouwen kost een gunst
START = 12                                       # uit zoveel van de laagst aangeschreven teams mag een nieuwe manager kiezen
KERST, DEADLINE = 62, 101                        # speeldagen waarop het bestuur tussendoor oordeelt
UITSLAG = ("Geen play-offs", "Eerste ronde", "Tweede ronde", "Conferentiefinale", "Finale")
BONUS = (0, 5, 15, 25, 35)                       # punten voor de managerscore, per gehaalde ronde
TITEL = 30                                       # en nog eens voor de titel
DIVISIE = 5                                      # voor de divisiewinnaar
RIVAAL = 12                                      # per seizoen te verdelen over je medespelers, naar het deel van de onderlinge duels dat je wint
BASIS = 30                                       # wie precies doet wat van zijn team verwacht mocht worden
ERFENIS = (.8, .5, .25)                          # zoveel van het verschil met een gemiddeld team blijft in jaar 1, 2 en 3 over (gemeten)


_AANZIEN = {}


def aanzien_start():
    """0 tot 100: half de grootte van de markt, half hoe sterk het roster is waarmee je begint."""
    if not _AANZIEN:
        r = {t: sorted((waarde(p) for p in D["spelers"] if p["team"] == t), reverse=True)[:10] for t in TEAMS}
        kracht = {t: sum(v * m for v, m in zip(x, MINUTEN)) for t, x in r.items()}
        rij = sorted(TEAMS, key=kracht.get)
        _AANZIEN.update({t: round(10 * GROOTTE[t] + 50 * rij.index(t) / 29) for t in TEAMS})
    return dict(_AANZIEN)


def startteams():
    a = aanzien_start()
    return sorted(TEAMS, key=lambda t: (a[t], t))[:START]


def verwacht(g):
    """Hoeveel zeges mag je per team verwachten, op basis van de selecties?"""
    s = {}
    for t in TEAMS:
        r = sorted((waarde(g["sp"][i]) for i in g["selectie"][t]), reverse=True)[:10]
        s[t] = sum(v * m for v, m in zip(r, MINUTEN)) / 48
    m = sum(s.values()) / 30
    return {t: max(14, min(66, 41 + 2.2 * (x - m))) for t, x in s.items()}


# ---- de afspraak ----
def nieuw(vertrouwen=60):
    return {"koers": "meedoen", "vertrouwen": vertrouwen, "opbouw": 0, "zeges": 0, "verwacht": 0, "roster": 0, "netto": 0, "plus": 0, "gunst": None, "ultimatum": None, "gemist": False, "start": None}


def grens(g, t, koers=None):
    """Hoeveel hoger of lager de hard cap van dit team ligt. Computerteams rekenen met de gewone grens."""
    b = g["bestuur"].get(t)
    if not b:
        return 1
    return (EIGENAAR[eigenaar(g, t)][2] if zeven(g) else 1) * BUDGET[GROOTTE[t]] * KOERS[koers or b["koers"]][2] * (1.05 if b.get("gunst") == "budget" else 1)


def eigenaar(g, t):
    """Elk team heeft een eigenaar met een vast karakter; per spel anders."""
    soort = list(EIGENAAR) * 8
    random.Random(f"{g['zaad']}-eigenaar").shuffle(soort)
    return soort[list(TEAMS).index(t)]


def _gehaald(g, t):
    """Telt dit seizoen mee voor de opdracht van de eigenaar?"""
    e = eigenaar(g, t)
    if e == "ambitieus":
        return rondes(g, t) >= 2
    if e == "zuinig":
        return g["stand"][t]["w"] >= 46 and sum(g["sp"][i]["loon"] for i in g["selectie"][t]) + sum(b for b, _ in g["dood"].get(t, [])) <= g["plafond"]
    if e == "geduldig":
        return sum(leeftijd(g, g["sp"][i]) < 25 and cijfer(waarde(g["sp"][i])) >= 75 for i in g["selectie"][t]) >= 2
    return rondes(g, t) >= 1


def stand_opdracht(g, t):
    o = (g["bestuur"].get(t) or {}).get("opdracht")
    if not o or not zeven(g):
        return None
    return {"tekst": EIGENAAR[eigenaar(g, t)][6], "tot": o["van"] + OPDRACHT["jaren"] - 1, "tel": o["tel"], "klaar": bool(o.get("klaar")), "nodig": 2 if eigenaar(g, t) == "ongeduldig" else 1}


def _opdracht(g, t):
    """Na een seizoen. Geeft 1 als de opdracht is gehaald, -1 als de tijd om is, anders 0."""
    b, o = g["bestuur"][t], stand_opdracht(g, t)
    if not o:
        return 0
    uit = 0
    if not o["klaar"]:
        b["opdracht"]["tel"] += _gehaald(g, t)
        uit = 1 if b["opdracht"]["tel"] >= o["nodig"] else -1 if g["jaar"] >= o["tot"] else 0
        b["opdracht"]["klaar"] = uit > 0
    if g["jaar"] >= o["tot"]:
        b["opdracht"] = None                       # een opdracht per drie jaar; bij de start van het volgende seizoen komt er een nieuwe
    if uit:
        meld(g, f"Opdracht van de eigenaar {'gehaald' if uit > 0 else 'niet gehaald'}: {o['tekst'][0].lower() + o['tekst'][1:]}", "bestuur", t)
    return uit


def stafpunten(g, t):
    b = g["bestuur"].get(t) or nieuw()
    return STAFPUNTEN + KOERS[b["koers"]][3] + (b.get("gunst") == "staf")


def scouts(g, t):
    b = g["bestuur"].get(t) or nieuw()
    return g["staf"][t]["scouts"] + KOERS[b["koers"]][4]


def _staf_past(g, t):
    s, te = g["staf"][t], False
    while sum(s.values()) > stafpunten(g, t):
        s[max(s, key=s.get)] -= 1
        te = True
    g["scouts"][t] = g["scouts"].get(t, [])[:scouts(g, t)]
    g["doelen"][t] = dict(list(g["doelen"].get(t, {}).items())[:s["trainers"]])
    return te


def _doel(b):
    b["zeges"] = int(max(10, min(66, round(b["verwacht"] + b["plus"]) + KOERS[b["koers"]][1] - (5 if b["gunst"] == "geduld" else 0))))


def zet_doelen(g, *wie):
    """Het doel bij de start van een seizoen: wat bij je roster past, plus of min de koers."""
    v = verwacht(g)
    for t in wie or g["managers"]:
        b = g["bestuur"][t]
        past = max(12, min(62, round(.85 * v[t] + 6)))
        b["start"] = b["start"] or [g["jaar"], past]
        jaren = max(0, g["jaar"] - b["start"][0])
        b.update(roster=past, verwacht=max(past, min(past + min(9, 3 * jaren), round(EIS + .2 * g["aanzien"][t] + 3 * min(jaren, 4)))), netto=0, plus=0)
        if zeven(g):
            b["verwacht"] = max(12, b["verwacht"] + EIGENAAR[eigenaar(g, t)][3])
            b["opdracht"] = b.get("opdracht") or {"van": g["jaar"], "tel": 0}
        _doel(b)


def vrij(g):
    return g["fase"] in ("zomer", "draft") or (g["fase"] == "seizoen" and g["dag"] == 0)


def zet_koers(g, t, koers, payroll, cap):
    """payroll: wat vaststaat aan salarissen; cap: de gewone hard cap."""
    is_manager(g, t)
    b = g["bestuur"][t]
    if koers not in KOERS:
        raise Fout("Onbekende koers.")
    if not vrij(g):
        raise Fout("De afspraak ligt vast vanaf de eerste wedstrijd. In de zomer maak je een nieuwe.")
    if koers == "opbouwen" and b["opbouw"] >= 3:
        raise Fout("Drie jaar opbouwen is genoeg, vindt het bestuur. Nu willen ze resultaat.")
    lager = grens(g, t, koers) < grens(g, t)
    if lager and payroll > cap * grens(g, t, koers):
        raise Fout(f"Bij {KOERS[koers][0]} is je hard cap {cap * grens(g, t, koers):.0f} miljoen, en je payroll is {payroll:.0f} miljoen. Verlaag eerst je payroll.")
    b["koers"] = koers
    _staf_past(g, t)
    if g["fase"] == "seizoen":
        zet_doelen(g, t)


def vraag(g, t, wat):
    """Een gunst vragen als het vertrouwen hoog is. Een per jaar, en het kost vertrouwen."""
    is_manager(g, t)
    b = g["bestuur"][t]
    if wat not in GUNST:
        raise Fout("Dat kun je niet vragen.")
    if b["gunst"]:
        raise Fout("Je hebt dit jaar al iets gevraagd.")
    if b["vertrouwen"] <= 75:
        raise Fout("Iets vragen kan pas boven de 75 vertrouwen.")
    if g["fase"] in ("playoffs", "klaar"):
        raise Fout("Wacht tot na het oordeel van het bestuur.")
    if wat == "staf" and not g["staf_open"].get(t):
        raise Fout("Je staf verander je in de zomer of voor de eerste wedstrijd.")
    if wat == "geduld" and g["fase"] == "seizoen" and g["dag"] >= DEADLINE:
        raise Fout("Zo laat in het seizoen verandert het bestuur het doel niet meer.")
    b["gunst"] = wat
    b["vertrouwen"] -= PRIJS
    if g["fase"] == "seizoen":
        _doel(b)
    meld(g, f"Het bestuur zegt ja: {GUNST[wat][0].lower()}. Dat kost {PRIJS} vertrouwen.", "bestuur", t)


def roster_anders(g, teams, voor):
    """Na een trade of contract tijdens het seizoen. Word je sterker, dan gaat je doel mee omhoog; zwakker worden verlaagt het niet."""
    if g["fase"] != "seizoen":
        return
    na = verwacht(g)
    for t in teams:
        b = g["bestuur"].get(t)
        if not b or t not in g["managers"]:
            continue
        if g["dag"] == 0:
            zet_doelen(g, t)
            continue
        s = g["stand"][t]
        b["netto"] += .85 * (na[t] - voor[t]) * (82 - s["w"] - s["v"]) / 82
        oud = b["zeges"]
        b["plus"] = round(max(b["plus"], b["netto"]), 2)
        _doel(b)
        if b["zeges"] > oud:
            meld(g, f"Je roster is sterker geworden. Het bestuur verwacht nu {b['zeges']} zeges in plaats van {oud}.", "bestuur", t)


# ---- vertrouwen ----
def rondes(g, t):
    """Hoeveel rondes van de play-offs dit team haalde."""
    return sum(any(t in (x["a"], x["b"]) for x in ronde) for ronde in g["series"])


def verwachte_ronde(zeges):
    return sum(zeges >= x for x in (41, 49, 57))


def _ultimatum(g, t, n):
    b, s = g["bestuur"][t], g["stand"][t]
    speelt = s["w"] + s["v"]
    n = min(n, 82 - speelt)
    b["ultimatum"] = {"zeges": max(4, round(n * (b["verwacht"] + b["plus"]) / 82)), "duels": n, "van": speelt, "w": s["w"]}
    meld(g, f"Ultimatum van het bestuur: win {b['ultimatum']['zeges']} van je volgende {n} wedstrijden.", "bestuur", t)


def dag(g):
    """Elke speeldag: loopt er een ultimatum af, of is het tijd voor een tussenoordeel?"""
    for t in g["managers"]:
        b, s = g["bestuur"][t], g["stand"][t]
        n, u = s["w"] + s["v"], b["ultimatum"]
        if u and n >= u["van"] + u["duels"]:
            won = s["w"] - u["w"]
            goed = won >= u["zeges"]
            b["ultimatum"] = None
            b["vertrouwen"] = max(40, b["vertrouwen"] + 8) if goed else max(0, b["vertrouwen"] - 10)
            b["gemist"] = b["gemist"] or not goed
            meld(g, f"Ultimatum gehaald: {won} zeges, nodig waren er {u['zeges']}. Het bestuur geeft je weer ruimte." if goed else
                 f"Ultimatum gemist: {won} zeges, nodig waren er {u['zeges']}. Sta je na het seizoen onder de 25, dan word je ontslagen.", "bestuur", t)
        if g["dag"] in (KERST, DEADLINE) and n:
            voor = 82 * (s["w"] / n - b["zeges"] / 82)
            d = round(max(-10, min(7, .45 * voor)))
            oud = b["vertrouwen"]
            d = _karakter(g, t, d)
            b["vertrouwen"] = max(0, min(100, oud + d))
            zin = "Het bestuur is tevreden" if d > 2 else "Het bestuur maakt zich zorgen" if d < -2 else "Het bestuur ziet dat je op schema ligt"
            meld(g, f"{zin}: {s['w']} zeges uit {n} wedstrijden, het doel is {b['zeges']} uit 82. Vertrouwen {oud} naar {b['vertrouwen']}.", "bestuur", t)
            if b["vertrouwen"] < 40 and not b["ultimatum"] and not b["gemist"]:
                _ultimatum(g, t, 20)


def _karakter(g, t, d):
    return round(d * EIGENAAR[eigenaar(g, t)][4 if d > 0 else 5]) if zeven(g) else d


def begin(g):
    """Een nieuw seizoen: nieuw doel, en wie onder de 40 staat, begint met een ultimatum."""
    zet_doelen(g)
    for t in g["managers"]:
        b = g["bestuur"][t]
        b["ultimatum"], b["gemist"] = None, False
        meld(g, f"Het bestuur verwacht dit seizoen {b['zeges']} zeges.", "bestuur", t)
        if b["vertrouwen"] < 40:
            _ultimatum(g, t, 25)


def oordeel(g, t):
    """Na de finale. Geeft de regel voor de loopbaan terug, met 'weg' als de manager ontslagen is."""
    b, s, r, kamp, m = g["bestuur"][t], g["stand"][t], rondes(g, t), g["kampioen"] == t, g["managers"][t]
    uitslag = "Kampioen" if kamp else UITSLAG[r]
    d = (s["w"] - b["zeges"]) * 1.1 + 4 * (divisie(g, t)[0] == t) + 6 * (r - verwachte_ronde(b["zeges"])) + (18 if kamp else 0)
    if b["koers"] == "winnen" and r < 2:
        d -= 8
    if b["koers"] == "opbouwen":
        jong = sum(g["stat"].get(i, {}).get("min", 0) for i in g["selectie"][t] if leeftijd(g, g["sp"][i]) < 25.5)
        d += 8 if jong > 82 * 240 * .38 else -8
    oud, opdr = b["vertrouwen"], _opdracht(g, t)
    d = _karakter(g, t, d)
    b["vertrouwen"] = int(max(0, min(100, oud + max(-25, min(30, d)) - .15 * (oud - 55) + OPDRACHT["vertrouwen"] * opdr)))
    b["opbouw"] = b["opbouw"] + 1 if b["koers"] == "opbouwen" else 0
    x = {"jaar": g["jaar"], "team": t, "w": s["w"], "v": s["v"], "doel": b["zeges"], "verwacht": b["verwacht"], "par": par(g, t), "uitslag": uitslag, "vertrouwen": b["vertrouwen"], "nr": m.get("nr", 0),
         "divisie": int(divisie(g, t)[0] == t), "rivaal": rivaalpunten(g, t), "opdracht": int(opdr > 0), **({"eerder": eerder(g, t)} if eerder(g, t) else {})}
    oud_r = m.setdefault("reputatie", 25)
    m["reputatie"] = int(max(5, min(100, oud_r + max(-10, min(14, round(.4 * (loopbaanscore({**x, "rivaal": 0, "opdracht": 0}) - BASIS)))) + OPDRACHT["reputatie"] * opdr)))
    x["reputatie"] = m["reputatie"]
    meld(g, f"Het bestuur: {s['w']} zeges, afgesproken waren er {b['zeges']}. {uitslag}. Vertrouwen {oud} naar {b['vertrouwen']}, reputatie {oud_r} naar {m['reputatie']}.", "bestuur", t)
    x_weg = b["vertrouwen"] < 25 and b["gemist"]
    b.update(gunst=None, ultimatum=None, gemist=False)
    return x, x_weg


# ---- score en naam ----
def par(g, t):
    """Zeges die een gemiddelde manager met dit team zou halen. Wat je erfde telt elk jaar minder; na drie jaar is het team van jou."""
    b = g["bestuur"][t]
    jaar, v = b.get("start") or [g["jaar"], b["verwacht"] or 41]
    k = g["jaar"] - jaar
    return round(41 + (v - 41) * (ERFENIS[k] if k < len(ERFENIS) else 0), 1)


def divisie(g, t):
    """De stand in de divisie van dit team, de beste eerst."""
    h = lambda x: (TEAMS[x]["conf"], TEAMS[x]["div"])
    return sorted((x for x in TEAMS if h(x) == h(t)), key=lambda x: (-g["stand"][x]["w"], g["stand"][x]["v"], -(g["stand"][x]["voor"] - g["stand"][x]["tegen"])))


def onderling(g, t):
    """Winst en verlies tegen elke andere manager, dit seizoen. Wie halverwege instapte, telt mee vanaf die dag."""
    uit, dag = {}, lambda x: (g["managers"][x].get("vanaf") or [0, 0, 0, 0])[3] if (g["managers"][x].get("vanaf") or [0])[0] == g["jaar"] else 0
    for d in g["duels"].values():
        if t in (d["thuis"], d["uit"]):
            x = d["uit"] if d["thuis"] == t else d["thuis"]
            if x in g["managers"] and d["dag"] >= max(dag(t), dag(x)):
                uit.setdefault(x, [0, 0])[(d["s"][0] > d["s"][1]) != (d["thuis"] == t)] += 1
    return uit


def rivaalpunten(g, t):
    """Het deel dat je wint telt, niet het aantal: wie elkaar vaker treft, heeft geen voordeel."""
    return round(sum(w / (w + v) for w, v in onderling(g, t).values()) * RIVAAL / max(1, len(g["managers"]) - 1), 1)


def _par_bonus(p):
    return max(0, 1.15 * (p - 34))


def eerder(g, t):
    """Wie halverwege instapt, krijgt geen punten voor wat het team daarvoor al deed."""
    v = g["managers"][t].get("vanaf")
    if not v or v[0] != g["jaar"]:
        return 0
    n = v[1] + v[2]
    return round(BASIS * n / 82 + v[1] - par(g, t) * n / 82, 1)


def loopbaanscore(x):
    titel = x["uitslag"] == "Kampioen"
    p = x["par"] if "par" in x else x.get("verwacht", x.get("doel"))
    return max(0, round(BASIS + x["w"] - x.get("eerder", 0) - p + BONUS[4 if titel else UITSLAG.index(x["uitslag"])] - _par_bonus(p) + (TITEL if titel else 0) + DIVISIE * x.get("divisie", 0))) + round(x.get("rivaal", 0)) + OPDRACHT["score"] * x.get("opdracht", 0)


def lopend(g, t):
    """De score van dit seizoen tot nu toe. Play-offs tellen mee zodra ze begonnen zijn."""
    s, p = g["stand"][t], par(g, t)
    n = s["w"] + s["v"]
    x = BASIS * n / 82 + s["w"] - p * n / 82 - eerder(g, t)
    if g["fase"] != "seizoen":
        x += BONUS[rondes(g, t)] - _par_bonus(p) + (TITEL if g["kampioen"] == t else 0) + DIVISIE * (divisie(g, t)[0] == t)
    return max(0, round(x)) + round(rivaalpunten(g, t))


def nieuw_aanzien(g):
    """Winnen maakt een team aantrekkelijker, maar langzaam; de grootte van de markt blijft."""
    for t in TEAMS:
        doel = 10 * GROOTTE[t] + max(0, min(50, 1.1 * (g["stand"][t]["w"] - 18))) + (8 if g["kampioen"] == t else 0)
        g["aanzien"][t] = round(min(100, .7 * g["aanzien"][t] + .3 * doel), 1)


def ontslagen(g, t):
    """Teams die een ontslagen manager willen hebben: wat bij zijn reputatie past, en anders de laagste."""
    r, vrij_ = g["managers"][t].get("reputatie", 25), sorted((x for x in TEAMS if x not in g["managers"]), key=lambda x: g["aanzien"][x])
    n = 4 + len(g["managers"])
    past = [x for x in vrij_ if g["aanzien"][x] <= r]
    return (past[-n:] if len(past) >= n else vrij_[:n])[::-1]


def instapteams(g):
    """Computerteams die iemand kan overnemen als de competitie al loopt: de kleinere, zoals bij de start."""
    return sorted((x for x in TEAMS if x not in g["managers"]), key=lambda x: (g["aanzien"][x], x))[:START]


def aanbod(g, t):
    """Een groter team dat teleurstelde, wil je hebben zodra je naam groot genoeg is."""
    r, hier = g["managers"][t].get("reputatie", 25), g["aanzien"][t]
    kan = [x for x in TEAMS if x not in g["managers"] and hier + 5 < g["aanzien"][x] <= r + 5]
    return sorted(kan, key=lambda x: g["stand"][x]["w"] - .8 * g["aanzien"][x])[:2]
