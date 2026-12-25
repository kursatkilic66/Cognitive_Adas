# Soar modeli: çalışma notu

Soar tarafını anlatabilmek için kısa Türkçe açıklama. ACT-R'ın karşılığı
[actr_aciklama_tr.md](actr_aciklama_tr.md), rapor metni [soar_results.md](soar_results.md)
dosyasındadır. Sayılar `results/summary/` tablolarından gelir.

## 1. Model bir kararı nasıl veriyor?

Model, ACT-R ile aynı 4 ipucunu görür: `stream`, `ahead`, `side`, `speed`.

| Durum | Ne yapar? | Maliyet |
| --- | --- | --- |
| Yakında kimse yok | Yalnızca `go` önerilir ve seçilir | 1 döngü |
| Bir boşluğu tartmak gerekiyor | Çıkmaza girer, alt durumda bir bilgiye bakar | 3 döngü |
| İki boşluğu tartmak gerekiyor | Çıkmaza girer, iki bilgiye bakar | 4 döngü |
| Aynı durum tekrar gelince (öğrenme açık) | Öğrenilen kural doğrudan karar verir | 1 döngü |

Örnek (otoyol, hızlı, önümdeki boşluk orta, yan şerit açık):

1. `go`, `wait` ve `change` önerilir. Aralarında tercih yoktur: **tie impasse** (çıkmaz).
2. Soar bir alt durum (substate) açar. "Takip mesafem güvenli mi?" → hayır.
3. "Yan şeritteki boşluk yeterli mi?" → evet. Üst duruma "`change` en iyisi" tercihi döner.
4. **Şerit değiştir.** 4 döngü sürdü. Öğrenme açıksa aynı durum ikinci kez 1 döngüde çözülür.

## 2. Öğrenme: chunking

Alt durum bir sonuç üretince Soar, o sonuca götüren akıl yürütmeyi tek bir kurala çevirir:
"hızlıysam, önümdeki boşluk orta ve yan şerit açıksa → `change`". Kural bir kez oluşur, hemen
kullanılır ve unutulmaz. ACT-R'da ise derlenen kural düşük faydayla başlar ve eski yolla yarışır.

## 3. Ne bulduk?

- **Doğruluk (K1):** %100. Sağlandı.
- **Hızlanma (K2):** son blok ilk bloğun %66–89'u; hedef en çok %60. **Sağlanmadı.** Soar çoğu
  durumu daha ilk blokta öğrendiği için başlangıç değeri zaten düşük.
- **Otomatikleşme (K3, ana ölçüt):** her durum ikinci karşılaşmada otomatik. ACT-R'da ortanca 16.
  Sağlandı.
- **Değişkenlik (K4):** aynı durum hep aynı döngüde çözülüyor. Kavşakta ölçüt **sağlanmadı**: iki
  nadir durum ilk kez son blokta görüldü.
- **Aktarım (K5):** kavşak ile dönel kavşak arasında var (%70–71), otoyoldan dönel kavşağa yok (%100).
- **Sürüş (K7):** öğrenmeyle otoyolda kaza %3,6'dan %0'a indi, kavşaklarda değişmedi (%0,8).

## 4. Gelebilecek sorular

**Soar ACT-R'dan daha mı güvenli sürüyor?**
Bunu söyleyemeyiz. Soar'da düşünmek 0,15–0,2 s, öğrenmesiz ACT-R'da 1,2–2,2 s sürüyor. İkisi de
varsayım. Her modeli kendi öğrenmesiz hâliyle karşılaştırıyoruz.

**K2 sağlanmadıysa Soar öğrenmiyor mu?**
Öğreniyor. Öğrenmesiz sürücüyle karşılaştırınca son blokta maliyet %29–34'e iniyor (Şekil 4). Bu ek
ölçüyü sonuçları gördükten sonra ekledik ve raporda öyle yazdık.

**27 bilgi neden semantic memory'de değil de kural olarak duruyor?**
Tasarım tercihi. Alt durumda kullanılan bilgi chunk'ın içine yazılıyor; ACT-R'da derlenen kural da
bilgiyi içine alıyor. Soar'ın ayrı bir semantic memory'si var, bu modelde kullanmadık.

**İnsan bir kerede öğrenir mi?**
Bunu göstermedik, insan verisi yok. Laird (2022b), insan öğrenmesini modellerken kuralların birkaç kez
öğrenildikten sonra kullanılması için Soar'ı değiştirmek gerektiğini yazıyor.

**Neden 10 sürücü var, model deterministik değil mi?**
Evet, deterministik. Sürücüler yalnızca karşılaştıkları trafikte farklı.

**ACT-R'daki duyarlılık analizi neden Soar'da yok?**
Orada denenen ayarlar (önceki kullanım sayısı, öğrenme hızı, gürültü) Soar modelinde bulunmuyor.

**`run_soar.py` ile bu model aynı mı?**
Hayır. O, sayısal girdiyle çalışan otoyol gösterimi (`driving.soar`). Karşılaştırmada `gap.soar` kullanılıyor.

## 5. Kod haritası

| Dosya | İçinde ne var? |
| --- | --- |
| [agents/soar/rules/gap.soar](../agents/soar/rules/gap.soar) | **Modelin kendisi:** 22 kural |
| [agents/soar/generated/knowledge.soar](../agents/soar/generated/knowledge.soar) | 27 olgu, `env/knowledge.py`'den üretilir |
| [agents/soar/gap_agent.py](../agents/soar/gap_agent.py) | Python ile Soar arasındaki bağlantı |
| [analysis/compare.py](../analysis/compare.py) | Ek karşılaştırma tabloları, Şekil 4, izler |

## 6. Kendini dene

1. `fig0_soar_model.png` üzerinde tek bir kararı baştan sona anlat.
2. Impasse, substate ve chunk kavramlarını birer cümleyle açıkla.
3. K2'nin neden sağlanmadığını açıkla.
4. Şekil 2'de Soar çizgisi neden dik, ACT-R çizgisi neden kademeli?
5. Kaza oranlarını iki model arasında neden doğrudan karşılaştırmıyoruz?
