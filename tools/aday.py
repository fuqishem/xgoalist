#!/usr/bin/env python3
"""Günün kupon adayları: kaynak uzlaşısı + gerçek oran + adil oran (tüm pazarlar) + oran hareketi + korner.

  python3 tools/aday.py 2026-12-26 [en_erken_saat=14:00]
Önce `kaynaklar.py uzlasi <gün>` çalışmış olmalı (kayit/<gün>.csv). Gün içinde tekrar çalıştırılırsa oran hareketi görünür.
"""
import csv, io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kaynaklar, model, pazar, veri  # noqa: E402


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def korner(code, cache={}):
    """Takım -> son 10 maç toplam korner ortalaması."""
    import datetime as dt
    if code not in cache:
        h = {}
        for s in reversed(model.season_codes(dt.date.today())):
            for r in csv.DictReader(io.StringIO(veri.get(f"https://www.football-data.co.uk/mmz4281/{s}/{code}.csv").lstrip("\ufeff"))):
                a, b = f(r.get("HC")), f(r.get("AC"))
                if a is not None and b is not None:
                    for t in (r["HomeTeam"], r["AwayTeam"]):
                        h.setdefault(t, []).append(a + b)
        cache[code] = {t: sum(v[-10:]) / 10 for t, v in h.items() if len(v) >= 10}
    return cache[code]


# 35.871 maçlık testten: iki takımın son-10 korner ortalaması -> gerçekleşen (8.5 Üst, 9.5 Üst)
KOR = [(9, .55, .44), (10, .61, .49), (11, .66, .55), (12, .70, .58), (99, .77, .66)]


def main(day, bas="14:00"):
    rows = list(csv.DictReader(open(os.path.join(kaynaklar.LOG, day + ".csv"))))
    fx = list(csv.DictReader(io.StringIO(veri.get("https://www.football-data.co.uk/fixtures.csv").lstrip("\ufeff"))))
    g = day[8:] + "." + day[5:7]
    mac = {}
    for r in rows:
        if not r["tr_saat"].startswith(g) or r["tr_saat"][6:] >= bas:
            mac.setdefault((r["ev"], r["dep"]), []).append(r)
    out = []
    for (h, a), rs in mac.items():
        son = {r["kaynak"]: r for r in rs}
        ilk, r = rs[0], rs[-1]
        o = [f(r[k]) for k in ("o1", "ox", "o2")]
        if None in o:
            continue
        s = sum(1 / x for x in o); mk = [1 / x / s for x in o]
        ps = [[f(q["p1"]), f(q["px"]), f(q["p2"])] for q in son.values() if q["p1"]]
        oy = [q["oy"] or "1X2"[max(range(3), key=lambda i: f(q[("p1", "px", "p2")[i]]))] for q in son.values() if q["oy"] or q["p1"]]
        top = max("1X2", key=oy.count) if oy else "1"; i = "1X2".index(top)
        fd = next((x for x in fx if veri.similar(x["HomeTeam"], h) and veri.similar(x["AwayTeam"], a) and x["Date"][:5] == day[8:] + "/" + day[5:7]), None)
        st = son.get("statarea", {})
        m, ou = None, None
        if fd and f(fd.get("Avg>2.5")) and f(fd.get("Avg<2.5")):
            ou = (f(fd["Avg>2.5"]), f(fd["Avg<2.5"])); m = pazar.adil(*o, *ou)
        io_ = [f(ilk[k]) for k in ("o1", "ox", "o2")]
        har = 100 * (o[i] / io_[i] - 1) if io_[i] else 0
        ks = []
        if fd:
            c = korner(fd["Div"]); ks = [c[t] for t in (fd["HomeTeam"], fd["AwayTeam"]) if t in c]
        out.append((-(oy.count(top) / max(1, len(oy))) * (len(oy) >= 4), r["tr_saat"], r["lig"], h, a, o, top, oy.count(top), len(oy),
                    sum(p[i] for p in ps) / len(ps) if ps else None, mk[i], har, ou, m, st, ks))
    out.sort(key=lambda x: (x[0], x[1]))
    for sc, t, lg, h, a, o, top, k, n, pk, pm, har, ou, m, st, ks in out:
        print(f"\n{t} | {lg} | {h} - {a} | {o[0]} {o[1]} {o[2]}")
        print(f"  uzlaşı {top}: {k}/{n}" + (f", kaynak %{100 * pk:.0f}" if pk else "") + f", piyasa %{100 * pm:.0f} (adil {1 / pm:.2f})" + (f", ORAN {har:+.0f}%" if abs(har) >= 3 else ""))
        if m:
            print(f"  gerçek 2.5Ü {ou[0]} / 2.5A {ou[1]} | adil: " + ", ".join(f"{q} {1 / m[q]:.2f}" for q in
                  ("1X", "X2", "KG Var", "KG Yok", "1.5 Üst", "2.5 Üst", "2.5 Alt", "3.5 Alt", f"MS{top} & 1.5 Üst", f"MS{top} & 2.5 Üst", f"MS{top} & KG Var") if q in m and m[q] > .15))
        if st.get("ust25"):
            print(f"  statarea 2.5Ü %{100 * f(st['ust25']):.0f}, KG %{100 * f(st['kg']):.0f}")
        if len(ks) == 2:
            e = sum(ks) / 2; b = next(x for x in KOR if e < x[0])
            print(f"  korner ort {e:.1f} → adil 8.5Ü {1 / b[1]:.2f}, 9.5Ü {1 / b[2]:.2f}, 9.5A {1 / (1 - b[2]):.2f}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    main(*sys.argv[1:3])
