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

# S1 ani engel senaryosu
python run_soar.py --render --verbose --scenario obstacle --speeds 25

# Hız deneyi (görüntüsüz, hızlı): 5 hız × 10 bölüm
python run_soar.py --speeds 15 20 25 30 35 --episodes 10
python run_soar.py --scenario obstacle --speeds 15 20 25 30 35 --episodes 10
python run_soar.py --traffic light --speeds 20 30 40 --episodes 5
```

| Parametre | Anlamı |
|---|---|
| `--speeds` | Ego aracın hedef hızları (m/s). 25 m/s = 90 km/h, 35 m/s = 126 km/h |
| `--start-speed` | Başlangıç hızı (varsayılan 15 m/s). Kurallar aracı hedef hıza çıkarır |
| `--duration` | Bölüm süresi, saniye (varsayılan 30) |
| `--fast` | `--render` ile pencereyi beklemeden hızlı oynatır |
| `--scenario` | `highway` (S2+S3) veya `obstacle` (S1 ani engel) |
| `--traffic` | `light` / `normal` / `dense` |
| `--episodes`, `--seed` | Her hız için bölüm sayısı ve ilk tohum. Aynı tohum aynı trafiği verir |
| `--verbose` | Her kararı yazdırır |
| `--watch 1` | Soar'ın kendi izini gösterir (seçilen operatörler). `--watch 5` en ayrıntılısıdır |
| `--no-delay` | Model süresi gecikmesini kapatır |

Her koşu `results/` klasörüne iki dosya yazar. `*.jsonl` her adımın durumunu, eylemini ve kural izini içerir. `*_summary.csv` bölüm başına metrikleri (çarpışma, ortalama hız, min. TTC, şerit değişimi, tepki süresi, karar başına döngü) içerir.

## 3. Dosyalar

| Dosya | Görevi | CoALA karşılığı |
|---|---|---|
| `env/adapter.py` | highway-env → sembolik durum (Tablo 4 alanları) | Algılama |
| `env/scenarios.py` | Ortam ayarları, hız, S1 engel ekleme | Ortam |
| `agents/base.py` | Ortak `DriverAgent` arayüzü (ACT-R ajanı da bunu uygular) | — |
| `agents/soar/soar_agent.py` | Python ↔ Soar köprüsü (SML) | Working memory I/O |
| `agents/soar/rules/driving.soar` | Sürüş kuralları | Procedural bellek |
| `run_soar.py` | Ortak koşturucu, metrikler, loglama | Karar döngüsü dış halkası |

## 4. Soar kuralları nasıl çalışıyor

Her simülasyon adımında (0.2 s) Python, `^car` altına yeni durumu yazar ve `^step`'i artırır. Soar tarafında şunlar olur:

1. **Yorumlama (elaboration).** Ham sayılardan sembolik sonuçlar çıkar: `^hazard-close yes` (önde kaçılması gereken tehlike var), `^can-go left` (sol şerit boş ve şerit değişimi sürmüyor), `^better-lane left` (sol şerit daha açık). Bu, CoALA'daki *iç eylem: akıl yürütme* adımıdır.
2. **Öner.** Koşulu tutan her karar tablosu satırı bir `drive` operatörü önerir. Her operatör `^action`, `^rule` ve `^priority` taşır.
3. **Değerlendir.** Tercih kuralları devreye girer. `higher-priority` kuralı güvenliği hızın önüne koyar, T1 kuralı ise eşitlikte freni şerit değiştirmeye tercih eder.
4. **Seç ve uygula.** Soar'ın karar prosedürü bir operatör seçer. Uygulama kuralı output-link'e `^command ^action SLOWER ^rule K4` yazar. Aynı anda önerilen tüm adaylar da `^candidate` olarak yazılır; karar izi bunlardan oluşur.

| Kural | EĞER | O HALDE | Öncelik |
|---|---|---|---|
| K1 | TTC < 1.5 s ve iki yan şerit de dolu | SLOWER | 100 |
| K2 | tehlike yakın ve sol boş | LANE_LEFT | 90 |
| K3 | tehlike yakın, sol dolu, sağ boş | LANE_RIGHT | 90 |
| K4 | TTC < 3 s | SLOWER | 80 |
| K4b | takip süresi (headway) < 1.5 s | SLOWER | 75 |
| K5 | öndeki araç hedef hızdan 5 m/s yavaş, 40 m'den yakın, yan şerit boş ve daha açık | şerit değiştir (eşitlikte sol) | 50/49 |
| K6 | önde 60 m boş yol var ve hız hedefin altında | FASTER | 20 |
| K8 | hız hedefin 3 m/s üstünde | SLOWER | 15 |
| K7 | hiçbiri | IDLE | 0 |

"Tehlike yakın" iki durumu kapsar: duran engelin 25 m'den ya da 3 s'den yakın olması, ya da herhangi bir araçla TTC'nin 1.5 s'nin altına düşmesi.

**Plandaki tabloya göre değişiklikler** (ekip arkadaşınla konuşup ACT-R tarafına da aynen taşınmalı):

- **K4b eklendi.** Öndeki araca 1.5 s'den yakın takip edilirse yavaşlanıyor. Bu kural olmadan araç, sert fren yapan öndeki araca çarpıyordu.
- **K8 eklendi.** Hedef hızın üstündeyken yavaşlanıyor; farklı hız denemeleri için gerekli.
- **K2/K3 genişletildi.** Engel için 25 m sınırına ek olarak 3 s sınırı da var, çünkü 35 m/s'de 25 m yalnızca 0.7 s eder. Kaçış artık sert fren yapan araçlar için de çalışıyor.
- **K5'e "daha açık şerit" koşulu eklendi.** Bu koşul olmadan araç şeritler arasında zikzak çiziyordu.

Eşiklerin tamamı `.soar` dosyasının başındaki `^params` bloğunda toplu duruyor. Bunlar ajanın dünya bilgisidir (CoALA'da semantic bilgi). Pilot deneyden sonra orada ayarlanıp dondurulabilir.

## 5. Model süresi

Her karar, harcanan Soar karar döngüsü sayısı × 50 ms olarak hesaplanır. Şu an her karar 1 döngü, yani 50 ms sürüyor; bu da 0.2 s'lik adım içinde kalıyor. Chunking veya alt hedefler (impasse) eklendiğinde döngü sayısı değişecek. H2 hipotezi tam olarak bunu ölçüyor (`cycles_per_decision` sütunu).

## 6. Sorun giderme

- **`ModuleNotFoundError: soar_sml`**: Sanal ortam etkin değil ya da Python 32 bit. `python -c "import struct; print(struct.calcsize('P')*8)"` çıktısı 64 olmalı.
- **Pencere açılmıyor ya da donuyor**: `--render` olmadan çalıştırın. Pencereyi kapatmak için terminalde Ctrl+C kullanın.
- **Kural dosyasında hata**: Hata mesajı Soar'ın ayrıştırıcı çıktısını gösterir. Kural adı ve satır orada yazar.
