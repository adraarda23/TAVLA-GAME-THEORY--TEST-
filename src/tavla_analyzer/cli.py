"""Türk Tavlası Analiz Aracı — CLI."""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

import click
import structlog

from tavla_analyzer.core.dice import DICE_COMBINATIONS
from tavla_analyzer.core.state import BackgammonState

log = structlog.get_logger()


def _make_output_dir(base: str) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    p = Path(base) / f"analysis_{ts}"
    p.mkdir(parents=True, exist_ok=True)
    return p


@click.group()
@click.version_option(version="0.1.0")
def main() -> None:
    """Türk Tavlası game theory tabanlı strateji analiz aracı."""
    structlog.configure(
        processors=[
            structlog.dev.ConsoleRenderer(colors=True),
        ]
    )


@main.command()
@click.option("--num-positions", default=1000, show_default=True, help="Analiz edilecek pozisyon sayısı")
@click.option("--output", default="reports", show_default=True, help="Çıktı dizini")
@click.option("--seed", default=42, show_default=True, help="Random seed")
@click.option("--workers", default=1, show_default=True, help="Paralel worker sayısı")
@click.option("--phase", default=None, help="Sadece bu faz analiz edilsin (örn: race)")
@click.option("--no-pdf", is_flag=True, default=False, help="PDF üretimi atlansın")
def batch(
    num_positions: int,
    output: str,
    seed: int,
    workers: int,
    phase: str | None,
    no_pdf: bool,
) -> None:
    """Toplu pozisyon analizi — ana kullanım."""
    from tavla_analyzer.analysis.aggregator import aggregate_statistics, run_batch_analysis
    from tavla_analyzer.analysis.monte_carlo import (
        SAMPLE_SIZES,
        generate_position_pool,
    )
    from tavla_analyzer.reporting.html_report import render_html_report
    from tavla_analyzer.reporting.pdf_report import render_pdf_report
    from tavla_analyzer.strategy.phase import GamePhase

    out_dir = _make_output_dir(output)
    click.echo(f"Çıktı dizini: {out_dir}")

    # Sample sayılarını hesapla
    if phase:
        try:
            phase_enum = GamePhase(phase)
        except ValueError:
            click.echo(f"Geçersiz faz: {phase}. Seçenekler: {[p.value for p in GamePhase]}")
            raise SystemExit(1)
        sizes = {phase_enum.value: num_positions}
    else:
        # Oransal dağıt
        total_default = sum(SAMPLE_SIZES.values())
        sizes = {
            p: max(1, int(num_positions * n / total_default))
            for p, n in SAMPLE_SIZES.items()
        }

    click.echo(f"Pozisyon örnekleniyor (seed={seed})...")
    t0 = time.time()
    samples = generate_position_pool(seed=seed, sample_sizes=sizes, show_progress=True)
    click.echo(f"  {len(samples)} pozisyon örneklendi ({time.time()-t0:.1f}s)")

    click.echo(f"Analiz çalıştırılıyor ({workers} worker)...")
    t1 = time.time()
    records = run_batch_analysis(samples, num_workers=workers, show_progress=True)
    click.echo(f"  {len(records)} kayıt üretildi ({time.time()-t1:.1f}s)")

    click.echo("İstatistikler hesaplanıyor...")
    summaries = aggregate_statistics(records)

    # JSON çıktısı
    json_path = out_dir / "raw_data.json"
    json_data = [
        {
            "phase": r.phase,
            "dice_cat": r.dice_cat,
            "aggressive_ev": r.aggressive_ev,
            "defensive_ev": r.defensive_ev,
            "structural_ev": r.structural_ev,
            "best_category": r.best_category,
        }
        for r in records
    ]
    json_path.write_text(json.dumps(json_data, indent=2, ensure_ascii=False))
    click.echo(f"JSON kaydedildi: {json_path}")

    # HTML raporu
    html_path = out_dir / "report.html"
    render_html_report(summaries, records, html_path, seed=seed)
    click.echo(f"HTML raporu: {html_path}")

    # PDF raporu
    if not no_pdf:
        pdf_path = out_dir / "report.pdf"
        success = render_pdf_report(html_path, pdf_path)
        if success:
            click.echo(f"PDF raporu: {pdf_path}")

    total_time = time.time() - t0
    click.echo(f"\nToplam süre: {total_time:.1f}s")
    click.echo(click.style("Analiz tamamlandı!", fg="green", bold=True))


