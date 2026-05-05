"""Plotly ile görselleştirmeler — EV farkları, Türkçe açıklamalı."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from tavla_analyzer.analysis.statistics import PhaseStatsSummary
from tavla_analyzer.strategy.classifier import MoveCategory

_PHASE_ORDER = [
    "opening", "early_midgame", "midgame", "transition",
    "race", "holding", "prime", "blitz", "backgame", "bearoff",
]

_PHASE_LABELS: dict[str, str] = {
    "opening": "Açılış",
    "early_midgame": "Erken Orta Oyun",
    "midgame": "Orta Oyun",
    "transition": "Geçiş",
    "race": "Yarış",
    "holding": "Tutma",
    "prime": "Barikat",
    "blitz": "Saldırı",
    "backgame": "Geri Oyun",
    "bearoff": "Toplama",
}

_DICE_ORDER = ["low", "mid", "high"]
_DICE_LABELS_FLAT: dict[str, str] = {
    "low": "Düşük Zar (2–5)",
    "mid": "Orta Zar (6–8)",
    "high": "Yüksek Zar (9+)",
}

_STRATEGY_TR: dict[Any, str] = {
    MoveCategory.AGGRESSIVE: "Saldırgan",
    MoveCategory.DEFENSIVE: "Savunmacı",
    MoveCategory.STRUCTURAL: "Yapısal",
    "AGGRESSIVE": "Saldırgan",
    "DEFENSIVE": "Savunmacı",
    "STRUCTURAL": "Yapısal",
    "": "—",
}

_STR_BG: dict[str, str] = {
    "Saldırgan": "#fadbd8",
    "Savunmacı": "#d6eaf8",
    "Yapısal": "#d5f5e3",
    "—": "#f2f3f4",
}

_STR_COLOR: dict[str, str] = {
    "Saldırgan": "#e74c3c",
    "Savunmacı": "#3498db",
    "Yapısal": "#2ecc71",
}


def _phase_idx(phase: str) -> int:
    return _PHASE_ORDER.index(phase) if phase in _PHASE_ORDER else 99


def make_heatmap(summaries: list[PhaseStatsSummary]) -> go.Figure:
    """Oyun rehberi tablosu: hangi aşamada hangi strateji, ortalama EV ile."""
    lookup: dict[tuple[str, str], tuple[str, float]] = {}
    for s in summaries:
        best = s.best_strategy or ""
        best_tr = _STRATEGY_TR.get(best, "—")
        stat_map: dict[Any, Any] = {
            MoveCategory.AGGRESSIVE: s.aggressive,
            MoveCategory.DEFENSIVE: s.defensive,
            MoveCategory.STRUCTURAL: s.structural,
        }
        stat = stat_map.get(best)
        mean_ev = stat.mean if stat else 0.0
        lookup[(s.phase, s.dice_category)] = (best_tr, mean_ev)

    phase_names = [_PHASE_LABELS.get(p, p) for p in _PHASE_ORDER]
    low_vals: list[str] = []
    mid_vals: list[str] = []
    high_vals: list[str] = []
    low_colors: list[str] = []
    mid_colors: list[str] = []
    high_colors: list[str] = []

    for phase in _PHASE_ORDER:
        for col_vals, col_colors, dice_key in [
            (low_vals, low_colors, "low"),
            (mid_vals, mid_colors, "mid"),
            (high_vals, high_colors, "high"),
        ]:
            st, ev = lookup.get((phase, dice_key), ("—", 0.0))
            sign = "+" if ev >= 0 else ""
            col_vals.append(f"<b>{st}</b><br>EV: {sign}{ev:.1f}")
            col_colors.append(_STR_BG.get(st, "#f2f3f4"))

    fig = go.Figure(data=[go.Table(
        columnwidth=[2.5, 1.5, 1.5, 1.5],
        header=dict(
            values=[
                "<b>Oyun Aşaması</b>",
                "<b>Düşük Zar (2–5)</b>",
                "<b>Orta Zar (6–8)</b>",
                "<b>Yüksek Zar (9+)</b>",
            ],
            fill_color="#2c3e50",
            font=dict(color="white", size=14),
            align="center",
            height=44,
        ),
        cells=dict(
            values=[phase_names, low_vals, mid_vals, high_vals],
            fill_color=[
                ["#ecf0f1"] * len(_PHASE_ORDER),
                low_colors,
                mid_colors,
                high_colors,
            ],
            font=dict(size=13),
            align="center",
            height=42,
        ),
    )])

    fig.update_layout(
        title={"text": "Oyun Rehberi — Hangi Aşamada Hangi Strateji?", "font": {"size": 17}},
        height=540,
        margin=dict(l=10, r=10, t=60, b=10),
    )
    return fig


def make_ev_distribution(summaries: list[PhaseStatsSummary]) -> go.Figure:
    """EV karşılaştırması: her aşamada stratejilerin ortalama beklenen değeri."""
    rows: list[dict[str, Any]] = []
    for s in summaries:
        if s.phase not in _PHASE_ORDER:
            continue
        phase_tr = _PHASE_LABELS.get(s.phase, s.phase)
        for cat_label, stat in [
            ("Saldırgan", s.aggressive),
            ("Savunmacı", s.defensive),
            ("Yapısal", s.structural),
        ]:
            if stat and stat.n > 0:
                rows.append({
                    "phase": phase_tr,
                    "phase_raw": s.phase,
                    "phase_idx": _phase_idx(s.phase),
                    "strateji": cat_label,
                    "mean_ev": stat.mean,
                    "ci_lower": stat.ci_lower,
                    "ci_upper": stat.ci_upper,
                    "n": stat.n,
                })

    if not rows:
        return go.Figure()

    df = pd.DataFrame(rows)
    df_avg = (
        df.groupby(["phase_raw", "phase", "phase_idx", "strateji"])
        .agg(mean_ev=("mean_ev", "mean"), n=("n", "sum"))
        .reset_index()
        .sort_values("phase_idx")
    )

    phase_order_tr = [_PHASE_LABELS.get(p, p) for p in _PHASE_ORDER]
    df_avg["phase"] = pd.Categorical(df_avg["phase"], categories=phase_order_tr, ordered=True)
    df_avg = df_avg.sort_values(["phase", "strateji"])

    ev_label = df_avg["mean_ev"].apply(lambda x: f"{x:+.1f}")

    fig = px.bar(
        df_avg,
        x="phase",
        y="mean_ev",
        color="strateji",
        barmode="group",
        color_discrete_map=_STR_COLOR,
        title="Her Aşamada Stratejilerin Ortalama Beklenen Değeri — Sıfırın Altı Zararlı, Üstü Faydalı",
        labels={
            "mean_ev": "Ortalama EV",
            "phase": "Oyun Aşaması",
            "strateji": "Strateji",
        },
        text=ev_label,
    )
    fig.update_traces(textposition="outside", textfont_size=11)
    fig.update_layout(
        height=520,
        yaxis_title="Ortalama Beklenen Değer (EV) — pozitif = hamle ortalamada kazandırır",
        legend_title="Strateji",
        font=dict(size=13),
        xaxis_tickangle=30,
    )
    fig.add_hline(
        y=0,
        line_width=2,
        line_color="#2c3e50",
        annotation_text="0 = tarafsız",
        annotation_position="right",
        annotation_font_size=11,
    )
    return fig


def make_forest_plot(summaries: list[PhaseStatsSummary]) -> go.Figure:
    """Yanlış strateji ne kadar pahalıya patlar? — EV farkı görselleştirmesi."""
    rows: list[dict[str, Any]] = []
    for s in summaries:
        if s.phase not in _PHASE_ORDER:
            continue
        evs: dict[str, float] = {}
        if s.aggressive and s.aggressive.n >= 10:
            evs["Saldırgan"] = s.aggressive.mean
        if s.defensive and s.defensive.n >= 10:
            evs["Savunmacı"] = s.defensive.mean
        if s.structural and s.structural.n >= 10:
            evs["Yapısal"] = s.structural.mean

        if len(evs) < 2:
            continue

        best_name = max(evs, key=lambda k: evs[k])
        worst_name = min(evs, key=lambda k: evs[k])
        margin = evs[best_name] - evs[worst_name]

        rows.append({
            "phase": _PHASE_LABELS.get(s.phase, s.phase),
            "phase_raw": s.phase,
            "phase_idx": _phase_idx(s.phase),
            "dice": _DICE_LABELS_FLAT.get(s.dice_category, s.dice_category),
            "kazanan": best_name,
            "kaybeden": worst_name,
            "kazanan_ev": evs[best_name],
            "kaybeden_ev": evs[worst_name],
            "fark": margin,
        })

    if not rows:
        return go.Figure()

    df = pd.DataFrame(rows).sort_values(["phase_idx", "dice"])
    df["etiket"] = df["phase"] + "  ·  " + df["dice"]
    df["aciklama"] = df.apply(
        lambda r: f"{r['kazanan']} ({r['kazanan_ev']:+.1f}) vs {r['kaybeden']} ({r['kaybeden_ev']:+.1f})",
        axis=1,
    )

    fig = px.bar(
        df,
        x="fark",
        y="etiket",
        color="kazanan",
        orientation="h",
        color_discrete_map=_STR_COLOR,
        title="Yanlış Strateji Ne Kadar Pahalıya Patlar? — En İyi ile En Kötü Arasındaki EV Farkı",
        labels={
            "fark": "EV Farkı (puan)",
            "etiket": "",
            "kazanan": "Kazanan Strateji",
        },
        hover_data={"aciklama": True, "fark": ":.1f"},
        text=df["aciklama"],
    )
    fig.update_traces(textposition="inside", insidetextanchor="middle", textfont_size=11)
    fig.update_layout(
        height=max(450, 30 * len(df)),
        xaxis_title="EV farkı — 5 puanın altı önemsiz, üstü dikkat, 15+ kritik",
        font=dict(size=12),
    )
    # "önemsiz" eşiği
    fig.add_vline(
        x=5,
        line_dash="dot",
        line_color="#e67e22",
        annotation_text="5 puan eşiği",
        annotation_position="top",
        annotation_font_size=11,
        annotation_font_color="#e67e22",
    )
    fig.add_vline(
        x=15,
        line_dash="dot",
        line_color="#e74c3c",
        annotation_text="15 puan — kritik",
        annotation_position="top",
        annotation_font_size=11,
        annotation_font_color="#e74c3c",
    )
    return fig


def make_decision_boundary(summaries: list[PhaseStatsSummary]) -> go.Figure:
    """Oyun boyunca strateji EV değişimi — açılıştan toplamaya."""
    rows: list[dict[str, Any]] = []
    for s in summaries:
        if s.phase not in _PHASE_ORDER:
            continue
        phase_idx = _phase_idx(s.phase)
        phase_tr = _PHASE_LABELS.get(s.phase, s.phase)
        for cat_label, stat in [
            ("Saldırgan", s.aggressive),
            ("Savunmacı", s.defensive),
            ("Yapısal", s.structural),
        ]:
            if stat and stat.n >= 5:
                rows.append({
                    "phase_idx": phase_idx,
                    "phase": phase_tr,
                    "strateji": cat_label,
                    "mean_ev": stat.mean,
                })

    if not rows:
        return go.Figure()

    df = pd.DataFrame(rows)
    df_avg = (
        df.groupby(["phase_idx", "phase", "strateji"])["mean_ev"]
        .mean()
        .reset_index()
        .sort_values("phase_idx")
    )

    phase_order_tr = [_PHASE_LABELS.get(p, p) for p in _PHASE_ORDER]
    df_avg["phase"] = pd.Categorical(df_avg["phase"], categories=phase_order_tr, ordered=True)
    df_avg = df_avg.sort_values("phase")

    fig = px.line(
        df_avg,
        x="phase",
        y="mean_ev",
        color="strateji",
        markers=True,
        color_discrete_map=_STR_COLOR,
        title="Oyun Boyunca Strateji EV Değişimi — Hangi Aşamada Hangi Strateji Öne Geçiyor?",
        labels={
            "mean_ev": "Ortalama EV",
            "phase": "Oyun Aşaması  →  (Açılıştan Toplamaya)",
            "strateji": "Strateji",
        },
    )
    fig.update_traces(line_width=3, marker_size=10)
    fig.update_layout(
        height=460,
        yaxis_title="Ortalama EV — yüksek = bu aşamada bu strateji daha değerli",
        font=dict(size=13),
        legend_title="Strateji",
        xaxis_tickangle=30,
    )
    fig.add_hline(
        y=0,
        line_width=2,
        line_color="#2c3e50",
        annotation_text="0 = tarafsız",
        annotation_position="right",
        annotation_font_size=11,
    )
    return fig
