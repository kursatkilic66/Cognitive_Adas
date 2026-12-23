# SOAR deney sonuçları

Hedef hız 25 m/s, başlangıç 15 m/s, bölüm 30 s, her koşul için aynı tohumlar (0..N-1). Değerler ortalama ± std.

## S1 Ani engel

| Metrik | Öğrenme kapalı (n=50) | Öğrenme açık (n=50) |
|---|---|---|
| Çarpışma oranı | 0/50 (%0) | 0/50 (%0) |
| Min. TTC (s) | 1.68 ± 0.44 | 1.68 ± 0.44 |
| Ort. takip süresi (s) | 3.09 ± 1.42 | 3.09 ± 1.42 |
| Ort. hız (m/s) | 20.1 ± 4.9 | 20.1 ± 4.9 |
| Hız dalgalanması, std (m/s) | 4.49 ± 2.10 | 4.49 ± 2.10 |
| Şerit değişimi | 2.06 ± 1.10 | 2.06 ± 1.10 |
| Kabul edilen boşluk (m) | 93.1 ± 145.3 | 93.1 ± 145.3 |
| Tepki süresi (s) | 0.08 ± 0.06 | 0.08 ± 0.06 |
| Döngü / karar | 1.417 ± 0.155 | 1.000 ± 0.003 |
| Döngü / çatışmalı karar | 4.25 ± 0.25 | 1.00 ± 0.02 |
| Model süresi / karar (ms) | 70.9 ± 7.8 | 50.0 ± 0.1 |
| Wall-clock / karar (ms) | 3.45 ± 0.51 | 3.35 ± 0.16 |
| Öğrenilen chunk sayısı | 0 | 1 |

Eşleştirilmiş Wilcoxon (aynı tohum, kapalı vs açık):

- Çarpışma (kesin McNemar): yalnız kapalıyken 0, yalnız açıkken 0, p=1
- Döngü / çatışmalı karar: n=50, W+=1275, p=7.56e-10
- Min. TTC: fark eden çift sayısı yetersiz (n=0)
- Tepki süresi: fark eden çift sayısı yetersiz (n=0)
- Ort. hız: fark eden çift sayısı yetersiz (n=0)
- Şerit değişimi: fark eden çift sayısı yetersiz (n=0)

## S2 Araç takibi

| Metrik | Öğrenme kapalı (n=50) | Öğrenme açık (n=50) |
|---|---|---|
| Çarpışma oranı | 0/50 (%0) | 0/50 (%0) |
| Min. TTC (s) | 2.52 ± 1.37 | 2.52 ± 1.37 |
| Ort. takip süresi (s) | 3.69 ± 1.39 | 3.69 ± 1.39 |
| Ort. hız (m/s) | 20.1 ± 2.9 | 20.1 ± 2.9 |
| Hız dalgalanması, std (m/s) | 6.12 ± 1.99 | 6.12 ± 1.99 |
| Şerit değişimi | 1.16 ± 0.55 | 1.16 ± 0.55 |
| Kabul edilen boşluk (m) | 42.8 ± 24.8 | 42.8 ± 24.8 |
| Tepki süresi (s) | 1.99 ± 2.59 | 1.99 ± 2.59 |
| Döngü / karar | 1.522 ± 0.206 | 1.000 ± 0.003 |
| Döngü / çatışmalı karar | 4.17 ± 0.19 | 1.00 ± 0.02 |
| Model süresi / karar (ms) | 76.1 ± 10.3 | 50.0 ± 0.1 |
| Wall-clock / karar (ms) | 3.68 ± 0.57 | 3.76 ± 0.86 |
| Öğrenilen chunk sayısı | 0 | 1 |

Eşleştirilmiş Wilcoxon (aynı tohum, kapalı vs açık):

- Çarpışma (kesin McNemar): yalnız kapalıyken 0, yalnız açıkken 0, p=1
- Döngü / çatışmalı karar: n=50, W+=1275, p=7.56e-10
- Min. TTC: fark eden çift sayısı yetersiz (n=0)
- Tepki süresi: fark eden çift sayısı yetersiz (n=0)
- Ort. hız: fark eden çift sayısı yetersiz (n=0)
- Şerit değişimi: fark eden çift sayısı yetersiz (n=0)

