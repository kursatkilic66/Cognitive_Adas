# CLAUDE.md — SOAR ve ACT-R ile trafikte boşluk kararı: karşılaştırmalı bilişsel model

Bu dosya, Claude Code'un bu depoda çalışırken bilmesi gerekenleri içerir: amaç, kararlar,
görevin tanımı, deney düzeni, kriterler ve bilinen tuzaklar.
Son güncelleme: 26 Aralık 2026 (D30–D31: Soar modeli birleştirildi, final raporu yazıldı).

---

## 0. Claude Code için çalışma kuralları

- **Dil:** Kullanıcıyla Türkçe konuş. Kod, yorumlar, değişken adları, commit mesajları ve
  README İngilizce olsun (final raporu İngilizce).
- **Bu bir bilişsel modelleme projesi, mühendislik projesi değil.** Amaç bir aracı
  sürmek değil, kararların pratikle nasıl otomatikleştiğini iki mimaride açıklamak.
  Algılama, sürekli kontrol, rota planlama veya yeni mimari eklemeyi önerme;
  kapsam dışıdır (bkz. §2, D4).
- **Doğrulanmamış API'ye güvenme.** `VERIFY` ile işaretli her çağrıyı ilgili
  kütüphanenin kaynak koduna veya resmî örneğine bakarak doğrula. Emin değilsen
  küçük bir deneme betiğiyle dene, sonra kullan.
- **Alan bilgisi tek kaynaktan gelir.** Boşluk tablosu ve ipuçları yalnızca
  `env/knowledge.py` içinde tanımlanır. Soar ve ACT-R dosyalarındaki bilgi bu
  modülden **üretilir**; elle düzenlenmez (bkz. §4, D7).
- **Her şey tohumlu (seeded) ve yeniden üretilebilir olmalı.** Rastgelelik yalnızca
  açıkça verilen seed'lerden gelir. Rapordaki her sayı `results/` altındaki bir
  dosyadan bir betikle üretilebilmeli.
- **Sonuç uydurma.** Bir deney çalışmadıysa, sonuç yoksa veya bir kriter
  sağlanmadıysa bunu açıkça söyle. Kriterleri ve eşikleri sonuçları gördükten sonra
  değiştirme (§7).
- **Testler yeşil kalmalı.** Her değişiklikten sonra `pytest -q` çalıştır.
- **Karar değişirse §2'yi güncelle.** Yeni bir karar alındığında karar günlüğüne
  tarih ve gerekçeyle ekle; eski kararı silme, "yerine geçti" diye işaretle.
- **Birden fazla dosyaya dokunan işlerde** önce kısa bir plan yaz, kullanıcı
  onaylayınca uygula.

---

## 1. Proje özeti

- **Ders:** Cognitive Architectures (CSE3271), 2026–2027 Güz, Manisa Celal Bayar
  Üniversitesi. Final projesi + sunum, ders notunun %60'ı.
- **Bilişsel süreç:** Karar vermenin pratikle otomatikleşmesi.
- **Görev:** Trafikte boşluk değerlendirmek. Üç senaryo: otoyolda takip ve şerit değiştirme,
  ışıksız kavşakta sola dönüş, dönel kavşağa giriş.
- **Ölçülenler:** kararın doğruluğu ve maliyeti, otomatikleşme, aktarım, ayrıca sürüş
  (çarpışma, varış, hız).

**Araştırma sorusu (rapordaki hali):**

> How do Soar's impasse-driven chunking and ACT-R's production compilation, together
> with utility and base-level learning, differ in explaining the shift from deliberate
> to automatic decisions when a driving agent repeatedly judges gaps in traffic on a
> highway, at an intersection and at a roundabout?

**Hipotezler:**

- **H1, iki model de hızlanır:** Öğrenme açıkken karar maliyeti düşer, kapalıyken düşmez.
- **H2, eğri biçimi farklıdır (birincil):** Soar bir impasse'ten sonra bir anda otomatikleşir;
  ACT-R kademeli.
