#!/usr/bin/env python3
"""Piyasanın 1X2 + 2.5 Üst/Alt oranlarından diğer pazarların adil oranı (KG, Alt/Üst çizgileri, MS&Üst, MS&KG, handikap...).

  python3 tools/pazar.py 1.80 3.60 4.50 1.90 1.90      # 1 X 2 Üst2.5 Alt2.5
Adil oran = marjsız. Bets10 oranı bunun ALTINDAYSA seçim beklenen değerde kaybettirir. numpy gerekir.
"""
import math, sys
import numpy as np
I = np.arange(13); F = np.array([math.factorial(i) for i in I], float); RHO = -0.05
H, A = np.meshgrid(I, I, indexing="ij")


def matris(lh, la):
    P = np.outer(np.exp(-lh) * lh ** I / F, np.exp(-la) * la ** I / F)
    P[0, 0] *= 1 - lh * la * RHO; P[0, 1] *= 1 + lh * RHO; P[1, 0] *= 1 + la * RHO; P[1, 1] *= 1 - RHO
    return P / P.sum()


def coz(p1, p2, po):
    """Beklenen golleri piyasaya en yakın olacak şekilde bulur (toplam ve fark üzerinde Newton)."""
    x = np.array([2.6, 0.3 if p1 > p2 else -0.3])
    f = lambda x: (lambda P: np.array([P[H + A >= 3].sum() - po, P[H > A].sum() - P[H < A].sum() - (p1 - p2)]))(
        matris(max(.08, (x[0] + x[1]) / 2), max(.08, (x[0] - x[1]) / 2)))
    for _ in range(12):
        y = f(x)
        if abs(y).max() < 1e-5:
            break
        J = np.column_stack([(f(x + np.eye(2)[k] * 1e-4) - y) / 1e-4 for k in (0, 1)])
        x = x - np.clip(np.linalg.solve(J, y), -.8, .8)
        x[0] = min(max(x[0], .6), 7); x[1] = min(max(x[1], -x[0] + .16), x[0] - .16)
    return max(.08, (x[0] + x[1]) / 2), max(.08, (x[0] - x[1]) / 2)


def pazarlar(P):
    T, kg = H + A, (H > 0) & (A > 0)
    m = {"MS1": H > A, "MSX": H == A, "MS2": H < A, "1X": H >= A, "X2": H <= A, "12": H != A, "KG Var": kg, "KG Yok": ~kg}
    for l in (1.5, 2.5, 3.5):
        m[f"{l} Üst"] = T > l; m[f"{l} Alt"] = T < l
    for n in ("MS1", "MS2", "1X", "X2"):
        for k in ("KG Var", "1.5 Üst", "2.5 Üst", "3.5 Alt"):
            m[f"{n} & {k}"] = m[n] & m[k]
    m["KG Var & 2.5 Üst"] = kg & (T > 2.5)
    m["Ev 1.5 Üst"] = H > 1.5; m["Dep 1.5 Üst"] = A > 1.5; m["Ev -1.5"] = H - A > 1.5; m["Dep -1.5"] = A - H > 1.5
    return {k: float(P[v].sum()) for k, v in m.items()}


def adil(o1, ox, o2, u, a):
    s = 1 / o1 + 1 / ox + 1 / o2
    return pazarlar(matris(*coz(1 / o1 / s, 1 / o2 / s, (1 / u) / (1 / u + 1 / a))))


if __name__ == "__main__":
    if len(sys.argv) != 6:
        print(__doc__); sys.exit(1)
    for k, v in adil(*map(float, sys.argv[1:])).items():
        print(f"{k:18s} %{100 * v:4.0f}  adil {1 / v:.2f}")
