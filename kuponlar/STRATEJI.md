# Kupon stratejisi — Matthew Benham ilkeleri (25.11.2026'dan itibaren)

Benham (Smartodds, Brentford, FC Midtjylland): sonuçlara değil süreç verisine bakar, kendi modeliyle piyasayı yener, yalnızca değerli bahse girer.

## Uygulanan kurallar
1. **Sonuç değil süreç:** Takım gücü xG/xGA ve şut kalitesiyle ölçülür (model %50 gol + %50 xG). Puan tablosu tek başına kullanılmaz.
2. **Şans → ortalamaya dönüş:** `veri.py lig` çıktısındaki "şans" (P − xPuan). +6 ve üstü = şanslı takım (karşısına/aleyhine eğilim), −6 ve altı = şanssız takım (lehine eğilim).
3. **Yalnızca değer:** Her seçimde olasılık = %50 model + %50 marjsız piyasa. Beklenen değer (EV) ≥ +%3 ise "değer", −%3 ile +%3 arası "nötr", altı "alma". Modelin kapsamadığı liglerde (ŞL, NBA vb.) değer kanıtı yoktur → bunu açıkça belirt.
4. **Piyasaya saygı:** Model ile piyasa arasındaki fark çok büyükse (>15 puan) önce modelin bilmediği bir haber ara (rotasyon, sakatlık). Genelde piyasa haklıdır.
5. **Marj gerçeği:** Kombine kuponlarda her ayağın marjı çarpılır; 10 ayaklı kupon değersiz ayaklarla uzun vadede kaybettirir. Kupon ayakları mümkün olduğunca değer/nötr seçimlerden kurulur; ana öneri tekli değer bahisleridir.
6. **Kasa yönetimi:** Tekli değer bahislerinde pay = çeyrek Kelly (kasanın %'si). Kuponlara kasanın küçük, sabit bir kısmı (ör. %0.5-1) ayrılır.
7. **Ölçüm:** Kısa vadeli sonuç değil, kapanış oranını geçmek (CLV) ve uzun vadeli ROI ölçülür (`model.py kapanis <tarih>`). istatistik.md'de seçimler değer/nötr/negatif olarak ayrı izlenir.
8. **Duran top ve detay:** Korner/kart/İY pazarları `model.py istat` verisiyle seçilir, tahminle değil.

## Çok kaynaklı uzlaşı (06.12.2026'dan itibaren)
Sportsmole artık tek kaynak değil; 8 bağımsız kaynaktan biri (`tools/kaynaklar.py uzlasi <tarih>`):
vitibet, statarea, zulubet (olasılık) · scorepredictor, footballpredictions.com, sportsmole, footballwhispers (skor/tahmin) · olbg (bahisçi oyları).

Bir seçim ancak üç şart birlikte sağlanırsa alınır:
1. **Kaynak uzlaşısı:** en az 4 kaynak, oy verenlerin ≥%75'i aynı sonuç ("UZLAŞI" satırı).
2. **Piyasa:** kaynakların ortalama olasılığı ≥ marjsız piyasa olasılığı (aksi halde uzlaşı var ama değer yok → "zayıf").
3. **Model:** modelin kapsadığı maçlarda model edge'i belirgin negatif olmamalı (≥ −3 puan).
Kaynaklar ile model çelişirse maç alınmaz. Her gün kaynak bazında isabet istatistik.md'de tutulur; isabeti düşük kaynakların ağırlığı azaltılır.

## Günlük format (14.12.2026'dan itibaren)
"Günlük tahmin" = yalnızca futbol, ~10 oranlık (9.5-11) en fazla 4 kupon; yeterli nitelikli maç yoksa daha az.
Kurallar aynı: yalnızca TR 14:00 sonrası (gün içinde istenirse henüz başlamamış maçlar), her maç tek kuponda,
çok kaynaklı uzlaşı + piyasa + model şartı; MS/ÇŞ yanında KG, Alt/Üst, korner pazarları da kullanılır
(Alt/Üst: model + Statarea + son 10 maç; korner: `model.py istat` ortalamaları).

## GERİYE DÖNÜK TEST VE YENİ KURALLAR (23.12.2026) — yukarıdaki çelişen maddelerin yerine geçer
`tools/backtest.py`: 20 lig, 2022/23–2026/27, 29.856 maç; her maç yalnızca önceki maçlarla tahmin edildi.
- Model piyasadan zayıf (1X2 log-kayıp 1.017 / 0.995). 10 ayarda en iyi model payı %0: piyasaya bilgi eklemiyor.
- "Değer" bahisleri (EV ≥ +%3): 12.223 bahis, ROI −%14.8 (±2.7); her sezon negatif. Kelly payı önerileri geçersiz.
- 1.25-2.50 arasında modelin piyasadan ≥7 puan yüksek gördükleri −%8; ≥10 puan düşük gördükleri +%1 (±3.5): model vetosu da ters çalışıyordu.
- Modelle Alt/Üst seçimi −%5 ile −%9. Çifte şans −%5; modelin desteklediği çifte şans −%7.
- Oran aralığına göre ROI: 1.30 altı ≈ −%1, 1.30-1.60 ≈ −%1, 1.60-2.00 −%3, 2.00-2.50 −%5, 4+ −%18.
- Tahmin sitelerinin geçmişi olmadığı için uzlaşı kuralı test EDİLEMEDİ.

### Kupon kriterleri (kullanıcının belirlediği, DEĞİŞMEZ)
En fazla 4 kupon, her biri ~10 oran; nitelikli maç yetmezse daha az. Yalnız futbol, TR 14:00 sonrası, her maç tek kuponda.
Tüm pazarlar (MS, ÇŞ, KG, Alt/Üst, korner, kombinasyon). Yalnızca favorilere yönelme yok.

### Yöntem
1. Model ne seçim ne veto için kullanılır. Değer/Kelly listesi verilmez.
2. Seçim: kaynak uzlaşısı (≥4 kaynak, ≥%75). Kanıtlanmadı; `kayit/` + `kaynaklar.py karne` ile ölçülür.
3. Adil oran `pazar.py`: piyasanın 1X2 ve Alt/Üst oranından KG, çizgi, kombinasyon. 35.871 maçta tahmin/gerçek farkı genelde ≤2 puan. "~" tahmini oranların yerine geçer; her ayağa adil oran yazılır.
4. Oran hareketi: maç öncesi ortalama fiyattan kapanışa ≥%5 düşen favoriler (1.60-2.50) düşüşten ÖNCEKİ fiyattan +%5..+%11, düşmüş fiyattan ≈ −%5..+%1; ≥%5 yükselenler −%7..−%12. Yani Bets10 düşüşü henüz yansıtmadıysa öncelik ver; oranı ≥%5 yükselen seçimi alma.
5. Korner: iki takımın son-10 ortalaması → 9.5 Üst: <9 %44, 9-10 %49, 10-11 %55, 11-12 %58, 12+ %66.
6. Kullanılmayacak sinyaller (testte kaybettirdi): son 10 maç Üst/Alt yüzdesi, xG'ye/şuta göre "şanslı-şanssız" takım, model edge'i.
7. Favorinin eksikleri `kadro.py` ile kontrol edilir.
8. Her "günlük tahmin"de önceki kuponların sonucu işlenir.
Sıra: `kaynaklar.py uzlasi <gün>` → `aday.py <gün>` → `kadro.py <lig>`.
