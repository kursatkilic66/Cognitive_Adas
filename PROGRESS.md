# İlerleme takibi

**Son güncelleme:** 26 Aralık 2026 Cumartesi. Rapor yazıldı, sunum kaldı.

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
| Rapor (Word şablonu) | Yazıldı: [report/project_report.docx](report/project_report.docx). Sarı alanlar doldurulacak |
| Sunum (10–12 dakika) | Başlamadı |

---

## 2. ACT-R tarafı

- [x] **A0** Üç senaryo, ortak ipuçları, ACT-R modeli, deney, tablolar, şekiller, sonuç metni
- [x] **A1** PR #2 birleştirildi (23.12, 14:20)
- [ ] **A2** Çalışma notunu oku: [report/actr_aciklama_tr.md](report/actr_aciklama_tr.md)
- [x] **A3** "Cognitive-science background" bölümü: pratikle otomatikleşme ve boşluk kararı
  (gap acceptance). Kaynaklar CLAUDE.md §12'de; künyeleri Crossref'te doğrulanan iki yeni kaynak
  var: Logan (1988) ve Zgonnikov ve ark. (2024)
- [x] **A4** `actr_results.md` içeriğini Word şablonuna taşı (§5)
- [x] **A5** Soar verisi gelince şekilleri yenile, çakışan etiket varsa düzelt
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
- [x] **S7** Soar metinleri: [report/soar_results.md](report/soar_results.md)
- [ ] **S8** Raporun tamamını oku, özellikle Soar kısımlarını kontrol et; yapay zekâ beyanını tamamla
- [ ] **S9** Sunumun Soar slaytları

ACT-R kurmak **gerekmez**: ACT-R sonuçları depoda hazır. `env/` değişecekse önce haberleşin;
iki modelin sonucunu da etkiler.

## 4. Ortak işler

- [x] **O1** K3 sonucu, H1–H5, araştırma sorusunun cevabı, sınırlar
- [x] **O2** Executive Summary ve Conclusion (en son)
- [x] **O3** Kaynakça: künyeler Crossref ve arXiv'de kontrol edildi. İstisna: Newell ve Rosenbloom (1981)
  kitap bölümü ve Leurent (2018) yazılımı; bu ikisini elle kontrol edin
- [ ] **O4** Raporun sarı alanları: isimler, numaralar, hoca, tarih, katkı ve yapay zekâ beyanı
  (biçim tamam: A4, 2,54 cm, Times New Roman 11, 17 sayfa)
- [ ] **O5** 10–12 dakikalık sunumu birleştir ve prova et

---

## 6. Karar ve soru bekleyenler

- [x] **Q1** Hoca taslağının yerini final raporu aldı: [report/project_report.docx](report/project_report.docx)
- [ ] **Q2** Hocaya: teslim tarihi ve biçimi, geçerli puanlama, yapay zekâ beyanının biçimi
- [ ] **Q3** Hocaya onay notu: "Ana mimari Soar, karşılaştırma aynı görevde ACT-R"
- [ ] **Q4** Takım adı

---

## 7. Günlük

| Tarih | Ne oldu |
| --- | --- |
| 22.12 | Sarı ışık görevi için ACT-R modeli ve deneyi bitti (artık arşivde). |
| 23.12 | Ortak karar: üç highway-env senaryosu. Kürşat'ın kodu birleştirildi, intersection ve roundabout eklendi, ACT-R yeni göreve uyarlandı, deney koşuldu. |
| 23.12 | PR #2 birleştirildi. Hoca taslağı yeni göreve göre yenilendi; senaryo şekli eklendi, şekil yazıları büyütüldü. |
| 25.12 | Soar modeli, deney ve karşılaştırma bitti; şema, animasyonlar ve çalışma notu eklendi. |
| 26.12 | Soar tarafı kök yapıya alındı ve doğrulandı (CLAUDE.md, D30). Final raporu yazıldı. |