## S3 Yavaş araç

| Metrik | Öğrenme kapalı (n=50) | Öğrenme açık (n=50) |
|---|---|---|
| Çarpışma oranı | 0/50 (%0) | 0/50 (%0) |
| Min. TTC (s) | 7.14 ± 1.87 | 7.14 ± 1.87 |
| Ort. takip süresi (s) | 2.66 ± 0.45 | 2.66 ± 0.45 |
| Ort. hız (m/s) | 21.8 ± 1.4 | 21.8 ± 1.4 |
| Hız dalgalanması, std (m/s) | 3.20 ± 0.87 | 3.20 ± 0.87 |
| Şerit değişimi | 1.50 ± 0.79 | 1.50 ± 0.79 |
| Kabul edilen boşluk (m) | 104.6 ± 151.8 | 104.6 ± 151.8 |
| Tepki süresi (s) | 1.63 ± 1.82 | 1.63 ± 1.82 |
| Döngü / karar | 1.190 ± 0.088 | 1.000 ± 0.003 |
| Döngü / çatışmalı karar | 4.02 ± 0.07 | 1.01 ± 0.05 |
| Model süresi / karar (ms) | 59.5 ± 4.4 | 50.0 ± 0.1 |
| Wall-clock / karar (ms) | 3.09 ± 1.10 | 2.97 ± 1.11 |
| Öğrenilen chunk sayısı | 0 | 1 |

Eşleştirilmiş Wilcoxon (aynı tohum, kapalı vs açık):

- Çarpışma (kesin McNemar): yalnız kapalıyken 0, yalnız açıkken 0, p=1
- Döngü / çatışmalı karar: n=50, W+=1275, p=7.56e-10
- Min. TTC: fark eden çift sayısı yetersiz (n=0)
- Tepki süresi: fark eden çift sayısı yetersiz (n=0)
- Ort. hız: fark eden çift sayısı yetersiz (n=0)
- Şerit değişimi: fark eden çift sayısı yetersiz (n=0)

## Başarı kriterleri (Proje Planı, Tablo 7)

| Kriter | Koşul | Sonuç | Durum |
|---|---|---|---|
| Min. TTC ≥ 1 s | S1 Ani engel, öğrenme kapalı | bölümlerin %92'inde | ✗ |
| Min. TTC ≥ 1 s | S1 Ani engel, öğrenme açık | bölümlerin %92'inde | ✗ |
| Çarpışma ≤ %5 | S2 Araç takibi, öğrenme kapalı | %0 | ✓ |
| Min. TTC ≥ 1 s | S2 Araç takibi, öğrenme kapalı | bölümlerin %100'inde | ✓ |
| Ort. takip ≥ 1.5 s | S2 Araç takibi, öğrenme kapalı | 3.69 s | ✓ |
| Ort. hız ≥ hedefin %80'i | S2 Araç takibi, öğrenme kapalı | %80 | ✓ |
| Çarpışma ≤ %5 | S2 Araç takibi, öğrenme açık | %0 | ✓ |
| Min. TTC ≥ 1 s | S2 Araç takibi, öğrenme açık | bölümlerin %100'inde | ✓ |
| Ort. takip ≥ 1.5 s | S2 Araç takibi, öğrenme açık | 3.69 s | ✓ |
| Ort. hız ≥ hedefin %80'i | S2 Araç takibi, öğrenme açık | %80 | ✓ |
| Çarpışma ≤ %5 | S3 Yavaş araç, öğrenme kapalı | %0 | ✓ |
| Ort. hız ≥ hedefin %80'i | S3 Yavaş araç, öğrenme kapalı | %87 | ✓ |
| Çarpışma ≤ %5 | S3 Yavaş araç, öğrenme açık | %0 | ✓ |
| Ort. hız ≥ hedefin %80'i | S3 Yavaş araç, öğrenme açık | %87 | ✓ |

H2 (chunking ile karar başına döngü azalır) için `h2_cycles.png` grafiğine bakın.
