#!/usr/bin/env python3
"""Çok kaynaklı tahmin uzlaşısı (Sportsmole + alternatifleri).

Kullanım (repo kökünden):
  python3 -I tools/kaynaklar.py uzlasi 2026-12-06        # günün maçları için tüm kaynakların tahmini + uzlaşı
  python3 -I tools/kaynaklar.py karne                    # kaynakların gerçek isabeti (kayit/ günlüğünden)
  python3 -I tools/kaynaklar.py uzlasi 2026-12-06 --hepsi # uzlaşısı zayıf maçları da göster

Kaynaklar (hepsi herkese açık sayfalar; 403 veren sitelere girilmez):
  Olasılık verenler : vitibet.com, statarea.com (+2.5Ü/KG), zulubet.com
  Skor/tahmin       : scorepredictor.net, footballpredictions.com, sportsmole.co.uk ("We say"), footballwhispers.com
  Topluluk          : olbg.com (bahisçi oy oranı)
Uzlaşı kuralı (STRATEJI.md): ≥4 kaynak, oy veren kaynakların ≥%75'i aynı sonuç, ortalama olasılık ≥ marjsız piyasa olasılığı.
"""
import csv, datetime as dt, html, io, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import veri  # noqa: E402


def flat(t):
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", t)
    t = html.unescape(re.sub(r"<[^>]+>", " | ", t))
    t = re.sub(r"\s+", " ", t)
    return re.sub(r"(\|\s*)+", "| ", t)


def sgn(a, b):
    return "1" if a > b else ("X" if a == b else "2")


def src_vitibet():
    t = flat(veri.get("https://www.vitibet.com/index.php?clanek=quicktips&sekce=fotbal&lang=en"))
    out = []
    for m in re.finditer(r"\d\d:\d\d \| ([^|]+?) \| ([^|]+?) \| INDEX \| [+-]?[\d.]+ \| 1 \| (\d+)% \| X \| (\d+)% \| 2 \| (\d+)% \| Tip \| (\d+)-(\d+)", t):
        h, a, p1, px, p2, g1, g2 = m.groups()
        out.append(dict(ev=h, dep=a, p=(int(p1) / 100, int(px) / 100, int(p2) / 100), oy=sgn(int(g1), int(g2)), skor=f"{g1}-{g2}"))
    return out


def src_statarea():
    t = flat(veri.get("https://www.statarea.com/predictions"))
    out = []
    pat = (r"TIP \| \S+ \| \d{4}-\d\d-\d\d \d\d:\d\d \| - \| ([^|]+?) \| - \| ([^|]+?) \| 1 \| X \| 2 \| H1 \| HX \| H2 \| 1\.5 \| 2\.5 \| 3\.5 \| BTS \| OTS \| "
           r"(\d+) \| (\d+) \| (\d+) \| \d+ \| \d+ \| \d+ \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+)")
    for m in re.finditer(pat, t):
        h, a, p1, px, p2, o15, o25, o35, bts, _ = m.groups()
        out.append(dict(ev=h, dep=a, p=(int(p1) / 100, int(px) / 100, int(p2) / 100), o25=int(o25) / 100, kg=int(bts) / 100))
    return out


def src_zulubet():
    t = flat(veri.get("https://www.zulubet.com/"))
    out = []
    for m in re.finditer(r"\d\d-\d\d, \d\d:\d\d \| (.+?) - ([^|]+?) \| 1: (\d+)% \| X: (\d+)% \| 2: (\d+)%", t):
        h, a, p1, px, p2 = m.groups()
        out.append(dict(ev=h, dep=a, p=(int(p1) / 100, int(px) / 100, int(p2) / 100)))
    return out


def src_scorepredictor():
    t = flat(veri.get("https://scorepredictor.net/index.php?section=football"))
    out = []
    for m in re.finditer(r"\| ([^|]+?) \| (\d+) \| (\d+) \| ([^|]+?) \| -?\d+ \| (?:1X|X2|12|1|X|2) \| details", t):
        h, g1, g2, a = m.groups()
        out.append(dict(ev=h, dep=a, oy=sgn(int(g1), int(g2)), skor=f"{g1}-{g2}"))
    return out


def src_fpcom():
    t = flat(veri.get("https://footballpredictions.com/footballpredictions/"))
    out = []
    for m in re.finditer(r"([^|]{2,40}?) vs ([^|]{2,40}?) Prediction \|(.{0,700}?)Prediction: \| (\d+)-(\d+)", t):
        h, a, _, g1, g2 = m.groups()
        out.append(dict(ev=h.strip(), dep=a.strip(), oy=sgn(int(g1), int(g2)), skor=f"{g1}-{g2}"))
    return out


