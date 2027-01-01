"""Echte cijfers in een lopend spel.

Elke nacht rekent GitHub de spelerscijfers opnieuw uit (deel/live). ECHT is het laatste resultaat: per speler uit spelers.json,
in dezelfde volgorde, [team, minuten, aanval, verdediging, *cijfers]. Een spel volgt de verandering, niet het cijfer zelf: wat
een speler in jouw spel leerde, blijft van hem. Dat kan alleen zolang het spel in hetzelfde seizoen zit als de echte NBA.

Zolang de datum in het spel niet voorbij de laatste echte wedstrijddag ligt, volgt het spel ook de echte afwezigheid en trades,
op hun eigen datum. Daarna neemt de simulatie het over. Over het team van een manager beslist hij zelf.
"""
import datetime
from basis import D, RUW, TEAMS, Fout, cijfer, is_manager, liga, meld, start, waarde, zeven

ECHT = {}
VELD = ("off", "def", *RUW)
GRENS = {"p3": (.15, .5), "p2": (.35, .72), "pv": (.35, .97)}
START = 2026                                     # het seizoen waarin elk nieuw spel begint


def zet(d):
    """Neem nieuwe cijfers aan, als ze kloppen."""
    if isinstance(d, dict) and type(d.get("seizoen")) is int and isinstance(d.get("tot"), str) and len(d.get("p", [])) == len(D["spelers"]) \
            and all(x is None or (x[0] in TEAMS and len(x) == 2 + len(VELD) and all(isinstance(y, (int, float)) for y in x[1:])) for x in d["p"]):
        ECHT.clear()
        ECHT.update({k: v for k, v in d.items() if k not in ("af", "weg")})
        try:
            n, dag = len(D["spelers"]), datetime.date.fromisoformat
            dag(d["tot"])
            af = {D["spelers"][int(i)]["id"]: [(dag(a), b and dag(b)) for a, b in r] for i, r in d["af"].items() if 0 <= int(i) < n}
            weg = [(D["spelers"][i]["id"], a, b, x) for i, a, b, x in d["weg"] if 0 <= i < n and a in TEAMS and b in TEAMS and dag(x)]
            ECHT.update(af=af, weg=weg)
        except (KeyError, TypeError, ValueError, AttributeError):
            pass                                 # dan alleen de cijfers


def spelers():
    """De spelers waarmee een nieuw spel begint, met de nieuwste cijfers en teams."""
    if ECHT.get("seizoen") != START or ECHT["tot"] <= D["tot"]:
        return D["spelers"]
    eerst = {}                                   # een nieuw spel begint op de eerste speeldag, dus met de teams van toen
    for i, van, _, _ in ECHT.get("weg", ()):
        eerst.setdefault(i, van)
    return [s if x is None else {**s, "team": eerst.get(s["id"], x[0]), "mpg2": x[1], **dict(zip(VELD, x[2:]))} for s, x in zip(D["spelers"], ECHT["p"])]


def tot():
    return max(D["tot"], ECHT["tot"]) if ECHT.get("seizoen") == START else D["tot"]


def begin(g, rij):
    """rij: de spelers waarmee dit spel begon."""
    g["live"], g["echt"] = True, {"tot": tot(), "c": {s["id"]: [s[k] for k in VELD] for s in rij}, "vanaf": ""}
    _afwezig(g)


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


def datum(g):
    """De kalenderdag waarop de volgende speeldag valt. Zelfde rekensom als kalender() in app.js."""
    return start(g) + datetime.timedelta(days=int(g["dag"] * 174 / len(g["schema"]) + .5) if zeven(g) else g["dag"])


def volgt(g):
    """Is van deze dag bekend wat er in het echt gebeurde?"""
    return bool(g.get("live") and g.get("echt") and "af" in ECHT and g["fase"] == "seizoen" and ECHT["seizoen"] == g["jaar"] and datum(g).isoformat() <= ECHT["tot"])


def dag(g):
    """Voor elke speeldag: wie is er in het echt afwezig, en wie wisselde er van team?"""
    if volgt(g):
        _trades(g)
        _afwezig(g)


