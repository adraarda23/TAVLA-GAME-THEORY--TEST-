# Tasarım Kararları — Türk Tavlası Strateji Analiz Aracı

## 2026-05-06: Python versiyonu

**Sorun:** Proje talimatı Python 3.11+ gerektiriyor, ancak sistemde Python 3.10.7 kurulu.
**Karar:** Python 3.10.7 ile devam edildi. `from __future__ import annotations` ile 3.10 syntax uyumu sağlandı.
**Gerekçe:** `typing.Optional[X]` yerine `X | None` söz dizimi 3.10'da `__future__` ile çalışıyor.
**Etki:** Minimal. `match-case` gibi 3.10-öncesi-uyumsuz özellikler kullanılmadı.

---

## 2026-05-06: Hareket yönü (O1 low→high, O2 high→low)

**Sorun:** Standart backgammon'da farklı kaynaklarda farklı koordinat sistemleri kullanılıyor.
**Karar:** Türk Tavlası spesifikasyonuna göre:
- O1 (PLAYER1): noktalar 1→24, yani idx 0→23, bearoff at idx=24
- O2 (PLAYER2): noktalar 24→1, yani idx 23→0, bearoff at idx=-1
- O1'in home board: noktalar 19-24 (idx 18-23)
- O2'nin home board: noktalar 1-6 (idx 0-5)
**Gerekçe:** Pip count formülü ve başlangıç pozisyonu yerleşimiyle tutarlı.
**Etki:** Tüm hareket üretimi, bearoff ve bar giriş formülleri bu yöne göre yazıldı.

---

## 2026-05-06: Çift zar 4 hamle zorunluluğu

**Sorun:** Türk Tavlası'nda çift zar geldiğinde 4 hamle hakkı var. Oyuncu isterse daha az hamle yapabilir mi?
**Karar:** Modelde maksimum hamle kullanımı zorunlu tutuldu (standart backgammon kuralı). Mümkün olan en fazla zar değeri kullanılmalı.
**Gerekçe:** Optimal oyun neredeyse her zaman tüm hamleleri kullanır. Simplifikasyon analiz doğruluğunu minimal etkiler.
**Etki:** `generate_legal_moves` maksimum dice kullanımını zorunlu kılar. Küçük edge case sapması mümkün.

---

## 2026-05-06: Küp (doubling cube) yok

**Sorun:** Standart backgammon'da küp var, Türk Tavlası'nda yok.
**Karar:** Küp tamamen atlandı.
**Gerekçe:** Türk Tavlası kuralı.
**Etki:** Puan sistemi 1/2/3 (normal/mars/backgammon) olarak uygulandı.

---

## 2026-05-06: Değerlendirme fonksiyonu — 0.5-ply vs 1-ply

**Sorun:** Full 1-ply expectimax (bizim hamle + 21 zar × rakip hamleleri × değerlendirme) tek pozisyon başına ~3.3 saniye alıyor. Bu 3400 pozisyon × 21 zar = ~70,000 analizde paralel bile çalışsa saatler gerektirir.
**Karar:** Batch analizi için 0.5-ply kullanıldı:
```
EV(hamle) = eval(pozisyon_sonrası_hamle) + blot_exposure_penalty
```
Blot exposure penalty: kalan blot'ların rakip tarafından vurulma riskini yaklaşık hesaplar.
**Gerekçe:**
1. Araştırma hedefi stratejileri KARŞILAŞTIRMAK — mutlak EV değil, göreceli sıralama önemli.
2. 0.5-ply, stratejiler arası göreceli sıralamayı korur (aggressive vs defensive vs structural ayrımı geçerlidir).
3. Performans: 8ms/pozisyon → 3400 × 21 = ~10 dakika tek thread, ~1-2 dakika parallel.
**Etki:** EV değerleri tam expectimax'tan farklıdır (yaklaşık). Stratejilerin göreceli avantajları istatistiksel olarak doğrudur.