- **H3, değişkenlik farklıdır:** ACT-R'da aynı durumun maliyeti değişir, Soar'da değişmez.
- **H4, aktarım bilgiye bağlıdır:** Kavşak ve dönel kavşak aynı olguları kullandığı için
  birinde yapılan pratik diğerine, otoyol pratiğinden daha çok yarar.
- **H5, öğrenme sürüşü iyileştirir:** Düşünme kısaldıkça sürüş referans sürücüye yaklaşır.

---

## 2. Karar günlüğü

| No | Tarih | Karar | Gerekçe |
| --- | --- | --- | --- |
| D1 | 15.12.2026 | Ana mimari **Soar**. | Impasse → substate → chunking döngüsü "önce düşün, sonra otomatik" geçişini doğrudan üretiyor. |
| D2 | 21.12.2026 | Karşılaştırma modeli **ACT-R**; ikisi de uygulanır ve aynı görevde koşar. CLARION karşılaştırması düştü (raporda yalnızca bir paragraf). | Hocanın önerisi; aynı fenomen için farklı mekanizma (chunking ve production compilation). |
| D3 | 15.12.2026 | *(Yerine D21 geçti.)* Görev: sinyalize kavşakta **tek karar anı**. Kapsam dışı: algılama, sürekli kontrol, rota planlama, çok araçlı etkileşim. | Guideline odaklı ve yanıtlanabilir bir bilişsel soru istiyor. |
| D4 | 15.12.2026 | Algı soyut: girdiler sembolik bölmeler (bin) halinde verilir ve hatasız kabul edilir. | Soar sembolik çalışır; chunk genelliği temsile bağlıdır. |
| D5 | 15.12.2026 | Soar: sarı ışıkta go/stop **tie impasse**, alt durumda deterministik değerlendirme, `chunk always`. | §5.5 |
| D6 | 21.12.2026 | ACT-R: production compilation + utility learning + base-level learning. **Resmî ACT-R** yazılımı kullanılır; pyactr kullanılmaz. | pyactr'de production compilation yok; bu mekanizma H2 için şart. |
| D7 | 21.12.2026 | **Adil karşılaştırma:** iki model aynı alan bilgisini (aynı tablolar), aynı senaryo sırasını ve aynı seed'leri kullanır. Bilgi `env/knowledge.py`'den üretilir. | Farkın mimariden geldiğini gösterebilmek için. |
| D8 | 21.12.2026 | Deney 2 × 2: mimari (Soar, ACT-R) × öğrenme (kapalı, açık), ayrıca wet transfer blokları. | §7 |
| D9 | 21.12.2026 | Birincil ölçü **göreli maliyet** (her modelin kendi 1. bloğuna göre %). Soar'ın ms çevirisi (karar döngüsü × 50 ms) yalnızca ikincil ve etiketli. | Birimler farklı; 50 ms varsayımı Laird (2022b)'ye dayanır. |
| D10 | 21.12.2026 | *(Yerine D21 geçti.)* **highway-env ikinci katman:** `intersection` ortamı (işaretsiz kavşak, boşluk kabulü), aynı iki ajan bir algı adaptörüyle bağlanır. Ana deney önce tamamlanır. | Ekolojik test ve sunum videosu; ancak ortamda trafik ışığı yok. |
| D11 | 21.12.2026 | highway-env'e trafik ışığı **eklenmeyecek**. | Diğer araçların da ışığa uyması gerekir; 1–2 haftalık ve riskli iş. |
| D12 | 15.12.2026 | İnsan verisi toplanmaz; "ampirik olarak doğrulandı" denmez. Sonuç dili: "bu mekanizma bu davranışı üretebilir". | Guideline kuralı. |
| D13 | 22.12.2026 | *(Yerine D22 geçti.)* Fizik tablosunun sayısal parametreleri §5.1'deki gibi sabitlendi. | Referans politikanın elle yazılması yerine formülden türetilmesi için. |
| D14 | 22.12.2026 | ACT-R, hazır uygulama ve `actr.py` yerine **resmî 7.27.7 kaynak kodundan** (tek iş parçacıklı yapı, SBCL) derlenir; Python ile stdin/stdout üzerinden konuşur. §5.6'daki ilk iki maddenin **yerine geçti**. Kurulum: `python -m tools.setup_actr`. | Hazır uygulama macOS 27'de açılmıyor (sabit bellek adresi sistemle çakışıyor). Tek iş parçacıklı yapı ek kütüphane ve port istemez, paralel koşar. Kurulum Hafta 7 iziyle doğrulandı. |
| D15 | 22.12.2026 | Ortak çekirdeği (`env/`, `tools/gen_knowledge.py`, testler) ACT-R tarafı yazar. Soar üreticisi ve ajanı SOAR dalında eklenir. highway katmanı sembolik deneyden sonra yapılır. | İş bölümü; D7 ve D10. |
| D16 | 22.12.2026 | *(Yerine D24 geçti.)* Denemeler **karıştırılmış desteden** çekilir (deste bitmeden konfigürasyon tekrarlanmaz). Sarı destesi 36, diğer deste 72 konfigürasyon. | Her sarı konfigürasyon koşu başına 5–6 kez görülür; K3 konfigürasyonlar arasında karşılaştırılabilir olur. |
| D17 | 22.12.2026 | ACT-R'da belirtilmeyen değerler: tabloda olmayan her parametre **ACT-R varsayılanında** (`:iu 0`, `:nu 0`, `:tt 2.0`). Olguların önceki kullanımı 10 kez / 1000 s. Öğrenme kapalıyken aktivasyon oturum başındaki değerde (−0.46) sabit. ACT-R seed'i = koşu seed'i + 1. | Varsayılanlar araştırmacı serbestliğini azaltır. −0.46, hiç kullanılmayan olgunun bile oturum boyunca eşiğin (−2) üstünde kalmasını sağlar. ACT-R 0 seed'ini kabul etmez. |
| D18 | 22.12.2026 | *(Yerine D26 geçti.)* Kriterlerin işlemsel tanımları **öğrenme açık deneyden önce** `analysis/criteria.py` içinde sabitlendi (dosyanın başındaki açıklama). ACT-R'da `time_ms` = tuşa basılana kadar geçen süre; motor süresini içermeyen `decision_ms` ayrı dosyada yardımcı ölçüdür. | §8'deki kurallar değişmedi, yalnızca hesaplanışları netleşti. |
| D19 | 22.12.2026 | *(Sarı ışık deneyine aitti, arşivde.)* Ana sonuçlar görüldükten **sonra** keşif koşuları eklendi (`analysis/sensitivity.py`: parametre duyarlılığı ve 40 blokluk pratik; `k2_same_mix.csv`: blokların deneme karışımı eşitlenmiş maliyet). Kriterler yalnızca ana koşulardan hesaplanır; ana parametreler değişmedi. | ACT-R'da K2 sağlanmadı (%72,6; hedef ≤ %60) ve K3'te otomatik karara hiç ulaşılmadı. Keşif koşuları nedenini açıklar: sonuç, olguların önceden ne kadar iyi bilindiği varsayımına bağlı. Raporda ayrı ve etiketli verilir. |
| D20 | 22.12.2026 | Hedef bitiş **24.12.2026 Perşembe**. Görevler ve takvim `PROGRESS.md`'de izlenir; §10'daki tarihlerin **yerine geçti**. | Kullanıcının kararı. highway-env katmanının bu takvimde bırakılması yalnızca öneridir, onay bekliyor (`PROGRESS.md`, Q1). |
| D21 | 23.12.2026 | **Yeni görev:** highway-env'in **highway**, **intersection** ve **roundabout** senaryoları. Karşılaştırma yalnızca bu üçüyle yapılır. Sarı ışık deneyi PR'dan çıkarıldı; `archive/yellow-light` dalında duruyor. | Kullanıcının ve Kürşat'ın ortak kararı. Kürşat'ın Soar kodu zaten highway-env üzerinde. Araştırma sorusu (otomatikleşme) korunur. |
| D22 | 23.12.2026 | Üç senaryo tek soruya indirgenir: **"Bu boşluk bu hızda yeterli mi?"** İki model aynı 4 ipucunu (`env/cues.py`), aynı 27 olguyu (`env/knowledge.py`) ve aynı alt düzey kontrolü kullanır. Olgular formülden hesaplanır. | D7: fark mimariden gelmeli. Ortak soru, senaryolar arası aktarımı da ölçülebilir kılar. |
| D23 | 23.12.2026 | **Düşünmek zaman alır:** cevap gelene kadar araç önceki kararı uygular. Eski E1 uzantısının yerine geçti, artık ana koşul. Soar için süre = karar döngüsü × 50 ms. | Öğrenmeyi sürüşe bağlar; Kürşat'ın koşucusunda da varsayılan böyle. |
| D24 | 23.12.2026 | Bir koşu = bir sürücü, 10 blok × 5 bölüm. Karar yalnızca durum değişince ve en erken 0,6 s sonra sorulur. 10 koşu, trafik seed'i 1000–1499; ayar seed'i 0–99. Öğrenme açıkken sonda bir aktarım bloğu. | Aynı durumda art arda karar saymamak; ayar ve değerlendirme trafiğini ayırmak. |
| D25 | 23.12.2026 | `intersection-v0` ve `roundabout-v0` kullanılır (`v2`/`v1` değil). | highway-env 1.12.2'nin yeni sürümlerinde bazı araçlar geri geri gidiyor ve yapay kazalara yol açıyor. |
| D26 | 23.12.2026 | K1–K7 yeni göreve göre yazıldı ve değerlendirme koşularından **önce** commit edildi (`7b2dd72`, `analysis/criteria.py`). Eşikler (K1 %95, K2 %60 ve ±%10) eskisiyle aynı. | Sonuca göre kriter seçmemek. K2 baştan aynı karışımla ağırlıklandırılır; sarı ışık deneyinde bu eksikti. |
| D27 | 23.12.2026 | Bütün kararlar ve bölümler `results/data/` altında sıkıştırılmış olarak **git'e girer**. | Her iki taraf da diğerinin yazılımını kurmadan karşılaştırma yapabilsin. |
| D28 | 23.12.2026 | ACT-R kurallarında olumsuz koşul (`- slot değer`) kullanılmaz; "kimse yok" boş alanla gösterilir. | ACT-R olumsuz koşullu kuralları derlemiyor; model sessizce hiç öğrenmiyordu. Test: `tests/test_actr.py`. |
| D29 | 23.12.2026 | İlk değerlendirme koşuları **geçersiz sayıldı ve silindi**; deney düzeltmeden sonra baştan koşuldu. Kriterler ve parametreler değişmedi. | highway-env'in kavşak ortamı diğer araçların sınıf ayarlarını bütün işlem için değiştiriyor; aynı işlemde sonra koşan bölümler farklı trafik görüyordu. `make_env` artık ayarları her bölümde geri alıyor (`tests/test_driving.py`). |
| D30 | 26.12.2026 | Kürşat'ın Soar modeli (`SOAR` dalı, `9eb3bc2`, `soar-actr-karsilastirma/` klasörü) bu deponun kök yapısına alındı. Kriterler ve `env/` değişmedi. | Tek kod tabanı. Tablolar ham veriden yeniden üretildi; Soar'ın bütün kararları, modelin yazılı kurallarını izleyen bağımsız bir vekille aynı trafikte birebir tekrarlandı. |
| D31 | 26.12.2026 | Final raporu: `report/project_report.docx`, hocanın şablonuyla. Soar'ın sağlamadığı K2 ve K4 (kavşak) "sağlanmadı" diye raporlandı. Sonradan eklenen ölçüler (`analysis/compare.py`) keşif olarak etiketlendi. | §7: kriterler sonuçtan sonra değişmez. |

