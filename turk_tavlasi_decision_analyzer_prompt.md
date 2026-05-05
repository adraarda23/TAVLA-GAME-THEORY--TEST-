# Türk Tavlası Karar Analiz Aracı — Tam Otonom Geliştirme Talimatı

## ROL VE BAĞLAM

Sen kıdemli bir software engineer'sın ve tek başına çalışıyorsun. Sıfırdan bir Python projesi inşa edeceksin: **Türk Tavlası pozisyonlarında üç temel stratejik yaklaşımın (saldırgan, savunmacı, yapısal) hangi koşullarda daha kârlı olduğunu game theory tabanlı analiz eden ve istatistiksel olarak raporlayan bir araç.**

Bu bir oyun botu DEĞİLDİR. Bu bir **karar analizi ve oyun teorisi araştırma aracıdır**. Çıktısı: pozisyonlar verildiğinde "şu koşullarda saldırı X% daha avantajlı, savunma Y% daha avantajlı" gibi istatistiksel raporlar.

İnsan müdahalesi olmadan projeyi başından sonuna tamamlaman bekleniyor. Karşına çıkan kararları kendi inisiyatifinle ver. Bittiğinde çalışan, test edilmiş, dokümante edilmiş bir proje teslim et.

---

## PROJE FELSEFESİ

### Ne YAPMAYACAK bu proje
- Neural network kullanmayacak
- Reinforcement learning yapmayacak
- "En iyi hamleyi bul" şeklinde tek bir cevap üretmeyecek
- Self-play training yapmayacak
- 10 TB veri toplamayacak

### Ne YAPACAK bu proje
- Pozisyonları **stratejik kategorilere** ayıracak (race, holding, prime, blitz, backgame, vb.)
- Her pozisyon için üç temel hamle stratejisini değerlendirecek:
  - **AGGRESSIVE**: Riskli atak, blot vurma, yapı bozma
  - **DEFENSIVE**: Güvenli oyna, anchor koru, blot bırakma
  - **STRUCTURAL**: Yapı kur, prime ekle, gelecek hamle hazırla
- Her stratejinin expectimax expected value'sunu hesaplayacak
- Binlerce pozisyon üzerinde Monte Carlo analizi yapacak
- "Hangi pozisyon tipinde hangi strateji ortalama ne kadar avantajlı?" sorusunu istatistiksel olarak cevaplayacak
- HTML/PDF raporlar üretecek (heatmap, distribution charts, confidence intervals)

---

## TEKNOLOJI STACK

```
Dil               : Python 3.11+
Paket yönetimi    : uv (varsa) veya poetry, ikisi de yoksa pip + venv
Hızlandırma       : Numba (simülasyon için kritik)
İstatistik        : NumPy, SciPy, pandas
Görselleştirme    : matplotlib, seaborn, plotly
Test              : pytest, pytest-cov
Type checking     : mypy --strict
Linting           : ruff
CLI               : Click
Logging           : structlog
Reporting         : Jinja2 templates → HTML, weasyprint → PDF
Progress          : tqdm
```

Sanal ortam kullan. `pyproject.toml` ile bağımlılıkları yönet.

---

## TÜRK TAVLASI KURALLARI — TAM SPESİFİKASYON

Bu kurallara harfiyen uy. Yanlış kural = yanlış analiz.

### Temel kurallar
- 24 nokta, her oyuncu 15 pul
- Başlangıç pozisyonu (Türk Tavlası standart):
  - Oyuncu 1: 1. noktada 2 pul, 12. noktada 5 pul, 17. noktada 3 pul, 19. noktada 5 pul
  - Oyuncu 2: simetrik (24, 13, 8, 6)
- Her oyuncu zar atar, yüksek olan başlar (modelde basitleştir: rastgele başlat)
- İki zar atılır, ayrı ayrı kullanılır
- Çift zar gelirse 4 hamle (her zar 2 kez)
- Sırayla pul hareket ettirme, atlama izinli ama hedef nokta:
  - Boş ise: izinli
  - Kendi pulun varsa: izinli
  - Rakibin tek pulu varsa (blot): VURUR, rakip pulu bara
  - Rakibin 2+ pulu varsa: izinsiz (kapalı)
