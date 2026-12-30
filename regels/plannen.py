"""Speelplannen: welke systemen er zijn, bij welke spelers ze passen en hoe ze tegen elkaar uitpakken.

Een systeem telt op drie manieren: past het bij je spelers, hoe goed is het ingeslepen, en hoe
staat het tegenover wat de tegenstander doet. Alles is in punten per 100 aanvallen.
"""
from basis import MINUTEN, MINUTEN_PO, TEAMS, leeftijd, ruis, waarde

# stijl: driepunters, vrije worpen, balverlies, tempo, aanvallende rebounds (keer het gewone)
AANVAL = {
    "motion": ("Motion", "Bal en spelers blijven bewegen. Iedereen moet kunnen passen en schieten.", (1.05, .95, 1, 1, .97), {"ast": .5, "p3": .4, "tov": -.4, "ster": -.3}),
    "pnr": ("Pick-and-roll", "Balhandelaar en grote man als vast koppel. Vraagt een spelmaker en een big die afmaakt.", (1, 1.03, 1, 1, 1), {"spelmaker": .7, "bigp2": .5}),
    "vijfuit": ("Five-out", "Vijf man achter de driepuntslijn, ook je center. Ruimte voor drives.", (1.22, .9, 1, 1.01, .85), {"drie": .7, "bigdrie": .6}),
    "princeton": ("Princeton", "Laag tempo, backdoor-cuts, een big die de bal verdeelt.", (.97, .95, .97, .965, .95), {"bigast": .8, "p2": .4, "tov": -.2}),
    "triangle": ("Triangle", "Driehoek aan de sterke kant met passende bigs en een ster. Werkt beter met ervaren spelers.", (.88, 1, .98, .98, 1.03), {"binnen": .4, "bigast": .4, "ster": .3, "jong": -.3}),
    "post": ("Post-up", "De bal gaat eerst naar binnen. Vraagt een scorende big en lengte.", (.78, 1.12, 1.02, .975, 1.12), {"bigbinnen": .8, "orb": .3, "lang": .3}),
    "iso": ("Isolatie", "Je ster krijgt de bal en de ruimte. Weinig balverlies, weinig passes.", (.95, 1.1, .93, .98, 1), {"ster": .8, "fta": .4, "ast": -.3}),
    "snel": ("Fast break", "Rennen na elke rebound en steal. Vraagt jonge benen en een diepe bank.", (1.05, 1, 1.06, 1.045, .92), {"stl": .5, "jong": .4, "diepte": .4, "drb": .3}),
}
VERD = {
    "man": ("Man-to-man", "Ieder zijn eigen man. Zo goed als je verdedigers zijn.", (1, 1, 1, 1, 1), {"def": 1}),
    "switch": ("Alles switchen", "Bij elke screen wisselen. Vraagt spelers van ongeveer dezelfde lengte.", (.92, 1, 1, 1, 1.06), {"gelijk": .7, "def": .3}),
    "drop": ("Drop", "De center zakt terug en bewaakt de ring. Vraagt een echte blokker.", (1.08, .92, .93, 1, .96), {"blk": .8, "drb": .3, "lang": .2}),
    "blitz": ("Blitz", "Twee man op de balhandelaar. Levert steals op, kost open schoten.", (1.04, 1.08, 1.12, 1.01, 1.05), {"stl": .7, "diepte": .3, "jong": .2}),
    "zone23": ("Zone 2-3", "Beschermt de bucket en zwakke verdedigers. Geeft driepunters weg.", (1.1, .88, .98, .985, 1.08), {"def": -.6, "lang": .5}),
    "zone32": ("Zone 3-2", "Drie man hoog tegen schutters. Kwetsbaar onder de ring.", (.88, 1, 1.02, .99, 1.08), {"def": -.4, "stl": .4, "gelijk": .3}),
    "boxone": ("Box-and-one", "Vier man in zone, een man op hun ster.", (1.02, .95, 1.04, .99, 1.04), {"def": -.2, "stl": .3, "blk": .2}),
    "press": ("Full-court press", "Druk over het hele veld. Slopend, dus je bank moet diep zijn.", (1.02, 1.1, 1.16, 1.04, 1.04), {"diepte": .6, "stl": .5, "jong": .4}),
}
_T = {  # voordeel voor de aanval tegen: man switch drop blitz zone23 zone32 boxone press
    "motion": (.3, -.9, 0, 1, .2, -.4, .9, 0), "pnr": (.7, -1.2, .4, -.9, -.3, .4, 0, .3),
    "vijfuit": (0, -.5, 1.2, .5, 1.2, -1.3, .2, -.3), "princeton": (.4, .2, -.7, .6, -.9, .3, 0, .6),
    "triangle": (.2, .5, -.2, .3, -.5, .6, -.3, -.6), "post": (.2, 1.3, -.9, -.2, -1.2, 1, .3, 0),
    "iso": (0, .5, .3, -1.2, -.2, .2, -1.4, .2), "snel": (0, 0, -.1, .6, .4, .2, .1, -1)}
