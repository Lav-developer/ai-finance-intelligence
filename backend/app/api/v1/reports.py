"""Report generation endpoint."""
import os
from datetime import date, datetime, timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Report, User
from app.schemas.reports import ReportPublic, ReportSection
from app.services.dashboard_analytics import build_dashboard, period_comparison
from app.services.financial_health import compute_financial_health
from app.services.forecast import forecast_cash_flow
from app.services.anomaly_detection import persist_anomalies, detect_anomalies
# Note: anomaly persistence happens at /anomalies?run=true — reports only consume existing data.
from app.services.recommendations import generate_recommendations

router = APIRouter(prefix="/reports", tags=["reports"])

# PDF storage directory
REPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "static", "reports")
os.makedirs(REPORT_DIR, exist_ok=True)


def _generate_pdf(report: ReportPublic, *, path: str) -> None:
    from fpdf import FPDF

    def sanitise(text: str) -> str:
        if not text:
            return ""
        replacements = {
            "\u20b9": "INR ",
            "\u2192": "to",
            "\u2190": "from",
            "\u2191": "up",
            "\u2193": "down",
            "\u2022": "-",
            "\u2014": "--",
            "\u2013": "-",
            "\u2018": "'",
            "\u2019": "'",
            "\u201c": '"',
            "\u201d": '"',
            "\u00b1": "+/-",
            "\u00d7": "x",
            "\u03c3": "sigma",
            "\u207a": "+",
            "\u208a": "+",
            "\u00b0": " deg ",
            "\u03b1": "alpha",
        }
        for k, v in replacements.items():
            text = text.replace(k, v)
        return text.encode("latin-1", "replace").decode("latin-1")

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(left=12, top=12, right=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, sanitise(report.title), ln=1)
    pdf.set_font("Helvetica", size=10)
    if report.period_start:
        pdf.cell(0, 8, sanitise(f"Period: {report.period_start} to {report.period_end}"), ln=1)
    pdf.cell(0, 8, sanitise(f"Generated: {report.created_at.strftime('%Y-%m-%d %H:%M UTC')}"), ln=1)
    pdf.ln(3)

    page_width = pdf.w - pdf.l_margin - pdf.r_margin

    def _render_paragraph(text: str) -> None:
        pdf.set_font("Helvetica", size=10)
        # FPDF's cell/multi_cell struggles with very long unbroken words. Pre-wrap manually
        # using width estimation via get_string_width (works after set_font is called).
        words = text.split(" ")
        line_words: List[str] = []
        line_width = 0.0
        for w in words:
            if not w:
                continue
            token_width = pdf.get_string_width(w + " ")
            if line_width + token_width > page_width and line_words:
                pdf.cell(0, 5, " ".join(line_words), ln=1)
                line_words = [w]
                line_width = token_width
            else:
                line_words.append(w)
                line_width += token_width
        if line_words:
            pdf.cell(0, 5, " ".join(line_words), ln=1)

    for section in report.sections:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, sanitise(section.heading), ln=1)
        pdf.ln(1)
        for raw_line in section.content.split("\n"):
            safe_line = sanitise(raw_line.rstrip())
            if not safe_line:
                pdf.ln(2)
                continue
            _render_paragraph(safe_line)
        pdf.ln(3)
    pdf.output(path)


