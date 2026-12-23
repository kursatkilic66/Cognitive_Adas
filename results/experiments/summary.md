# SOAR deney sonuçları

Hedef hız 25 m/s, başlangıç 15 m/s, bölüm 30 s, her koşul için aynı tohumlar (0..N-1). Değerler ortalama ± std.

## S1 Ani engel

| Metrik | Öğrenme kapalı (n=50) | Öğrenme açık (n=50) |
|---|---|---|
| Çarpışma oranı | 4/50 (%8) | 0/50 (%0) |
| Min. TTC (s) | 1.48 ± 0.68 | 1.60 ± 0.46 |
| Ort. takip süresi (s) | 3.09 ± 1.26 | 3.05 ± 1.22 |
| Ort. hız (m/s) | 21.9 ± 1.3 | 20.3 ± 4.9 |
| Hız dalgalanması, std (m/s) | 4.33 ± 1.32 | 4.57 ± 2.03 |
| Şerit değişimi | 2.02 ± 1.27 | 1.98 ± 0.98 |
| Kabul edilen boşluk (m) | 115.5 ± 158.6 | 92.0 ± 103.8 |
| Tepki süresi (s) | 0.39 ± 0.14 | 0.13 ± 0.06 |
| Döngü / karar | 1.422 ± 0.318 | 1.000 ± 0.003 |
| Döngü / çatışmalı karar | 4.34 ± 0.26 | 1.00 ± 0.02 |
| Model süresi / karar (ms) | 71.1 ± 15.9 | 50.0 ± 0.1 |
| Wall-clock / karar (ms) | 3.46 ± 0.31 | 3.41 ± 0.46 |
| Öğrenilen chunk sayısı | 0 | 1 |

Eşleştirilmiş Wilcoxon (aynı tohum, kapalı vs açık):

- Çarpışma (kesin McNemar): yalnız kapalıyken 4, yalnız açıkken 0, p=0.125
- Döngü / çatışmalı karar: n=50, W+=1275, p=7.56e-10
- Min. TTC: n=41, W+=145, p=0.000216
- Tepki süresi: n=47, W+=1128, p=2.4e-09
- Ort. hız: n=50, W+=843, p=0.0473
- Şerit değişimi: n=15, W+=68, p=0.65

## S2 Araç takibi

| Metrik | Öğrenme kapalı (n=50) | Öğrenme açık (n=50) |
|---|---|---|
| Çarpışma oranı | 0/50 (%0) | 0/50 (%0) |
| Min. TTC (s) | 2.17 ± 1.72 | 2.44 ± 1.41 |
| Ort. takip süresi (s) | 4.00 ± 1.72 | 3.83 ± 1.56 |
| Ort. hız (m/s) | 20.1 ± 3.2 | 20.0 ± 3.0 |
| Hız dalgalanması, std (m/s) | 6.42 ± 2.38 | 6.22 ± 2.07 |
| Şerit değişimi | 1.16 ± 0.51 | 1.12 ± 0.48 |
| Kabul edilen boşluk (m) | 41.4 ± 27.3 | 41.8 ± 25.1 |
| Tepki süresi (s) | 2.35 ± 2.91 | 2.04 ± 2.60 |
| Döngü / karar | 1.394 ± 0.149 | 1.000 ± 0.003 |
| Döngü / çatışmalı karar | 4.31 ± 0.22 | 1.00 ± 0.02 |
| Model süresi / karar (ms) | 69.7 ± 7.4 | 50.0 ± 0.1 |
| Wall-clock / karar (ms) | 3.46 ± 0.48 | 3.49 ± 0.31 |
| Öğrenilen chunk sayısı | 0 | 1 |

Eşleştirilmiş Wilcoxon (aynı tohum, kapalı vs açık):

- Çarpışma (kesin McNemar): yalnız kapalıyken 0, yalnız açıkken 0, p=1
- Döngü / çatışmalı karar: n=50, W+=1275, p=7.56e-10
- Min. TTC: n=50, W+=50, p=1.42e-08
- Tepki süresi: n=45, W+=1034, p=5.54e-09
- Ort. hız: n=50, W+=858, p=0.0333
- Şerit değişimi: fark eden çift sayısı yetersiz (n=4)