@main.command()
@click.option("--position-file", required=True, help="Pozisyon JSON dosyası")
@click.option("--output", default="report_single.html", help="HTML çıktı dosyası")
@click.option("--dice", default="3,1", help="Zar değerleri (örn: 3,1)")
def single(position_file: str, output: str, dice: str) -> None:
    """Tek bir pozisyon analizi."""
    from tavla_analyzer.search.expectimax import analyze_position
    from tavla_analyzer.strategy.phase import detect_phase

    try:
        pos_data = json.loads(Path(position_file).read_text())
        state = BackgammonState(
            board=tuple(pos_data["board"]),
            bar=tuple(pos_data.get("bar", [0, 0])),
            borne_off=tuple(pos_data.get("borne_off", [0, 0])),
            turn=pos_data.get("turn", 0),
        )
    except Exception as e:
        click.echo(f"Pozisyon dosyası okunamadı: {e}")
        raise SystemExit(1)

    try:
        d1, d2 = [int(x.strip()) for x in dice.split(",")]
        dice_tuple = (d1, d2)
    except Exception:
        click.echo("Zar formatı hatalı. Örnek: --dice 3,1")
        raise SystemExit(1)

    phase = detect_phase(state)
    result = analyze_position(state, dice_tuple)

    click.echo(f"\nFaz: {phase.value}")
    click.echo(f"Zar: {dice_tuple}")
    click.echo(f"En iyi strateji: {result.best_overall}")
    for cat, attr in [("AGGRESSIVE", "aggressive"), ("DEFENSIVE", "defensive"), ("STRUCTURAL", "structural")]:
        data = getattr(result, attr)
        if data:
            click.echo(f"  {cat}: EV={data.ev:.3f} ({data.move_count} hamle)")


@main.command()
def quicktest() -> None:
    """Hızlı sanity test — temel fonksiyonlar çalışıyor mu?"""
    from tavla_analyzer.core.dice import DICE_COMBINATIONS
    from tavla_analyzer.core.moves import generate_legal_moves
    from tavla_analyzer.core.rules import validate_checker_count
    from tavla_analyzer.search.expectimax import analyze_position

    click.echo("Sanity testleri çalıştırılıyor...")

    # 1. Zar olasılıkları
    total = sum(p for _, p in DICE_COMBINATIONS)
    assert abs(total - 1.0) < 1e-9, "Zar olasılıkları toplamı 1 değil!"
    click.echo("  ✓ Zar olasılıkları")

    # 2. Başlangıç pozisyonu
    s = BackgammonState()
    validate_checker_count(s)
    click.echo("  ✓ Başlangıç pozisyonu geçerli")

    # 3. Hamle üretimi
    moves = generate_legal_moves(s, (3, 1))
    assert len(moves) > 0
    click.echo(f"  ✓ Hamle üretimi ({len(moves)} hamle)")

    # 4. Expectimax analizi (tek zar)
    result = analyze_position(s, (3, 1))
    assert result.best_overall is not None
    click.echo(f"  ✓ Expectimax analizi (en iyi: {result.best_overall})")

    click.echo(click.style("\nTüm sanity testleri geçti!", fg="green", bold=True))


@main.command()
def benchmark() -> None:
    """Performans benchmark — tek pozisyon analiz süresi."""
    from tavla_analyzer.search.expectimax import analyze_position

    s = BackgammonState()
    n_runs = 5
    click.echo(f"{n_runs} pozisyon analizi başlatılıyor...")

    total = 0.0
    for i in range(n_runs):
        t0 = time.time()
        for dice, _ in DICE_COMBINATIONS:
            analyze_position(s, dice)
        elapsed = time.time() - t0
        total += elapsed
        click.echo(f"  Run {i+1}: {elapsed:.2f}s (21 zar)")

    avg = total / n_runs
    click.echo(f"\nOrtalama: {avg:.2f}s / run (21 zar kombinasyonu)")
    per_pos = avg / 21
    click.echo(f"Pozisyon başı: {per_pos*1000:.0f}ms")
    if per_pos < 0.5:
        click.echo(click.style("✓ Hedef <500ms/pozisyon karşılandı", fg="green"))
    else:
        click.echo(click.style(f"⚠ Hedef 500ms aşıldı ({per_pos*1000:.0f}ms)", fg="yellow"))