def src_olbg():
    out = []
    for page in (1, 2, 3):
        t = flat(veri.get(f"https://www.olbg.com/betting-tips/Football/{page}"))
        for m in re.finditer(r"([^|]{2,40}?) v ([^|]{2,40}?) \| [^|]+ \| [^|]+ \| \d\d:\d\d \| ([^|]+?) \| Full Time Result \| (\d+)/(\d+) Win Tips", t):
            h, a, pick, n, tot = m.groups()
            h, a, pick = h.strip(), a.strip(), pick.strip()
            oy = "1" if veri.similar(pick, h) else ("2" if veri.similar(pick, a) else ("X" if pick.lower() == "draw" else None))
            if oy:
                out.append(dict(ev=h, dep=a, oy=oy, not_=f"{n}/{tot} bahisçi"))
    return out


def src_whispers():
    t = flat(veri.get("https://footballwhispers.com/blog/todays-betting-tips/"))
    out = []
    for m in re.finditer(r"\| ([^|]{2,40}?) \| vs \| ([^|]{2,40}?) \| Our prediction \| ([^|]+?) \|", t):
        h, a, pick = (x.strip() for x in m.groups())
        pl = pick.lower()
        oy = None
        if "draw" in pl and "no draw" not in pl:
            oy = "X"
        elif "to win" in pl or "win" in pl:
            oy = "1" if veri.similar(pick.split(" to ")[0], h) else ("2" if veri.similar(pick.split(" to ")[0], a) else None)
        out.append(dict(ev=h, dep=a, oy=oy, not_=pick))
    return out


def src_sportsmole(limit=60):
    idx = veri.get("https://www.sportsmole.co.uk/football/preview/")
    links = sorted(set(re.findall(r'href="(/football/[^"]*preview/[^"]*\.html)"', idx)))[:limit]
    out = []
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        sayfa = list(ex.map(lambda l: flat(veri.get("https://www.sportsmole.co.uk" + l)), links))
    for t in sayfa:
        m = re.search(r"We say: \| ([^|]+?) (\d+)-(\d+) ([^|]+?) \|", t) or re.search(r"We say: ([A-Z][^|]{2,40}?) (\d+)-(\d+) ([A-Z][^|]{2,40}?) ", t)
        if m:
            h, g1, g2, a = m.groups()
            out.append(dict(ev=h.strip(), dep=a.strip(), oy=sgn(int(g1), int(g2)), skor=f"{g1}-{g2}"))
    return out


SOURCES = {"vitibet": src_vitibet, "statarea": src_statarea, "zulubet": src_zulubet, "scorepredictor": src_scorepredictor,
           "footballpredictions": src_fpcom, "olbg": src_olbg, "whispers": src_whispers, "sportsmole": src_sportsmole}


def match(rows, h, a):
    return next((r for r in rows if veri.similar(r["ev"], h) and veri.similar(r["dep"], a)), None)


LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kayit")


def kaydet(day, fixtures, data):
    """Başlamamış maçlar için her kaynağın tahminini ve oranları kayit/<gün>.csv'ye ekler (ileride test için)."""
    os.makedirs(LOG, exist_ok=True)
    now, p = dt.datetime.now(veri.TR), os.path.join(LOG, day + ".csv")
    new = not os.path.exists(p)
    with open(p, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["kayit_ani", "tr_saat", "lig", "ev", "dep", "o1", "ox", "o2", "kaynak", "p1", "px", "p2", "oy", "ust25", "kg"])
        for f in fixtures:
            t = dt.datetime.strptime(f"{day[:4]}.{f['tr_saat']}", "%Y.%d.%m %H:%M").replace(tzinfo=veri.TR)
            if t.month < int(day[5:7]):
                t = t.replace(year=t.year + 1)
            if t <= now:
                continue
            for name, rows in data.items():
                r = match(rows, f["ev"], f["deplasman"])
                if r:
                    w.writerow([now.strftime("%F %H:%M"), f["tr_saat"], f["lig"], f["ev"], f["deplasman"], f["1"], f["X"], f["2"], name,
                                *(r.get("p") or ("", "", "")), r.get("oy") or "", r.get("o25", ""), r.get("kg", "")])