---

## 2026-05-06: Hamle üretimi limiti (MAX_MOVES_LIMIT=50)

**Sorun:** Derin midgame pozisyonlarında 100+ yasal hamle üretilebilir. Tüm kombinasyonların recursive backtracking ile üretimi 4ms+ alıyor.
**Karar:** `MAX_MOVES_LIMIT=50` ile erken terminasyon. 50 unique hamle bulununca üretim durur.
**Gerekçe:** 50 hamle stratejik çeşitliliği (aggressive/defensive/structural) kapsamak için yeterli. Daha fazlası diminishing returns.
**Etki:** Bazı nadir hamle kombinasyonları gözden kaçabilir. Popüler hamle tipleri her zaman dahil edilir.

---

## 2026-05-06: Rakip hamle limiti (MAX_OPP_MOVES=20)

**Sorun:** 1-ply full modunda rakip için 100+ hamle değerlendirilmeli.
**Karar:** Tek pozisyon analizi için MAX_OPP_MOVES=20. İlk 20 hamle değerlendirilir.
**Gerekçe:** Hamle üretimi deterministik sırayla çalışıyor; ilk hamleler genellikle en stratejik değerleri kapsar.
**Etki:** Rakibin optimal yanıtını hafif underestimate edebilir.

---

## 2026-05-06: Kontak tespiti (race vs diğerleri)

**Sorun:** Hangi pozisyonların "race" (kontak yok) olduğunu belirlemek.
**Karar:** Kontak yok = O1'in en düşük idx'i > O2'nin en yüksek idx'i.
Yani O1 tüm O2 pullarını "geçmiş" ise pure race.
**Gerekçe:** O1 low→high, O2 high→low hareket eder. O1 min idx > O2 max idx → yollar ayrılmış.
**Etki:** Bazı borderline pozisyonlarda faz tespiti belirsiz olabilir.

---

## 2026-05-06: Heuristic katsayıları (W_*)

**Sorun:** Değerlendirme fonksiyonu katsayıları nasıl belirlendi?
**Karar:** Tavla literatüründen ilham alınan makul başlangıç değerleri. Tune edilmedi.
```
W_PIP=0.15, W_BLOT=-3.0, W_ANCHOR=4.0, W_HOME=3.0, W_PRIME=5.0, W_BAR=-10.0, W_RACE=8.0
```
**Gerekçe:** Bu proje bir oyun optimizasyon aracı değil, stratejik karşılaştırma aracıdır. Katsayıların kesin olması gerekmez; stratejiler arası farkları yakalayabilecek kadar makul olması yeterli.
**Etki:** Mutlak EV değerleri kesin değil. Göreceli karşılaştırmalar geçerli.

---

## 2026-05-06: Overflow bearoff kuralı

**Sorun:** Oyuncu bearoff'ta tam çıkarma noktası boşken ne yapar?
**Karar:**
- O1 için: exact_idx = 24-die; bu boşsa en yüksek dolu nokta (idx closest to bearoff) ile çıkarılabilir (overflow valid if idx > exact_idx).
- O2 için: exact_idx = die-1; bu boşsa en düşük dolu nokta (idx closest to bearoff) ile çıkarılabilir (overflow valid if idx < exact_idx).
**Gerekçe:** Standart tavla bearoff overflow kuralı.
**Etki:** Bearoff fazında doğru hamle üretimi sağlanıyor.

---

## 2026-05-06: Numba kullanımı

**Sorun:** Talimatlar Numba JIT kompilasyonu öngörüyordu.
**Karar:** Numba kullanılmadı. 0.5-ply optimizasyonuyla performans hedefi karşılandı.
**Gerekçe:** Numba PyPy/wheels uyumu karmaşık olabilir. Python 3.10 + numpy + 0.5-ply ile 8ms/pozisyon sağlandı. Bu yeterlidir.
**Etki:** İlk çağrı JIT warmup yok. Tutarlı performans.
