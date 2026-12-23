#!/usr/bin/env python3
"""Modelin ileriye dönük (walk-forward) testi: her maç yalnızca ondan önceki maçlarla tahmin edilir.

  python3 tools/backtest.py <csv_klasoru>     # dosyalar: <sezon>_<lig>.csv (football-data.co.uk)

Model tools/model.py ile aynıdır (yarı ömür, +1 çekme, rho); haftalık yeniden kurulur. numpy gerekir.
Oran: Avg* = maç öncesi ortalama, AvgC* = kapanış ortalaması. Vergi/limit yok sayılır.
"""
import csv, datetime as dt, glob, math, os, sys
from multiprocessing import Pool
import numpy as np

HALF, RHO = float(os.environ.get("HALF", 110)), -0.08
SHR, SOT = float(os.environ.get("SHR", 1)), float(os.environ.get("SOT", 0))  # ortalamaya çekme, isabetli şut payı
F = np.array([math.factorial(i) for i in range(11)], float)


def fl(r, k):
    try:
        v = float(r.get(k) or "nan")
        return v if v > 0 or k in ("FTHG", "FTAG", "HxG", "AxG") else math.nan
    except ValueError:
        return math.nan


def load(path):
    out = []
    for r in csv.DictReader(open(path, encoding="utf-8-sig", errors="replace")):
        d = None
        for f in ("%d/%m/%Y", "%d/%m/%y"):
            try:
                d = dt.datetime.strptime(r["Date"], f).toordinal(); break
            except (ValueError, KeyError, TypeError):
                pass
        hg, ag = fl(r, "FTHG"), fl(r, "FTAG")
        if d is None or math.isnan(hg) or math.isnan(ag):
            continue
        hx, ax = fl(r, "HxG"), fl(r, "AxG")
        x = not (math.isnan(hx) or math.isnan(ax))
        gh, ga = ((hg + hx) / 2, (ag + ax) / 2) if x else (hg, ag)
        sh, sa = fl(r, "HST"), fl(r, "AST")
        if SOT and sh > 0 and sa > 0:
            gh, ga = (1 - SOT) * gh + SOT * .32 * sh, (1 - SOT) * ga + SOT * .32 * sa
        o = [fl(r, k) for k in ("AvgH", "AvgD", "AvgA", "Avg>2.5", "Avg<2.5", "AvgCH", "AvgCD", "AvgCA", "AvgC>2.5", "AvgC<2.5")]
        out.append((d, r["HomeTeam"], r["AwayTeam"], hg, ag, gh, ga, o))
    return sorted(out, key=lambda z: z[0])


def fit(d, h, a, hg, ag, n, today):
    w = 0.5 ** ((today - d) / HALF)
    att, dfn, home = np.ones(n), np.ones(n), 1.2
    B = lambda i, v: np.bincount(i, v, n)
    M = 1.0 if SHR == 1 else (w * (hg + ag)).sum() / w.sum() / 2  # SHR=1: model.py ile aynı
    for _ in range(60):
        att = (B(h, w * hg) + B(a, w * ag) + SHR * M) / (B(h, w * dfn[a] * home) + B(a, w * dfn[h]) + SHR)
        att /= att.mean()
        dfn = (B(h, w * ag) + B(a, w * hg) + SHR * M) / (B(h, w * att[a]) + B(a, w * att[h] * home) + SHR)
        home = (w * hg).sum() / (w * att[h] * dfn[a]).sum()
    return att, dfn, home


def probs(lh, la):
    i = np.arange(11)
    P = np.outer(np.exp(-lh) * lh ** i / F, np.exp(-la) * la ** i / F)
    P[0, 0] *= 1 - lh * la * RHO; P[0, 1] *= 1 + lh * RHO; P[1, 0] *= 1 + la * RHO; P[1, 1] *= 1 - RHO
    P /= P.sum()
    s = np.add.outer(i, i)
    return np.tril(P, -1).sum(), np.trace(P), np.triu(P, 1).sum(), P[s >= 3].sum()


def job(a):
    prev, cur, season, lg = a
    test = load(cur); hist = load(prev) + test
    idx = {t: i for i, t in enumerate(sorted({m[1] for m in hist} | {m[2] for m in hist}))}
    D = np.array([m[0] for m in hist], float); H = np.array([idx[m[1]] for m in hist]); A = np.array([idx[m[2]] for m in hist])
    HG = np.array([m[5] for m in hist]); AG = np.array([m[6] for m in hist])
    out, mdl, start = [], None, -99
    for m in test:
        if m[0] - start >= 7:
            k = D < m[0]
            if k.sum() < 51:
                continue
            start = m[0]
            seen = np.bincount(np.r_[H[k], A[k]], minlength=len(idx))
            # yalnızca o ana dek görülen takımlar (model.py ile aynı)
            t = np.flatnonzero(seen); re = np.full(len(idx), -1); re[t] = np.arange(len(t))
            mdl = (fit(D[k], re[H[k]], re[A[k]], HG[k], AG[k], len(t), start), re, seen)
        (at, df, ho), re, seen = mdl
        i, j = idx[m[1]], idx[m[2]]
        if min(seen[i], seen[j]) < 8 or any(math.isnan(x) for x in m[7]):
            continue
        p = probs(at[re[i]] * df[re[j]] * ho, at[re[j]] * df[re[i]])
        res = 0 if m[3] > m[4] else 1 if m[3] == m[4] else 2
        out.append([int(season), m[0], res, m[3] + m[4] >= 3, *p, *m[7]])
    return [(lg, *o) for o in out]


def run(folder):
    S = sorted({os.path.basename(f)[:4] for f in glob.glob(folder + "/*.csv")})
    L = sorted({os.path.basename(f)[5:-4] for f in glob.glob(folder + "/*.csv")})
    jobs = [(f"{folder}/{p}_{l}.csv", f"{folder}/{c}_{l}.csv", c, l) for p, c in zip(S, S[1:]) for l in L]
    with Pool() as pool:
        rows = [r for x in pool.map(job, jobs, chunksize=2) for r in x]
    return np.array([r[0] for r in rows]), np.array([r[1:] for r in rows], float)


if __name__ == "__main__":
    lg, X = run(sys.argv[1])
    np.savez(sys.argv[2] if len(sys.argv) > 2 else "bt.npz", lg=lg, X=X)
    print(X.shape)
