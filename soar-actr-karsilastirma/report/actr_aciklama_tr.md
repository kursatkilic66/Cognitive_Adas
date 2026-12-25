# ACT-R modeli: çalışma notu

Ekipteki herkesin ACT-R tarafını anlatabilmesi için kısa Türkçe açıklama. Rapor metni
[actr_results.md](actr_results.md) dosyasındadır. Sayılar `results/summary/` tablolarından gelir.

## 1. Bir dakikada proje

Sürücü highway-env simülasyonunda üç yerde sürüyor: **otoyol**, **ışıksız kavşak**, **dönel
kavşak**. Üçünde de aynı soruyu soruyor: *"Bu boşluk bu hızda yeterli mi?"* Başta düşünerek
karar veriyor, pratikle otomatikleşiyor. Biz bu geçişi iki mimaride karşılaştırıyoruz.

**İşin püf noktası:** Düşünmek zaman alıyor ve bu sırada araç yol almaya devam ediyor. Doğru ama
geç gelen bir cevap kazaya yol açabiliyor.

Görmek için: `python -m env.runner --arch actr --scenarios intersection --render`, ya da
[demo_intersection.gif](../results/figures/demo_intersection.gif) (solda ilk sürüş, sağda 50
sürüş sonrası).

## 2. Model bir kararı nasıl veriyor?

Model simülasyonu görmez, yalnızca 4 ipucu alır: `stream` (yan şerit mi, kesişen trafik mi),
`ahead` (önümdeki boşluk), `side` (gireceğim boşluk), `speed` (hızım).

| Durum | Ne yapar? | Süre |
| --- | --- | --- |
| Yakında kimse yok | Tek kural: devam et | yaklaşık 200–350 ms |
| Bir boşluğu tartmak gerekiyor | Bellekten bir bilgi hatırlar, karar verir | yaklaşık 1 s |
| İki boşluğu tartmak gerekiyor | İki bilgi hatırlar | yaklaşık 1,5–2,5 s |

Örnek (otoyol, hızlı, önümdeki boşluk orta, yan şerit açık): "Takip mesafem güvenli mi?" →
hayır. "Yan şeritteki boşluk yeterli mi?" → evet. **Şerit değiştir.** İlk seferde 2615 ms, çok
tekrardan sonra tek kuralla 200 ms.

Bilgi hatırlanamazsa güvenli cevap verilir: bekle.

## 3. Öğrenmeyi sağlayan üç mekanizma

- **Base-level learning:** Kullanılan bilgi daha hızlı hatırlanır.
- **Production compilation:** Art arda çalışan iki kural birleşir ve bilgi kuralın içine yazılır.
  Artık hatırlamaya gerek kalmaz.
- **Utility learning:** Yeni kural güven kazandıkça seçilir. Faydası 0'dan başlar ve her
  tekrarda eski kurala olan farkın %20'sini kapatır. Bu yüzden geçiş kademelidir.

## 4. Ne bulduk?

- **Doğruluk (K1):** bütün senaryolarda en az %99,9. Sağlandı.
- **Hızlanma (K2):** karar maliyeti başlangıcın %42–48'ine indi (hedef en çok %60). Sağlandı.
  Öğrenme kapalıyken değişmedi.
- **Otomatikleşme (K3):** bir durum ortanca 16. karşılaşmada ilk kez düşünmeden çözüldü. Soar
  sonucu bekleniyor.
- **Aktarım (K5):** kavşakta pratik yapan, dönel kavşağa neredeyse hazır başlıyor (%52). Otoyolda
  pratik yapmanın dönel kavşağa faydası yok (%104).
- **Sürüş (K7):** öğrenmeyle kaza oranı kavşakta %19,6'dan %4,0'a, otoyolda %11,2'den %4,0'a,
  dönel kavşakta %5,6'dan %1,2'ye indi.

## 5. Gelebilecek sorular

**İki koşul da aynı şeyi biliyorsa neden kaza oranı farklı?**
Fark bilgide değil, zamanda. Öğrenmeyen model otoyolda sürenin %70'ini düşünerek geçiriyor.
Cevap geldiğinde durum çoktan değişmiş olabiliyor.

**Neden kavşaktan dönel kavşağa aktarım var, otoyoldan yok?**
İkisi de "kesişen trafiğin önünden geçebilir miyim?" bilgisini kullanıyor. Model hangi senaryoda
olduğunu bilmiyor, yalnızca ipuçlarını görüyor; öğrendiği kural bu yüzden iki yerde de çalışıyor.
Otoyolda ise takip ve şerit değiştirme bilgisi öğreniliyor.

**Neden hiç %100 otomatik olmuyor?**
Pratikle hatırlamak da çok hızlanıyor. Yeni kuralın üstünlüğü küçüldüğü için gürültü bazen eski
yolu seçiyor.

**"Referans sürücü" ne işe yarıyor?**
Aynı bilgiyi hatasız ve hiç zaman harcamadan uyguluyor. Algı ve kontrolün ne kadar iyi
sürebildiğini gösteriyor: neredeyse hiç kaza yapmıyor. Demek ki modelin kazaları düşünme
süresinden geliyor.

**Sonuç varsayımlara bağlı mı?**
Yönü ve hedefi bağlı değil: denediğimiz bütün değerlerde K2 sağlanıyor. Büyüklüğü bağlı; sürücü
bilgileri baştan daha iyi biliyorsa kazanacağı daha az şey oluyor.

**Kriterleri sonuca göre mi seçtiniz?**
Hayır. Kriterler deneyden önce commit edildi. İlk koşularda simülatörün bir hatasını bulduk
(kavşak bölümleri sonraki trafiği değiştiriyordu), o sonuçları attık ve aynı kriterlerle baştan
koştuk.

**İnsanlar da böyle mi sürüyor?**
Bunu söyleyemeyiz. İnsan verisi yok. Yalnızca bu mekanizmaların böyle bir davranışı
üretebildiğini gösterdik. Süreler gerçek sürücü tepki süresi değildir.

**Neden iki kavşakta da `v0` sürümü?**
Yeni sürümlerde bazı araçlar geri geri gidiyor ve yapay kazalara yol açıyor.

## 6. Kod haritası

| Dosya | İçinde ne var? |
| --- | --- |
| [env/knowledge.py](../env/knowledge.py) | İpuçları, 27 olgu, doğru karar |
| [env/cues.py](../env/cues.py) | Simülasyon → ipuçları, karar → direksiyon ve gaz |
| [agents/actr/driver-model.lisp](../agents/actr/driver-model.lisp) | **Modelin kendisi:** parametreler ve 16 kural |
| [agents/actr/actr_agent.py](../agents/actr/actr_agent.py) | Python ile ACT-R arasındaki bağlantı |
| [env/runner.py](../env/runner.py) | Deney döngüsü |
| [analysis/criteria.py](../analysis/criteria.py) | K1–K7 hesapları |

## 7. Kendini dene

1. Kavşakta tek bir kararı baştan sona anlat (`results/summary/actr_traces.txt`, iz C).
2. Aynı dosyadaki E örneğinde öğrenmeyen model doğru cevap verdiği hâlde neden kaza yaptı?
3. Üç öğrenme mekanizmasını birer cümleyle açıkla.
4. Aktarım sonucunu (%52'ye karşı %104) açıkla.
5. Şekil 1, 2 ve 3'ü eksenlerini okuyarak yorumla.
