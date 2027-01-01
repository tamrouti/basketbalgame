#!/usr/bin/env python3
"""Maakt echt.json: de nieuwste echte cijfers voor een lopend spel. Draait elke nacht op GitHub (.github/workflows/live.yml).

Bron: SportsDataverse (sportsdataverse.org), CC BY 4.0. In het resultaat staan geen namen, alleen cijfers in de volgorde van volgorde.json.
"""
import datetime, json, os, sys, tempfile, urllib.error, urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.dirname(HIER), os.path.dirname(os.path.dirname(HIER))]
import maak_spelers

URL = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_player_boxscores/player_box_{}.csv"
VELD = ("off", "def", "fga", "tpa", "fta", "orb", "drb", "ast", "stl", "blk", "tov", "pf", "p2", "p3", "pv")


def main(uit):
    nu = datetime.date.today()
    jaar = nu.year + (nu.month >= 10)               # jaartal = einde van het seizoen
    with tempfile.TemporaryDirectory() as m:
        for j in (jaar - 1, jaar):
            try:
                urllib.request.urlretrieve(URL.format(j), os.path.join(m, f"pb{j}.csv"))
            except urllib.error.HTTPError as f:
                if f.code == 404 and j == jaar:     # het nieuwe seizoen is nog niet begonnen
                    print("nog geen cijfers van dit seizoen")
                    return
                raise
        d, _ = maak_spelers.bereken(m, {jaar - 1: .5, jaar: 1.0})
    bij = {s["id"]: s for s in d["spelers"]}
    rij = [bij.get(i) for i in json.load(open(os.path.join(HIER, "volgorde.json")))]
    if sum(x is not None for x in rij) < 200:
        raise SystemExit("te weinig spelers herkend; niets gewijzigd")
    json.dump({"bron": d["bron"], "tot": d["tot"], "seizoen": jaar - 1, "p": [s and [s["team"], s["mpg2"], *(s[k] for k in VELD)] for s in rij]}, open(uit, "w"), separators=(",", ":"))
    print(d["tot"], sum(x is not None for x in rij), "spelers")


if __name__ == "__main__":
    main(sys.argv[1])
