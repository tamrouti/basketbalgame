"""De competitie: seizoen, opstelling, ruilen, play-offs. Alles staat in een gewone dict (json).

Voorbereid op samen spelen: `managers` kan meer teams bevatten, elke handeling noemt haar team,
en een speeldag gaat pas door als alle managers klaar zijn.
"""
import datetime, random
from basis import (D, LG, MAXIMAAL, MINIMAAL, MINUTEN, TEAMS, Fout, cijfer, is_manager, leeftijd, liga, meld, posities, seizoen, zeven, acht,
                   start, ruis, waarde)
import bestuur
import archief, handel, jaren, live, mensen, ontwikkel, plannen
from motor import STAT, Ploeg, Wedstrijd
from ontwikkel import piek

DEADLINE = 105                                  # laatste speeldag waarop je mag ruilen


def _schema(rng):
    codes, duels = list(TEAMS), []
    plek = lambda t: (TEAMS[t]["conf"], TEAMS[t]["div"])
    for conf in ("Oost", "West"):
        divs = {}
        for t in codes:
            if TEAMS[t]["conf"] == conf:
                divs.setdefault(TEAMS[t]["div"], []).append(t)
        divs = list(divs.values())
        for d in divs:
            rng.shuffle(d)
        for x in range(3):
            for i, a in enumerate(divs[x]):
                for b in divs[x][i + 1:]:
                    duels += [(a, b), (b, a)] * 2
            for y in range(x + 1, 3):
                for i, a in enumerate(divs[x]):
                    for j, b in enumerate(divs[y]):
                        duels += [(a, b), (b, a)]
                        k = (j - i) % 5          # drie van de vijf spelen vier keer, twee spelen drie keer
                        if k < 3:
                            duels += [(a, b), (b, a)]
                        else:
                            duels.append((a, b) if k == 3 else (b, a))
    oost, west = ([t for t in codes if TEAMS[t]["conf"] == c] for c in ("Oost", "West"))
    duels += [d for a in oost for b in west for d in ((a, b), (b, a))]
    rng.shuffle(duels)
    dagen, over = [], duels
    laatst = {t: -9 for t in codes}
    rest = {t: 82 for t in codes}
    while over:
        nr, vandaag, bezet, blijft = len(dagen), [], set(), []
        over.sort(key=lambda d: -(rest[d[0]] + rest[d[1]]) + rng.random() * 6
                  + 5 * ((laatst[d[0]] == nr - 1) + (laatst[d[1]] == nr - 1)))
        for a, b in over:
            if len(vandaag) < 8 and a not in bezet and b not in bezet:
                vandaag.append([a, b])
                bezet |= {a, b}
            else:
                blijft.append((a, b))
        for t in bezet:
            laatst[t] = nr
            rest[t] -= 1
        dagen.append(vandaag)
        over = blijft
    return dagen


CONF = {"Oost": "East", "West": "West"}
MANAGER = "Manager"                               # zo heet de manager als hij niets invult


def nieuw(team, naam=MANAGER, zaad=None, samen=None):
    """samen: bij een gezamenlijke competitie de managers als {team: {naam, nr}}; nr blijft hetzelfde na een ontslag."""
    managers = samen or {team: {"naam": naam, "nr": 0}}
    if any(t not in TEAMS for t in managers):
        raise Fout("Dat team bestaat niet.")
    zaad = zaad or random.randrange(1 << 30)
    rij, sel = live.spelers(), {t: [] for t in TEAMS}
    for s in sorted(rij, key=lambda s: -(s["off"] + s["def"] + .12 * s["mpg2"])):
        if len(sel[s["team"]]) < MAXIMAAL:
            sel[s["team"]].append(s["id"])
    bezet = {i for v in sel.values() for i in v}
    g = {"zaad": zaad, "dag": 0, "fase": "seizoen", "managers": managers, "klaar": [], "ontslag": {}, "voorstel": [], "staf_draft": [],
         "selectie": sel, "vrij": [s["id"] for s in rij if s["id"] not in bezet], "volgorde": {},
         "schema": _schema(random.Random(zaad)), "stand": _lege_stand(), "stat": {}, "blessure": {}, "duels": {}, "vandaag": [],
         "nieuws": [], "series": [], "ronde": 0, "kampioen": None, "verslag": {}, "regels": 8}
    opzetten(g, rij)
    live.begin(g, rij)
    for t in managers:
        meld(g, f"Welkom bij de {TEAMS[t]['naam']}. Kies je koers, je speelplan en je training, en speel dan verder.", "", t)
    return g


def _lege_stand():
    return {t: {"w": 0, "v": 0, "voor": 0, "tegen": 0, "reeks": 0} for t in TEAMS}


def opzetten(g, rij=D["spelers"]):
    """Alles wat bij meerdere jaren hoort. Werkt ook op een lopend spel uit de eerste versie."""
    rng = random.Random(f"{g['zaad']}-opzet")
    g.update(versie=5, moe={}, jaar=2026, plafond=jaren.PLAFOND, aflopend={}, dood={}, historie=[], loopbaan=[], draft=[], ontslag={},
             kennis={t: {} for t in TEAMS}, plan={}, training={t: {"aanval": 3, "verd": 3, "individu": 2, "conditie": 2} for t in TEAMS},
             staf={t: {"trainers": 3, "scouts": 3, "medisch": 3} for t in TEAMS}, staf_open={t: True for t in g["managers"]},
             doelen={}, scouts={t: ["draft", "vrij", "vrij"] for t in g["managers"]}, bekend={},
             routine={t: {r: 50 for r in rng.sample(list(ontwikkel.ROUTINES), 2)} for t in TEAMS},
             bestuur={t: bestuur.nieuw() for t in g["managers"]}, aanzien=bestuur.aanzien_start(), aanbod={})
    for m in g["managers"].values():
        m.setdefault("reputatie", 25)
    for n in g["nieuws"]:
        n.setdefault("jaar", 2026)
        n.setdefault("soort", "")
    g["gewoonte"] = {t: list(r) for t, r in g["routine"].items()}
    g["sp"] = {s["id"]: {**{k: v for k, v in s.items() if k not in ("team", "laatst", "mpg", "gp", "pts")}, "loop": [], "herkomst": None} for s in rij}
    jaren.talent(g, rng)
    jaren.eerste_contracten(g, rng)
    g["picks"] = [[2027 + j, r, t, t] for j in range(3) for r in (1, 2) for t in TEAMS]
    g["lichting"] = jaren.lichting(g, rng)
    for t in TEAMS:
        g["plan"][t] = {**plannen.STANDAARD, "aanval": ["pnr"], "verd": ["man"]}
        if t not in g["volgorde"]:
            g["volgorde"][t] = auto_volgorde(g, t)
        elif t in g["managers"]:
            g["plan"][t]["auto"] = g["volgorde"][t] == auto_volgorde(g, t)
    g["ijk"] = ontwikkel.ijk(g)
    g["ref"] = plannen.referentie(g)
    for t in TEAMS:                                # iedereen begint met wat het best past, al redelijk ingeslepen
        a, v = plannen.beste(g, t)
        g["plan"][t].update(aanval=a, verd=v)
        g["kennis"][t] = {n: 60 for n in a + v}
    plannen.kies_rotaties(g)
    _plangemiddelde(g)
    jaren.zet_doelen(g)