TEGEN = {a: {v: 1.2 * (x - sum(r) / 8) for v, x in zip(VERD, r)} for a, r in _T.items()}
TEMPO = {"rustig": "Rustig", "gewoon": "Gewoon", "snel": "Snel"}
REBOUND = {"terug": "Snel terug", "gewoon": "In balans", "aanval": "Vol op de aanvallende rebound"}
SPEELTIJD = {"gewoon": "De besten", "jeugd": "Ook jong talent"}
ROTATIE = {7: "7 spelers", 8: "8 spelers", 9: "9 spelers", 10: "10 spelers"}
SCHEMA = {7: [40, 39, 37, 36, 34, 29, 25], 8: [38, 37, 35, 33, 31, 26, 22, 18], 9: [36, 35, 33, 32, 30, 24, 21, 17, 12], 10: [33, 32, 31, 29, 28, 24, 21, 18, 14, 10]}
SCHEMA_PO = {7: [42, 41, 39, 37, 35, 26, 20], 8: MINUTEN_PO, 9: MINUTEN_PO, 10: MINUTEN_PO}
# een kleine rotatie raakt sneller op elkaar ingespeeld, maar de spelers worden moe (zie vermoeid)
SAMENSPEL = {7: 1.3, 8: 1.15, 9: 1, 10: .88}
STANDAARD = {"aanval": ["pnr"], "verd": ["man"], "tempo": "gewoon", "rebound": "gewoon", "speeltijd": "gewoon", "rotatie": 9, "spil": None, "auto": True}


def kenmerken(g, t):
    """Wat voor ploeg is dit? Gewogen naar speeltijd, over de eerste tien fitte spelers."""
    rij = [g["sp"][i] for i in g["volgorde"][t] if not g["blessure"].get(i)][:10]
    w = MINUTEN[:len(rij)]
    n = sum(w) or 1
    gem = lambda f, r=None: sum(f(p) * m for p, m in (r or zip(rij, w))) / (sum(m for _, m in r) if r else n)
    big = [(p, m) for p, m in zip(rij, w) if p["pos"] == "C"] or sorted(zip(rij, w), key=lambda x: -x[0]["lengte"])[:2]
    lengte = gem(lambda p: p["lengte"])
    k = {x: gem(lambda p: p[x]) for x in ("ast", "p3", "tov", "orb", "drb", "stl", "blk", "p2", "fta", "def")}
    k.update(drie=gem(lambda p: p["tpa"] * p["p3"]), binnen=gem(lambda p: (p["fga"] - p["tpa"]) * p["p2"]), lang=lengte,
             gelijk=-gem(lambda p: abs(p["lengte"] - lengte)), jong=-gem(lambda p: leeftijd(g, p)),
             ster=max((p["off"] for p in rij[:5]), default=0), spelmaker=max((p["ast"] for p in rij[:7]), default=0),
             diepte=sum(waarde(p) for p in rij[5:10]) / 5, bigp2=gem(lambda p: p["p2"], big), bigast=gem(lambda p: p["ast"], big),
             bigdrie=gem(lambda p: p["tpa"] * p["p3"], big), bigbinnen=gem(lambda p: (p["fga"] - p["tpa"]) * p["p2"], big))
    return k


