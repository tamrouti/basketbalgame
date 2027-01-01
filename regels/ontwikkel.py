"""Spelers beter maken: groei en veroudering, training, routines en scouten.

Zichtbaar is wat in het echt ook zichtbaar is: cijfers, leeftijd, lengte. Onzeker zijn twee dingen:
hoe ver een speler nog groeit en hoe goed een systeem hem ligt. Scouten maakt dat duidelijker.
"""
import random
from basis import LG, RUW, TEAMS, Fout, cijfer, is_manager, leeftijd, meld, ruis, uit_cijfers, waarde, zeven
import bestuur, mensen
from plannen import AANVAL, VERD, aanleg, SAMENSPEL

DOELEN = {"alles": "Alles een beetje", "schot": "Schot", "afmaken": "Afmaken onder de ring", "passen": "Passen en balbehandeling",
          "rebound": "Rebounden", "verdediging": "Verdedigen"}
TRAINING = {"aanval": ("Aanval inslijpen", "Je aanvalssystemen groeien sneller."), "verd": ("Verdediging inslijpen", "Je verdedigingssystemen groeien sneller."),
            "individu": ("Individueel trainen", "Alle spelers worden sneller beter, jonge spelers het meest."),
            "conditie": ("Conditie en herstel", "Minder blessures en oudere spelers gaan minder snel achteruit.")}
ROUTINES = {"schieten": ("Schietroutine", "Elke dag honderd raak voor je naar huis gaat. Beter van afstand en aan de lijn."),
            "video": ("Videoanalyse", "Je staf haalt meer uit de keuze tussen je systemen, en systemen slijten er sneller in."),
            "herstel": ("Slaap en herstel", "Minder blessures, spelers blijven langer goed."),
            "jeugd": ("Extra uur met de jeugd", "Spelers onder de 24 groeien sneller."),
            "verdedigen": ("Verdedigend voetenwerk", "De hele ploeg verdedigt iets beter."),
            "kracht": ("Krachttraining", "Meer rebounds aan beide kanten.")}
STAF = {"trainers": ("Trainers", "Spelers groeien sneller en je kunt meer spelers persoonlijk begeleiden."),
        "scouts": ("Scouts", "Een scoutopdracht per punt."), "medisch": ("Medische staf", "Minder en kortere blessures.")}
STAP = {"schot": {"p3": ("+", .010), "pv": ("+", .010), "tpa": ("*", 1.05)}, "afmaken": {"p2": ("+", .012), "fta": ("*", 1.05), "fga": ("*", 1.015)},
        "passen": {"ast": ("*", 1.07), "tov": ("*", .97)}, "rebound": {"orb": ("*", 1.05), "drb": ("*", 1.05)},
        "verdediging": {"def": ("+", .5), "stl": ("*", 1.03), "blk": ("*", 1.03)}}
GRENS = {"p3": (.2, .45), "p2": (.4, .67), "pv": (.45, .94), "fga": (4, 27), "fta": (.4, 11), "ast": (.5, 13), "tov": (.5, 5), "orb": (.2, 6), "drb": (1.5, 13), "stl": (.3, 2.6), "blk": (.05, 4)}
_J = {18: 2.2, 19: 1.9, 20: 1.6, 21: 1.3, 22: 1.0, 23: .75, 24: .5, 25: .3, 26: .12, 27: 0, 28: -.12, 29: -.3, 30: -.5, 31: -.7, 32: -.9, 33: -1.1, 34: -1.35}


def _zet(p, stap, n):
    voor = uit_cijfers(p)
    for k, (soort, x) in STAP[stap].items():
        p[k] = p[k] + x * n if soort == "+" else p[k] * x ** n
        if k in GRENS:
            p[k] = min(GRENS[k][1], max(GRENS[k][0], p[k]))
    p["tpa"] = min(p["tpa"], p["fga"] * .95)
    na = uit_cijfers(p)
    p["off"] += na[0] - voor[0]
    p["def"] += na[1] - voor[1]


def groei(p, delta, doel="alles", rng=random):
    """Maak een speler delta punten beter of slechter, verdeeld over zijn vaardigheden."""
    eind = waarde(p) + delta
    w = {k: rng.uniform(.5, 1.5) * (3 if k == doel else 1) for k in STAP}
    for k in w:
        q = dict(p)
        _zet(q, k, 1)
        winst = waarde(q) - waarde(p)
        if winst > .08:
            _zet(p, k, max(-3, min(3, delta * w[k] / sum(w.values()) / winst)))
    rest = eind - waarde(p)
    p["def"] += rest * .4
    q = dict(p)
    _zet(q, "afmaken", 1)
    winst = max(.1, waarde(q) - waarde(p))
    _zet(p, "afmaken", max(-4, min(4, rest * .6 / winst)))