def _plangemiddelde(g):
    """Speelplannen zijn onderling verschillend, maar tillen niet de hele competitie op."""
    a = v = 0
    for t in TEAMS:
        p = plannen.past(g, t)
        a += plannen.effect(g, t, g["plan"][t]["aanval"][0], p) / 30
        v += plannen.effect(g, t, g["plan"][t]["verd"][0], p) / 30
    g["plangem"] = [round(a, 3), round(v, 3)]


def auto_volgorde(g, t):
    SP, pl = g["sp"], g["plan"].get(t) or {}
    jeugd = pl.get("speeltijd") == "jeugd" and g["fase"] != "playoffs"
    score = {i: waarde(SP[i]) + (min(5, .8 * max(0, piek(g, SP[i]) - waarde(SP[i]))) if jeugd and leeftijd(g, SP[i]) < 25 else 0) for i in g["selectie"][t]}
    rij = sorted(g["selectie"][t], key=lambda i: -score[i])
    fit = [i for i in rij if not g["blessure"].get(i)]
    basis = fit[:5]
    # minstens een grote man en twee guards in de basis, als die er zijn en niet veel minder zijn
    for pos, n in (("C", 1), ("G", 2)):
        while sum(pos in posities(SP[i]) for i in basis) < n:
            kan = [i for i in fit if i not in basis and pos in posities(SP[i])]
            ruim = [i for i in basis if pos not in posities(SP[i]) and not ("C" in posities(SP[i]) and pos == "G"
                    and sum("C" in posities(SP[j]) for j in basis) < 2)]
            if not kan or not ruim or score[ruim[-1]] - score[kan[0]] > 4:
                break
            basis[basis.index(ruim[-1])] = kan[0]
    return basis + [i for i in rij if i not in basis]


def zet_plan(g, t, plan=None, volgorde=None):
    is_manager(g, t)
    pl = g["plan"][t]
    if volgorde is not None:
        if sorted(volgorde) != sorted(g["selectie"][t]):
            raise Fout("De opstelling past niet bij je roster. Ververs de pagina.")
        g["volgorde"][t] = volgorde
        pl["auto"] = False
    for k, v in (plan or {}).items():
        if k in ("aanval", "verd"):
            namen = plannen.AANVAL if k == "aanval" else plannen.VERD
            if not isinstance(v, list) or not 1 <= len(v) <= 2 or len(set(v)) != len(v) or any(x not in namen for x in v):
                raise Fout("Kies een hoofdsysteem en hooguit een tweede systeem.")
        elif k == "rotatie":
            if v not in plannen.ROTATIE:
                raise Fout("Onbekende keuze.")
        elif k in ("tempo", "rebound", "speeltijd"):
            if v not in {"tempo": plannen.TEMPO, "rebound": plannen.REBOUND, "speeltijd": plannen.SPEELTIJD}[k]:
                raise Fout("Onbekende keuze.")
        elif k == "spil":
            if v and v not in g["selectie"][t]:
                raise Fout("Die speler zit niet bij je team.")
        elif k != "auto":
            raise Fout("Onbekende keuze.")
        pl[k] = v
    if pl["auto"]:
        g["volgorde"][t] = auto_volgorde(g, t)


def _verplaats(g, i, van, naar):
    if van:
        g["selectie"][van].remove(i)
        g["volgorde"][van].remove(i)
    else:
        g["vrij"].remove(i)
    if naar:
        g["selectie"][naar].append(i)
        g["volgorde"][naar].append(i)
    else:
        g["vrij"].append(i)


def ruilwaarde(g, i, koers):
    """Wat is een speler waard in een ruil? Nu, straks, en of zijn contract een koopje of een last is."""
    p = g["sp"][i]
    lt, v = leeftijd(g, p), waarde(p)
    later = piek(g, p) if lt < 27 else v - .5 * max(0, lt - 28) ** .8
    w = {"winnen": .75, "midden": .55, "opbouwen": .3}[koers]
    kwad = lambda x: max(0.0, x + 4) ** 2          # een ster is meer waard dan drie gewone spelers samen
    contract = max(-45, min(45, (jaren.markt(g, p) - p["loon"]) * min(3, max(1, p["jaren"])) * .45))
    return w * kwad(v) + (1 - w) * kwad(later) + contract


def pickwaarde(g, pick, verw):
    jaar, ronde, van, _ = pick
    if ronde == 2:
        return 3.0
    # hoe zwakker het team, hoe hoger de keuze; verder weg wordt alles gemiddeld
    ver = jaar - g["jaar"] - 1
    kracht = (verw[van] - 41) * .6 ** ver
    return max(10, 34 - 1.1 * kracht) * .93 ** ver


def stand_van(g, t, verw):
    return "winnen" if verw[t] > 47 else "opbouwen" if verw[t] < 33 else "midden"


def taxatie(g, ander, krijg, koers, verw):
    """Hoe een computerteam spelers en draftkeuzes waardeert; krijg = de spelers die het zelf afstaat."""
    def w(i, eigen):
        x = ruilwaarde(g, i, koers) - (8 if g["blessure"].get(i, 0) > 20 else 0)
        if eigen:
            return x
        zelfde = sum(g["sp"][j]["pos"] == g["sp"][i]["pos"] and waarde(g["sp"][j]) > waarde(g["sp"][i]) for j in g["selectie"][ander] if j not in krijg)
        return x * (1.06 if zelfde < 2 else 1 if zelfde < 4 else .9) if x > 0 else x
    extra = 1.15 if koers == "opbouwen" else .85 if koers == "winnen" else 1
    return w, lambda pick: extra * pickwaarde(g, pick, verw)


STER = .5                                       # zoveel van het gat tussen het beste stuk aan beide kanten telt extra
PIJN = {"winnen": 12, "midden": 8, "opbouwen": 3}   # wat een verloren zege dit jaar kost, per soort team


def vraagprijs(spelers, keuzes, beste_bod):
    """Wat een computerteam terug wil. Drie halve spelers zijn geen hele: het beste stuk moet van de juiste kant komen."""
    v = sum(spelers) + keuzes
    return v + STER * max(0, max(spelers + [0]) - beste_bod) + 1.5 + .05 * abs(v)


def zeges_erbij(g, t, weg, erbij):
    """Verwachte zeges erbij over een heel seizoen, op basis van de beste tien."""
    som = lambda r: sum(v * m for v, m in zip(sorted((waarde(g["sp"][i]) for i in r), reverse=True), MINUTEN)) / 48
    nu = g["selectie"][t]
    return 2.2 * (som([i for i in nu if i not in weg] + list(erbij)) - som(nu))


def mag_erin(g, som, uit, t):
    """Hoeveel salaris een team in een trade hooguit binnen mag halen. som: payroll nu, uit: salaris dat weggaat."""
    over = som - uit
    return max(uit, g["plafond"] - over, min(uit * 1.25 + 1, jaren.hard(g, t) - over))


