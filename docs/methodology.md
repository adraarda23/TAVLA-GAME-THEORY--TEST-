# Metodoloji

## 1. Expectimax Matematiği

### 0.5-ply Yaklaşımı (Varsayılan)

Bir hamlinin beklenen değeri:
```
EV(s, m) = eval(apply(s, m)) + blot_exposure_penalty(apply(s, m))
```

Burada `blot_exposure_penalty` rakibin her olası zarıyla maruz kaldığımız risk tahminidir:
```
penalty = Σ_{blot_idx} Σ_{die=1}^{6} -0.5 × (1/die) × 1[rakip_at(blot_idx + die)]
```

### Full 1-ply (Tek Pozisyon Analizi İçin)

```
EV_1ply(s, m) = E_{d ~ dice}[eval(apply(apply(s, m), opp_best(s, d)))]
```

Burada `opp_best` rakibin optimal hamlesidir. Tüm 21 zar kombinasyonu üzerinden ağırlıklı ortalama.

### Neden 0.5-ply Yeterli?

Araştırma hedefi mutlak EV değil, stratejiler arası göreceli sıralamalardır. 0.5-ply:
- Stratejilerin göreceli avantajlarını korur
- 8ms/pozisyon performans sağlar (1-ply: ~3.3s/pozisyon)
- Blot exposure cezasıyla "rakip yanıtı" kısmen yaklaşık modellenir

## 2. Strateji Kategorizasyon Mantığı

Her yasal hamle için üç skor hesaplanır:

### AGGRESSIVE Skoru
```
agg = 10 × hits + 3 × hits + (-2) × own_blots_left + 2 × checkers_in_opp_home
```
- `hits`: Rakip blot vurma sayısı (en güçlü sinyal)
- `own_blots_left`: Hamle sonrası kalan kendi blot sayısı (ceza)
- `checkers_in_opp_home`: Rakip eve gönderilen pul sayısı

### DEFENSIVE Skoru
```
def = (-5) × own_blots_left + 4 × anchor_delta + 3 × shots_avoided + 2 × home_strength
```
- `anchor_delta`: Anchor strength değişimi
- `shots_avoided`: Azalan maruz kalma

### STRUCTURAL Skoru
```
str = 8 × new_points_made + 5 × prime_extension + 6 × key_points_made
```
- `new_points_made`: Kapatılan yeni noktalar
- `prime_extension`: Prime uzunluğu artışı
- `key_points_made`: Stratejik önem taşıyan noktalar (bar-point, 5-point vb.)

**Tie-breaking:** STRUCTURAL > DEFENSIVE > AGGRESSIVE

## 3. İstatistiksel Test Seçimi

### Welch t-testi (Varsayılan)

İki grup karşılaştırması için Welch t-testi kullanıldı çünkü:
- Gruplar eşit büyüklükte olmayabilir
- Varyanslar eşit olmayabilir
- Normal dağılım yaklaşımı yeterli büyük n için geçerli

### Cohen's d (Effect Size)

```
d = (μ_a - μ_b) / √((σ_a² + σ_b²) / 2)
```

Yorumlama:
- |d| < 0.2: önemsiz
- 0.2 ≤ |d| < 0.5: küçük
- 0.5 ≤ |d| < 0.8: orta
- |d| ≥ 0.8: büyük

### Confidence Intervals (%95)

Student t-dağılımı üzerinden:
```
CI = x̄ ± t_{α/2, n-1} × (s / √n)
```

## 4. Heuristic Katsayılarının Kaynağı

| Katsayı | Değer | Gerekçe |
|---------|-------|---------|
| W_PIP | 0.15 | Pip farkı önemli ama tek başına belirleyici değil |
| W_BLOT | -3.0 | Her blot ciddi risk; 3 puana değer |
| W_ANCHOR | 4.0 | Güçlü anchor = pozisyonel avantaj |
| W_HOME | 3.0 | Home board kapatma her noktada değer |
| W_PRIME | 5.0 | Prime uzun olduğunda güçlü baskı |
| W_BAR | -10.0 | Bar'daki pul en kötü durum |
| W_RACE | 8.0 | Temas yoksa pip farkı kritik |

Katsayılar tune edilmemiştir. Analiz için göreceli doğruluğu yeterlidir.

## 5. Limitations ve Assumptions

1. **Katsayı optimizasyonu yok**: Sabit heuristic ağırlıkları kullanıldı. Farklı katsayılar farklı bulgulara yol açabilir.

2. **0.5-ply yaklaşım**: Tam 1-ply expectimax yerine kullanıldı (performans nedeniyle). Mutlak EV değerleri yaklaşık.

3. **Rastgele self-play örnekleme**: Pozisyon havuzu random oyunlardan üretildi. Gerçek expert oyunlarından üretilmiş havuz daha temsili olurdu.

4. **Faz tespiti heuristik**: Oyun fazı (race, holding, vb.) kurala dayalı tespitle belirlendi. Bazı borderline pozisyonlar yanlış kategorize edilebilir.

5. **Hamle limiti**: Her pozisyon için en fazla 50 unique hamle üretildi. Nadir hamle kombinasyonları gözden kaçabilir.