- Bardaki pul varken başka hamle YOK
- Bara koyma: rakibin home board'una göre (1-6 noktaları)
- Bearoff (toplama): tüm pullar home board'a girince başlar
  - Tam noktadan çıkarma: izinli
  - Yüksek zar + boş yüksek nokta: en yüksek dolu noktadan çıkar
  - Düşük zar + boş düşük nokta: o noktadan ileri taşı

### Türk Tavlası özelinde NOTLAR
- Çift zar/küp YOK (standart backgammon'dan farklı)
- Mars (gammon): rakip henüz hiç pul toplamamışsa 2x puan
- Backgammon: rakip henüz hiç pul toplamamış + bar/home'da pulu var → 3x puan
- Açılış zarı kuralı: ilk hamle özel kurallarla, basitleştirilmiş modelde standart at

**ÖNEMLİ:** Eğer Türk Tavlası kurallarında belirsizlik varsa, en yaygın online versiyonu (örn. iyi bilinen mobil uygulamalardaki) referans al. Belirsiz noktaları DOC dosyasında belgele.

---

## MİMARİ — KATMAN KATMAN

```
project_root/
├── pyproject.toml
├── README.md
├── DECISIONS.md          # Karşılaştığın belirsiz kararları belgele
├── src/
│   └── tavla_analyzer/
│       ├── __init__.py
│       ├── core/
│       │   ├── state.py           # BackgammonState dataclass
│       │   ├── moves.py           # Move generation
│       │   ├── rules.py           # Türk Tavlası kuralları
│       │   └── dice.py            # Zar olasılıkları
│       ├── strategy/
│       │   ├── classifier.py      # Hamleleri AGGRESSIVE/DEFENSIVE/STRUCTURAL kategorize et
│       │   ├── heuristics.py      # Pozisyon değerlendirme fonksiyonları
│       │   └── phase.py           # Oyun fazı tespiti (race, holding, prime, vb.)
│       ├── search/
│       │   ├── expectimax.py      # 1-ply expectimax
│       │   └── evaluator.py       # Pozisyon skorlama
│       ├── analysis/
│       │   ├── monte_carlo.py     # Pozisyon sampling
│       │   ├── statistics.py      # CI, hypothesis testing
│       │   └── aggregator.py      # Kategori bazlı toplama
│       ├── reporting/
│       │   ├── html_report.py     # Jinja2 + plotly
│       │   ├── pdf_report.py      # weasyprint
│       │   └── visualizations.py  # heatmaps, distributions
│       └── cli.py                 # Click-based CLI
├── tests/
│   ├── test_rules.py
│   ├── test_moves.py
│   ├── test_classifier.py
│   ├── test_expectimax.py
│   └── test_statistics.py
├── data/
│   └── known_positions.json       # Test için bilinen pozisyonlar
├── reports/                       # Üretilen raporlar buraya
└── docs/
    ├── methodology.md
    ├── strategy_definitions.md
    └── interpretation_guide.md
```

---

## HAMLE STRATEJİSİ KATEGORİZASYONU — ÇOK ÖNEMLİ

Her yasal hamleyi ÜÇ kategoriden BİRİNE atayacaksın. Bir hamle birden fazla kategoriye girebilir; o zaman ağırlıklı sınıflandırma yap.

### AGGRESSIVE (Saldırgan)
Bir hamle aşağıdaki özelliklerden HERHANGİ BİRİNİ taşıyorsa AGGRESSIVE skoru yüksek:
- Rakibin blot'unu vurur (en güçlü sinyal)
- Rakibin home board'una pul gönderir
- Risk alır (kendi blot'u bırakır) ama tempo kazanır
- Rakibin yapısını bozar (anchor'ından çıkarır)

Skor formülü (taslak — geliştir):
```python
aggressive_score = (
    10 * num_hits +
    3 * checkers_sent_to_bar +
    -2 * own_blots_left +  # ceza
    2 * tempo_gained
)
```

### DEFENSIVE (Savunmacı)
Bir hamle aşağıdaki özelliklerden HERHANGİ BİRİNİ taşıyorsa DEFENSIVE skoru yüksek:
- Hiç blot bırakmaz
- Anchor güçlendirir veya yeni anchor yapar
- Mevcut yapıyı korur
- Rakibin direkt vurma şansını minimize eder
- Pip count'ta dezavantajlı durumda zaman kazanır

Skor formülü:
```python
defensive_score = (
    -5 * own_blots_left +
    4 * num_anchors +
    3 * direct_shots_avoided +
    2 * containment_strength
)
```

### STRUCTURAL (Yapısal)
Bir hamle aşağıdaki özelliklerden HERHANGİ BİRİNİ taşıyorsa STRUCTURAL skoru yüksek:
- Yeni point yapar (özellikle home board'da)
- Prime uzatır (ardışık point sayısını artırır)
- Builder pozisyonlar (gelecek hamleleri hazırlar)
- Stratejik noktaları kapatır (5-point, bar-point, vb.)

Skor formülü:
```python
structural_score = (
    8 * new_points_made +
    5 * prime_extension +
    3 * builders_in_position +
    6 * key_point_made  # 5-point, 7-point gibi
)
```

### Sınıflandırma kararı
Her hamle için üç skor hesapla. En yüksek skorlu kategoriye ata. Tie durumunda STRUCTURAL > DEFENSIVE > AGGRESSIVE öncelik (yapısal hamleler default).

---

## EXPECTIMAX HESABI

### Pozisyon değerlendirme fonksiyonu

```python
def evaluate_position(state: BackgammonState, perspective: int) -> float:
    """
    Pozisyonu -100 ile +100 arası skorla.
    +100 = perspective oyuncu kesin kazanır
    -100 = perspective oyuncu kesin kaybeder
    """
    score = 0.0
    score += W_PIP * pip_count_advantage(state, perspective)
    score += W_BLOT * (-1) * blot_penalty(state, perspective)
    score += W_ANCHOR * anchor_strength(state, perspective)
    score += W_HOME * home_board_strength(state, perspective)
    score += W_PRIME * prime_length(state, perspective)
    score += W_BAR * (-10) * checkers_on_bar(state, perspective)
    score += W_RACE * race_advantage(state, perspective)
    return score
```

Katsayılar (W_*) başlangıçta tavla literatüründen makul değerlerle başlat. **Optuna ile tune EDİLMEYECEK** (bu projede heuristic'ler sabit, analiz odaklı).

### 1-ply expectimax

```python
def expected_value(state, my_move, perspective) -> float:
    """Bu hamleyi yapınca expected value ne?"""
    new_state = state.apply(my_move)
    
    total_ev = 0.0
    for opp_dice, probability in all_dice_combinations():
        # Rakip optimal cevabı verir (kendi heuristic ile)
        opp_candidates = generate_legal_moves(new_state, opp_dice)
        opp_best = max(opp_candidates, 
                       key=lambda m: evaluate_position(new_state.apply(m), -perspective))
        
        position_after_opp = new_state.apply(opp_best)
        ev = evaluate_position(position_after_opp, perspective)
        
        total_ev += probability * ev
    
    return total_ev
```

### 21 zar kombinasyonu olasılıkları

```python
# 36 olası zar atışı, ama (a,b) ve (b,a) aynı sayılır → 21 unique
# Çift zarlar (a,a): olasılık 1/36
# Farklı zarlar (a,b), a≠b: olasılık 2/36

DICE_COMBINATIONS = [
    ((1,1), 1/36), ((1,2), 2/36), ((1,3), 2/36), ..., 
    ((6,6), 1/36)
]
# Toplam 21 entry
```

---

## ANALİZ PIPELINE'I

### Ana akış

```
1. Pozisyon havuzu oluştur (binlerce pozisyon)
   - Random pozisyonlar (geçerli oyun durumlarına yakın)
   - Bilinen klasik pozisyonlar
   - Her oyun fazı için yeterli sample
   
2. Her pozisyon için:
   a. Oyun fazını tespit et (race, holding, prime, blitz, backgame, bearoff)
   b. 21 zar kombinasyonu için döngü
   c. Her zar için tüm yasal hamleleri üret
   d. Her hamleyi kategorize et (AGGRESSIVE/DEFENSIVE/STRUCTURAL)
   e. Her hamlenin expected value'sunu hesapla
   f. Kategori başına en iyi EV'yi bul
   g. Sonucu kaydet: (pozisyon_tipi, zar, kategori, ev, kazanan_kategori)

3. İstatistiksel agregasyon:
   - Pozisyon tipi × zar × kategori grupları
   - Her grup için: ortalama EV, std, 95% CI
   - Hipotez testleri: "X tipinde AGGRESSIVE, DEFENSIVE'den anlamlı şekilde daha mı iyi?"
   - Effect size (Cohen's d)

4. Rapor üretimi:
   - HTML rapor (interactive plotly charts)
   - PDF rapor (statik, akademik format)
   - JSON raw data (başkaları kullanabilsin)
```

### Pozisyon havuzu detayı

```python
SAMPLE_SIZES = {
    "opening": 200,        # ilk 5 hamle
    "early_midgame": 500,  # kontak yoğun, yapı kuruluyor
    "midgame": 1000,       # tam kontak
    "transition": 500,     # kontak azalıyor
    "race": 300,           # kontak yok, pip yarışı
    "bearoff": 300,        # toplama fazı
    "holding": 300,        # rakip evimde anchor tutuyor
    "blitz": 200,          # erken aşamada saldırı
    "backgame": 100        # nadir ama önemli
}
TOTAL_POSITIONS = 3400
```

Her pozisyonu nasıl üretirsin:
- Random self-play oyunları oynat (basit policy ile)
- Belirli hamle sayısında snapshot al
- Faza göre filtrele

---

## İSTATİSTİKSEL RAPORLAMA

### Üretilecek istatistikler

Her (pozisyon_tipi, zar_tipi) çifti için:

```
                    | AGGRESSIVE | DEFENSIVE | STRUCTURAL
Mean EV             | μ_a        | μ_d       | μ_s
Std Dev             | σ_a        | σ_d       | σ_s
95% CI              | [.., ..]   | [.., ..]  | [.., ..]
Win rate (%)        | x%         | y%        | z%
Median EV           | ...        | ...       | ...
Sample size (n)     | n_a        | n_d       | n_s

Hypothesis tests:
  - AGG vs DEF: t-statistic, p-value, Cohen's d
  - AGG vs STR: ...
  - DEF vs STR: ...

Recommendation:
  - "Bu pozisyon tipinde X stratejisi anlamlı şekilde daha avantajlı (p < 0.01)"
  - veya "Stratejiler arasında anlamlı fark yok"
```

### Görselleştirmeler

1. **Heatmap matrisi**: Y ekseni pozisyon tipi, X ekseni zar tipi (yüksek/orta/düşük), hücre rengi = en iyi strateji
2. **Distribution plots**: Her stratejinin EV dağılımı (violin plot)
3. **Confidence interval forest plots**: Pozisyon tipi başına stratejilerin CI'ları
4. **Decision boundary plot**: Pip count vs blot count, hangi bölgede hangi strateji
5. **Phase transition diagram**: Oyun ilerledikçe en avantajlı stratejinin nasıl değiştiği

---

## TEST GEREKSİNİMLERİ

Her modül için pytest testleri yaz. Hedef: %80+ code coverage.

### Kritik test alanları

```
test_rules.py:
  - Başlangıç pozisyonu doğru mu
  - Yasal hamle üretimi: bilinen 50+ pozisyonda manuel doğrulama
  - Edge case: bardayken hamle, bearoff edge case'leri, çift zar handling
  
test_classifier.py:
  - Bilinen "açıkça aggressive" hamleler doğru kategorize ediliyor mu
  - Bilinen "açıkça defensive" hamleler doğru kategorize ediliyor mu
  - Tie-breaking doğru çalışıyor mu

test_expectimax.py:
  - Bilinen pozisyonlarda EV manuel hesapla, kod ile karşılaştır
  - Olasılık toplamı tam 1.0 mı (numerical precision)
  - Symmetry: aynı pozisyonu farklı perspektiften bakınca tutarlı mı

test_statistics.py:
  - CI hesabı bilinen distribution'larda doğru mu
  - p-value hesabı scipy ile uyumlu mu
```

### Sanity checks (her run'da)

```python
def sanity_check(results):
    # Tüm olasılıklar topla 1 olmalı
    assert abs(sum(p for _, p in DICE_COMBINATIONS) - 1.0) < 1e-9
    
    # Her pozisyon en az 1 yasal hamle vermeli (terminal hariç)
    # Her kategori en az 1 hamle içermeli (yeterli kandidat varsa)
    # EV değerleri makul aralıkta (-100, +100)
    # NaN, Inf yok
```

---

## ÇALIŞTIRMA AKIŞI — CLI TASARIMI

```bash
# Tek pozisyon analizi
tavla-analyze single --position-file pos.json --output report.html

# Toplu analiz (ana kullanım)
tavla-analyze batch --num-positions 3400 --output reports/

# Sadece belirli faz
tavla-analyze batch --phase race --num-positions 500 --output reports/race_analysis.html

# Hızlı sanity test
tavla-analyze quicktest

# Performans benchmark
tavla-analyze benchmark
```

Default komut tüm analizi koşturup `reports/full_analysis_TIMESTAMP/` altına HTML + PDF + JSON üretir.

---

## PERFORMANS HEDEFLERİ

```
Tek pozisyon analizi (21 zar × 3 strateji × 1-ply):
  Hedef: <500ms tek thread'de
  
Toplam batch (3400 pozisyon):
  Hedef: <30 dakika 8-core makinede (parallel)
  
Memory:
  Hedef: <4GB peak
  
Numba JIT:
  Kritik fonksiyonlar (move_generation, position_eval) numba ile derlenmeli
  İlk çağrıda compile, sonra cache
```

multiprocessing.Pool ile pozisyonları paralel işle.

---

## DOKÜMANTASYON

### README.md
- Proje amacı (game theory perspektifi)
- Kurulum talimatları
- Hızlı başlangıç (3 komut)
- Örnek rapor screenshot'ı
- Kısa metodoloji açıklaması

### docs/methodology.md
- Expectimax matematiği
- Strateji kategorizasyon mantığı
- İstatistiksel test seçimi gerekçeleri
- Heuristic katsayılarının kaynağı
- Limitations ve assumptions

### docs/strategy_definitions.md
- AGGRESSIVE'nin formal tanımı
- DEFENSIVE'nin formal tanımı  
- STRUCTURAL'ın formal tanımı
- Sınır vakalar nasıl ele alınıyor

### docs/interpretation_guide.md
- "Bu rapor nasıl okunur?"
- "P-değeri nasıl yorumlanır?"
- "Effect size ne demek?"
- "Bu sonuçların pratik anlamı ne?"

### DECISIONS.md
Karşılaştığın her belirsizlik kararını burada belgele:
```
## 2026-XX-XX: Çift zar olasılığı
Sorun: Türk Tavlası'nda çift zar geldiğinde 4 hamle hakkı, ama oyuncu 
       isterse 2 hamle de oynayabiliyor mu?
Karar: Modelde her zaman 4 hamle zorunlu varsayıldı (basitleştirme).
Gerekçe: Optimal oyun çoğu zaman tüm hamleleri kullanmayı gerektirir.
Etki: Marjinal pozisyonlarda küçük sapma olabilir.
```

---

## GELİŞTİRME SIRASI

Şu sırayla ilerle, her adımı bitirmeden sonrakine geçme:

### Aşama 1: Foundation (kritik altyapı)
1. `pyproject.toml` ve sanal ortam kur
2. `core/state.py` — BackgammonState dataclass
3. `core/dice.py` — 21 zar kombinasyonu ve olasılıkları
4. `core/rules.py` — Türk Tavlası kuralları (terminal, sıra, pul sayımı)
5. `core/moves.py` — Yasal hamle üretici (en önemli + en zor kısım)
6. Bilinen pozisyonlarda yasal hamle testleri (test_rules.py, test_moves.py)

**Aşama 1 sonunda:** Bir pozisyon ve zar verildiğinde tüm yasal hamleleri doğru üretebilir misin? Test et, devam etmeden önce DOĞRULA.

### Aşama 2: Evaluation
7. `strategy/heuristics.py` — pip_count, blot_count, anchor_strength, vb. fonksiyonlar
8. `strategy/phase.py` — Oyun fazı tespit
9. `search/evaluator.py` — Pozisyon skorlama
10. `strategy/classifier.py` — Hamle kategorizasyonu
11. Test edilebilir bilinen pozisyonlarla doğrulama

### Aşama 3: Search
12. `search/expectimax.py` — 1-ply expectimax
13. Numba ile kritik path optimize
14. Performance benchmark, target <500ms/position

### Aşama 4: Analysis
15. `analysis/monte_carlo.py` — Pozisyon havuzu üretimi
16. `analysis/aggregator.py` — Sonuç toplama
17. `analysis/statistics.py` — CI, hypothesis tests

### Aşama 5: Reporting
18. `reporting/visualizations.py` — Plotly charts
19. `reporting/html_report.py` — Jinja2 template + render
20. `reporting/pdf_report.py` — weasyprint export

### Aşama 6: CLI ve Dokümantasyon
21. `cli.py` — Click commands
22. README.md, docs/, DECISIONS.md
23. End-to-end test: tam batch analizi koşturup rapor üret

### Aşama 7: Quality
24. mypy --strict ile type check, hataları düzelt
25. ruff ile lint, formatla
26. pytest --cov ile coverage raporu, %80'in altındaki modülleri güçlendir
27. Final sanity check: gerçek bir analiz koştur, raporun mantıklı olduğunu doğrula

---

## ÖNEMLİ MÜHENDİSLİK PRENSİPLERİ

### Kod kalitesi
- Tüm public fonksiyonlarda type hint ve docstring
- Magic number kullanma, sabit olarak tanımla (`HOME_BOARD_START = 19`)
- Tek dosya 500 satırı geçmesin, geçiyorsa böl
- Cyclomatic complexity her fonksiyonda <10

### Hata yönetimi
- Geçersiz input → açıklayıcı exception (custom exception sınıfları)
- Edge case'ler test edilmiş olmalı (empty board, all-bar, terminal positions)
- Numerical precision: float karşılaştırmasında her zaman tolerance kullan

### Performans
- Numba kullanan fonksiyonları izole tut, pure Python fonksiyonlardan ayır
- Memoization gereken yerlerde `functools.lru_cache`
- Pozisyon hash'leme: deterministik ve hızlı
- Profiling yap: cProfile ile bottleneck'leri tespit et

### Reproducibility
- Random seed her zaman explicit (default 42)
- Sonuçlar deterministik olmalı (aynı seed → aynı output)
- Rapor metadata: timestamp, version, parameters, seed

---

## BEKLENEN ÇIKTILAR

Proje bittiğinde şunlar olmalı:

1. **Çalışan kod**: `tavla-analyze batch` komutuyla 30 dakikada tam rapor üreten sistem
2. **Test suite**: `pytest --cov` ile %80+ coverage, hepsi geçer
3. **HTML raporu**: Interactive plotly charts ile görsel rapor (örnek `reports/example_report.html`)
4. **PDF raporu**: Akademik formatta basılabilir rapor
5. **JSON raw data**: Başkalarının kullanabilmesi için ham analiz çıktısı
6. **Dokümantasyon**: README, methodology, strategy definitions, interpretation guide
7. **DECISIONS.md**: Verdiğin tüm tasarım kararlarının kaydı

### Örnek beklenen rapor içeriği

```
TÜRK TAVLASI STRATEJİ ANALİZİ RAPORU
Tarih: 2026-XX-XX
Toplam analiz edilen pozisyon: 3,400
Toplam hamle değerlendirmesi: ~2,140,000

YÖNETİCİ ÖZETİ
═══════════════
- RACE pozisyonlarında DEFENSIVE strateji ortalama 0.34 ± 0.08 EV avantajlı (p<0.001)
- BLITZ pozisyonlarında AGGRESSIVE strateji baskın: 0.67 ± 0.12 EV (p<0.001)  
- HOLDING pozisyonlarında STRUCTURAL stratejisi nüanslı: düşük zarda iyi, yüksekte değil
- ...

DETAYLI BULGULAR
═══════════════
[Heatmap]
[Per-phase analysis]
[Statistical tests]
[Recommendations table]
```

---

## SON TALİMATLAR

1. **Hiçbir adımda bana sorma**, kararları kendin ver ve DECISIONS.md'ye yaz
2. **Her aşama sonunda sanity check yap** — bir sonraki aşamaya geçmeden önce şu anki aşama gerçekten çalışıyor mu test et
3. **Kod yazarken ileri çalış**: Önce çalışan kaba versiyon, sonra optimize, sonra polish
4. **Eğer tıkanırsan**: Daha basit bir versiyona indir (örn. 21 zar yerine 3 zar tipi grupla), ama TAMAMLAMAYI hedefle
5. **Final teslim**: Bittiğinde README'de "How to run" bölümü test edilmiş olsun. Yeni biri klonlayıp 5 dakikada çalıştırabilmeli
6. **Token bütçesi**: Verimli çalış, gereksiz uzun açıklamalar yazma, kod ve commit mesajlarına odaklan
7. **Git kullan**: Her aşama sonunda meaningful commit at

Şimdi başla. Aşama 1'den itibaren ilerle. Bittiğinde özet bir tamamlanma raporu yaz.
