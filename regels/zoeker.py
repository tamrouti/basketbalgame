"""Ruilen vanuit een behoefte: welke speler of positie wil je verbeteren, wie kan dat, en wat kost hij?"""
from itertools import combinations
import jaren, ontwikkel, spel
from basis import MAXIMAAL, MINIMAAL, TEAMS, Fout, cijfer, is_manager, leeftijd, posities as kan_op, waarde

BASIS = {"G": 2, "F": 2, "C": 1}
LET_OP = {"cijfer": "Gewoon een betere speler", "schot": "Schot van afstand", "scoren": "Scoren", "passen": "Passen", "verdedigen": "Verdedigen",
          "rebound": "Rebounden", "talent": "Jong talent", "plan": "Past bij mijn speelplan"}


def _maat(g, t, let_op):
    """Geeft een functie: hoe goed is speler i in wat je zoekt?"""
    midden = lambda x: (x[0] + x[1]) / 2
    e = lambda i: spel.eigenschappen(g, g["sp"][i])
    if let_op == "plan":
        n = [g["plan"][t]["aanval"][0], g["plan"][t]["verd"][0]]
        # wat je scouts denken; hoe minder ze weten, hoe vaker ze zich vergissen
        return lambda i: round(sum(midden(ontwikkel.schatting(g, t, i, x, ontwikkel.aanleg(g, i, x), 1.3)) for x in n), 1)
    return {"cijfer": lambda i: cijfer(waarde(g["sp"][i])), "schot": lambda i: e(i)["Driepunter"], "scoren": lambda i: e(i)["Scoren"], "passen": lambda i: e(i)["Passen"],
            "verdedigen": lambda i: e(i)["Verdedigen"], "rebound": lambda i: round((e(i)["Aanvallende rebound"] + e(i)["Verdedigende rebound"]) / 2),
            "talent": lambda i: round(sum(spel._speler_beeld(g, t, i, g["sp"][i]).get("kan", [0, 0])) / 2)}[let_op]


def posities(g, t):
    """Hoe sterk zijn je basisspelers per positie, vergeleken met de andere teams?"""
    uit = {}
    for pos, n in BASIS.items():
        s = {}
        for x in TEAMS:
            r = sorted((waarde(g["sp"][i]) for i in g["selectie"][x] if pos in kan_op(g["sp"][i])), reverse=True)[:n]
            s[x] = sum(r + [-6] * (n - len(r))) / n
        uit[pos] = 1 + sum(v > s[t] for v in s.values())
    return uit


def voorstel(g, t, doel, weg=None, verw=None, reden=None):
    """Het goedkoopste pakket waar het andere team ja op zegt; weg = de speler die je wilt vervangen. In de lijst reden komt waarom het niet lukt."""
    past = False
    verw = verw or jaren.verwacht(g)
    ander = next((x for x in TEAMS if doel in g["selectie"][x]), None)
    if not ander or ander in g["managers"]:
        raise Fout("Die speler zit niet bij een ander team.")
    sp, seizoen = g["sp"], g["fase"] == "seizoen"
    top, koers = MAXIMAAL if seizoen else 18, spel.stand_van(g, ander, verw)
    mijn, hun = g["selectie"][t], g["selectie"][ander]
    loon, vol = lambda r: sum(sp[i]["loon"] for i in r), {x: jaren.loonsom(g, x) for x in (t, ander)}

    def mag(x, uit, erin):
        return erin <= spel.mag_erin(g, vol[x], uit, x) + 1e-6
    eigen = [x for x in g["picks"] if x[3] == t]
    mij = {i: spel.ruilwaarde(g, i, "midden") for i in (*mijn, *hun)}
    # je geeft geen speler die nu beter is dan wie je krijgt, behalve degene die je zelf aanwijst
    kan = [i for i in mijn if i == weg or waarde(sp[i]) < waarde(sp[doel])]
    rest = sorted((i for i in hun if i != doel), key=lambda i: waarde(sp[i]))[:4]
    beste = None
    for n in range(4):
        for m in range(3):                                    # soms moet er een bankspeler mee terug om de aantallen te laten kloppen
            if not (MINIMAAL if seizoen else 0) <= len(mijn) - n + 1 + m <= top or not (MINIMAAL if seizoen else 0) <= len(hun) + n - 1 - m <= top:
                continue
            for terug in combinations(rest, m):
                krijg = [doel, *terug]
                w, pw = spel.taxatie(g, ander, krijg, koers, verw)
                erin, prijs = loon(krijg), [w(i, True) for i in krijg]
                bod = {i: w(i, False) for i in kan}
                keuzes = sorted((sum(spel.pickwaarde(g, x, verw) for x in c), sum(map(pw, c)), max(map(pw, c), default=0), c) for k in range(3) for c in combinations(eigen, k))
                veel = max(k[1] for k in keuzes)
                for geef in combinations(kan, n):
                    uit = loon(geef)
                    if not mag(t, uit, erin) or not mag(ander, erin, uit):
                        continue
                    past = True
                    kost = sum(mij[i] for i in geef) - sum(mij[i] for i in terug)
                    if weg and weg not in geef:
                        kost += 12                            # liefst gaat de speler weg die je wilt vervangen
                    if beste and kost >= beste[0]:
                        continue
                    b, top1 = sum(bod[i] for i in geef), max((bod[i] for i in geef), default=0)
                    if b + veel < sum(prijs):       # zelfs met de duurste draftkeuzes te weinig
                        continue
                    b += spel.PIJN[koers] * min(0, spel.zeges_erbij(g, ander, krijg, geef))
                    for duur, waard, hoog, c in keuzes:
                        if beste and kost + duur >= beste[0]:
                            break
                        if (geef or c) and b + waard >= spel.vraagprijs(prijs, 0, max(top1, hoog)):
                            beste = kost + duur, geef, krijg, c
                            break
    if not beste:
        if reden is not None:
            reden.append("bod" if past else "salaris")
        return None
    _, geef, krijg, c = beste
    b = {"ander": ander, "geef": list(geef), "krijg": krijg, "pgeef": [f"{j}-{r}-{van}" for j, r, van, _ in c], "pkrijg": []}
    if not spel.beoordeel_ruil(g, t, *b.values())[0]:
        return None
    return {**b, "zeges": round(spel.zeges_erbij(g, t, geef, krijg), 1)}


