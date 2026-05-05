# Rapor Yorumlama Kılavuzu

## Bu Rapor Nasıl Okunur?

### Heatmap (Strateji Matrisi)
Y ekseni = oyun fazı, X ekseni = zar tipi (low/mid/high).
Her hücre: o (faz, zar) senaryosunda en avantajlı strateji.

**Örnek:** "RACE × high → STRUCTURAL" = Race pozisyonunda yüksek zar geldiğinde yapısal hamleler ortalama en yüksek EV'yi veriyor.

### EV (Expected Value) Tablosu
| Değer Aralığı | Anlam |
|--------------|-------|
| +10 ile +100 | Güçlü avantaj |
| 0 ile +10 | Hafif avantaj |
| -10 ile 0 | Hafif dezavantaj |
| -100 ile -10 | Güçlü dezavantaj |

**Not:** EV değerleri görecelidir — rakip de iyi oynuyor varsayılıyor.

---

## P-Değeri Nasıl Yorumlanır?

P-değeri, "iki stratejinin aslında eşit olduğu" sıfır hipotezi altında gözlemlenen farkın ne kadar olasılıklı olduğunu gösterir.

| p-değeri | Anlamlılık |
|----------|-----------|
| p < 0.001 | Çok güçlü kanıt (***) |
| p < 0.01 | Güçlü kanıt (**) |
| p < 0.05 | Anlamlı (*) |
| p ≥ 0.05 | Yetersiz kanıt — stratejiler benzer davranıyor |

**Dikkat:** p < 0.05 tek başına yeterli değil; sample boyutu ve effect size da önemli.

---

## Effect Size (Cohen's d) Ne Demek?

Cohen's d, iki grup ortalaması arasındaki farkı standart sapma cinsinden ölçer.

| |d| | Pratik Anlam |
|------|--------------|
| < 0.2 | Önemsiz fark |
| 0.2 – 0.5 | Küçük fark — dikkatli oyunda nadiren belirleyici |
| 0.5 – 0.8 | Orta fark — açıkça hissedilir avantaj |
| > 0.8 | Büyük fark — bu stratejide ciddi kazanç |

---

## Bu Sonuçların Pratik Anlamı Ne?

### "Race pozisyonlarında DEFENSIVE avantajlı (p<0.001, d=0.45)"
→ Race'de güvenli oynamak, saldırıdan orta düzeyde daha iyi. Oyunda: pip avantajınız varsa blot bırakmayın.

### "Blitz pozisyonlarında AGGRESSIVE baskın (p<0.001, d=0.8+)"
→ Erken saldırıda yüksek baskı stratejisi büyük avantaj. Oyunda: fırsat varsa rakip blot'u vurun.

### "Holding pozisyonunda anlamlı fark yok"
→ Holding game'de üç strateji de benzer sonuç veriyor. Oyunda: bağlama durumu diğer faktörlere bağlı.

---

## Güven Aralığı Ne Demek?

%95 CI = [3.2, 4.8] anlamı: Bu senaryoda AGGRESSIVE stratejisinin ortalama EV değerinin %95 olasılıkla 3.2 ile 4.8 arasında olduğunu tahmin ediyoruz.

Dar CI → kesin sonuç (çok veri var).
Geniş CI → belirsizlik (az veri veya yüksek varyans).

---

## Sınırlamalar

1. Analiz heuristic bir değerlendirme fonksiyonuna dayanıyor — mükemmel oynayan insan veya güçlü AI referans alınmadı.
2. Pozisyon havuzu random self-play'den üretildi — expert oyun pozisyonlarından farklı.
3. Bazı nadir fazlar (backgame, vb.) daha az örnekle temsil edildi.
