"""PDF report generation for admin dashboard using ReportLab."""
from io import BytesIO
from datetime import datetime

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


def generate_pdf_report(report_data, title="Dashboard Report"):
    """Generate a PDF report from dashboard data. Returns bytes."""
    if not REPORTLAB_AVAILABLE:
        raise ImportError("reportlab is required for PDF export. Install with: pip install reportlab")

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72,
    )
    styles = getSampleStyleSheet()
    story = []

    # Title
    story.append(Paragraph(title, styles['Title']))
    story.append(Spacer(1, 12))
    story.append(Paragraph(
        f"Generated on {datetime.now().strftime('%B %d, %Y at %H:%M')}",
        styles['Normal']
    ))
    story.append(Spacer(1, 24))

    # Metrics section
    metrics = report_data.get('metrics', {})
    if metrics:
        story.append(Paragraph("Key Metrics", styles['Heading2']))
        story.append(Spacer(1, 8))

        total_users = metrics.get('total_users', {})
        active_listings = metrics.get('active_listings', {})
        pending_approvals = metrics.get('pending_approvals', {})
        total_memes = metrics.get('total_memes', {})

        data = [
            ['Metric', 'Value'],
            ['Total Users', str(total_users.get('total', total_users) if isinstance(total_users, dict) else total_users)],
            ['Active Listings', str(active_listings.get('total', active_listings) if isinstance(active_listings, dict) else active_listings)],
            ['Pending Approvals', str(pending_approvals.get('total', pending_approvals) if isinstance(pending_approvals, dict) else pending_approvals)],
            ['Total Memes', str(total_memes.get('total', total_memes) if isinstance(total_memes, dict) else total_memes)],
        ]
        t = Table(data, colWidths=[3*inch, 2*inch])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ]))
        story.append(t)
        story.append(Spacer(1, 24))

    # Timeframe
    story.append(Paragraph(f"Timeframe: {report_data.get('timeframe', 'N/A')}", styles['Normal']))
    story.append(Spacer(1, 24))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