def jaargroei(lt, tal, v):
    """Verwachte groei in een jaar. Wie al heel goed is, heeft minder ruimte."""
    a = min(45, max(18, int(lt)))
    x = _J.get(a, -1.7)
    x += (_J.get(a + 1, -1.7) - x) * (lt - int(lt))
    if x > 0:
        x *= max(.15, 1 + .45 * tal) * max(.15, 1 - max(0, v - 2) / 13)
    return x


def piek(g, p):
    v, lt = waarde(p), leeftijd(g, p)
    while lt < 27:
        # gemeten met toets_beloften.py: niet iedereen krijgt de minuten om alles eruit te halen
        v += .68 * jaargroei(lt, p["tal"], v)
        lt += 1
    return v


def _factor(g, t, p, lt):
    """Hoe goed ontwikkelt een speler zich bij dit team?"""
    if not t:
        return .8, 1.1
    tr, st, ro = g["training"][t], g["staf"][t], g["routine"][t]
    s = g["stat"].get(p["id"])
    mpg = s["min"] / s["w"] * min(1, s["w"] / 30) if s else 0
    op = (.75 + mpg / 60) * (1 + .09 * (tr["individu"] - 2.5)) * (1 + .07 * (st["trainers"] - 3))
    if lt < 24:
        op *= 1 + .35 * ro.get("jeugd", 0) / 100
    neer = (1 - .06 * (tr["conditie"] - 2.5)) * (1 - .25 * ro.get("herstel", 0) / 100)
    jong, oud = mensen.groei(g, t, lt)
    return op * jong * mensen.tevreden(g, t, p["id"], .1), neer * oud


def ronde(g, deel, rng):
    """Een ontwikkelronde: deel van een jaargroei voor iedereen."""
    waar = {i: t for t, r in g["selectie"].items() for i in r}
    bericht = {t: [] for t in g["managers"]}
    for i, p in g["sp"].items():
        t, lt = waar.get(i), leeftijd(g, p)
        op, neer = _factor(g, t, p, lt)
        x = jaargroei(lt, p["tal"], waarde(p))
        x *= op if x > 0 else neer
        doel = g["doelen"].get(t, {}).get(i) if t else None
        if doel:
            x += .42 * (1 + .1 * (g["staf"][t]["trainers"] - 3)) * max(.25, min(1, (33 - lt) / 9))
        x = x * deel + rng.gauss(0, (.75 if lt < 25 else .55) * deel ** .5)
        voor = cijfer(waarde(p))
        groei(p, x, doel or "alles", rng)
        if t in bericht:
            bericht[t].append((cijfer(waarde(p)) - voor, p["naam"]))
    for t, r in bericht.items():
        op = [f"{n} (+{d})" for d, n in sorted(r, reverse=True) if d > 0][:4]
        neer = [f"{n} ({d})" for d, n in sorted(r) if d < 0][:3]
        meld(g, "Ontwikkeling. " + ("Beter: " + ", ".join(op) + ". " if op else "Niemand duidelijk beter. ") + ("Minder: " + ", ".join(neer) + "." if neer else ""), "training", t)


def op_niveau(g):
    """Houd de competitie gemiddeld gelijk aan de echte NBA; anders wordt iedereen langzaam beter of slechter."""
    for k in RUW + ("def", "off"):
        som = n = 0
        for t in TEAMS:
            for i, m in zip(g["volgorde"][t][:10], (35, 34, 32, 31, 29, 23, 20, 17, 12, 7)):
                som += g["sp"][i][k] * m
                n += m
        nu, moet = som / n, g["ijk"][k]
        for p in g["sp"].values():
            p[k] = p[k] + moet - nu if k in ("off", "def", "p2", "p3", "pv") else p[k] * moet / nu
            if k == "tpa":
                p[k] = min(p[k], p["fga"] * .95)


def ijk(g):
    uit = {}
    for k in RUW + ("def", "off"):
        r = [(g["sp"][i][k], m) for t in TEAMS for i, m in zip(g["volgorde"][t][:10], (35, 34, 32, 31, 29, 23, 20, 17, 12, 7))]
        uit[k] = sum(x * m for x, m in r) / sum(m for _, m in r)
    return uit


INGESLEPEN = (40, 60, 80)                       # hoever een systeem komt met 0, 1 of 2 trainingspunten; met 3 of meer is er geen grens