def zoek(g, t, weg=None, pos=None, let_op="cijfer", doel=None):
    is_manager(g, t)
    if g["fase"] in ("playoffs", "klaar") or (g["fase"] == "seizoen" and g["dag"] > spel.DEADLINE):
        raise Fout("De trade deadline is voorbij. In de zomer kan het weer.")
    sp, verw = g["sp"], jaren.verwacht(g)
    if doel:
        waarom = []
        v = voorstel(g, t, doel, None, verw, waarom)
        return {"rij": [{"id": doel, "maat": None, "bod": v, "reden": (waarom or [None])[0]}], "maat": None}
    if weg:
        if weg not in g["selectie"][t]:
            raise Fout("Die speler zit niet meer in je team.")
        pos = sp[weg]["pos"]
    if pos not in BASIS or let_op not in LET_OP:
        raise Fout("Kies een speler of een positie.")
    maat = _maat(g, t, let_op)
    if not weg:                                               # een positie verbeteren: je zwakste basisspeler daar is de lat
        r = sorted((i for i in g["selectie"][t] if pos in kan_op(sp[i])), key=lambda i: -waarde(sp[i]))[:BASIS[pos]]
        weg = r[-1] if len(r) == BASIS[pos] else None
    lat, basis = (maat(weg), waarde(sp[weg])) if weg else (-99, -99)
    # zoek je een eigenschap, dan mag hij als geheel iets minder zijn; een talent hoeft er nu nog niet te staan
    ruimte = {"cijfer": 0, "talent": 6}.get(let_op, .8)
    rij = [i for x in TEAMS if x not in g["managers"] for i in g["selectie"][x] if pos in kan_op(sp[i]) and waarde(sp[i]) > basis - ruimte
           and g["blessure"].get(i, 0) <= 20 and (leeftijd(g, sp[i]) < 24 if let_op == "talent" else True)]
    m = {i: maat(i) for i in rij}
    rij = sorted((i for i in rij if m[i] > lat), key=lambda i: (-m[i], -waarde(sp[i])))
    # sterren staan bovenaan maar zijn vaak onbetaalbaar: kijk door tot er genoeg haalbare namen zijn
    ja, nee = [], []
    for i in rij[:60]:
        waarom = []
        v = voorstel(g, t, i, weg, verw, waarom)
        (ja if v else nee).append({"id": i, "maat": m[i], "bod": v, "reden": (waarom or [None])[0]})
        if len(ja) == 12:
            break
    return {"weg": weg, "lat": lat if weg else None, "maat": let_op, "rij": ja, "nee": nee[:6]}