def karne():
    """Kayıtlı kaynak tahminlerini ESPN skorlarıyla karşılaştırır: isabet, log-kayıp (piyasaya karşı), eşit pay ROI."""
    import glob, math
    S = {}
    for p in sorted(glob.glob(os.path.join(LOG, "*.csv"))):
        d = dt.date.fromisoformat(os.path.basename(p)[:-4])
        sk = [x for k in (0, 1) for x in veri.espn_day(d + dt.timedelta(days=k)) if x["skor"]]
        son = {(r["ev"], r["dep"], r["kaynak"]): r for r in csv.DictReader(open(p))}  # maç başına son kayıt
        for r in son.values():
            m = match(sk, r["ev"], r["dep"])
            if not m or not r["o1"]:
                continue
            a, b = map(int, m["skor"].split(" - ")); x = "1X2".index(sgn(a, b))
            o = [float(r[k]) for k in ("o1", "ox", "o2")]; s = sum(1 / v for v in o)
            pr = [float(r[k]) for k in ("p1", "px", "p2")] if r["p1"] else None
            i = "1X2".index(r["oy"]) if r["oy"] else pr.index(max(pr)) if pr else None
            if i is None:
                continue
            S.setdefault(r["kaynak"], []).append((i == x, o[i] * (i == x) - 1, -math.log(max(pr[x], .01)) if pr else None, -math.log(1 / o[x] / s)))
    for k, v in sorted(S.items()):
        q = [(c, e) for *_, c, e in v if c is not None]
        ll = f" | log-kayıp {sum(c for c, _ in q) / len(q):.3f} (piyasa {sum(e for _, e in q) / len(q):.3f})" if q else ""
        print(f"{k}: {len(v)} maç, isabet %{100 * sum(z[0] for z in v) / len(v):.0f}, ROI %{100 * sum(z[1] for z in v) / len(v):+.0f}{ll}")
    if not S:
        print("henüz sonuçlanmış kayıt yok")


def uzlasi(day, hepsi=False):
    d = dt.date.fromisoformat(day)
    # günün maçları (veri.py futbol çıktısı)
    buf = io.StringIO()
    old = sys.stdout
    sys.stdout = buf
    try:
        veri.cmd_futbol(day)
    finally:
        sys.stdout = old
    fixtures = list(csv.DictReader(io.StringIO(buf.getvalue())))
    data = {}
    for name, fn in SOURCES.items():
        try:
            data[name] = fn()
        except Exception as e:  # kaynak bozulursa diğerleri çalışsın
            data[name] = []
            print(f"# {name} hata: {e}", file=sys.stderr)
    print("# kaynak başına satır: " + ", ".join(f"{k}={len(v)}" for k, v in data.items()), file=sys.stderr)
    kaydet(day, fixtures, data)
    res = []
    for f in fixtures:
        h, a = f["ev"], f["deplasman"]
        probs, votes, notes, o25s, kgs = [], [], [], [], []
        for name, rows in data.items():
            r = match(rows, h, a)
            if not r:
                continue
            if "p" in r:
                probs.append(r["p"])
                votes.append(max(zip(r["p"], "1X2"))[1])
            elif r.get("oy"):
                votes.append(r["oy"])
            if r.get("o25") is not None:
                o25s.append(r["o25"]); kgs.append(r["kg"])
            notes.append(f"{name}:{r.get('skor') or r.get('oy') or ''}{' (' + r['not_'] + ')' if r.get('not_') else ''}")
        if not notes:
            continue
        mk = None
        try:
            inv = [1 / float(f[k]) for k in ("1", "X", "2")]
            mk = [x / sum(inv) for x in inv]
        except Exception:
            pass
        avg = [sum(p[i] for p in probs) / len(probs) for i in range(3)] if probs else None
        top = max("1X2", key=votes.count) if votes else None
        agree = votes.count(top) / len(votes) if votes else 0
        ok = len(notes) >= 4 and agree >= 0.75 and (not avg or not mk or avg["1X2".index(top)] >= mk["1X2".index(top)] - 0.02)
        res.append((ok, len(notes), agree, f, top, avg, mk, notes, o25s, kgs))
    res.sort(key=lambda r: (not r[0], -r[1] * r[2]))
    print("durum | saat | lig | maç | kaynak | uzlaşı | ort. olasılık 1/X/2 | piyasa 1/X/2 | 2.5Ü/KG (statarea) | kaynak detayları")
    for ok, n, agree, f, top, avg, mk, notes, o25s, kgs in res:
        if not ok and not hepsi:
            continue
        av = " ".join(f"{x * 100:.0f}" for x in avg) if avg else "-"
        mks = " ".join(f"{x * 100:.0f}" for x in mk) if mk else "-"
        ou = f"{o25s[0] * 100:.0f}/{kgs[0] * 100:.0f}" if o25s else "-"
        print(f"{'UZLAŞI' if ok else 'zayıf'} | {f['tr_saat']} | {f['lig']} | {f['ev']} - {f['deplasman']} | {n} | {top} %{agree * 100:.0f} | {av} | {mks} | {ou} | {'; '.join(notes)}")


if __name__ == "__main__":
    if sys.argv[1:] == ["karne"]:
        karne(); sys.exit()
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    if sys.argv[1] == "uzlasi":
        uzlasi(sys.argv[2], "--hepsi" in sys.argv)