def _json_safe(value):
    """Recursively convert date/datetime to ISO strings."""
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def _build_report_sections(db: Session, user: User, start: date, end: date) -> List[ReportSection]:
    sections: List[ReportSection] = []
    sections.append(ReportSection(
        heading="Executive Summary",
        content="This report summarises your financial activity for the selected period. Numbers below are computed from your actual transactions.",
        source="ai",
    ))
    dashboard = build_dashboard(db, user.id, period="custom", custom_start=start, custom_end=end)
    kpi = dashboard["kpi"]
    sections.append(ReportSection(
        heading="Key Metrics",
        content=(
            f"Total Income: ₹{kpi['total_income']:,.0f}\n"
            f"Total Expenses: ₹{kpi['total_expenses']:,.0f}\n"
            f"Net Cash Flow: ₹{kpi['net_cash_flow']:,.0f}\n"
            f"Savings Rate: {kpi['savings_rate']:.1f}%\n"
            f"Current Balance: ₹{kpi['current_balance']:,.0f}\n"
            f"Burn Rate (₹/mo): ₹{kpi['burn_rate']:,.0f}\n"
            f"Transactions: {kpi['tx_count']}"
        ),
        data={"kpi": kpi},
        source="fact",
    ))
    comparison = period_comparison(db, user.id, period="30d")
    sections.append(ReportSection(
        heading="Period Comparison",
        content=(
            f"Income change: ₹{comparison['income_diff']:,.0f} ({comparison['income_diff_pct']:+.1f}%)\n"
            f"Expense change: ₹{comparison['expenses_diff']:,.0f} ({comparison['expenses_diff_pct']:+.1f}%)\n"
            f"Savings change: ₹{comparison['savings_diff']:,.0f}"
        ),
        data=comparison,
        source="fact",
    ))
    health = compute_financial_health(db, user.id, period_months=6)
    sections.append(ReportSection(
        heading="Financial Health",
        content=(
            f"Overall Score: {health['overall_score']:.0f}/100 ({health['rating']})\n\n{health['explanation']}\n\n"
            + "\n".join(health.get("factors", []))
        ),
        data={"score": health["overall_score"], "rating": health["rating"], "components": health["components"]},
        source="model",
    ))
    anomalies = detect_anomalies(db, user.id, limit=5)
    # Don't persist here — anomaly persistence runs on the dedicated /anomalies?run=true endpoint.
    anom_text = "\n".join(f"\u2022 {a['reason']}" for a in anomalies) or "No anomalies detected."
    sections.append(ReportSection(
        heading="Anomalies",
        content=anom_text,
        data={"count": len(anomalies), "items": [_json_safe(a) for a in anomalies]},
        source="model",
    ))

    fcst = forecast_cash_flow(db, user.id, horizon_days=90, persist=False)
    sections.append(ReportSection(
        heading="90-Day Forecast",
        content=(
            f"Predicted income: ₹{fcst['expected_income']:,.0f}\n"
            f"Predicted expenses: ₹{fcst['expected_expenses']:,.0f}\n"
            f"Expected savings: ₹{fcst['expected_savings']:,.0f}\n"
            f"Projected ending balance: ₹{fcst['ending_balance_predicted']:,.0f}\n\n"
            "Note: forecasts are model estimates, not guarantees."
        ),
        data={
            "expected_income": fcst["expected_income"],
            "expected_expenses": fcst["expected_expenses"],
            "expected_savings": fcst["expected_savings"],
            "ending_balance": fcst["ending_balance_predicted"],
        },
        source="model",
    ))

    recs = generate_recommendations(db, user.id, period_months=6)
    rec_text = "\n".join(f"\u2022 {r['title']}: {r['explanation']}" for r in recs) or "No specific recommendations."
    sections.append(ReportSection(
        heading="Recommendations",
        content=rec_text,
        data={"items": [_json_safe(r) for r in recs]},
        source="model",
    ))

    sections.append(ReportSection(
        heading="Methodology",
        content=(
            "Income, expense and category metrics are computed using SQL aggregations over your transactions. "
            "Anomalies are detected with Z-score, IQR, duplicate and category-spike heuristics. "
            "Risk score combines Cash Flow Stability, Savings Rate, Expense Control, Debt Burden, Liquidity and "
            "Income Stability with configurable weights. Forecast uses a day-of-week average plus mild monthly "
            "seasonality. Recommendations are derived from observed growth and savings-rate gaps."
        ),
        source="ai",
    ))

    return sections


