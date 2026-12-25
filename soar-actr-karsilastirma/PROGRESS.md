# İlerleme takibi

**Hedef:** 24 Aralık 2026 Perşembe akşamı rapor ve sunum hazır.
**Son güncelleme:** 23 Aralık 2026 Çarşamba

**Ortak karar (23.12):** İki model highway-env'in **highway**, **intersection** ve **roundabout**
senaryolarında karşılaştırılır. Sarı ışık görevi bırakıldı (`archive/yellow-light` dalı).

Bir iş bitince kutusunu işaretle ve en alttaki günlüğe bir satır ekle. Kodlar: **A** = ACT-R
tarafı, **S** = Soar tarafı (Kürşat), **O** = ikiniz birlikte, **Q** = karar veya soru. K1–K7
raporun değerlendirme kriterleridir.

| Bölüm | Durum |
| --- | --- |
| Üç senaryo, ortak ipuçları, deney ve analiz kodu, testler | Bitti |
| ACT-R modeli, deney, sonuçlar, rapor metni | Bitti: [report/actr_results.md](report/actr_results.md) |
| Soar: Python bağlantısı ve otoyol gösterimi | Bitti (`run_soar.py`) |
| Soar: karşılaştırma modeli, deney, sonuçlar | Bitti: [report/soar_results.md](report/soar_results.md) |
| Rapor (Word şablonu) ve sunum | Başlamadı |

---

## 1. Kalan günler

| Gün | ACT-R tarafı | Soar tarafı | Gün sonunda |
| --- | --- | --- | --- |
| **Çarşamba 23** | A1, A2, A3 | S1–S5 | Soar sonuçları çıktı |
| **Perşembe 24** | A4, A5, A6 | S6, S7 | O1–O5 bitti: teslime hazır |

**Çarşamba akşamı kontrolü:** S5 bitmediyse Soar için tam deney yerine tek bir durumun adım adım
süreç izi yazılır (yönerge bunu kabul ediyor) ve raporda "K3 karşılaştırması test edilmedi" denir.

---

## 2. ACT-R tarafı

- [x] **A0** Üç senaryo, ortak ipuçları, ACT-R modeli, deney, tablolar, şekiller, sonuç metni
- [ ] **A1** PR'ı Kürşat'a haber ver; birleştirsin
- [ ] **A2** Çalışma notunu oku: [report/actr_aciklama_tr.md](report/actr_aciklama_tr.md)
- [ ] **A3** "Cognitive-science background" bölümü: pratikle otomatikleşme ve boşluk kararı
  (gap acceptance). Kaynaklar CLAUDE.md §12'de; boşluk kararı için ek kaynak bulunmalı
- [ ] **A4** `actr_results.md` içeriğini Word şablonuna taşı (§5)
- [ ] **A5** Soar verisi gelince şekilleri yenile, çakışan etiket varsa düzelt
- [ ] **A6** Sunumun ACT-R slaytları (canlı gösterim: `--render`, ya da `demo_*.gif`)

## 3. Soar tarafı (Kürşat)

Ayrıntı: README "Adding the Soar model", CLAUDE.md §5.2 ve §10.

- [x] **S1** `render_soar`: 27 olgu `tools/gen_knowledge.py`'den üretilir, `TARGETS`'a eklenir
- [x] **S2** Kurallar: 4 sembolik ipucu; düşünme gereken durumda operatörler yalnızca `+` ile
  önerilir ve tie impasse oluşur; alt durumda olgular değerlendirilir
- [x] **S3** `agents/soar/gap_agent.py`: `SoarGapAgent(learning, seed)`. `soar_agent.py`'deki
  bağlantı kodu kullanılabilir. `learning=True` → `chunk always`
- [x] **S4** Test: 96 durumun hepsi referansla aynı; öğrenme açıkken aynı durum ikinci kez
  gelince impasse yok
- [x] **S5** `python -m env.runner --arch soar`, `python -m analysis.criteria`,
  `python -m analysis.plots`; `results/` ile birlikte commit
- [x] **S6** Rapor için Soar izi: ilk karşılaşma (impasse) ve ikinci karşılaşma (chunk)
- [ ] **S7** Soar metinleri (§5) ve slaytları

ACT-R kurmak **gerekmez**: ACT-R sonuçları depoda hazır. `env/` değişecekse önce haberleşin;
iki modelin sonucunu da etkiler.

## 4. Ortak işler (Perşembe)

- [ ] **O1** K3 sonucu, H1–H5, araştırma sorusunun cevabı, sınırlar
- [ ] **O2** Executive Summary ve Conclusion (en son)
- [ ] **O3** Kaynakça: her kaydı aslından kontrol et
- [ ] **O4** Biçim: A4, 2,54 cm, Times New Roman 10–12, en çok 20 sayfa, yer tutucu kalmasın
- [ ] **O5** 10–12 dakikalık sunumu birleştir ve prova et

---

## 5. Rapor şablonuna girecek veriler

"AR" = [report/actr_results.md](report/actr_results.md). Tablolar `results/summary/`, şekiller
`results/figures/`.

| Şablon bölümü | Girecek veri | ACT-R | Soar |
| --- | --- | --- | --- |
| Description (2,5 p) | Üç senaryo, 4 ipucu, 96 durum, yapay görev, insan verisi yok | AR 2 | – |
| Theoretical Framework (25 p) | Karşılaştırma tablosu, CoALA tablosu, mekanizmalar | AR 1; A3 | S7 |
| CoALA Model (28 p) | Diyagram (`fig0`), girdiler, bellekler, kurallar, parametreler, örnek iz | AR 2 | S6, S7 |
| Implementation | Sürümler, dosyalar, komutlar, deney düzeni, kriterler | AR 3 | S7 |
| Results (20 p) | `criteria.csv`, Şekil 1–3, aktarım, kurallar, sürüş tablosu | AR 4, 5 | S5 |
| Discussion (20 p) | Hipotezler, sınırlar | AR 6, O1 | O1 |
| References (2,5 p) | Doğrulanmış kayıtlar | AR 7 | O3 |
| Yapay zekâ beyanı | Taslak | AR 8 | O3 |
| Appendix | Kurallar, izler, duyarlılık tablosu | hazır | S6 |

---

## 6. Karar ve soru bekleyenler

- [ ] **Q1** Hocaya gösterilecek taslak sarı ışık görevini anlatıyordu (`archive/yellow-light`).
  Yeni göreve göre yenilenmeli
- [ ] **Q2** Hocaya: teslim tarihi ve biçimi, geçerli puanlama, yapay zekâ beyanının biçimi
- [ ] **Q3** Hocaya onay notu: "Ana mimari Soar, karşılaştırma aynı görevde ACT-R"
- [ ] **Q4** Takım adı

---

## 7. Günlük

| Tarih | Ne oldu |
| --- | --- |
| 22.12 | Sarı ışık görevi için ACT-R modeli ve deneyi bitti (artık arşivde). |
| 23.12 | Ortak karar: üç highway-env senaryosu. Kürşat'ın kodu birleştirildi, intersection ve roundabout eklendi, ACT-R yeni göreve uyarlandı, deney koşuldu. |
| 25.12 | Soar modeli, deney ve karşılaştırma bitti; şema, animasyonlar ve çalışma notu eklendi. |
