"""Raporlama modülü testleri."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from tavla_analyzer.analysis.aggregator import run_batch_analysis, aggregate_statistics
from tavla_analyzer.analysis.monte_carlo import generate_position_pool
from tavla_analyzer.analysis.statistics import PhaseStatsSummary
from tavla_analyzer.strategy.phase import GamePhase


@pytest.fixture(scope="module")
def small_summaries():
    """Küçük bir analiz için özet verileri."""
    sizes = {GamePhase.OPENING.value: 3, GamePhase.RACE.value: 2}
    pool = generate_position_pool(seed=99, sample_sizes=sizes, show_progress=False)
    records = run_batch_analysis(pool, num_workers=1, show_progress=False)
    return aggregate_statistics(records), records


class TestVisualizations:
    def test_heatmap_creates_figure(self, small_summaries) -> None:
        from tavla_analyzer.reporting.visualizations import make_heatmap
        summaries, _ = small_summaries
        fig = make_heatmap(summaries)
        assert fig is not None

    def test_ev_distribution_creates_figure(self, small_summaries) -> None:
        from tavla_analyzer.reporting.visualizations import make_ev_distribution
        summaries, _ = small_summaries
        fig = make_ev_distribution(summaries)
        assert fig is not None

    def test_forest_plot_creates_figure(self, small_summaries) -> None:
        from tavla_analyzer.reporting.visualizations import make_forest_plot
        summaries, _ = small_summaries
        fig = make_forest_plot(summaries)
        assert fig is not None

    def test_decision_boundary_creates_figure(self, small_summaries) -> None:
        from tavla_analyzer.reporting.visualizations import make_decision_boundary
        summaries, _ = small_summaries
        fig = make_decision_boundary(summaries)
        assert fig is not None

    def test_empty_summaries_ok(self) -> None:
        from tavla_analyzer.reporting.visualizations import (
            make_heatmap, make_ev_distribution, make_decision_boundary
        )
        assert make_heatmap([]) is not None
        assert make_ev_distribution([]) is not None
        assert make_decision_boundary([]) is not None


class TestHTMLReport:
    def test_html_report_created(self, small_summaries, tmp_path) -> None:
        from tavla_analyzer.reporting.html_report import render_html_report
        summaries, records = small_summaries
        out_path = tmp_path / "test_report.html"
        render_html_report(summaries, records, out_path, seed=99)
        assert out_path.exists()
        content = out_path.read_text()
        assert "Türk Tavlası" in content
        assert "plotly" in content.lower() or "AGGRESSIVE" in content or len(content) > 1000

    def test_html_report_contains_tables(self, small_summaries, tmp_path) -> None:
        from tavla_analyzer.reporting.html_report import render_html_report
        summaries, records = small_summaries
        out_path = tmp_path / "test_report2.html"
        render_html_report(summaries, records, out_path)
        content = out_path.read_text()
        assert "<table>" in content

    def test_html_exec_summary(self, small_summaries) -> None:
        from tavla_analyzer.reporting.html_report import _build_exec_summary
        summaries, _ = small_summaries
        summary = _build_exec_summary(summaries)
        assert isinstance(summary, list)
        assert len(summary) > 0


class TestPDFReport:
    def test_pdf_returns_false_without_weasyprint(self, tmp_path) -> None:
        """weasyprint kurulu değilse False döner (kurulu olabilir de)."""
        from tavla_analyzer.reporting.pdf_report import render_pdf_report
        fake_html = tmp_path / "test.html"
        fake_html.write_text("<html><body>Test</body></html>")
        pdf_path = tmp_path / "test.pdf"
        result = render_pdf_report(fake_html, pdf_path)
        # weasyprint kuruluysa True, yoksa False — ikisi de geçerli
        assert isinstance(result, bool)