def rekening(g, t, ander, geef, krijg):
    """Wat een trade met beide teams doet: bedragen, grenzen en wat er niet mag. Dit is de enige plek met de salarisregels."""
    top, laagst, uit_ = MAXIMAAL if g["fase"] == "seizoen" else 18, MINIMAAL if g["fase"] == "seizoen" else 0, []
    loon = lambda r: sum(g["sp"][i]["loon"] for i in r)
    mln = lambda x: f"{x:.1f}".replace(".", ",") + " miljoen"
    for team, weg, er in ((t, geef, krijg), (ander, krijg, geef)):
        som, uit, erin = jaren.loonsom(g, team), loon(weg), loon(er)
        na, n, max_, fout = som - uit + erin, len(g["selectie"][team]) - len(weg) + len(er), mag_erin(g, som, uit, team), []
        wie = f"De {TEAMS[team]['naam']}"
        if erin > max_ + 1e-6:
            te_veel = mln(max(.1, erin - max_))
            grens = f"de hard cap van {mln(jaren.hard(g, team))}" if na > jaren.hard(g, team) and erin <= uit * 1.25 + 1 else f"de salary cap van {mln(g['plafond'])}"
            fout.append(f"{wie} krijgen {te_veel} te veel salaris binnen. Ze komen boven {grens} en mogen dan hooguit {mln(max_)} terugkrijgen voor {mln(uit)}.")
        if n > top:
            fout.append(f"{wie} komen op {n} spelers. Het maximum is {top}, dus er {'moet' if n - top == 1 else 'moeten'} nog {n - top} weg.")
        elif n < laagst:
            fout.append(f"{wie} houden {n} spelers over. Tijdens het seizoen zijn er minstens {laagst} nodig.")
        uit_.append({"team": team, "nu": som, "uit": round(uit, 1), "erin": round(erin, 1), "na": round(na, 1), "max": round(max_, 1), "hard": round(jaren.hard(g, team), 1), "spelers": n, "top": top, "laagst": laagst,
                     "loonfout": erin > max_ + 1e-6, "aantalfout": n > top or n < laagst, "fout": fout})
    return uit_


def peil(g, t, ander, geef, krijg, pgeef=(), pkrijg=()):
    """Voor het scherm: mag dit, wat zijn de bedragen en wat vindt het andere team?"""
    is_manager(g, t)
    if ander not in TEAMS or ander == t or any(i not in g["selectie"][t] for i in geef) or any(i not in g["selectie"][ander] for i in krijg):
        raise Fout("Die spelers zitten niet meer bij dat team.")
    r = rekening(g, t, ander, geef, krijg)
    uit = {"ok": False, "rekening": r, "fout": [], "tekst": "", "zeges": 0}
    if not (geef or pgeef) or not (krijg or pkrijg):
        return {**uit, "stand": "leeg"}
    fout = [x for y in r for x in y["fout"]]
    if max(map(len, (geef, krijg, pgeef, pkrijg))) > 4:
        fout.insert(0, "Per kant mogen er hooguit vier spelers en vier draft picks in een trade.")
    uit["zeges"] = round(zeges_erbij(g, t, geef, krijg), 1)
    if fout:
        return {**uit, "stand": "fout", "fout": fout}
    ok, tekst = beoordeel_ruil(g, t, ander, geef, krijg, pgeef, pkrijg)
    return {**uit, "ok": ok, "stand": "ja" if ok else "nee", "tekst": tekst}


def toets_ruil(g, t, ander, geef, krijg, pgeef=(), pkrijg=()):
    """Mag deze trade volgens de regels? Geeft de draft picks op naam terug."""
    if t in g["managers"]:
        is_manager(g, t)
    if ander not in TEAMS or ander == t:
        raise Fout("Kies een ander team.")
    if g["fase"] == "playoffs" or (g["fase"] == "seizoen" and g["dag"] > DEADLINE):
        raise Fout("De trade deadline is voorbij. Na de finale kan het weer.")
    if not (geef or pgeef) or not (krijg or pkrijg) or max(map(len, (geef, krijg, pgeef, pkrijg))) > 4:
        raise Fout("Kies aan beide kanten iets, hooguit vier spelers en vier draft picks.")
    if len(set(geef)) < len(geef) or len(set(krijg)) < len(krijg) or \
            any(i not in g["selectie"][t] for i in geef) or any(i not in g["selectie"][ander] for i in krijg):
        raise Fout("Die spelers zitten niet meer bij dat team.")
    picks = {f"{j}-{r}-{van}": x for x in g["picks"] for j, r, van, _ in [x]}
    for r, eig in ((pgeef, t), (pkrijg, ander)):
        if len(set(r)) < len(r) or any(x not in picks or picks[x][3] != eig for x in r):
            raise Fout("Die draft pick is niet meer van dat team.")
    fout = [x for y in rekening(g, t, ander, geef, krijg) for x in y["fout"]]
    if fout:
        raise Fout(fout[0])
    return picks


def beoordeel_ruil(g, t, ander, geef, krijg, pgeef=(), pkrijg=()):
    picks = toets_ruil(g, t, ander, geef, krijg, pgeef, pkrijg)
    if ander in g["managers"]:
        return True, f"De regels staan dit toe. {g['managers'][ander]['naam']} beslist."
    verw = jaren.verwacht(g)
    koers = stand_van(g, ander, verw)

    w, pw = taxatie(g, ander, krijg, koers, verw)
    stuk = [w(i, False) for i in geef] + [pw(picks[x]) for x in pgeef]
    bod = sum(stuk) + PIJN[koers] * min(0, zeges_erbij(g, ander, krijg, geef))
    vraag = vraagprijs([w(i, True) for i in krijg], sum(pw(picks[x]) for x in pkrijg), max(stuk))
    waarom = {"winnen": "Zij willen nu winnen en letten vooral op wat een speler dit jaar kan.", "opbouwen": "Zij bouwen op: jonge spelers en draft picks tellen zwaar.", "midden": "Zij kijken naar nu en later."}[koers]
    if bod >= vraag:
        return True, f"De {TEAMS[ander]['naam']} gaan akkoord. {waarom}"
    v = (bod + 10) / (vraag + 10)
    return False, ("Bijna. Doe er iets bij. " if v > .85 else "Dat vinden ze te weinig. " if v > .55 else "Daar beginnen ze niet aan. ") + waarom


def ruil(g, t, ander, geef, krijg, pgeef=(), pkrijg=()):
    is_manager(g, t)
    ok, tekst = beoordeel_ruil(g, t, ander, geef, krijg, pgeef, pkrijg)
    if ok and ander in g["managers"]:                 # een mens beslist zelf: het wordt een voorstel
        if ander in g["ontslag"]:
            raise Fout("Dat team heeft nu geen manager.")
        g["voorstel"] = [v for v in g["voorstel"] if (v["van"], v["aan"]) != (t, ander)]
        g["teller"] = g.get("teller", 0) + 1
        g["voorstel"].append({"id": g["teller"], "van": t, "aan": ander, "geef": list(geef), "krijg": list(krijg), "pgeef": list(pgeef), "pkrijg": list(pkrijg)})
        meld(g, f"{g['managers'][t]['naam']} stelt een trade voor. Bekijk het bij Overzicht.", "voorstel", ander)
        return "voorstel", f"Je voorstel ligt bij {g['managers'][ander]['naam']}."
    if ok:
        _wissel(g, t, ander, geef, krijg, pgeef, pkrijg)
    return ok, tekst


def _voorstelfout(g, v):
    """Kan dit voorstel nog? Sinds het gedaan is, kan er van alles veranderd zijn."""
    try:
        toets_ruil(g, v["van"], v["aan"], v["geef"], v["krijg"], v["pgeef"], v["pkrijg"])
    except Fout as f:
        return str(f)


def antwoord(g, t, nummer, ja):
    """Een voorstel aannemen, afwijzen of (als het van jou is) intrekken."""
    is_manager(g, t)
    v = next((v for v in g["voorstel"] if v["id"] == nummer and t in (v["van"], v["aan"])), None)
    if not v:
        raise Fout("Dat voorstel is er niet meer.")
    if ja:
        if t != v["aan"]:
            raise Fout("De ander moet dit voorstel aannemen.")
        toets_ruil(g, v["van"], t, v["geef"], v["krijg"], v["pgeef"], v["pkrijg"])
        _wissel(g, v["van"], t, v["geef"], v["krijg"], v["pgeef"], v["pkrijg"])
    elif t == v["aan"] and v["van"] in g["managers"]:
        meld(g, f"{g['managers'][t]['naam']} wijst je trade af.", "ruil", v["van"])
    g["voorstel"] = [x for x in g["voorstel"] if x is not v]


