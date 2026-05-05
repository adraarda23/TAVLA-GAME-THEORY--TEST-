"""PDF rapor üretici — weasyprint (opsiyonel)."""

from __future__ import annotations

from pathlib import Path


def render_pdf_report(html_path: Path, pdf_path: Path) -> bool:
    """HTML dosyasından PDF üret.

    weasyprint kurulu değilse False döner.
    """
    try:
        from weasyprint import HTML  # type: ignore[import]
    except ImportError:
        print(
            "⚠ weasyprint kurulu değil. PDF üretimi atlandı.\n"
            "  Kurmak için: pip install weasyprint"
        )
        return False

    try:
        HTML(filename=str(html_path)).write_pdf(str(pdf_path))
        return True
    except Exception as exc:
        print(f"⚠ PDF üretimi başarısız: {exc}")
        return False
