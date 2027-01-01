"""De mensen in je club: hoe tevreden je spelers zijn, en wie je trainers, scouts en medische staf leidt.

Alleen voor teams met een manager; computerteams rekenen met het gemiddelde. Geldt vanaf de spelregels van versie 8.
"""
import random
from basis import MINUTEN, Fout, acht, is_manager, meld, waarde
import plannen

BEGIN = 60                                       # zo tevreden begint iedereen
BOOS, WEG = 35, 25                               # onder BOOS krijg je bericht, onder WEG tekent hij niet bij
# rol: eigenschap: naam en wat je merkt als dit zijn sterke kant is; een zwakke kant werkt half zo hard de andere kant op
STAF = {"trainers": ("Hoofdtrainer", {"jeugd": ("Jong talent", "Spelers onder de 24 groeien sneller."), "systemen": ("Tactiek", "Je systemen slijten sneller in."),
                                      "ervaren": ("Ervaren spelers", "Oudere spelers gaan minder snel achteruit."), "sfeer": ("Sfeer", "Spelers zijn sneller tevreden.")}),
        "scouts": ("Hoofd scouting", {"draft": ("Draft", "Je leert draftspelers sneller kennen."), "vrij": ("Free agents", "Je leert free agents sneller kennen."),
                                      "teams": ("Andere teams", "Je leert spelers van andere teams sneller kennen.")}),
        "medisch": ("Hoofd medische staf", {"voorkomen": ("Blessures voorkomen", "Minder blessures."), "herstel": ("Revalidatie", "Blessures duren korter."),
                                            "fris": ("Belasting", "Spelers worden minder snel moe.")})}
VOOR = "Anna Bram Carla Dirk Elena Frank Greta Hugo Ines Joris Karin Lars Mila Nico Olga Paul Rosa Stef Tess Victor Wendy Yara Zeno Amir Bilal Dina Femi Keiko Luca Mateo Nadia Omar Priya Sofia Tomas".split()
ACHTER = "Arends Bakker Costa Dekker Engel Fischer Garcia Hofman Ibsen Jansen Keller Lindqvist Moreau Novak Okafor Petrov Quist Rossi Santos Tanaka Ueda Visser Weber Yilmaz Zeman Bergman Duarte Haddad Kovac Mensah".split()


def _sleutel(g):
    return g["jaar"] + (g["fase"] in ("draft", "zomer"))


def _maak(rng, rol):
    plus, min_ = rng.sample(list(STAF[rol][1]), 2)
    return {"naam": f"{rng.choice(VOOR)} {rng.choice(ACHTER)}", "plus": plus, "min": min_}


def staf(g, t):
    """De drie hoofden van dit team."""
    if t not in g.setdefault("mensen", {}):
        rng = random.Random(f"{g['zaad']}-{t}-staf")
        g["mensen"][t] = {rol: _maak(rng, rol) for rol in STAF}
    return g["mensen"][t]


def kandidaten(g, t):
    rng = random.Random(f"{g['zaad']}-{_sleutel(g)}-{t}-kandidaten")
    return {rol: [_maak(rng, rol) for _ in range(3)] for rol in STAF}


def mag_wisselen(g, t):
    return acht(g) and bool(g["staf_open"].get(t)) and g.get("staf_wissel", {}).get(t) != _sleutel(g)


def neem_aan(g, t, rol, n):
    is_manager(g, t)
    if not acht(g):
        raise Fout("Dit kan vanaf het volgende seizoen.")
    if rol not in STAF or type(n) is not int or not 0 <= n < 3:
        raise Fout("Die kandidaat is er niet.")
    if not g["staf_open"].get(t):
        raise Fout("Je staf verander je in de zomer of voor de eerste wedstrijd.")
    if not mag_wisselen(g, t):
        raise Fout("Je hebt dit jaar al iemand vervangen. Volgende zomer kan het weer.")
    nieuw, oud = kandidaten(g, t)[rol][n], staf(g, t)[rol]
    g["mensen"][t][rol] = nieuw
    g.setdefault("staf_wissel", {})[t] = _sleutel(g)
    meld(g, f"{nieuw['naam']} volgt {oud['naam']} op als {STAF[rol][0][0].lower() + STAF[rol][0][1:]}.", "staf", t)