**Açık kararlar (kullanıcıya veya hocaya sorulacak):** `PROGRESS.md` içindeki Q listesi.

---

## 3. Depo yapısı

```
env/
  knowledge.py       # TEK KAYNAK: ipuçları, olgular, referans karar
  scenarios.py       # highway-env ortamları (Kürşat'ın dosyası + intersection, roundabout)
  adapter.py         # otoyol algısı (Kürşat)
  cues.py            # ortam → 4 ipucu; karar → highway-env eylemi (iki model için ortak)
  agent_api.py       # Result ve Agent: iki modelin uyduğu arayüz
  runner.py          # deney: python -m env.runner --arch actr|soar|reference
agents/
  reference_agent.py # tabloyu hatasız ve süresiz uygulayan sürücü
  actr/              # driver-model.lisp (model), bridge.lisp, actr_agent.py, generated/
  soar/              # gap_agent.py, rules/gap.soar (karşılaştırma modeli) ve otoyol gösterimi
  base.py            # run_soar.py'nin eski arayüzü
tools/               # setup_actr.py, gen_knowledge.py
analysis/            # criteria.py, plots.py, diagram.py, scenes.py, compare.py, traces.py, sensitivity.py, demo.py
results/data/        # bütün kararlar ve bölümler (git'te)
results/summary/     # rapor tabloları     results/figures/  # rapor şekilleri
report/              # rapor metni (İngilizce), Türkçe çalışma notları, final raporu (project_report.docx)
run_soar.py, main.py # Kürşat'ın otoyol gösterimi
```

