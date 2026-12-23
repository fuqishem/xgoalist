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

1. Model ne seçim ne veto için kullanılır; yalnızca bilgi.
2. Değer/Kelly listesi verilmez.
3. Ayaklar öncelikle 1.20-1.60 oranlı favorilerden; 2.00 üstü seçim istisna.
4. Her ayağa "en az oran" yazılır (marjsız adil oran). Bets10 bunun altındaysa ayak beklenen değerde kaybettirir.
5. Kaynak uzlaşısı (≥4 kaynak, ≥%75) sürer ama kanıtlanmamış sayılır; `kayit/` günlüğü + `kaynaklar.py karne` ile ölçülür. Birkaç yüz maçta piyasayı geçemeyen kaynak çıkarılır.
6. Favorinin eksikleri `kadro.py` ile kontrol edilir (bilgi amaçlı, etkisi ölçülmedi).
7. Her "günlük tahmin"de önceki kuponların sonucu işlenir.
