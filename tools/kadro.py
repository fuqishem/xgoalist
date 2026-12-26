#!/usr/bin/env python3
"""Eksik oyuncular (Transfermarkt): takım başına sakat/cezalı, dönüş tarihi ve toplam piyasa değeri.

  python3 -I tools/kadro.py TR1 [takım]      # GB1 GB2 ES1 ES2 IT1 IT2 L1 L2 FR1 FR2 NL1 PO1 BE1 TR1 GR1 SC1 A1 DK1
Not: toplam değer yalnızca bilgi amaçlıdır; tahmine katkısı henüz ölçülmedi.
"""
import html, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import veri  # noqa: E402


def rows(page, code):
    t = veri.get(f"https://www.transfermarkt.com/x/{page}/wettbewerb/{code}")
    for r in re.split(r'<tr class="(?:odd|even)">', t)[1:]:
        r = r.split("</tbody>")[0]
        pl = re.search(r'title="([^"]+)" href="/[^"]+/profil/spieler', r)
        cl = re.search(r'title="([^"]+)" href="/[^"]+/startseite/verein', r)
        td = [html.unescape(re.sub(r"<[^>]+>|\s+", " ", x)).strip() for x in re.findall(r"(?s)<td class=\"(?:links|zentriert|rechts)[^\"]*\">(.*?)</td>", r)]
        if pl and cl:
            yield html.unescape(cl[1]), html.unescape(pl[1]), [x for x in td if x]


def deger(s):
    m = re.fullmatch(r"€([\d.]+)(M|K)", s.replace(" ", ""))
    return float(m[1]) * (1 if m[2] == "M" else .001) if m else 0.0


def eksikler(code):
    out = {}
    for page in ("verletztespieler", "sperrenausfaelle"):
        for cl, pl, td in rows(page, code):
            if page == "sperrenausfaelle" and not any(re.search("[A-Za-z]{4}", x) for x in td):
                continue  # yalnızca kart sayısı: ceza sınırındaki oyuncu, cezalı değil
            v = max([deger(x) for x in td] or [0])
            out.setdefault(cl, {}).setdefault(pl, (v, " ".join(x for x in td if not deger(x))))
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    d = eksikler(sys.argv[1])
    if not d:
        sys.exit("veri alınamadı")
    for cl, ps in sorted(d.items(), key=lambda z: -sum(v for v, _ in z[1].values())):
        if len(sys.argv) > 2 and not veri.similar(sys.argv[2], cl):
            continue
        print(f"## {cl}: {len(ps)} eksik, €{sum(v for v, _ in ps.values()):.1f}M")
        print("   " + "; ".join(f"{p} (€{v:.1f}M, {n})" for p, (v, n) in sorted(ps.items(), key=lambda z: -z[1][0])[:8]))