---

## 4. Görev tanımı (`env/knowledge.py`, `env/cues.py`)

| İpucu | Değerler | Anlamı |
| --- | --- | --- |
| `stream` | `lane`, `crossing` | `side` neyi gösteriyor: yan şerit mi, kesişen trafik mi |
| `ahead` | `none`, `long`, `medium`, `short` | Öndeki araçla zaman aralığı |
| `side` | aynı | Yan şeritteki ya da kesişen trafikteki boşluk |
| `speed` | `slow`, `medium`, `fast` | Kendi hızım: < 6 m/s, < 20 m/s, üstü |

Boşluk sınırları: 1,5 s, 3 s, 6 s. Kararlar: `go`, `wait`, `change`.

**27 olgu:** `follow` (öndekini takip), `cross` (kesişen trafiğin önünden geçme), `change`
(şerit değiştirme) × 3 boşluk × 3 hız → `safe` / `unsafe`. Formüller `needed_gap()` içinde.

**Referans karar** (`reference_decision`):

- Otoyol: önü boşsa ya da takip güvenliyse `go`; değilse yan şerit uygunsa `change`, değilse `wait`.
- Kavşaklar: kesişen boşluk ya da öndeki boşluk güvensizse `wait`, değilse `go`.

`facts_needed` 0 ise durum bir bakışta bellidir; 1 veya 2 ise düşünmek gerekir ("hard").
`situation()` kararda rolü olmayan ipuçlarını atar; K3 ve K4 bunu kullanır.

