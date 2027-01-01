"""Echte cijfers in een lopend spel.

Elke nacht rekent GitHub de spelerscijfers opnieuw uit (deel/live). ECHT is het laatste resultaat: per speler uit spelers.json,
in dezelfde volgorde, [team, minuten, aanval, verdediging, *cijfers]. Een spel volgt de verandering, niet het cijfer zelf: wat
een speler in jouw spel leerde, blijft van hem. Dat kan alleen zolang het spel in hetzelfde seizoen zit als de echte NBA.
"""
import datetime
from basis import D, RUW, TEAMS, Fout, cijfer, is_manager, liga, meld, waarde

ECHT = {}
VELD = ("off", "def", *RUW)
GRENS = {"p3": (.15, .5), "p2": (.35, .72), "pv": (.35, .97)}
START = 2026                                     # het seizoen waarin elk nieuw spel begint


def zet(d):
    """Neem nieuwe cijfers aan, als ze kloppen."""
    if isinstance(d, dict) and type(d.get("seizoen")) is int and isinstance(d.get("tot"), str) and len(d.get("p", [])) == len(D["spelers"]) \
            and all(x is None or (x[0] in TEAMS and len(x) == 2 + len(VELD) and all(isinstance(y, (int, float)) for y in x[1:])) for x in d["p"]):
        ECHT.clear()
        ECHT.update(d)


def spelers():
    """De spelers waarmee een nieuw spel begint, met de nieuwste cijfers en teams."""
    if ECHT.get("seizoen") != START or ECHT["tot"] <= D["tot"]:
        return D["spelers"]
    return [s if x is None else {**s, "team": x[0], "mpg2": x[1], **dict(zip(VELD, x[2:]))} for s, x in zip(D["spelers"], ECHT["p"])]


def tot():
    return max(D["tot"], ECHT["tot"]) if ECHT.get("seizoen") == START else D["tot"]


def begin(g, rij):
    """rij: de spelers waarmee dit spel begon."""
    g["live"], g["echt"] = True, {"tot": tot(), "c": {s["id"]: [s[k] for k in VELD] for s in rij}}


def schakel(g, t, aan):
    is_manager(g, t)
    if g["managers"][t].get("nr", 0) != 0:
        raise Fout("Alleen de maker kan dit veranderen.")
    g["live"] = bool(aan)
    g["echt"] = None                             # opnieuw beginnen te meten; anders komt alles van de tussentijd in een keer
    if aan:
        _nul(g)


def _nul(g):
    """Vanaf nu meten. Er verandert nog niets."""
    if ECHT.get("seizoen") == g["jaar"]:
        g["echt"] = {"tot": ECHT["tot"], "c": {s["id"]: x[2:] for s, x in zip(D["spelers"], ECHT["p"]) if x and s["id"] in g["sp"]}}


def bij(g):
    """Net voor er gespeeld wordt: zijn er nieuwe echte cijfers?"""
    if not g.get("live") or g["fase"] != "seizoen" or ECHT.get("seizoen") != g["jaar"]:
        return
    e = g.get("echt")
    if not e:
        return _nul(g)
    if ECHT["tot"] <= e["tot"]:
        return
    anders = {}
    for s, x in zip(D["spelers"], ECHT["p"]):
        i = s["id"]
        if not x or i not in g["sp"]:
            continue
        p, oud = g["sp"][i], e["c"].get(i)
        e["c"][i] = x[2:]
        if not oud:
            continue
        voor = cijfer(waarde(p))
        for k, a, b in zip(VELD, oud, x[2:]):
            n = p[k] + b - a
            if k not in ("off", "def"):
                n = min(GRENS[k][1], max(GRENS[k][0], n)) if k in GRENS else max(.01, n)
            p[k] = round(n, 4)
        p["tpa"] = min(p["tpa"], p["fga"] * .97)
        anders[i] = cijfer(waarde(p)) - voor
    e["tot"] = ECHT["tot"]
    dag = datetime.date.fromisoformat(ECHT["tot"])
    dag = f"{dag.day} {('jan', 'feb', 'mrt', 'apr', 'mei', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec')[dag.month - 1]}"
    zin = lambda r: ", ".join(f"{g['sp'][i]['naam']} ({anders[i]:+d})" for i in r)
    for t in g["managers"]:
        r = sorted((i for i in g["selectie"][t] if anders.get(i)), key=lambda i: -anders[i])
        meld(g, f"Echte cijfers tot en met {dag} verwerkt. " + (f"Bij jou: {zin(r[:5])}." if r else "Bij jou verandert er niets."), "live", t)
    top = sorted((i for i in anders if abs(anders[i]) >= 2 and waarde(g["sp"][i]) > 1 and i not in g["vrij"]), key=lambda i: -abs(anders[i]))[:3]
    if top:
        liga(g, f"In het echt opvallend: {zin(top)}.", "live")


def beeld(g):
    return {"aan": bool(g.get("live")), "tot": (g.get("echt") or {}).get("tot"), "nu": ECHT.get("tot"), "zelfde": ECHT.get("seizoen") == g["jaar"]}
