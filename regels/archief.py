"""De geschiedenis van een competitie: records, prijzen en de eregalerij."""
from basis import TEAMS, liga, waarde

RECORDS = {"punten": "Meeste punten in een wedstrijd", "rebounds": "Meeste rebounds in een wedstrijd", "assists": "Meeste assists in een wedstrijd",
           "ploeg": "Meeste punten van een team", "reeks": "Langste winstreeks", "zeges": "Meeste zeges in een seizoen", "gemiddeld": "Hoogste puntengemiddelde in een seizoen"}
EER = 30                                         # zoveel punten boven 76, over al zijn seizoenen, is goed voor de eregalerij


def _a(g):
    return g.setdefault("archief", {"records": {}, "eer": [], "sinds": [g["jaar"], g["dag"]]})


def _record(g, soort, x, wie, team, nieuws=True):
    r = _a(g)["records"]
    if x > r.get(soort, {"x": 0})["x"]:
        eerste = soort not in r
        r[soort] = {"x": x, "wie": wie, "team": team, "jaar": g["jaar"]}
        if nieuws and not eerste and g["dag"] > 40:
            liga(g, f"Record: {wie or 'de ' + TEAMS[team]['naam']}, {RECORDS[soort][0].lower() + RECORDS[soort][1:]} ({x}).", "record", team)


def wedstrijd(g, ploegen):
    """ploegen: (team, punten, {speler: cijfers})."""
    for t, pt, stat in ploegen:
        _record(g, "ploeg", pt, None, t, False)
        for i, s in stat.items():
            if s["min"] > 0:
                for soort, x in (("punten", s["pts"]), ("rebounds", s["orb"] + s["drb"]), ("assists", s["ast"])):
                    _record(g, soort, x, g["sp"][i]["naam"], t, soort == "punten")
        _record(g, "reeks", g["stand"][t]["reeks"], None, t, False)


def prijzen(g, kandidaat, waar, mvp):
    """Na de finale, als het seizoen al is bijgeschreven. Geeft de prijzen voor de lijst met kampioenen."""
    sp, st = g["sp"], g["stat"]
    naam = lambda i: [sp[i]["naam"], waar[i]] if i else None
    per = lambda i, k: st[i][k] / st[i]["w"]
    for t in TEAMS:
        _record(g, "zeges", g["stand"][t]["w"], None, t)
    top = max(kandidaat, key=lambda i: per(i, "pts"))
    _record(g, "gemiddeld", round(per(top, "pts"), 1), sp[top]["naam"], waar[top])
    nieuw = [i for i, s in st.items() if waar.get(i) and sp[i].get("herkomst") and sp[i]["herkomst"][0] == g["jaar"] and s["w"] > 30]
    sprong = lambda i: sp[i]["loop"][-1][-1] - sp[i]["loop"][-2][-1]
    beter = [i for i in kandidaat if len(sp[i]["loop"]) > 1 and sprong(i) > 1]
    sp[mvp]["mvp"] = sp[mvp].get("mvp", 0) + 1
    return {"scorer": [*naam(top), round(per(top, "pts"), 1)], "verdediger": naam(max(kandidaat, key=lambda i: sp[i]["def"] + .4 * per(i, "stl") + .4 * per(i, "blk"))),
            "talent": naam(max(nieuw, key=lambda i: waarde(sp[i]) + .15 * per(i, "pts"), default=None)), "sprong": [*naam(max(beter, key=sprong)), max(map(sprong, beter))] if beter else None}


def afscheid(g, p):
    """Een speler stopt. Was hij groot in deze competitie?"""
    punten = sum(max(0, x[-1] - 76) for x in p["loop"] if x[2] >= 40)
    if punten < EER and not p.get("mvp"):
        return
    _a(g)["eer"].append({"naam": p["naam"], "jaar": g["jaar"], "seizoenen": len(p["loop"]), "top": max(x[-1] for x in p["loop"]), "mvp": p.get("mvp", 0),
                         "punten": max(x[4] for x in p["loop"]), "teams": list(dict.fromkeys(x[1] for x in p["loop"] if x[1]))})
    liga(g, f"{p['naam']} stopt en krijgt een plek in de eregalerij.", "record")


def beeld(g):
    return _a(g)