---

## 5. Modeller

**Ortak arayüz** (`env/agent_api.py`): `decide(cues) -> Result`, `feedback(correct)`,
`rest(seconds)`, `close()`. Koşucu modelin türünü bilmez.

### 5.1 ACT-R (`agents/actr/`)

- Resmî ACT-R 7.27.7, kaynak koddan (D14). 16 kural; `imaginal` = durum, `goal` = kontrol
  durumu, `retrieval` = olgu, `manual` = tuş (g = go, w = wait, c = change).
- Düşünme: `judge-lane` / `judge-crossing` bir olgu ister, gerekirse ikinci olgu istenir, sonra
  karar verilir. Olgu hatırlanamazsa `wait`.
- Parametreler: `:esc t :ans 0.25 :egs 0.5 :lf 0.5 :rt -2`; öğrenme açıkken `:epl t :ul t
  :bll 0.5 :alpha 0.2`. Diğerleri ACT-R varsayılanı. Ödül 10 / 0. Önceki kullanım 10 kez / 1000 s.

### 5.2 Soar (`agents/soar/`), Kürşat tarafından yazıldı

`soar_agent.py` yalnızca otoyol gösterimidir (sayısal girdi). Karşılaştırma modeli `gap_agent.py`:

- `agents/soar/gap_agent.py` içinde `SoarGapAgent(learning, seed)`; arayüz §5'teki gibi.
  `Result.impasse` mutlaka `True`/`False`; `steps` = karar döngüsü; `learned_total` = chunk sayısı.
