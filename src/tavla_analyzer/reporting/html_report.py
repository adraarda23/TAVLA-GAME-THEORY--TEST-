"""HTML rapor üretici — Jinja2 + Plotly."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jinja2 import DictLoader, Environment

from tavla_analyzer.analysis.aggregator import RawRecord
from tavla_analyzer.analysis.statistics import PhaseStatsSummary
from tavla_analyzer.reporting.visualizations import (
    make_decision_boundary,
    make_ev_distribution,
    make_forest_plot,
    make_heatmap,
)

_TEMPLATE = """
<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <title>Türk Tavlası Strateji Analizi Raporu</title>
  <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
  <style>
    body { font-family: 'Segoe UI', sans-serif; margin: 0; padding: 20px; background: #f5f5f5; color: #333; }
    .container { max-width: 1400px; margin: auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,.1); }
    h1 { color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }
    h2 { color: #34495e; margin-top: 40px; }
    h3 { color: #7f8c8d; }
    .meta { background: #ecf0f1; padding: 15px; border-radius: 5px; margin: 20px 0; }
    .meta span { margin-right: 30px; font-size: 0.95em; }
    .chart-container { margin: 30px 0; }
    table { width: 100%; border-collapse: collapse; font-size: 0.9em; }
    th { background: #3498db; color: white; padding: 8px 12px; text-align: left; }
    td { padding: 6px 12px; border-bottom: 1px solid #eee; }
    tr:hover td { background: #f9f9f9; }
    .badge-agg { background: #e74c3c; color: white; padding: 2px 8px; border-radius: 3px; }
    .badge-def { background: #3498db; color: white; padding: 2px 8px; border-radius: 3px; }
    .badge-str { background: #2ecc71; color: white; padding: 2px 8px; border-radius: 3px; }
    .sig { color: #e74c3c; font-weight: bold; }
    .exec-summary { background: #eafaf1; border-left: 4px solid #2ecc71; padding: 15px; margin: 20px 0; }
  </style>
</head>
<body>
<div class="container">
  <h1>🎲 Türk Tavlası Strateji Analizi Raporu</h1>
  <div class="meta">
    <span><strong>Tarih:</strong> {{ meta.date }}</span>
    <span><strong>Versiyon:</strong> {{ meta.version }}</span>
    <span><strong>Toplam Pozisyon:</strong> {{ meta.total_positions }}</span>
    <span><strong>Toplam Hamle Değerlendirmesi:</strong> {{ meta.total_evals }}</span>
    <span><strong>Seed:</strong> {{ meta.seed }}</span>
  </div>

  <div class="exec-summary">
    <h2 style="margin-top:0">Yönetici Özeti</h2>
    <ul>
    {% for item in exec_summary %}
      <li>{{ item }}</li>
    {% endfor %}
    </ul>
  </div>

  <h2>1. Oyun Rehberi — Hangi Aşamada Hangi Strateji?</h2>
  <p style="color:#7f8c8d;margin-top:-10px">Her satır bir oyun aşaması, her sütun bir zar büyüklüğü. Hücredeki renk önerilen stratejiyi, <b>EV sayısı</b> o stratejinin ortalama beklenen değerini gösterir. EV ne kadar yüksekse o strateji o aşamada o kadar avantajlı.</p>
  <div class="chart-container" id="heatmap"></div>

  <h2>2. Stratejilerin Ortalama Beklenen Değeri (EV)</h2>
  <p style="color:#7f8c8d;margin-top:-10px">Her oyun aşamasında üç stratejinin ortalama beklenen değeri yan yana. <b>Sıfırın altındaki çubuk</b> o stratejinin o aşamada ortalamada zararlı olduğunu gösterir. Çubuklar arasındaki fark ne kadar büyükse strateji seçimi o kadar kritik.</p>
  <div class="chart-container" id="ev_dist"></div>

  <h2>3. Yanlış Strateji Ne Kadar Pahalıya Patlar?</h2>
  <p style="color:#7f8c8d;margin-top:-10px">Her satır bir aşama × zar kombinasyonu. Çubuk uzunluğu = en iyi ile en kötü strateji arasındaki EV farkı. <b>Turuncu çizgi (5 puan)</b> altı önemsiz, <b>kırmızı çizgi (15 puan)</b> üstü kritik — orada yanlış oynamak maçı kaybettirir.</p>
  <div class="chart-container" id="forest"></div>

  <h2>4. Oyun Boyunca Strateji Değişimi</h2>
  <p style="color:#7f8c8d;margin-top:-10px">Açılıştan toplamaya her aşamada stratejilerin ortalama EV'si. <b>Tepede olan çizgi</b> o aşamada önerilen strateji. Çizgiler birbirinin üzerine biniyorsa fark az, uzaklaştıkça strateji seçimi kritikleşiyor.</p>
  <div class="chart-container" id="decision"></div>

  <h2>5. Detaylı İstatistik Tablosu</h2>
  <table>
    <thead>
      <tr>
        <th>Faz</th><th>Zar</th>
        <th>AGG: Ort (CI)</th><th>DEF: Ort (CI)</th><th>STR: Ort (CI)</th>
        <th>n</th><th>En İyi</th>
      </tr>
    </thead>
    <tbody>
    {% for row in stats_rows %}
      <tr>
        <td>{{ row.phase }}</td>
        <td>{{ row.dice }}</td>
        <td>{{ row.agg }}</td>
        <td>{{ row.dfn }}</td>
        <td>{{ row.str }}</td>
        <td>{{ row.n }}</td>
        <td>
          {% if row.best == 'AGGRESSIVE' %}<span class="badge-agg">AGG</span>
          {% elif row.best == 'DEFENSIVE' %}<span class="badge-def">DEF</span>
          {% elif row.best == 'STRUCTURAL' %}<span class="badge-str">STR</span>
          {% else %}—{% endif %}
        </td>
      </tr>
    {% endfor %}
    </tbody>
  </table>

  <h2>6. Hipotez Testi Sonuçları</h2>
  <table>
    <thead>
      <tr><th>Faz</th><th>Zar</th><th>Karşılaştırma</th><th>t</th><th>p</th><th>d</th><th>Öneri</th></tr>
    </thead>
    <tbody>
    {% for row in comparison_rows %}
      <tr>
        <td>{{ row.phase }}</td>
        <td>{{ row.dice }}</td>
        <td>{{ row.pair }}</td>
        <td>{{ "%.3f"|format(row.t) }}</td>
        <td class="{{ 'sig' if row.sig }}">{{ "%.4f"|format(row.p) }}</td>
        <td>{{ "%.3f"|format(row.d) }}</td>
        <td>{{ row.rec }}</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>

</div>

<script>
  Plotly.newPlot('heatmap', {{ heatmap_json }}.data, {{ heatmap_json }}.layout);
  Plotly.newPlot('ev_dist', {{ ev_dist_json }}.data, {{ ev_dist_json }}.layout);
  Plotly.newPlot('forest', {{ forest_json }}.data, {{ forest_json }}.layout);
  Plotly.newPlot('decision', {{ decision_json }}.data, {{ decision_json }}.layout);
</script>
</body>
</html>
"""


def _fmt_stat(stat: object) -> str:  # type: ignore[return]
    if stat is None:
        return "—"
    from tavla_analyzer.analysis.statistics import StrategyStats
    if isinstance(stat, StrategyStats):
        return f"{stat.mean:.3f} [{stat.ci_lower:.3f}, {stat.ci_upper:.3f}]"
    return "—"


def render_html_report(
    summaries: list[PhaseStatsSummary],
    records: list[RawRecord],
    output_path: Path,
    seed: int = 42,
    version: str = "0.1.0",
) -> None:
    """HTML raporu üret ve dosyaya yaz."""
    total_positions = len({(r.phase, r.dice_cat) for r in records})
    total_evals = len(records)

    # Görseller
    heatmap_fig = make_heatmap(summaries)
    ev_dist_fig = make_ev_distribution(summaries)
    forest_fig = make_forest_plot(summaries)
    decision_fig = make_decision_boundary(summaries)

    def fig_json(fig: object) -> str:
        import plotly.io as pio
        return pio.to_json(fig)

    # Tablo satırları
    stats_rows = []
    for s in summaries:
        max_n = max(
            (s.aggressive.n if s.aggressive else 0),
            (s.defensive.n if s.defensive else 0),
            (s.structural.n if s.structural else 0),
        )
        stats_rows.append({
            "phase": s.phase,
            "dice": s.dice_category,
            "agg": _fmt_stat(s.aggressive),
            "dfn": _fmt_stat(s.defensive),
            "str": _fmt_stat(s.structural),
            "n": max_n,
            "best": s.best_strategy,
        })

    comparison_rows = []
    for s in summaries:
        for cmp in s.comparisons:
            comparison_rows.append({
                "phase": s.phase,
                "dice": s.dice_category,
                "pair": f"{cmp.a_name} vs {cmp.b_name}",
                "t": cmp.t_statistic,
                "p": cmp.p_value,
                "d": cmp.cohens_d,
                "sig": cmp.significant,
                "rec": cmp.recommendation,
            })

    # Özet cümleler
    exec_summary = _build_exec_summary(summaries)

    env = Environment(loader=DictLoader({"report.html": _TEMPLATE}))
    tmpl = env.get_template("report.html")
    html = tmpl.render(
        meta={
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "version": version,
            "total_positions": total_evals // 21 if total_evals >= 21 else total_evals,
            "total_evals": total_evals,
            "seed": seed,
        },
        exec_summary=exec_summary,
        heatmap_json=fig_json(heatmap_fig),
        ev_dist_json=fig_json(ev_dist_fig),
        forest_json=fig_json(forest_fig),
        decision_json=fig_json(decision_fig),
        stats_rows=stats_rows,
        comparison_rows=comparison_rows,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")


_PHASE_TR = {
    "opening": "Açılış", "early_midgame": "Erken Orta Oyun", "midgame": "Orta Oyun",
    "transition": "Geçiş", "race": "Yarış", "holding": "Tutma", "prime": "Barikat",
    "blitz": "Saldırı", "backgame": "Geri Oyun", "bearoff": "Toplama",
}
_STRAT_TR = {"AGGRESSIVE": "Saldırgan", "DEFENSIVE": "Savunmacı", "STRUCTURAL": "Yapısal"}


def _build_exec_summary(summaries: list[PhaseStatsSummary]) -> list[str]:
    """Yönetici özet — EV farkları ile anlamlı bulgular."""
    lines: list[str] = []

    # En büyük EV farkı olan (faz, zar) kombinasyonu
    biggest: tuple[float, str] | None = None
    for s in summaries:
        evs: dict[str, float] = {}
        if s.aggressive and s.aggressive.n >= 5:
            evs["Saldırgan"] = s.aggressive.mean
        if s.defensive and s.defensive.n >= 5:
            evs["Savunmacı"] = s.defensive.mean
        if s.structural and s.structural.n >= 5:
            evs["Yapısal"] = s.structural.mean
        if len(evs) < 2:
            continue
        best = max(evs, key=lambda k: evs[k])
        worst = min(evs, key=lambda k: evs[k])
        gap = evs[best] - evs[worst]
        phase_tr = _PHASE_TR.get(s.phase, s.phase)
        desc = (
            f"<b>{phase_tr}</b> fazında {best} ({evs[best]:+.1f} EV) vs "
            f"{worst} ({evs[worst]:+.1f} EV) — {gap:.1f} puan fark"
        )
        if biggest is None or gap > biggest[0]:
            biggest = (gap, desc)

    if biggest:
        lines.append(f"En kritik fark: {biggest[1]}. Bu aşamada yanlış strateji maçı kaybettirir.")

    # Hangi strateji en çok senaryoda kazanıyor
    best_counts: dict[str, int] = {}
    for s in summaries:
        if s.best_strategy:
            tr = _STRAT_TR.get(str(s.best_strategy), str(s.best_strategy))
            best_counts[tr] = best_counts.get(tr, 0) + 1
    for cat, count in sorted(best_counts.items(), key=lambda x: -x[1]):
        total = sum(best_counts.values())
        lines.append(f"{cat} stratejisi {count}/{total} senaryoda en avantajlı (%{100*count//total}).")

    # İstatistiksel anlamlılık
    sig_count = sum(1 for s in summaries for c in s.comparisons if c.significant)
    total_comp = sum(len(s.comparisons) for s in summaries)
    lines.append(
        f"{total_comp} strateji karşılaştırmasından {sig_count} tanesi istatistiksel olarak anlamlı (p < 0.05)."
    )

    # Tehlikeli kombinasyonlar: EV negatif olan stratejiler
    danger = []
    for s in summaries:
        for cat_label, stat in [
            ("Saldırgan", s.aggressive), ("Savunmacı", s.defensive), ("Yapısal", s.structural)
        ]:
            if stat and stat.n >= 10 and stat.mean < -5:
                phase_tr = _PHASE_TR.get(s.phase, s.phase)
                danger.append(f"{phase_tr} — {cat_label} (EV: {stat.mean:.1f})")
    if danger:
        lines.append(f"Zararlı kombinasyonlar (EV &lt; −5): {'; '.join(danger[:4])}.")

    return lines if lines else ["Analiz verisi henüz yeterli değil."]