def _wissel(g, t, ander, geef, krijg, pgeef, pkrijg):
    namen = [g["sp"][i]["naam"] for i in krijg], [g["sp"][i]["naam"] for i in geef]
    voor = jaren.verwacht(g) if g["fase"] == "seizoen" else None
    for i in geef:
        _verplaats(g, i, t, ander)
    for i in krijg:
        _verplaats(g, i, ander, t)
    for x in g["picks"]:
        s = f"{x[0]}-{x[1]}-{x[2]}"
        if s in pgeef or s in pkrijg:
            x[3] = ander if s in pgeef else t
            namen[1 if s in pgeef else 0].append(f"een {'eerste' if x[1] == 1 else 'tweede'} ronde {x[0]}")
    for a, r in ((t, krijg), (ander, geef)):
        _wennen(g, a, r)
        if g["plan"][a]["auto"]:
            g["volgorde"][a] = auto_volgorde(g, a)
    bestuur.roster_anders(g, (t, ander), voor)
    for a, b, erbij, weg in ((t, ander, *namen), (ander, t, *namen[::-1])):
        if a in g["managers"]:
            meld(g, f"Trade met de {TEAMS[b]['naam']}: {', '.join(erbij)} erbij, {', '.join(weg)} weg.", "ruil", a)
    for m in g["managers"]:
        if m not in (t, ander):
            meld(g, f"De {TEAMS[t]['naam']} en de {TEAMS[ander]['naam']} doen een trade: {', '.join(namen[1])} voor {', '.join(namen[0])}.", "stand", m)
            g["nieuws"][0]["liga"] = []


def _wennen(g, t, nieuwen):
    """Nieuwe spelers kennen je systemen nog niet."""
    for i in nieuwen:
        zwaar = max(0, min(1, (waarde(g["sp"][i]) + 4) / 9))
        for n in g["kennis"][t]:
            g["kennis"][t][n] = round(max(10, g["kennis"][t][n] * (1 - .07 * zwaar)), 2)


def _ploeg(g, t, tegen, po, cache):
    for x in (t, tegen):
        if x not in cache:
            cache[x] = plannen.past(g, x)
    pl, ro = g["plan"][t], g["routine"][t]
    a, v = plannen.kies(g, t, tegen, cache[t], cache[tegen])
    pa = plannen.effect(g, t, a, cache[t]) - g["plangem"][0]
    pd = plannen.effect(g, t, v, cache[t]) - g["plangem"][1] + .8 * (ro.get("verdedigen", 0) / 100 - .17)
    if v == "boxone":
        pd += .8 * cache[tegen]["_ster"]
    moe = plannen.last(g, t) / 2
    return Ploeg(t, [g["sp"][i] for i in g["volgorde"][t] if not g["blessure"].get(i)], a, v, pl["tempo"], pl["rebound"], pa - moe, pd - moe,
                 (plannen.SCHEMA_PO if po else plannen.SCHEMA)[pl["rotatie"]], pl["spil"], .008 * (ro.get("schieten", 0) / 100 - .17), 1 + .05 * (ro.get("kracht", 0) / 100 - .17), playoffs=po)


def hersteltijd(g, t):
    """Hoe lang een blessure duurt door de medische staf; 1 is gewoon."""
    return (1 - .1 * (g["staf"][t]["medisch"] - 3)) * (1 - .2 * mensen.hulp(g, t, "medisch", "herstel"))


def _duel(g, rng, a, b, po=False):
    echt = live.volgt(g)
    cache = {}
    eigen = a in g["managers"] or b in g["managers"]
    for t in (a, b):                              # computerteams herstellen zelf hun opstelling
        if g["plan"][t]["auto"]:
            g["volgorde"][t] = auto_volgorde(g, t)
        if sum(not g["blessure"].get(i) for i in g["selectie"][t]) < 8:
            for i in sorted(g["selectie"][t], key=lambda i: g["blessure"].get(i, 0))[:8]:
                g["blessure"].pop(i, None)
    w = Wedstrijd(_ploeg(g, a, b, po, cache), _ploeg(g, b, a, po, cache), LG, rng, verslag=eigen).speel()
    pa, pb = w.p[0].punten, w.p[1].punten
    if not po:
        for t, x, y in ((a, pa, pb), (b, pb, pa)):
            s = g["stand"][t]
            s["voor"] += x
            s["tegen"] += y
            s["w" if x > y else "v"] += 1
            s["reeks"] = (max(0, s["reeks"]) + 1) if x > y else (min(0, s["reeks"]) - 1)
            if s["reeks"] in (8, 12, 16, 20):
                liga(g, f"De {TEAMS[t]['naam']} winnen {s['reeks']} wedstrijden op rij.", "stand")
            elif s["reeks"] in (-10, -15, -20):
                liga(g, f"De {TEAMS[t]['naam']} verliezen {-s['reeks']} wedstrijden op rij.", "stand")
    archief.wedstrijd(g, [(q.code, q.punten, q.stat) for q in w.p])
    for q in w.p:
        for i, st in q.stat.items():
            if st["min"] <= 0:
                continue
            if not po:
                r = g["stat"].setdefault(i, {"w": 0, **dict.fromkeys(STAT, 0)})
                r["w"] += 1
                for k in STAT:
                    r[k] = round(r[k] + st[k], 1)
            t, lt = q.code, leeftijd(g, g["sp"][i])
            if st["pts"] >= 47:
                liga(g, f"{g['sp'][i]['naam']} scoort {st['pts']} punten voor de {TEAMS[t]['naam']} tegen de {TEAMS[b if t == a else a]['naam']}.", "topspelers")
            kans = (1 - .09 * (g["training"][t]["conditie"] - 2)) * (1 - .3 * g["routine"][t].get("herstel", 0) / 100) * (1 + max(0, lt - 29) * .05) * (1 - .2 * mensen.hulp(g, t, "medisch", "voorkomen"))
            g["moe"][i] = round(min(100, g["moe"].get(i, 0) + .55 * max(0, st["min"] - 24) * (1 - .06 * (g["training"][t]["conditie"] - 2)) * (1 + (.06 * max(0, g["training"][t]["individu"] - 2) if zeven(g) else 0))
                                    * (1 - .15 * g["routine"][t].get("herstel", 0) / 100) * (1 + max(0, lt - 30) * .04) * (1 - .1 * mensen.hulp(g, t, "medisch", "fris"))), 1)
            kans *= max(.6, 1 + .015 * (g["moe"][i] - plannen.NORMAAL))
            if echt:                              # gewone blessures komen uit het echt; alleen overbelasting komt er nog bij
                kans = max(0, kans - 1)
            if rng.random() < .0045 * st["min"] / 24 * kans and not (echt and i in g["blessure"]):
                n = min(90, int(rng.expovariate(1 / 10) * hersteltijd(g, t)) + 2)
                g["blessure"][i] = n
                if n >= 10 and waarde(g["sp"][i]) > 4:
                    liga(g, f"{g['sp'][i]['naam']} ({TEAMS[q.code]['naam']}) is ongeveer {n} speeldagen geblesseerd.", "stand", q.code)
                if q.code in g["managers"]:
                    meld(g, f"{g['sp'][i]['naam']} is geblesseerd en mist ongeveer {n} speeldagen.", "blessure", q.code)
    r = {"thuis": a, "uit": b, "s": [pa, pb]}
    if eigen:
        nr = str(len(g["duels"]) + 1)
        r["nr"] = nr
        g["duels"][nr] = {**r, "dag": g["dag"], "po": po, "kwart": w.kwart,
                          "plan": [[q.aanval, q.verd_] for q in w.p], "namen": {i: g["sp"][i]["naam"] for q in w.p for i in q.stat},
                          "box": [[[i, *(round(st[k], 1) for k in STAT)] for i, st in q.stat.items() if st["min"] > 0] for q in w.p]}
        for m in (a, b):
            if m in g["managers"]:
                g["verslag"][m] = {"nr": nr, "regels": w.verslag}
    return r