## S3 Yavaş araç

| Metrik | Öğrenme kapalı (n=50) | Öğrenme açık (n=50) |
|---|---|---|
| Çarpışma oranı | 0/50 (%0) | 0/50 (%0) |
| Min. TTC (s) | 7.01 ± 1.99 | 7.08 ± 1.85 |
| Ort. takip süresi (s) | 2.75 ± 0.46 | 2.65 ± 0.47 |
| Ort. hız (m/s) | 21.7 ± 1.4 | 21.8 ± 1.3 |
| Hız dalgalanması, std (m/s) | 3.63 ± 1.00 | 3.20 ± 0.88 |
| Şerit değişimi | 1.34 ± 0.56 | 1.40 ± 0.61 |
| Kabul edilen boşluk (m) | 104.9 ± 151.7 | 104.9 ± 151.7 |
| Tepki süresi (s) | 1.90 ± 1.81 | 1.69 ± 1.81 |
| Döngü / karar | 1.171 ± 0.078 | 1.000 ± 0.003 |
| Döngü / çatışmalı karar | 4.01 ± 0.05 | 1.01 ± 0.05 |
| Model süresi / karar (ms) | 58.5 ± 3.9 | 50.0 ± 0.1 |
| Wall-clock / karar (ms) | 3.44 ± 0.43 | 3.45 ± 0.45 |
| Öğrenilen chunk sayısı | 0 | 1 |

Eşleştirilmiş Wilcoxon (aynı tohum, kapalı vs açık):

- Çarpışma (kesin McNemar): yalnız kapalıyken 0, yalnız açıkken 0, p=1
- Döngü / çatışmalı karar: n=50, W+=1275, p=7.56e-10
- Min. TTC: n=50, W+=429, p=0.0441
- Tepki süresi: n=49, W+=1225, p=1.11e-09
- Ort. hız: n=50, W+=746, p=0.297
- Şerit değişimi: fark eden çift sayısı yetersiz (n=2)

## Başarı kriterleri (Proje Planı, Tablo 7)

| Kriter | Koşul | Sonuç | Durum |
|---|---|---|---|
| Min. TTC ≥ 1 s | S1 Ani engel, öğrenme kapalı | bölümlerin %84'inde | ✗ |
| Min. TTC ≥ 1 s | S1 Ani engel, öğrenme açık | bölümlerin %92'inde | ✗ |
| Çarpışma ≤ %5 | S2 Araç takibi, öğrenme kapalı | %0 | ✓ |
| Min. TTC ≥ 1 s | S2 Araç takibi, öğrenme kapalı | bölümlerin %96'inde | ✗ |
| Ort. takip ≥ 1.5 s | S2 Araç takibi, öğrenme kapalı | 4.00 s | ✓ |
| Ort. hız ≥ hedefin %80'i | S2 Araç takibi, öğrenme kapalı | %80 | ✓ |
| Çarpışma ≤ %5 | S2 Araç takibi, öğrenme açık | %0 | ✓ |
| Min. TTC ≥ 1 s | S2 Araç takibi, öğrenme açık | bölümlerin %100'inde | ✓ |
| Ort. takip ≥ 1.5 s | S2 Araç takibi, öğrenme açık | 3.83 s | ✓ |
| Ort. hız ≥ hedefin %80'i | S2 Araç takibi, öğrenme açık | %80 | ✓ |
| Çarpışma ≤ %5 | S3 Yavaş araç, öğrenme kapalı | %0 | ✓ |
| Ort. hız ≥ hedefin %80'i | S3 Yavaş araç, öğrenme kapalı | %87 | ✓ |
| Çarpışma ≤ %5 | S3 Yavaş araç, öğrenme açık | %0 | ✓ |
| Ort. hız ≥ hedefin %80'i | S3 Yavaş araç, öğrenme açık | %87 | ✓ |

H2 (chunking ile karar başına döngü azalır) için `h2_cycles.png` grafiğine bakın.
