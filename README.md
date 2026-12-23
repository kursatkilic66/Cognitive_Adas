# SOAR ile highway-env'de araç sürme

Araç, `agents/soar/rules/driving.soar` dosyasındaki Soar IF-THEN kurallarıyla sürülür. Python yalnızca köprü görevi görür: durumu Soar'a yazar, Soar'ın kararını okur ve ortama iletir.

```
highway-env ──> adapter.py ──> input-link (^car ...) ──> Soar: öner → değerlendir → seç → uygula
     ▲                                                                       │
     └──────────── env.step(eylem) <── output-link (^command ^action ^rule) ◄┘
```

## 1. Windows kurulumu

Gereken: **64 bit Python 3.10–3.13** (python.org'dan). Soar ayrıca indirilmez, `soar-sml` paketinin içinde gelir.

PowerShell'de proje klasörüne gidin ve şunları çalıştırın:

```powershell
cd C:\Users\Kursat\Cognitive-Adas
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python test_soar_kurulum.py
```

Son komut `Soar sürümü: 9.6.x` ve `Kurulum tamam.` yazmalı.

> `Activate.ps1` "running scripts is disabled" hatası verirse bir kez şunu çalıştırın:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
> (ya da `cmd` içinde `.venv\Scripts\activate.bat` kullanın).

## 2. Çalıştırma

```powershell
# Pencerede gerçek zamanlı izle: 15 m/s ile başlar, 25 m/s hedefe çıkar, 30 s sürer
python run_soar.py --render

# Daha yavaş başla, daha uzun sür
python run_soar.py --render --start-speed 10 --duration 60

# Her adımda durumu, Soar'ın seçtiği kuralı ve aday kuralları yazdır
python run_soar.py --render --verbose --speeds 30

# Senaryolar: S1 ani engel, S2 ani fren yapan öndeki araç, S3 yolu kapatan yavaş araç
python run_soar.py --render --verbose --scenario obstacle
python run_soar.py --render --verbose --scenario follow
python run_soar.py --render --verbose --scenario slowlead

# Bol impasse gösterimi: yakın takip, 60 s, öğrenme kapalı
python run_soar.py --render --verbose --profile close --speeds 30 --seed 3 --duration 60 --learning off

# Öğrenme (chunking) açık
python run_soar.py --render --verbose --scenario follow --learning on

# Hız deneyi (görüntüsüz, hızlı): 5 hız × 10 bölüm
python run_soar.py --speeds 15 20 25 30 35 --episodes 10
python run_soar.py --scenario obstacle --speeds 15 20 25 30 35 --episodes 10
python run_soar.py --traffic light --speeds 20 30 40 --episodes 5
```

| Parametre | Anlamı |
|---|---|
| `--speeds` | Ego aracın hedef hızları (m/s). 25 m/s = 90 km/h, 35 m/s = 126 km/h |
| `--start-speed` | Başlangıç hızı (varsayılan 15 m/s). Kurallar aracı hedef hıza çıkarır |
| `--profile` | `normal` (varsayılan, deneyler bununla koşuldu) ya da `close`: öndeki araca daha yakın sürer (takip süresi 0.8 s, fren TTC 2 s, hızlanma için 22 m boş yol). `risky`: çok yakın takip ve geç fren (0.4 s, 1.2 s, 12 m, acil fren 0.8 s), çarpışma ihtimali yüksektir. İkisi de yalnızca gösterim içindir |
| `--duration` | Bölüm süresi, saniye (varsayılan 30) |
| `--fast` | `--render` ile pencereyi beklemeden hızlı oynatır |
| `--scenario` | `highway` (serbest sürüş), `obstacle` (S1), `follow` (S2), `slowlead` (S3) |
| `--learning` | `on` / `off`: SOAR chunking (öğrenme) açık ya da kapalı (varsayılan kapalı) |
| `--traffic` | `light` / `normal` / `dense` |
| `--episodes`, `--seed` | Her hız için bölüm sayısı ve ilk tohum. Aynı tohum aynı trafiği verir |
| `--verbose` | Her kararı yazdırır |
| `--watch 1` | Soar'ın kendi izini gösterir (seçilen operatörler). `--watch 5` en ayrıntılısıdır |
| `--no-delay` | Model süresi gecikmesini kapatır |

Her koşu `results/` klasörüne iki dosya yazar. `*.jsonl` her kararın durumunu, eylemini, döngü sayısını ve kural izini içerir. `*_summary.csv` bölüm başına metrikleri içerir: çarpışma, ortalama hız, hız dalgalanması, min. TTC, takip süresi, şerit değişimi, kabul edilen boşluk, tepki süresi, karar başına döngü, çatışmalı karar başına döngü ve öğrenilen chunk sayısı.

### Deneyler (3 senaryo × öğrenme açık/kapalı × 50 tohum)

```powershell
python run_experiments.py                     # 300 bölüm, yaklaşık 25 dakika
python run_experiments.py --no-delay          # gecikmesiz kontrol (results\experiments_no_delay)
python analysis\summarize.py results\experiments
```

`results\experiments\` içine her koşul için bir CSV, öğrenilen kurallar (`*_learned_rules.soar`), `summary.md` (tablolar, başarı kriterleri, Wilcoxon testleri) ve `h2_cycles.png` grafiği yazılır.

## 3. Dosyalar

| Dosya | Görevi | CoALA karşılığı |
|---|---|---|
| `env/adapter.py` | highway-env → sembolik durum (Tablo 4 alanları) | Algılama |
| `env/scenarios.py` | Ortam ayarları, S1–S3 senaryoları, zamanlama sabitleri | Ortam |
| `agents/base.py` | Ortak `DriverAgent` arayüzü (ACT-R ajanı da bunu uygular) | — |
| `agents/soar/soar_agent.py` | Python ↔ Soar köprüsü (SML) | Working memory I/O |
| `agents/soar/rules/driving.soar` | Sürüş kuralları | Procedural bellek |
| `run_soar.py` | Ortak koşturucu, gecikme uygulayıcı, metrikler, loglama | Karar döngüsü dış halkası |
| `run_experiments.py` | 50 tohumluk deney koşucusu | — |
| `analysis/summarize.py` | Sonuç tablosu, başarı kriterleri, H2 grafiği | — |

## 4. Soar kuralları nasıl çalışıyor

Her karar anında (0.2 s'de bir) Python, `^car` altına yeni durumu yazar ve `^step`'i artırır. Soar tarafında şunlar olur:

1. **Yorumlama (elaboration).** Ham sayılardan sembolik sonuçlar çıkar: `^hazard-close yes` (önde kaçılması gereken tehlike var), `^can-go left` (sol şerit boş ve şerit değişimi sürmüyor), `^better-lane left` (sol şerit daha açık). Bu, CoALA'daki *iç eylem: akıl yürütme* adımıdır.
2. **Öner.** Koşulu tutan her karar tablosu satırı bir `drive` operatörü önerir. Her operatör `^action`, `^rule` ve `^priority` taşır.
3. **Değerlendir.** Tek aday varsa (çoğunlukla K7 IDLE) doğrudan seçilir. Birden çok aday varsa ve hazır bir tercih kuralı yoksa Soar bir **çıkmaza (tie impasse)** girer ve bir **alt hedef** açar (`selection` durumu). Alt hedefte her aday bir `evaluate` operatörüyle tek tek değerlendirilir: güvenlik değeri, karar tablosundaki önceliktir. Değeri yüksek olan aday üst duruma tercih (`>`) olarak döner. T1 kuralı (eşitlikte fren > şerit değiştirme) elle yazılı, hazır bir tercih olarak kaldı.
4. **Seç ve uygula.** Soar'ın karar prosedürü bir operatör seçer. Uygulama kuralı output-link'e `^command ^action SLOWER ^rule K4` yazar. Aynı anda önerilen tüm adaylar da `^candidate` olarak yazılır; karar izi bunlardan oluşur.

| Kural | EĞER | O HALDE | Öncelik |
|---|---|---|---|
| K1 | TTC < 1.5 s ve iki yan şerit de dolu | SLOWER | 100 |
| K2 | tehlike yakın ve sol boş | LANE_LEFT | 90 |
| K3 | tehlike yakın, sol dolu, sağ boş | LANE_RIGHT | 90 |
| K4 | TTC < 3 s | SLOWER | 80 |
| K4b | takip süresi (headway) < 1.5 s | SLOWER | 75 |
| K5 | öndeki araç hedef hızdan 5 m/s yavaş, 60 m'den yakın, yan şerit boş ve daha açık | şerit değiştir (eşitlikte sol) | 50/49 |
| K6 | önde 60 m boş yol var ve hız hedefin altında | FASTER | 20 |
| K8 | hız hedefin 3 m/s üstünde | SLOWER | 15 |
| K7 | hiçbiri | IDLE | 0 |

"Tehlike yakın" iki durumu kapsar: duran engelin 25 m'den ya da 3 s'den yakın olması, ya da herhangi bir araçla TTC'nin 1.5 s'nin altına düşmesi.

**Plandaki tabloya göre değişiklikler** (ekip arkadaşınla konuşup ACT-R tarafına da aynen taşınmalı):

- **K4b eklendi.** Öndeki araca 1.5 s'den yakın takip edilirse yavaşlanıyor. Bu kural olmadan araç, sert fren yapan öndeki araca çarpıyordu.
- **K8 eklendi.** Hedef hızın üstündeyken yavaşlanıyor; farklı hız denemeleri için gerekli.
- **K2/K3 genişletildi.** Engel için 25 m sınırına ek olarak 3 s sınırı da var, çünkü 35 m/s'de 25 m yalnızca 0.7 s eder. Kaçış artık sert fren yapan araçlar için de çalışıyor.
- **K5'e "daha açık şerit" koşulu eklendi.** Bu koşul olmadan araç şeritler arasında zikzak çiziyordu.
- **K5 mesafesi 40 m'den 60 m'ye çıktı.** Önceden öndeki araç 40–60 m arasındayken ne sollama (K5) ne hızlanma (K6) tetikleniyordu; araç yavaş bir aracın arkasında takılı kalıyordu.

Bu tablo ACT-R tarafıyla henüz kesinleşmedi, eşikler geçici.

Eşiklerin tamamı `.soar` dosyasının başındaki `^params` bloğunda toplu duruyor. Bunlar ajanın dünya bilgisidir (CoALA'da semantic bilgi). Pilot deneyden sonra orada ayarlanıp dondurulabilir.

## 5. Öğrenme (chunking) ve H2

`--learning on` ile Soar'ın chunking mekanizması açılır. Alt hedefteki değerlendirme bir kez yapıldıktan sonra Soar bunu tek bir yeni kurala derler. Deneylerde öğrenilen kural şudur (`results\experiments\*_learned_rules.soar`):

```
sp {chunk*selection*compare*better*...
    (state <s1> ^name driving ^operator <o1> + ^operator <o2> +)
    (<o1> ^priority <p1>)
    (<o2> ^priority { <p2> < <p1> })
    -->
    (<s1> ^operator <o1> > <o2>)}
```

Yani ajan "iki aday varsa güvenlik değeri yüksek olanı seç" kuralını kendisi öğreniyor. Bundan sonra çatışmalar çıkmaza girmeden, 1 döngüde çözülüyor. Öğrenme kapalıyken her çatışma alt hedefte 4–6 döngü sürüyor (aday sayısına göre). Öğrenilen kurallar bölümler arasında korunur (`init-soar` onları silmez), yani 50 bölüm boyunca birikir.

Not: Soar'ın açıklama tabanlı chunking'i (EBC) sayıları genelleştirdiği için tek bir genel kural öğreniliyor, öğrenme ilk çatışmada tamamlanıyor. Bu, H2'nin "tekrarlarda döngü sayısı azalır" öngörüsünü destekliyor; ama azalma kademeli değil, tek adımda gerçekleşiyor. Raporda bu böyle yorumlanmalı.

### Sonuçlar (22 Aralık 2026, geçici eşiklerle)

Hedef hız 25 m/s, senaryo ve koşul başına aynı 50 tohum. Tam tablo: `results\experiments\summary.md`.

| Senaryo | Çarpışma, kapalı → açık | Tepki süresi (s), kapalı → açık | Döngü / çatışmalı karar, kapalı → açık |
|---|---|---|---|
| S1 Ani engel | 4/50 → 0/50 | 0.39 → 0.13 | 4.34 → 1.00 |
| S2 Araç takibi | 0/50 → 0/50 | 2.35 → 2.04 | 4.31 → 1.00 |
| S3 Yavaş araç | 0/50 → 0/50 | 1.90 → 1.69 | 4.01 → 1.01 |

Raporda dikkat edilecekler:

- S1'deki çarpışma farkı istatistiksel olarak anlamlı değil (kesin McNemar, p = 0.125). Döngü ve tepki süresi farkları anlamlı.
- Tablo 7'deki "min. TTC ≥ 1 s" ölçütü S1'de tutmuyor: öğrenme açıkken bile bölümlerin %92'sinde sağlanıyor. Bu tabloda ölçüt, bütün bölümler sağlıyorsa geçti sayıldı.
- S1'de öğrenme açıkken 5 bölümde araç engelin arkasında güvenle durup bekliyor. Ortalama hızın kapalı koşula göre düşük çıkmasının bir nedeni bu.
- S2'de ego çoğu bölümde öndeki araç fren yapınca şerit değiştirerek kaçıyor. Bölümlerin küçük bir kısmında frenden önce de şerit değiştiriyor; yani senaryo saf takip değil.
- S2 ve S3'te tepki süresi algı gecikmesi değildir. Kuralın eşiği (TTC, takip süresi) aşılana kadar geçen zamanı da içerir.
- Döngü başına 50 ms bir varsayımdır. Gecikmesiz kontrolde (`results\experiments_no_delay\summary.md`) öğrenme açık ve kapalı sürüşler aynıdır; sürüşteki farkın tamamı bu varsayımdan gelir.
- `results\ornek_*.csv` dosyaları eski kurallar ve eski zamanlamayla üretildi, raporda kullanılmamalı.

## 6. Zamanlama ve gecikme uygulayıcı (ACT-R ile ortak)

- Simülasyon **20 Hz**'de, yani 50 ms'lik karelerle ilerler. 1 kare = 1 Soar karar döngüsü.
- Ajan her **4 karede bir (0.2 s, 5 Hz)** karar verir.
- **Gecikme uygulayıcı:** Kararın model süresi `t_model` ise eylem `round(t_model / 50 ms)` kare **sonra** uygulanır. O zamana kadar araç önceki hedef hızını ve şeridini korur (highway-env'e IDLE gider). Örneğin 4 döngülük bir karar 200 ms sonra devreye girer. Önceden gecikme 0.2 s'lik adıma yuvarlandığı için 1–2 döngülük farklar kayboluyordu; artık her döngü sürüşe yansıyor.
- SOAR'da `t_model` = karar döngüsü sayısı × 50 ms. ACT-R ajanı `decide()` içinde kendi model süresini döndürmeli; koşturucu aynı şekilde uygular.
- **Karar döngüsü seridir:** ajan bir kararı uygulamadan yenisine başlamaz. Karar 200 ms ya da daha uzun sürerse sıradaki karar, eylem uygulandıktan sonraki ilk 0.2 s'lik ana kayar.
- `--no-delay` gecikmeyi kapatır. Bu kontrol koşusunda öğrenme açık ve kapalı sürüşler aynı olmalıdır; çünkü öğrenilen kural kararı değil, yalnızca karar süresini değiştirir.
- Tepki süresi = tehlikenin başladığı an → ilk kaçınma eyleminin **fiilen uygulandığı** an (gecikme dahil).

## 7. Sorun giderme

- **`ModuleNotFoundError: soar_sml`**: Sanal ortam etkin değil ya da Python 32 bit. `python -c "import struct; print(struct.calcsize('P')*8)"` çıktısı 64 olmalı.
- **Pencere açılmıyor ya da donuyor**: `--render` olmadan çalıştırın. Pencereyi kapatmak için terminalde Ctrl+C kullanın.
- **Kural dosyasında hata**: Hata mesajı Soar'ın ayrıştırıcı çıktısını gösterir. Kural adı ve satır orada yazar.