def ranglijst(g, conf=None):
    rij = [t for t in TEAMS if conf in (None, TEAMS[t]["conf"])]
    return sorted(rij, key=lambda t: (-g["stand"][t]["w"], g["stand"][t]["v"], -(g["stand"][t]["voor"] - g["stand"][t]["tegen"])))


def _start_playoffs(g):
    handel.opruimen(g, True)
    g["fase"], g["ronde"] = "playoffs", 1
    g["blessure"] = {i: n for i, n in g["blessure"].items() if n > 5}
    g["series"] = [[{"a": r[x], "b": r[y], "w": [0, 0], "conf": c, "sa": x + 1, "sb": y + 1} for x, y in ((0, 7), (3, 4), (2, 5), (1, 6))]
                   for c in ("Oost", "West") for r in [ranglijst(g, c)]]
    g["series"] = [[s for deel in g["series"] for s in deel]]
    for t in g["managers"]:
        plek = ranglijst(g, TEAMS[t]["conf"]).index(t) + 1
        meld(g, f"Het reguliere seizoen is klaar: plaats {plek} in {CONF[TEAMS[t]['conf']]}. " + ("Op naar de play-offs!" if plek <= 8 else "Net geen play-offs dit jaar." if plek < 11 else "Geen play-offs dit jaar."), "stand", t)


def _volgende_ronde(g):
    nu = g["series"][-1]
    win = [(s["a"], s["sa"]) if s["w"][0] == 4 else (s["b"], s["sb"]) for s in nu]
    for s, (t, _) in zip(nu, win):
        for m in g["managers"]:
            if m in (s["a"], s["b"]):
                ander = s["b"] if m == s["a"] else s["a"]
                meld(g, f"Serie {'gewonnen van' if t == m else 'verloren van'} de {TEAMS[ander]['naam']} ({max(s['w'])}-{min(s['w'])}).", "serie", m)
        ander = s["b"] if t == s["a"] else s["a"]
        if len(nu) > 1:
            liga(g, f"De {TEAMS[t]['naam']} schakelen de {TEAMS[ander]['naam']} uit ({max(s['w'])}-{min(s['w'])}).", "serie", t, ander)
    if len(nu) == 1:
        g["kampioen"], g["fase"] = win[0][0], "klaar"
        meld(g, f"De {TEAMS[win[0][0]]['naam']} zijn kampioen!", "serie")
        return
    nieuw_ = []
    for (a, sa), (b, sb) in zip(win[::2], win[1::2]):
        # thuisvoordeel voor de hoogst geplaatste, in de finale voor het beste record
        if (len(win) > 2 and sb < sa) or (len(win) == 2 and g["stand"][b]["w"] > g["stand"][a]["w"]):
            (a, sa), (b, sb) = (b, sb), (a, sa)
        nieuw_.append({"a": a, "b": b, "w": [0, 0], "conf": TEAMS[a]["conf"] if len(win) > 2 else "Finale", "sa": sa, "sb": sb})
    g["series"].append(nieuw_)
    g["ronde"] += 1


def moment(g):
    """Waar de competitie nu staat. Wie op Klaar drukt, bedoelt dit moment en niet een later."""
    return f"{g['jaar']}-{g['fase']}-{g['dag']}-{g['ronde']}"


def iedereen_klaar(g, t, op=None):
    """Zet een manager op klaar. Waar als iedereen klaar is en de competitie door mag."""
    if op and op != moment(g):
        raise Fout("Er is net doorgespeeld. Kijk eerst wat er veranderd is.")
    if t not in g["klaar"]:
        g["klaar"].append(t)
    if set(g["klaar"]) != set(g["managers"]):
        return False
    g["klaar"] = []
    return True


def niet_klaar(g, t):
    is_manager(g, t)
    g["klaar"] = [x for x in g["klaar"] if x != t]


def niet_wachten(g, t):
    """De gastheer speelt door zonder de rest. Hun staf neemt waar."""
    is_manager(g, t)
    if g["managers"][t].get("nr") != 0:
        raise Fout("Alleen wie de competitie begon, kan dit.")
    g["aanbod"] = {}
    for m in list(g["ontslag"]):
        jaren.baan(g, m, next(x for x in g["ontslag"][m] if x not in g["managers"]))
    if g["fase"] == "draft":
        nu = next((d for d in g["draft"] if not d["wie"]), None)
        if nu and nu["team"] in g["managers"]:
            m = nu["team"]
            zelf = m in g["staf_draft"]
            jaren.draft(g, m, alles=True)
            if not zelf and g["fase"] == "draft":
                g["staf_draft"].remove(m)
        else:
            jaren.draft(g, t)
        return ""
    if g["fase"] == "zomer":
        for m in g["managers"]:
            if m != t and m not in g["klaar"]:
                (jaren.staf_regelt if g["ronde"] >= 4 else jaren.staf_houdt)(g, m)
    g["klaar"] = [m for m in g["managers"] if m != t]
    return verder(g, t)


def verder(g, t, op=None):
    """De knop Klaar in een gezamenlijke competitie: gaat door naar het volgende beslismoment."""
    is_manager(g, t)
    if g["fase"] in ("seizoen", "playoffs"):
        return speel(g, t, "verder", op)
    if g["fase"] == "zomer" and g["ronde"] >= 4:
        _mag_beginnen(g, t)
    if g["fase"] == "draft":
        raise Fout("Eerst moet de draft klaar zijn.")
    if not iedereen_klaar(g, t, op):
        return ""
    if g["fase"] == "klaar":
        naar_zomer(g, t)
    elif g["ronde"] < 4:
        jaren.zomer(g, t)
    else:
        begin_seizoen(g, t)
    return ""


def _mag_beginnen(g, *wie):
    for m in wie:
        n = len(g["selectie"][m])
        if not MINIMAAL <= n <= MAXIMAAL:
            raise Fout(f"Je hebt {n} spelers. Dat moeten er {MINIMAAL} tot {MAXIMAAL} zijn.")
        if n > MINIMAAL and jaren.loonsom(g, m) - sum(x["loon"] for x in g["aflopend"].get(m, {}).values()) > jaren.hard(g, m):
            raise Fout(f"Je payroll is hoger dan je hard cap van {jaren.hard(g, m):.0f} miljoen. Verlaag je payroll met een trade, of begin met 13 spelers.")