def hulp(g, t, rol, kant):
    """1 als dit de sterke kant van het hoofd is, -0,5 als het zijn zwakke kant is, anders 0."""
    if t not in g["managers"] or not acht(g):
        return 0
    h = staf(g, t)[rol]
    return 1 if h["plus"] == kant else -.5 if h["min"] == kant else 0


# ---- tevredenheid ----
def sfeer(g, t, i):
    return g.get("sfeer", {}).get(t, {}).get(i, BEGIN)


def _doel(g, t):
    """Waar de tevredenheid van elke speler naartoe beweegt, en wat hem het meest dwarszit."""
    rij, fit = sorted(g["selectie"][t], key=lambda i: -waarde(g["sp"][i])), [i for i in g["volgorde"][t] if not g["blessure"].get(i)]
    schema, s = plannen.SCHEMA[g["plan"][t]["rotatie"]], g["stand"][t]
    n, uit = s["w"] + s["v"], {}
    for k, i in enumerate(rij):
        hoort = MINUTEN[k] if k < len(MINUTEN) else 0
        krijgt = schema[fit.index(i)] if i in fit and fit.index(i) < len(schema) else 0
        ster = waarde(g["sp"][i]) > 4
        spel = 0 if g["blessure"].get(i) else max(-45 if hoort > 15 else -12, min(5, 2.4 * (krijgt - .8 * hoort)))
        winst = (s["w"] / n - .5) * (80 if ster else 45) if n >= 10 else 0
        x = BEGIN + spel + winst + (6 if i in g["doelen"].get(t, {}) else 0) + 8 * hulp(g, t, "trainers", "sfeer")
        uit[i] = max(0, min(100, x)), "wil meer spelen" if spel < -8 and spel <= winst else "wil vaker winnen" if winst < -6 else ""
    return uit


def week(g):
    if not acht(g):
        return
    for t in g["managers"]:
        oud = g.setdefault("sfeer", {}).get(t, {})
        nu = g["sfeer"][t] = {}
        for i, (doel, reden) in _doel(g, t).items():
            x = oud.get(i, BEGIN)
            nu[i] = round(x + .17 * (doel - x), 1)
            if nu[i] < BOOS <= x and waarde(g["sp"][i]) > -3:
                meld(g, f"{g['sp'][i]['naam']} is ontevreden: hij {reden or 'wil weg'}. Zakt hij onder de {WEG}, dan tekent hij niet bij.", "sfeer", t)


def seizoen(g):
    """Een nieuw seizoen: iedereen begint halverwege opnieuw."""
    for t in list(g.get("sfeer", {})):
        if t not in g["managers"]:
            del g["sfeer"][t]
        else:
            g["sfeer"][t] = {i: round(BEGIN + .5 * (x - BEGIN), 1) for i, x in g["sfeer"][t].items() if i in g["selectie"][t]}


def beeld(g, t):
    if not acht(g):
        return {"sfeer": {}, "mensen": None}
    d = _doel(g, t)
    return {"sfeer": {i: [round(sfeer(g, t, i)), d[i][1]] for i in g["selectie"][t]} | {i: [round(sfeer(g, t, i)), ""] for i in g["aflopend"].get(t, {})},
            "mensen": {"staf": staf(g, t), "kandidaten": kandidaten(g, t) if mag_wisselen(g, t) else None}}


def groei(g, t, lt):
    """Factor op de groei en op de achteruitgang: (jong, oud). Wordt per speler nog met zijn tevredenheid vermenigvuldigd."""
    return 1 + .1 * hulp(g, t, "trainers", "jeugd") if lt < 24 else 1, 1 - .2 * hulp(g, t, "trainers", "ervaren")


def tevreden(g, t, i, kracht):
    return 1 + kracht * (sfeer(g, t, i) - BEGIN) / 40 if acht(g) and t in g["managers"] else 1
