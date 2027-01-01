"""Gedeelde gegevens en kleine hulpjes. Een spel is een gewone dict; spelers staan per spel in g["sp"]."""
import datetime, hashlib, json, math, os, random

HIER = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HIER, "spelers.json"), encoding="utf-8"))
LG, TEAMS, WEEG = D["competitie"], D["teams"], D["weeg"]
MAXIMAAL, MINIMAAL = 15, 13
RUW = ("fga", "tpa", "fta", "orb", "drb", "ast", "stl", "blk", "tov", "pf", "p2", "p3", "pv")
MINUTEN = [35, 34, 32, 31, 29, 23, 20, 17, 12, 7]
MINUTEN_PO = [39, 38, 36, 34, 32, 24, 19, 13, 5, 0]


class Fout(Exception):
    pass


def start(g):
    return datetime.date(g["jaar"], 10, 20)


def zeven(g):
    """De spelregels van versie 7 gelden in een lopend spel pas vanaf een nieuw seizoen."""
    return g.get("regels", 0) >= 7


def acht(g):
    """Idem voor versie 8: transfermarkt, tevredenheid en staf met een naam."""
    return g.get("regels", 0) >= 8


def seizoen(j):
    return f"{j}-{str(j + 1)[2:]}"


def waarde(p):
    """Punten per 100 aanvallen beter dan een gemiddelde speler."""
    return p["off"] + p["def"]


def cijfer(v):
    return int(max(40, min(99, round(67 + 2.35 * v))))


def leeftijd(g, p):
    return g["jaar"] + .8 - p["geb"] + (.7 if g["fase"] in ("draft", "zomer") else 0)


def meld(g, tekst, soort="", voor=None):
    """voor: het team van de manager voor wie dit nieuws is; leeg is voor iedereen."""
    n = {"dag": g["dag"], "jaar": g["jaar"], "tekst": tekst, "soort": soort}
    if voor and len(g["managers"]) > 1:
        n["voor"] = g["managers"][voor]["nr"]
    g["nieuws"].insert(0, n)
    _snoei(g, False, 80 * len(g["managers"]))


def liga(g, tekst, soort, *teams):
    """Nieuws uit de rest van de competitie. teams: over wie het gaat; hun eigen manager krijgt al een persoonlijk bericht."""
    g["nieuws"].insert(0, {"dag": g["dag"], "jaar": g["jaar"], "tekst": tekst, "soort": soort, "liga": list(teams)})
    _snoei(g, True, 60 * len(g["managers"]))


def _snoei(g, van_liga, n):
    """Elk soort nieuws heeft zijn eigen ruimte, zodat competitienieuws je eigen berichten niet verdringt."""
    weg = [k for k, x in enumerate(g["nieuws"]) if ("liga" in x) == van_liga][n:]
    for k in reversed(weg):
        del g["nieuws"][k]


def posities(p):
    """Eigen positie, en soms een tweede. De bron kent er maar een; de tweede is afgeleid uit lengte en speelstijl."""
    h, uit = p["lengte"], p["pos"]
    if uit == "G":
        return "GF" if h >= 198 or h >= 196 and p["drb"] >= 4 else "G"
    if uit == "C":
        return "CF" if h <= 213 and p["tpa"] >= 3.5 or h <= 208 and p["tpa"] >= 1.5 else "C"
    if h >= 213 or h >= 206 and (p["blk"] >= 1 or p["drb"] >= 7):
        return "FC"
    return "FG" if h <= 198 and p["tpa"] >= 3 or h <= 203 and p["ast"] >= 4.5 and p["tpa"] >= 3 else "F"


def ruis(*wat):
    """Vast toevalsgetal (normaal verdeeld) dat bij deze sleutel hoort."""
    h = hashlib.md5("|".join(map(str, wat)).encode()).digest()
    a, b = (int.from_bytes(h[i:i + 4], "big") + 1 for i in (0, 4))
    return math.sqrt(-2 * math.log(a / 4294967298)) * math.cos(2 * math.pi * b / 4294967298)


def uit_cijfers(p):
    """Deel van aanval en verdediging dat direct uit de spelerscijfers volgt."""
    tsa = p["fga"] + .44 * p["fta"]
    x = {"extra": 2 * (p["fga"] - p["tpa"]) * p["p2"] + 3 * p["tpa"] * p["p3"] + p["fta"] * p["pv"] - D["lg_tsa"] * tsa,
         "gebruik": tsa + p["tov"], **{k: p[k] for k in ("ast", "tov", "orb", "drb", "stl", "blk", "tpa", "pf")}}
    return (.75 * sum(WEEG[k][0] * v for k, v in x.items()) + .28 * x["gebruik"], -.55 * sum(WEEG[k][1] * v for k, v in x.items()))


def is_manager(g, t):
    if t not in g["managers"]:
        raise Fout("Je bent geen manager van dit team.")
    if t in g["ontslag"]:
        raise Fout("Kies eerst een nieuw team.")