def begin_seizoen(g, t):
    """Van de zomer naar een nieuw seizoen."""
    is_manager(g, t)
    if g["fase"] != "zomer":
        raise Fout("Het seizoen is al begonnen.")
    if len(g["managers"]) == 1:
        _mag_beginnen(g, t)
    else:                                             # wie na zijn klaar nog iets veranderde, wordt door de staf geholpen
        for m in g["managers"]:
            try:
                _mag_beginnen(g, m)
            except Fout:
                jaren.staf_regelt(g, m)
    for m in g["managers"]:
        for i in list(g["aflopend"].get(m, {})):
            jaren.laat_gaan(g, m, i)
    while g["ronde"] < 4:
        jaren.zomer(g, t)
    jaren.aanvullen(g)
    g["jaar"] += 1
    rng = random.Random(f"{g['zaad']}-{g['jaar']}")
    g.update(dag=0, fase="seizoen", ronde=0, klaar=[], aflopend={}, stand=_lege_stand(), stat={}, blessure={}, duels={}, vandaag=[], series=[],
             moe={}, kampioen=None, verslag={}, voorstel=[], tot={}, schema=_schema(rng), draft=[], lichting=jaren.lichting(g, rng))
    g["regels"], g["bod"], g["geruild"], g["echt"] = 8, {}, [], None
    g["picks"] += [[g["jaar"] + 3, r, x, x] for r in (1, 2) for x in TEAMS]
    for x in TEAMS:
        nieuw_ = [i for i in g["selectie"][x] if not g["sp"][i]["loop"] or g["sp"][i]["loop"][-1][1] != x]
        g["kennis"][x] = {n: round(max(10, f * .92), 2) for n, f in g["kennis"][x].items()}
        g["volgorde"][x] = auto_volgorde(g, x) if g["plan"][x]["auto"] else [i for i in g["volgorde"][x] if i in g["selectie"][x]]
        _wennen(g, x, [i for i in nieuw_ if i in g["volgorde"][x][:9]])
        if g["plan"][x]["spil"] not in g["selectie"][x]:
            g["plan"][x]["spil"] = None
    ontwikkel.op_niveau(g)
    g["ref"] = plannen.referentie(g)
    verw = jaren.verwacht(g)
    for x in TEAMS:
        if x not in g["managers"]:
            a, v = plannen.beste(g, x)
            g["plan"][x].update(aanval=a, verd=v, speeltijd="jeugd" if verw[x] < 28 else "gewoon")
            if rng.random() < .2:
                g["gewoonte"][x] = rng.sample(list(ontwikkel.ROUTINES), 2)
                for q in g["gewoonte"][x]:
                    g["routine"][x].setdefault(q, 0)
    plannen.kies_rotaties(g)
    _plangemiddelde(g)
    mensen.seizoen(g)
    bestuur.begin(g)


STOPS = {31: "eerste ontwikkelverslag", bestuur.KERST: "oordeel van het bestuur", DEADLINE - 4: "oordeel van het bestuur, vlak voor de trade deadline"}
RONDEN = {31: .1, 62: .1, 93: .1, 124: .1, 150: .1}   # speeldag: deel van de jaargroei


def speeldag(g):
    rng = random.Random(f"{g['zaad']}-{g['jaar']}-{g['dag']}-{g['fase']}")
    g["blessure"] = {i: n - 1 for i, n in g["blessure"].items() if n > 1}
    g["moe"] = {i: round(m * .93, 1) for i, m in g["moe"].items() if m > 1}
    if g["fase"] == "seizoen":
        live.dag(g)
        g["vandaag"] = [_duel(g, rng, a, b) for a, b in g["schema"][g["dag"]]]
        g["dag"] += 1
        for t in g["managers"]:
            g["staf_open"][t] = False
        bestuur.dag(g)
        if g["dag"] % 7 == 0:
            ontwikkel.week(g)
            mensen.week(g)
            handel.opruimen(g)
            handel.ronde(g)
            _plangemiddelde(g)
        if g["dag"] in RONDEN:
            ontwikkel.ronde(g, RONDEN[g["dag"]], rng)
        if g["dag"] == len(g["schema"]):
            _start_playoffs(g)
    elif g["fase"] == "playoffs":
        g["vandaag"] = []
        for s in g["series"][-1]:
            if max(s["w"]) == 4:
                continue
            thuis = sum(s["w"]) in (0, 1, 4, 6)
            r = _duel(g, rng, *((s["a"], s["b"]) if thuis else (s["b"], s["a"])), po=True)
            s["w"][0 if (r["s"][0] > r["s"][1]) == thuis else 1] += 1
            g["vandaag"].append(r)
        g["dag"] += 1
        if all(max(s["w"]) == 4 for s in g["series"][-1]):
            _volgende_ronde(g)


def speel(g, t, tot="verder", op=None):
    """tot: verder (tot er iets te beslissen valt), duel, week of einde. Geeft de reden waarom het stopt."""
    is_manager(g, t)
    if g["fase"] not in ("seizoen", "playoffs"):
        raise Fout("Er zijn nu geen wedstrijden.")
    if not iedereen_klaar(g, t, op):
        return ""
    live.bij(g)
    n, fase, ronde, begin = 0, g["fase"], g["ronde"], len(g["duels"])
    kern = {i for m in g["managers"] for i in g["volgorde"][m][:3]}
    while g["fase"] == fase and n < {"duel": 14, "week": 7}.get(tot, 400):
        ziek, aanbod = set(g["blessure"]), {v["id"] for v in g["voorstel"]}
        speeldag(g)
        n += 1
        if tot == "duel" and len(g["duels"]) > begin:
            break
        if tot != "verder":
            continue
        zwaar = len(g["managers"]) == 1 and [i for i in g["blessure"] if i in kern and i not in ziek and g["blessure"][i] >= 15]
        if zwaar:
            return f"{g['sp'][zwaar[0]]['naam']} is langer geblesseerd."
        nieuw_ = [v for v in g["voorstel"] if v["id"] not in aanbod]
        if len(g["managers"]) == 1 and nieuw_:
            return f"De {TEAMS[nieuw_[0]['van']]['naam']} stellen een trade voor."
        if g["fase"] == "seizoen" and g["dag"] in (31, bestuur.KERST):
            return "Het bestuur stelt een ultimatum." if g["dag"] == bestuur.KERST and any(b["ultimatum"] for b in g["bestuur"].values()) else "Oordeel van het bestuur, en een ontwikkelverslag." if g["dag"] == bestuur.KERST else "Je trainers hebben een ontwikkelverslag."
        if g["fase"] == "seizoen" and g["dag"] == DEADLINE - 4:
            return "Oordeel van het bestuur. Nog vijf dagen tot de trade deadline."
        if g["ronde"] != ronde and (g["fase"] != "playoffs" or any(m in (s["a"], s["b"]) for m in g["managers"] for s in g["series"][-1])):
            return "De ronde is klaar."
        if len(g["managers"]) > 1 and g["fase"] == "seizoen" and g["dag"] % 14 == 0:
            return "Twee weken gespeeld."
    return ""


def halte(g, t):
    """Waar Verder nu heen speelt: tot welke dag, waarom daar, en hoeveel wedstrijden van jou ertussen zitten. Zelfde stops als in speel."""
    if g["fase"] != "seizoen":
        return None
    eind = len(g["schema"])
    stops = [*STOPS.items(), (eind, "start van de play-offs")]
    if len(g["managers"]) > 1:
        stops += [(d, "twee weken verder") for d in range(14, eind, 14)]
    dag, waarom = min((s for s in stops if s[0] > g["dag"]), key=lambda s: s[0])
    return {"dag": dag, "waarom": waarom, "duels": sum(t in d for r in g["schema"][g["dag"]:dag] for d in r)}


def naar_zomer(g, t):
    is_manager(g, t)
    if g["fase"] != "klaar":
        raise Fout("Het seizoen is nog niet klaar.")
    jaren.einde_seizoen(g, ranglijst(g))


