# Türk Tavlası Strateji Analiz Aracı

Game theory tabanlı karar analizi: Türk Tavlası pozisyonlarında **AGGRESSIVE**, **DEFENSIVE** ve **STRUCTURAL** stratejilerin hangi koşullarda daha avantajlı olduğunu istatistiksel olarak analiz eder.

Bu bir oyun **botu değildir** — bir **araştırma aracıdır**.

## Proje Amacı

Binlerce pozisyon üzerinde Monte Carlo analizi yaparak şu soruyu yanıtlar:
> "Race pozisyonlarında savunmacı oynamak mı daha iyi, yoksa blitz pozisyonunda saldırı mı avantajlı?"

Çıktı: Her (oyun fazı × zar tipi) senaryosu için stratejilerin ortalama EV'si, güven aralıkları, hypothesis test sonuçları ve görsel raporlar.

## Kurulum

```bash
# 1. Python 3.10+ gerekli
git clone <repo>
cd tavla-analyzer

# 2. Sanal ortam oluştur
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. Bağımlılıkları yükle
pip install -e ".[dev]"
```

## Hızlı Başlangıç

```bash
# Sanity testi (her şey çalışıyor mu?)
tavla-analyze quicktest

# Küçük analiz (100 pozisyon, ~2 dakika)
tavla-analyze batch --num-positions 100 --output reports --no-pdf

# Tam analiz (3400 pozisyon, ~10-30 dakika)
tavla-analyze batch --num-positions 3400 --output reports --workers 4

# Sadece race fazı
tavla-analyze batch --phase race --num-positions 500 --output reports
```

## Raporlar

Analiz tamamlandığında `reports/analysis_TIMESTAMP/` altında:
- `report.html` — Interactive Plotly grafikleri (tarayıcıda açın)
- `raw_data.json` — Ham analiz verisi
- `report.pdf` — Basılabilir rapor (weasyprint kuruluysa)

## Metodoloji

### Strateji Kategorileri
| Strateji | Temel Özellikler |
|----------|-----------------|
| AGGRESSIVE | Rakip blot vurma, tempo kazanma, risk alma |
| DEFENSIVE | Blot minimize, anchor koruma, pip avantajı |
| STRUCTURAL | Yeni point kurma, prime uzatma, builder pozisyonu |

### Analiz Pipeline
1. **Pozisyon örnekleme**: Random self-play ile faz dengeli pozisyon havuzu
2. **Değerlendirme**: Her hamle için EV hesabı (0.5-ply heuristic evaluator)
3. **Sınıflandırma**: Hamleleri AGGRESSIVE/DEFENSIVE/STRUCTURAL olarak kategorize
4. **İstatistik**: Welch t-testi, Cohen's d, 95% CI
5. **Raporlama**: HTML + PDF rapor, JSON raw data

### Değerlendirme Fonksiyonu
```
EV(hamle) = eval(pozisyon_sonrası) + blot_exposure_penalty
eval = W_pip × pip_adv + W_blot × blot_pen + W_anchor × anchor + W_home × home + W_prime × prime + W_bar × bar
```

## Testler

```bash
pytest tests/ -v                    # Tüm testler
pytest tests/ --cov=tavla_analyzer  # Coverage raporu
```

## Proje Yapısı

```
src/tavla_analyzer/
├── core/          — Oyun motoru (state, moves, rules, dice)
├── strategy/      — Strateji sınıflandırma ve heuristics
├── search/        — Expectimax ve pozisyon değerlendirme
├── analysis/      — Monte Carlo, istatistik, aggregation
└── reporting/     — HTML, PDF, Plotly görselleştirme
```

## Tasarım Kararları

Belirsiz noktalardaki kararlar için: [`DECISIONS.md`](DECISIONS.md)

## Metodoloji Detayları

Detaylı metodoloji için: [`docs/methodology.md`](docs/methodology.md)