def referentie(g):
    alle = [kenmerken(g, t) for t in TEAMS]
    ref = {}
    for k in alle[0]:
        r = [a[k] for a in alle]
        m = sum(r) / 30
        ref[k] = [m, max(1e-6, (sum((x - m) ** 2 for x in r) / 30) ** .5)]
    return ref


def aanleg(g, i, n):
    """Verborgen: hoe goed ligt dit systeem deze speler? Alleen scouten of samen spelen maakt het duidelijk."""
    return ruis(g["zaad"], i, n) * .9


def past(g, t):
    """Hoe goed past elk systeem bij deze spelers, ten opzichte van de andere systemen?"""
    k = kenmerken(g, t)
    z = {a: max(-2.5, min(2.5, (x - g["ref"][a][0]) / g["ref"][a][1])) for a, x in k.items()}
    uit = {}
    rij = [i for i in g["volgorde"][t] if not g["blessure"].get(i)][:10]
    for groep in (AANVAL, VERD):
        s = {n: sum(w * z[f] for f, w in d[3].items()) / sum(w * w for w in d[3].values()) ** .5
             + 1.5 * sum(aanleg(g, i, n) * m for i, m in zip(rij, MINUTEN)) / 240 for n, d in groep.items()}
        m = sum(s.values()) / len(s)
        uit.update({n: max(-2.5, min(2.5, 1.15 * (x - m))) for n, x in s.items()})
    uit["_ster"] = z["ster"]
    return uit


def ingeslepen(f):
    return (f - 55) / 45 * 1.7


def effect(g, t, n, p=None):
    return (p or past(g, t))[n] + ingeslepen(g["kennis"][t].get(n, 10))


def kies(g, a, b, pa, pb):
    """De assistent van ploeg a kiest uit het eigen speelboek wat het best werkt tegen het hoofdplan van b."""
    A, B = g["plan"][a], g["plan"][b]
    video = 1 + .6 * g["routine"][a].get("video", 0) / 100
    aanval = max(A["aanval"], key=lambda n: effect(g, a, n, pa) + TEGEN[n][B["verd"][0]] * video)
    verd = max(A["verd"], key=lambda n: effect(g, a, n, pa) - TEGEN[B["aanval"][0]][n] * video + (.8 * pb["_ster"] if n == "boxone" else 0))
    return aanval, verd


def beste(g, t, vast=.8):
    """Voor computerteams: het best passende plan, met een lichte voorkeur voor wat al bekend is."""
    p = past(g, t)
    oud = g["plan"].get(t, {})
    s = lambda n, k: p[n] + (vast if n in oud.get(k, ()) else 0) + g["kennis"][t].get(n, 10) / 60
    a, v = sorted(AANVAL, key=lambda n: -s(n, "aanval")), sorted(VERD, key=lambda n: -s(n, "verd"))
    return [a[0]], [v[0], v[1]] if s(v[0], "verd") - s(v[1], "verd") < .5 else [v[0]]


def kies_rotaties(g):
    """Computerteams: wie weinig heeft achter de eerste zeven, speelt met een kleine rotatie."""
    gat = {}
    for t in TEAMS:
        v = sorted((waarde(g["sp"][i]) for i in g["selectie"][t]), reverse=True) + [-6] * 10
        gat[t] = sum(v[:7]) / 7 - (v[8] + v[9]) / 2
    for n, t in enumerate(sorted(TEAMS, key=lambda t: -gat[t])):
        if t not in g["managers"]:
            g["plan"][t]["rotatie"] = 7 if n < 4 else 8 if n < 13 else 9 if n < 24 else 10


NORMAAL = 40                                    # vermoeidheid van een gewone basisspeler


def last(g, t):
    """Punten per 100 aanvallen die vermoeidheid kost, gewogen naar speeltijd."""
    schema = SCHEMA[g["plan"][t]["rotatie"]]
    fit = [i for i in g["volgorde"][t] if not g["blessure"].get(i)]
    return MOE * sum((g["moe"].get(i, 0)) * m for i, m in zip(fit, schema)) / 240


MOE = .1