def week(g):
    """Elke zeven dagen: systemen slijten in, routines groeien, scouts leren bij."""
    for t in TEAMS:
        k, pl, tr, ro = g["kennis"][t], g["plan"][t], g["training"][t], g["routine"][t]
        for groep, namen in (("aanval", AANVAL), ("verd", VERD)):
            for n in namen:
                f = k.get(n, 10)
                if n in pl[groep]:
                    x = (1 + .75 * tr[groep]) * (1 + .25 * ro.get("video", 0) / 100) / len(pl[groep]) ** .7 * SAMENSPEL[pl["rotatie"]] * (1 + .2 * mensen.hulp(g, t, "trainers", "systemen"))
                    top = INGESLEPEN[tr[groep]] if zeven(g) and t in g["managers"] and tr[groep] < 3 else 100
                    k[n] = round(min(top, f + x * (1 - f / 108)) if f <= top else max(top, f - 2.5), 2)
                else:
                    k[n] = round(max(10, f - .5), 2)
        for r in list(ro):
            if r in g["gewoonte"][t]:
                ro[r] = round(min(100, ro[r] + 2.3), 1)
            else:
                ro[r] = round(ro[r] - 6, 1)
                if ro[r] <= 0:
                    del ro[r]
    for t in g["managers"]:
        for i in g["selectie"][t]:                 # wie bij je traint, leer je vanzelf kennen
            _leer(g, t, i, .05)
        for taak in g["scouts"][t][:bestuur.scouts(g, t)]:
            wie = list(g["lichting"]) if taak == "draft" else g["vrij"] if taak == "vrij" else g["selectie"].get(taak, [])
            wie = sorted(wie, key=lambda i: -waarde(g["sp"].get(i) or g["lichting"][i]))[:40]
            for i in wie:
                _leer(g, t, i, (.16 if taak == "draft" else .3 if taak in TEAMS else .12) * (1 + .4 * mensen.hulp(g, t, "scouts", taak if taak in ("draft", "vrij") else "teams")))


def bekend(g, t, i):
    """Hoe goed kent team t deze speler? 0 = alleen de cijfers, 1 = alles."""
    k = g["bekend"].setdefault(t, {}).get(i)
    if k is None:
        k = .5 if i in g["selectie"][t] else .08 if i in g["lichting"] else .25
    return k


def _leer(g, t, i, x):
    k = bekend(g, t, i)
    g["bekend"][t][i] = round(k + (1 - k) * x, 3)


def schatting(g, t, i, soort, echt, breed, rest=0):
    """Een marge rond de waarheid, met een vaste vergissing die kleiner wordt naarmate je meer weet."""
    o = 1 - bekend(g, t, i)
    m = echt + ruis(g["zaad"], t, i, soort) * breed * .55 * o
    return m - breed * o - rest, m + breed * o + rest    # rest: wat niemand vooraf kan weten


def label(lo, hi):
    if hi - lo > 1.9:
        return "onbekend"
    m = (lo + hi) / 2
    return "ligt hem goed" if m > .55 else "ligt hem niet" if m < -.55 else "gewoon"


def aanleg_beeld(g, t, i):
    return {n: label(*schatting(g, t, i, n, aanleg(g, i, n), 1.3)) for n in (*AANVAL, *VERD)}


def zet(g, t, training=None, routines=None, doelen=None, scouts=None, staf=None):
    is_manager(g, t)
    if training is not None:
        if set(training) != set(TRAINING) or any(type(x) is not int or not 0 <= x <= 6 for x in training.values()) or sum(training.values()) != 10:
            raise Fout("Verdeel precies tien punten, hooguit zes per onderdeel.")
        g["training"][t] = training
    if routines is not None:
        if len(set(routines)) != len(routines) or len(routines) > 2 or any(r not in ROUTINES for r in routines):
            raise Fout("Kies hooguit twee routines.")
        g["gewoonte"][t] = routines
        for r in routines:
            g["routine"][t].setdefault(r, 0)
    if doelen is not None:
        if len(doelen) > g["staf"][t]["trainers"] or any(i not in g["selectie"][t] or d not in DOELEN for i, d in doelen.items()):
            raise Fout(f"Je trainers kunnen {g['staf'][t]['trainers']} spelers persoonlijk begeleiden.")
        g["doelen"][t] = doelen
    if scouts is not None:
        if len(scouts) > bestuur.scouts(g, t) or any(x not in ("draft", "vrij") and x not in TEAMS for x in scouts):
            raise Fout("Zoveel scouts heb je niet.")
        g["scouts"][t] = scouts
    if staf is not None:
        if not g["staf_open"].get(t):
            raise Fout("Je staf verander je in de zomer.")
        if set(staf) != set(STAF) or any(type(x) is not int or not 1 <= x <= 5 for x in staf.values()) or sum(staf.values()) > bestuur.stafpunten(g, t):
            raise Fout(f"Verdeel {bestuur.stafpunten(g, t)} punten, een tot vijf per onderdeel.")
        g["staf"][t] = staf
        g["scouts"][t] = g["scouts"][t][:bestuur.scouts(g, t)]
        g["doelen"][t] = dict(list(g["doelen"][t].items())[:staf["trainers"]])