def _afwezig(g):
    if not volgt(g):
        return
    nu, tot, per = datum(g), datetime.date.fromisoformat(ECHT["tot"]), len(g["schema"]) / 174
    ziek, was = {}, set(g["echt"].get("ziek", ()))
    for t, r in g["selectie"].items():
        herstel = spel.hersteltijd(g, t)
        for i in r:
            for a, b in ECHT["af"].get(i, ()):
                # nog niet terug: reken op nog eens zo lang als hij al weg is, met een grens
                duur = (b - a).days + 1 if b else (tot - a).days + 1 + min(45, max(5, (tot - a).days))
                over = (a - nu).days + duur * herstel
                if a <= nu and over > 0:
                    ziek[i] = max(1, round(over * per))
    for i in was - set(ziek):
        g["blessure"].pop(i, None)
    for i, n in ziek.items():
        g["blessure"][i] = n
        if i not in was:
            t = next(t for t, r in g["selectie"].items() if i in r)
            if t in g["managers"] and n > 2:
                meld(g, f"{g['sp'][i]['naam']} is er in het echt niet bij en mist hier ongeveer {n} speeldagen.", "blessure", t)
            if n >= 10 and waarde(g["sp"][i]) > 4:
                liga(g, f"{g['sp'][i]['naam']} ({TEAMS[t]['naam']}) is ongeveer {n} speeldagen afwezig.", "stand", t)
    g["echt"]["ziek"] = list(ziek)


def _trades(g):
    e, nu = g["echt"], datum(g).isoformat()
    vanaf, gedaan = e.setdefault("vanaf", nu), e.setdefault("gedaan", [])
    # een paar dagen wachten: pas dan staat iedereen uit een trade op de lijst van zijn nieuwe team
    rijp = (datetime.date.fromisoformat(ECHT["tot"]) - datetime.timedelta(days=4)).isoformat()
    groep = []
    for x in ECHT["weg"]:
        for r in groep:
            if {r[0][1], r[0][2]} == {x[1], x[2]} and (datetime.date.fromisoformat(x[3]) - datetime.date.fromisoformat(r[0][3])).days <= 14:
                r.append(x)
                break
        else:
            groep.append([x])
    for r in groep:
        if not vanaf < r[0][3] <= min(nu, rijp):
            continue
        r = [x for x in r if f"{x[0]}-{x[2]}" not in gedaan]
        gedaan += [f"{x[0]}-{x[2]}" for x in r]
        if r:
            _trade(g, r)


def _trade(g, r):
    a, b = r[0][1:3]
    geef, krijg = [x[0] for x in r if x[1] == a], [x[0] for x in r if x[1] == b]
    namen = lambda s: ", ".join(g["sp"][i]["naam"] for i in s)
    # wie in dit spel ergens anders speelt, kan niet mee; dan gaat de hele trade niet door
    if not all(i in g["selectie"][a] for i in geef) or not all(i in g["selectie"][b] for i in krijg):
        return
    mijn = [t for t in (a, b) if t in g["managers"]]
    if not mijn:
        if krijg:
            spel._wissel(g, a, b, geef, krijg, [], [])
        else:
            for i in geef:
                spel._verplaats(g, i, a, b)
            if max(waarde(g["sp"][i]) for i in geef) > 0:
                liga(g, f"{namen(geef)} {'gaat' if len(geef) == 1 else 'gaan'} van de {TEAMS[a]['naam']} naar de {TEAMS[b]['naam']}.", "stand")
        for t in (a, b):
            jaren._op_maat(g, t)
            g["volgorde"][t] = spel.auto_volgorde(g, t)
        g.setdefault("geruild", []).extend(geef + krijg)
        return
    t, x = mijn[0], b if mijn[0] == a else a
    hun, mij = (krijg, geef) if t == a else (geef, krijg)
    if len(mijn) == 1 and hun and mij and not any(y["fout"] for y in spel.rekening(g, x, t, hun, mij)):
        g["teller"] = g.get("teller", 0) + 1
        g["voorstel"].append({"id": g["teller"], "van": x, "aan": t, "geef": hun, "krijg": mij, "pgeef": [], "pkrijg": [], "tot": g["dag"] + 14, "echt": True})
        meld(g, f"In het echt ruilt jouw team {namen(mij)} voor {namen(hun)} van de {TEAMS[x]['naam']}. Hier beslis jij: het voorstel staat bij Overzicht.", "voorstel", t)
        return
    for t in mijn:
        weg = geef if t == a else krijg
        if weg:
            meld(g, f"In het echt {'vertrekt' if len(weg) == 1 else 'vertrekken'} {namen(weg)} naar de {TEAMS[b if t == a else a]['naam']}. Hier {'blijft hij' if len(weg) == 1 else 'blijven ze'} bij jou.", "live", t)


def beeld(g):
    return {"aan": bool(g.get("live")), "tot": (g.get("echt") or {}).get("tot"), "nu": ECHT.get("tot"), "zelfde": ECHT.get("seizoen") == g["jaar"], "volgt": volgt(g)}


import jaren, spel                               # onderaan: spel gebruikt deze module zelf ook