@router.post("", response_model=ReportPublic, summary="Generate a financial report.")
def generate_report(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    report_type: str = Query("monthly"),
    title: str | None = Query(default=None),
    period_start: str | None = Query(default=None),
    period_end: str | None = Query(default=None),
):
    today = date.today()
    if report_type == "monthly":
        start = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
        end = today
    elif report_type == "quarterly":
        start = (today - timedelta(days=90)).replace(day=1)
        end = today
    elif report_type == "annual":
        start = today.replace(month=1, day=1)
        end = today
    else:
        if not period_start or not period_end:
            raise HTTPException(400, "Custom reports require period_start and period_end.")
        try:
            start = date.fromisoformat(period_start)
            end = date.fromisoformat(period_end)
        except Exception:
            raise HTTPException(400, "Invalid date format. Use ISO YYYY-MM-DD.")
    sections = _build_report_sections(db, user, start, end)

    # Sanitise sections so Pydantic can round-trip them through JSON.
    section_dicts = []
    for s in sections:
        d = s.data
        if d is None:
            d = {}
        elif not isinstance(d, dict):
            d = {"items": _json_safe(d)}
        safe = _json_safe(d)
        section_dicts.append({
            "heading": s.heading,
            "content": s.content,
            "data": safe,
            "source": s.source,
        })
    # Verify persistence-safe before commit
    import json
    try:
        json.dumps(section_dicts)
    except TypeError as e:
        for i, sec in enumerate(section_dicts):
            try:
                json.dumps(sec)
            except TypeError as ee:
                raise RuntimeError(f"section {i} ({sec['heading']}) not JSON-safe: {ee}")

    r = Report(
        user_id=user.id,
        title=title or f"{report_type.capitalize()} Financial Report",
        report_type=report_type,
        period_start=start.isoformat(),
        period_end=end.isoformat(),
        sections=section_dicts,
        created_at=datetime.utcnow(),
    )
    db.add(r)
    db.commit()
    db.refresh(r)

    # Re-load and serialise for the response.
    db.expire(r)
    sections_dicts = list(r.sections)
    sections_objs: List[ReportSection] = []
    for s in sections_dicts:
        sections_objs.append(
            ReportSection(
                heading=s.get("heading", ""),
                content=s.get("content", ""),
                data=s.get("data"),
                source=s.get("source", "model"),
            )
        )

    pdf_path = os.path.join(REPORT_DIR, f"report_user{user.id}_{r.id}.pdf")
    _generate_pdf(ReportPublic(
        id=r.id,
        title=r.title,
        report_type=r.report_type,
        period_start=r.period_start,
        period_end=r.period_end,
        sections=sections_objs,
        pdf_path=None,
        created_at=r.created_at,
    ), path=pdf_path)
    r.pdf_path = pdf_path
    db.commit()

    return ReportPublic(
        id=r.id,
        title=r.title,
        report_type=r.report_type,
        period_start=r.period_start,
        period_end=r.period_end,
        sections=sections_objs,
        pdf_path=pdf_path,
        created_at=r.created_at,
    )


@router.get("", response_model=List[ReportPublic])
def list_reports(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(Report).filter(Report.user_id == user.id).order_by(Report.created_at.desc()).limit(50).all()
    out = []
    for r in rows:
        sections_objs = [ReportSection(**s) for s in r.sections]
        out.append(ReportPublic(
            id=r.id, title=r.title, report_type=r.report_type,
            period_start=r.period_start, period_end=r.period_end,
            sections=sections_objs, pdf_path=r.pdf_path, created_at=r.created_at,
        ))
    return out


@router.get("/{report_id}", response_model=ReportPublic)
def get_report(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.query(Report).filter(Report.id == report_id, Report.user_id == user.id).first()
    if not r:
        raise HTTPException(404, "Report not found.")
    sections_objs = [ReportSection(**s) for s in r.sections]
    return ReportPublic(
        id=r.id, title=r.title, report_type=r.report_type,
        period_start=r.period_start, period_end=r.period_end,
        sections=sections_objs, pdf_path=r.pdf_path, created_at=r.created_at,
    )


@router.get("/{report_id}/pdf")
def get_pdf(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.query(Report).filter(Report.id == report_id, Report.user_id == user.id).first()
    if not r or not r.pdf_path or not os.path.exists(r.pdf_path):
        raise HTTPException(404, "PDF not available.")
    return FileResponse(r.pdf_path, media_type="application/pdf", filename=os.path.basename(r.pdf_path))