def volgende_duels(g, t, n=7):
    uit = []
    if g["fase"] == "seizoen":
        for d in range(g["dag"], len(g["schema"])):
            for a, b in g["schema"][d]:
                if t in (a, b):
                    uit.append({"dag": d, "thuis": a, "uit": b})
            if len(uit) >= n:
                break
    elif g["fase"] == "playoffs":
        for s in g["series"][-1]:
            if t in (s["a"], s["b"]) and max(s["w"]) < 4:
                nu = sum(s["w"])
                for d in range(nu, 7):            # wat na de vierde zege zou komen, is alleen nodig als de serie doorgaat
                    x = d in (0, 1, 4, 6)
                    uit.append({"dag": g["dag"] + d - nu, "thuis": s["a"] if x else s["b"], "uit": s["b"] if x else s["a"], "nodig": d - nu < 4 - max(s["w"])})
    return uit


def _speler_beeld(g, t, i, p, prospect=False):
    v, lt = waarde(p), leeftijd(g, p)
    b = {"naam": p["naam"], "pos": posities(p), "lt": int(lt), "cm": p["lengte"], "loon": p["loon"], "jaren": p["jaren"], "wt": round(ontwikkel.bekend(g, t, i), 2)}
    if prospect:                                   # van een draftspeler is ook het niveau een schatting
        a, z = ontwikkel.schatting(g, t, i, "nu", v, 3)
        b["c"] = [cijfer(a), cijfer(z)]
    else:
        b["c"] = cijfer(v)
    if lt < 26:
        a, z = ontwikkel.schatting(g, t, i, "piek", max(v, piek(g, p)), 4.5, .3 * min(6, max(1, 27 - lt)))
        onder = v if not prospect else -9
        b["kan"] = [cijfer(max(a, onder)), cijfer(max(z, onder))]
    return b


def beeld(g, t):
    """Wat het scherm nodig heeft."""
    pub = {k: g[k] for k in ("jaar", "dag", "fase", "stand", "blessure", "vandaag", "nieuws", "series", "ronde", "kampioen", "selectie", "vrij", "stat",
                             "historie", "loopbaan", "draft", "plafond")}
    ik = g["managers"][t].get("nr", 0)
    samen = len(g["managers"]) > 1
    if samen:
        pub["nieuws"] = [n for n in g["nieuws"] if n.get("voor", ik) == ik]
    pub["loopbaan"] = [{**x, "score": jaren.loopbaanscore(x)} for x in g["loopbaan"] if x.get("nr", 0) == ik]
    minuten = [(leeftijd(g, g["sp"][i]), g["stat"][i]["min"]) for i in g["selectie"][t] if i in g["stat"]]
    pub["jong"] = round(100 * sum(m for lt, m in minuten if lt < 25.5) / max(1, 240 * (g["stand"][t]["w"] + g["stand"][t]["v"])))
    pub["nieuws"] = [n for n in pub["nieuws"] if t not in n.get("liga", [])]
    pub.update(tussenstand=jaren.tussenstand(g), verwacht=g["bestuur"][t]["verwacht"] if g["bestuur"].get(t) else 0)
    keus = [x for x in g["ontslag"].get(t, []) if x not in g["managers"]][:4]
    pub.update(ontslag={"van": t, "keus": keus} if t in g["ontslag"] else None, klaar=g["klaar"], moment=moment(g), nr=ik,
               voorstel=[{**v, "fout": _voorstelfout(g, v), **({"zeges": zeges_erbij(g, t, v["krijg"], v["geef"])} if t == v["aan"] else {})} for v in g["voorstel"] if t in (v["van"], v["aan"])], staf_draft=t in g.get("staf_draft", []))
    p = plannen.past(g, t)
    zicht = {n: round(p[n] + ruis(g["zaad"], t, n, "plan") * .5 * (1 - g["kennis"][t].get(n, 10) / 100), 1) for n in (*plannen.AANVAL, *plannen.VERD)}
    open_ = g["fase"] in ("zomer", "seizoen")
    duur = lambda i, eigen: {j: jaren.vraagprijs(g, t, i, j, eigen) for j in ((1,) if g["fase"] == "seizoen" else (1, 2, 3, 4))}
    alle = sorted(g["vrij"], key=lambda i: -waarde(g["sp"][i]))
    # de besten, en de besten die voor het minimumsalaris tekenen: die kun je ook boven de salary cap halen
    laag = [i for i in alle[40:] if jaren.vraagprijs(g, t, i) <= jaren.minimum(g)][:15]
    vrij = alle[:40] + laag
    af = g["aflopend"].get(t, {})
    return {**pub, "vrij": vrij, "team": t, "managers": g["managers"], "seizoen": seizoen(g["jaar"]), "start": start(g).isoformat(),
            "dagen": len(g["schema"]), "deadline": DEADLINE, "volgorde": g["volgorde"][t], "plan": g["plan"][t], "past": zicht,
            "kennis": {n: g["kennis"][t].get(n, 10) for n in zicht}, "training": g["training"][t], "routine": g["routine"][t],
            "gewoonte": g["gewoonte"][t], "staf": g["staf"][t], "staf_open": bool(g["staf_open"].get(t)), "doelen": g["doelen"].get(t, {}),
            "scouts": g["scouts"].get(t, []), "bestuur": g["bestuur"].get(t), "loonsom": jaren.loonsom(g, t), "hard": round(jaren.hard(g, t), 1), "hard_koers": {k: round(jaren.hard(g) * bestuur.grens(g, t, k), 1) for k in bestuur.KOERS}, "vast": jaren.vast(g, t), "stafpunten": bestuur.stafpunten(g, t), "scoutplek": bestuur.scouts(g, t), "aanzien": g["aanzien"], "divisie": bestuur.divisie(g, t), "aanbod": g["aanbod"].get(t, []), "reputatie": g["managers"][t].get("reputatie", 25), "koers_vrij": bestuur.vrij(g), "par": bestuur.par(g, t) if t in g["bestuur"] else 0, "maximaal": 18 if g["fase"] == "zomer" else MAXIMAAL, "minimaal": MINIMAAL,
            "minimum": jaren.minimum(g), "loonsommen": {x: jaren.loonsom(g, x) for x in TEAMS}, "dood": g["dood"].get(t, []),
            "picks": [[f"{j}-{r}-{van}", j, r, van, e] for j, r, van, e in g["picks"]],
            "sp": {i: _speler_beeld(g, t, i, x) for i, x in g["sp"].items()},
            "lichting": {i: _speler_beeld(g, t, i, x, True) for i, x in g["lichting"].items()} if g["fase"] != "zomer" else {},
            "prijs": {i: duur(i, False) for i in vrij} if open_ else {}, "eigen": {i: duur(i, True) for i in af} if open_ else {},
            "komend": volgende_duels(g, t), "halte": halte(g, t), "oost": ranglijst(g, "Oost"), "west": ranglijst(g, "West"),
            "gespeeld": [{k: d[k] for k in ("nr", "thuis", "uit", "s", "dag", "po")} for d in list(g["duels"].values())[::-1] if not samen or t in (d["thuis"], d["uit"])],
            "minuten": (plannen.SCHEMA_PO if g["fase"] == "playoffs" else plannen.SCHEMA)[g["plan"][t]["rotatie"]], "rotaties": {x: g["plan"][x]["rotatie"] for x in TEAMS},
            "moe": {i: g["moe"].get(i, 0) for i in g["selectie"][t]}, "zeven": zeven(g), "acht": acht(g), **mensen.beeld(g, t), "archief": archief.beeld(g), "live": live.beeld(g), "bod": g.get("bod", {}).get(t, {}), "eigenaar": bestuur.eigenaar(g, t) if zeven(g) else None, "opdracht": bestuur.stand_opdracht(g, t), "plannen": {x: g["plan"][x]["aanval"][:1] + g["plan"][x]["verd"][:1] for x in TEAMS}}