- Girdi: 4 ipucu, **sembolik** WME olarak (sayı değil; chunk'lar yoksa aşırı özel olur).
- Düşünme gereken durumda birden çok operatör yalnızca `+` ile önerilir (`=` ve öncelik sayısı
  yok); tie impasse oluşur. Alt durumda olgular değerlendirilir ve üst duruma tercih yazılır.
- Olgular `tools/gen_knowledge.py` içinde `render_soar` ile üretilir (TARGETS), elle yazılmaz.
- `learning=True` → `chunk always`, `False` → `chunk never`. Kararlar arasında `init-soar`.
- Maliyet: önü boşsa 1 döngü; ilk karşılaşmada 3 (tek olgu) veya 4 (iki olgu); sonra hep 1.
- Koşu: `python -m env.runner --arch soar`, sonra `python -m analysis.criteria`,
  `python -m analysis.compare` ve `python -m analysis.plots`.

---

## 6. Deney düzeni

| Koşul | Koşu | Amaç |
| --- | --- | --- |
| actr off / on | 10'ar × 3 senaryo | H1–H5 |
| soar off / on | 10'ar × 3 senaryo | H1–H4; Soar deterministik olduğu için seed yalnızca trafiği değiştirir |
| reference | 10 × 3 senaryo | Ortak algı ve kontrolle en iyi sürüş |

- Aktarım bloğu (yalnızca on): intersection → roundabout, highway → roundabout,
  roundabout → intersection. Pratik yapmamış sürücünün 1. bloğuyla aynı trafikte karşılaştırılır.
- `results/data/{model}_decisions.csv.gz`: her karar bir satır. `{model}_episodes.csv`: her bölüm
  bir satır. `{model}_rules.csv.gz`: öğrenilen kurallar. `{model}_meta.json`: ayarlar ve sürümler.

---

## 7. Değerlendirme kriterleri (önceden tanımlı; sonuçtan sonra değiştirme)

Tam tanımlar `analysis/criteria.py` dosyasının başındadır.

| No | Kriter | Kural | Hipotez |
| --- | --- | --- | --- |
| K1 | Doğruluk | ACT-R ≥ %95, Soar %100 | İç kontrol |
| K2 | Pratik etkisi (düşünme gereken kararlar) | on: 10. blok ≤ %60; off: %90–110 | H1 |
| K3 | Otomatikleşme hızı (birincil) | ACT-R medyanı > Soar medyanı | H2 |
| K4 | Değişkenlik | Soar 0, ACT-R > 0 | H3 |
| K5 | Aktarım | Betimleyici | H4 |
| K6 | Öğrenilen kurallar | Betimleyici | Karşılaştırma |
| K7 | Sürüş (6–10. bloklar) | Betimleyici | H5 |

---

## 8. Kurulum ve komutlar

`README.md`. Değişiklikten sonra: `ruff check .`, `ruff format --check .`, `pytest -q`.
Kürşat'ın dosyaları kendi biçimini korur (`pyproject.toml`, `extend-exclude`).

---

## 9. Takvim

Görevler ve tarihler `PROGRESS.md`'dedir (D20).

---

## 10. Bilinen tuzaklar

**Soar:** Chunking varsayılan olarak kapalıdır. `=` tercihi tie impasse'i engeller. Alt durumda
rastgele seçim chunk oluşturmaz; sırayı `>` ile belirle. Sayısal girdi chunk'ları aşırı özel
yapar. `init-soar` chunk'ları korur, `excise` siler.

**ACT-R:** `reset` öğrenilenleri siler. Olumsuz koşullu kurallar derlenmez (D28). Yeni kural
düşük faydayla başlar; hemen kullanılmaması hata değildir.

**highway-env:** Kavşak ortamı araçların sınıf ayarlarını kalıcı değiştirir (D29); ortamı hep
`make_env` ile kur. `v1`/`v2` kavşaklarda araçlar geri gidebiliyor (D25). Kavşakta araç üretme
olasılığı her adımda uygulanır; karar sıklığı değişirse ölçekle. Diğer araçlar kendi aralarında
çarpışıp yolu kapatabilir (`others_crashed`). `requirements.txt` içindeki `pygame` ile
highway-env'in istediği `pygame-ce` aynı klasöre kurulur; birini kur.

**Genel:** Koşular sırasında dizüstünün kapağı kapanırsa Mac uyur ve deney durur.
Değerlendirme trafiğine (1000–1499) bakarak algı ayarlarını değiştirme.

---

## 11. Akademik kurallar (guideline)

- İnsan katılımcıdan veri yok. Sonuçlar "bu mekanizma bu davranışı üretebilir" diye
  ifade edilir; "insanlar böyle yapar" veya "ampirik olarak doğrulandı" denmez.
- Üretken yapay zekâ kullanımı (bu dosya ve Claude Code dahil) hocanın talimatına göre
  raporda beyan edilir.
- Ekipteki herkes kodun tamamını anlayıp sunumda cevap verebilmelidir; anlaşılmayan
  kod eklenmez.
- Rapor: 10–15 sayfa ana metin, referanslarla en çok 20 sayfa, APA kaynakça.

---

## 12. Temel kaynaklar

- Gazis, D., Herman, R., & Maradudin, A. (1960). The problem of the amber signal
  light in traffic flow. *Operations Research, 8*(1), 112–132.
- Logan, G. D. (1988). Toward an instance theory of automatization. *Psychological Review,
  95*(4), 492–527. (Otomatikleşme)
- Zgonnikov, A., Abbink, D., & Markkula, G. (2024). Should I stay or should I go? Cognitive
  modeling of left-turn gap acceptance decisions in human drivers. *Human Factors, 66*(5),
  1399–1413. (Boşluk kararı)
- Laird, J. E. (2022a). *Introduction to Soar*. arXiv:2205.03854.
- Laird, J. E. (2022b). *An analysis and comparison of ACT-R and Soar*. arXiv:2201.09305.
- Laird, J. E., Rosenbloom, P. S., & Newell, A. (1986). Chunking in Soar. *Machine
  Learning, 1*(1), 11–46.
- Anderson, J. R., et al. (2004). An integrated theory of the mind. *Psychological
  Review, 111*(4), 1036–1060.
- Taatgen, N. A., & Lee, F. J. (2003). Production compilation. *Human Factors, 45*(1), 61–76.
- Newell, A., & Rosenbloom, P. S. (1981). Mechanisms of skill acquisition and the law
  of practice.
- Salvucci, D. D. (2006). Modeling driver behavior in a cognitive architecture.
  *Human Factors, 48*(2), 362–380.
- Sumers, T. R., et al. (2024). Cognitive architectures for language agents. *TMLR*.
- Soar manual (procedural learning): https://soar.eecs.umich.edu/soar_manual/04_ProceduralKnowledgeLearning
- ACT-R yazılımı: http://act-r.psy.cmu.edu/software/
- highway-env: https://highway-env.farama.org/
