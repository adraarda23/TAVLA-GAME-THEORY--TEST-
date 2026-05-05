# Strateji Tanımları

## AGGRESSIVE (Saldırgan)

Rakibi zayıflatmayı, tempo kazanmayı ve pozisyonel baskı uygulamayı önceliklendiren hamleler.

### Formal Tanım
Aşağıdaki özelliklerden en az birini taşıyan hamle aggressive olarak sınıflandırılır:
- Rakibin blot'unu vurur (bara gönderir) → en güçlü sinyal
- Rakibin home board'una pul gönderir
- Kendi blot bırakır ama tempo kazanır

### Skor Formülü
```
agg = 10 × hits + 3 × hits + (-2) × own_blots_left + 2 × checkers_in_opp_home
```

### Ne Zaman Kullanılır?
- Rakip birden fazla blot bırakmışsa
- Rakip home board'unu henüz kapatmamışsa
- Erken ve orta oyunda tempo farkı kritikse

---

## DEFENSIVE (Savunmacı)

Güvenli pozisyon tutmayı, kendi blotlarını minimize etmeyi ve rakibin saldırılarını engellemeyi önceliklendiren hamleler.

### Formal Tanım
Aşağıdaki özelliklerden en az birini taşıyan hamle defensive olarak sınıflandırılır:
- Hiç blot bırakmaz
- Mevcut anchor'ı güçlendirir
- Rakibin doğrudan vurma şansını azaltır

### Skor Formülü
```
def = (-5) × own_blots_left + 4 × anchor_delta + 3 × shots_avoided + 2 × home_strength
```

### Ne Zaman Kullanılır?
- Pip count dezavantajında "holding game" yapılıyorsa
- Backgame durumunda
- Kendi home board'u henüz eksikse

---

## STRUCTURAL (Yapısal)

Uzun vadeli pozisyonel avantaj kurmayı — prime oluşturmayı, önemli noktaları kapatmayı ve builder pozisyonlar oluşturmayı önceliklendiren hamleler.

### Formal Tanım
Aşağıdaki özelliklerden en az birini taşıyan hamle structural olarak sınıflandırılır:
- Yeni nokta kapatır (≥2 pul)
- Prime uzatır (ardışık kapalı noktalar)
- Stratejik noktalara (5-point, bar-point) taşır

### Skor Formülü
```
str = 8 × new_points_made + 5 × prime_extension + 6 × key_points_made
```

### Ne Zaman Kullanılır?
- Early midgame'de yapı kurulurken
- Rakip home board'a girmeden önce prime kurmak için
- Uzun vadeli holding game planında

---

## Sınır Vakalar

### Hem Aggressive hem Structural
Rakip blot vururken aynı zamanda bir nokta kapatıyorsa → her iki skoru da hesapla, yüksek olanı seç.

### Pass (Boş Hamle)
Bar'dan girememe veya hareket edememe → DEFENSIVE olarak sınıflandırılır.

### Tie-Breaking
Tüm skorlar eşitse: STRUCTURAL > DEFENSIVE > AGGRESSIVE önceliği.
Gerekçe: Yapısal hamleler en uzun vadeli fayda sağlar.