def eigenschappen(g, p):
    """Van 1 tot 20, met 11 als gemiddelde NBA-speler."""
    ref = g["ijk"]
    def punt(k, breed, om=False):
        x = (p[k] - ref[k]) / breed
        return int(max(1, min(20, round(11 + 3.3 * (-x if om else x)))))
    return {"Scoren": int(max(1, min(20, round(11 + 3.3 * (p["fga"] + .44 * p["fta"] - ref["fga"] - .44 * ref["fta"]) / 3.6)))), "Driepunter": punt("p3", .035), "Afmaken": punt("p2", .05), "Vrije worpen": punt("pv", .08), "Passen": punt("ast", 2.3), "Balvastheid": punt("tov", .7, True),
           "Aanvallende rebound": punt("orb", 1), "Verdedigende rebound": punt("drb", 2), "Verdedigen": punt("def", 1.6), "Stelen": punt("stl", .35), "Blokken": punt("blk", .5)}


def speler(g, t, i):
    """Alles over een speler, met de onzekerheid die daarbij hoort."""
    pros = i in g["lichting"]
    p = g["lichting"].get(i) or g["sp"].get(i)
    if not p:
        raise Fout("Die speler is gestopt.")
    eig = eigenschappen(g, p)
    if pros:
        o = 1 - ontwikkel.bekend(g, t, i)
        eig = {k: [max(1, round(x + ruis(g["zaad"], t, i, k) * 2 * o - 3 * o)), min(20, round(x + ruis(g["zaad"], t, i, k) * 2 * o + 3 * o))] for k, x in eig.items()}
    return {**_speler_beeld(g, t, i, p, pros), "id": i, "eigenschappen": eig, "aanleg": ontwikkel.aanleg_beeld(g, t, i), "loop": p["loop"],
            "off": None if pros else round(p["off"], 1), "def": None if pros else round(p["def"], 1), "ervaring": p["ervaring"], "herkomst": p["herkomst"],
            "cijfers": None if pros else {k: round(p[k], 3 if k[0] == "p" and k != "pf" else 1) for k in ("fga", "tpa", "ast", "orb", "drb", "stl", "blk", "p2", "p3", "pv")}}


def vast():
    """Gegevens die niet veranderen."""
    s = lambda d: {k: [v[0], v[1]] for k, v in d.items()}
    return {"manager": MANAGER, "teams": TEAMS, "stat": STAT, "bron": D["bron"], "fictief": D.get("fictief", False), "tot": live.tot(), "records": archief.RECORDS, "hoofd": {k: [v[0], {a: list(b) for a, b in v[1].items()}] for k, v in mensen.STAF.items()}, "aanval": s(plannen.AANVAL), "verd": s(plannen.VERD),
            "tegen": {a: {v: round(x, 1) for v, x in r.items()} for a, r in plannen.TEGEN.items()}, "tempo": plannen.TEMPO, "rebound": plannen.REBOUND,
            "speeltijd": plannen.SPEELTIJD, "rotatie": plannen.ROTATIE, "doelen": ontwikkel.DOELEN, "training": s(ontwikkel.TRAINING), "routines": s(ontwikkel.ROUTINES),
            "staf": s(ontwikkel.STAF), "koers": {k: v[0] for k, v in bestuur.KOERS.items()}, "koers_doel": {k: v[1] for k, v in bestuur.KOERS.items()}, "gunst": s(bestuur.GUNST), "gunstprijs": bestuur.PRIJS, "eigenaar": {k: [v[0], v[1]] for k, v in bestuur.EIGENAAR.items()}, "grootte": bestuur.GROOTTE, "divisies": {c: {d: [t for t in TEAMS if (TEAMS[t]["conf"], TEAMS[t]["div"]) == (c, d)] for d in dict.fromkeys(TEAMS[t]["div"] for t in TEAMS if TEAMS[t]["conf"] == c)} for c in ("Oost", "West")}, "startteams": bestuur.startteams(), "aanzien": bestuur.aanzien_start()}


def _naar_vijf(g):
    g.update(aanzien=bestuur.aanzien_start(), aanbod={}, versie=5)
    oud_koers = {"winnen": 4, "meedoen": 0, "opbouwen": -7}
    for t, m in g["managers"].items():
        nr, o = m.get("nr", 0), g["bestuur"][t]
        b = g["bestuur"][t] = {**bestuur.nieuw(), **{k: o[k] for k in ("koers", "vertrouwen", "opbouw", "zeges")}}
        b["verwacht"] = o["zeges"] - oud_koers[o["koers"]]
        eigen = [x for x in g["loopbaan"] if x.get("nr", 0) == nr]
        hier = [x for x in eigen if x["team"] == t]
        b["start"] = [hier[0]["jaar"], hier[0].get("verwacht", hier[0]["doel"])] if hier else [g["jaar"], b["verwacht"]]
        for x in eigen:                              # oude seizoenen krijgen een score volgens de nieuwe telling
            k = x["jaar"] - hier[0]["jaar"] if x in hier else 0
            v = (hier[0] if x in hier else x).get("verwacht", x["doel"])
            x["par"] = round(41 + (v - 41) * (bestuur.ERFENIS[k] if k < 3 else 0), 1)
        m["reputatie"] = int(max(25, min(100, g["aanzien"][t] - 10 + sum(.4 * (bestuur.loopbaanscore(x) - bestuur.BASIS) for x in eigen))))
    meld(g, "Het bestuur is vernieuwd: je afspraak bepaalt nu ook je budget. Kijk bij Board.", "bestuur")


def bijwerken(g):
    """Een spel uit de eerste versie loopt gewoon door."""
    if g.get("versie", 1) < 2:
        g.pop("tactiek", None)
        for d in g["duels"].values():
            d.setdefault("namen", {x[0]: next((s["naam"] for s in D["spelers"] if s["id"] == x[0]), "?") for b in d["box"] for x in b})
        opzetten(g)
        meld(g, "De game is vernieuwd: je speelt nu meerdere jaren. Kijk naar je speelplan, training en scouts.")
        if g["fase"] == "seizoen" and g["dag"] >= 7:
            for _ in range(g["dag"] // 7):
                ontwikkel.week(g)
    if g["versie"] < 3:                           # 3: rotatie en vermoeidheid
        g["moe"] = {}
        for pl in g["plan"].values():
            oud = pl["speeltijd"]
            pl.update(rotatie=pl.get("rotatie", 8 if oud == "winnen" else 9), speeltijd="jeugd" if oud == "jeugd" else "gewoon")
        plannen.kies_rotaties(g)
        g["versie"] = 3
    if g["versie"] < 4:                           # 4: meer managers in een competitie
        o, v = g.get("ontslag"), g.get("verslag")
        t = next(iter(g["managers"]))
        g["managers"][t].setdefault("nr", 0)
        g.update(ontslag={o["van"]: o["keus"]} if o else {}, verslag={t: v} if v else {}, voorstel=[], staf_draft=[], versie=4)
    if g["versie"] < 5:                           # 5: bestuur met budget en ultimatum, aanzien en reputatie
        _naar_vijf(g)
    return g
