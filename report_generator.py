import os
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

class ReportGenerator:
    """Feature 4: Auto PDF Report Generator.
    Generates a professional PDF report of the scan results.
    """
    def __init__(self, output_path=None):
        self.output_path = output_path or os.path.expanduser(f"~/AI_Organizer_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        self.styles.add(ParagraphStyle(name='CenterTitle', fontSize=24, leading=30, alignment=1, spaceAfter=20))
        self.styles.add(ParagraphStyle(name='Header1', fontSize=18, leading=22, spaceBefore=20, spaceAfter=10, color=colors.HexColor("#6C63FF")))

    def generate(self, stats, chart_paths=None, security_risks=None, archive_suggestions=None):
        """Builds the PDF report."""
        doc = SimpleDocTemplate(self.output_path, pagesize=letter)
        story = []

        # Cover Page
        story.append(Spacer(1, 100))
        story.append(Paragraph("AI File Organizer", self.styles['CenterTitle']))
        story.append(Paragraph("Scan & Optimization Report", self.styles['CenterTitle']))
        story.append(Spacer(1, 20))
        story.append(Paragraph(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", self.styles['Normal']))
        story.append(Paragraph(f"Folder: {stats.get('folder_path', 'Unknown')}", self.styles['Normal']))
        story.append(PageBreak())

        # Executive Summary
        story.append(Paragraph("Executive Summary", self.styles['Header1']))
        summary_data = [
            ["Total Files Scanned", str(stats.get('total_files', 0))],
            ["Total Size", f"{stats.get('total_size_mb', 0):.2f} MB"],
            ["Junk Files Found", str(stats.get('junk_count', 0))],
            ["Duplicates Found", str(stats.get('duplicate_count', 0))],
            ["Security Risks", str(len(security_risks) if security_risks else 0)],
            ["Archive Suggestions", str(len(archive_suggestions) if archive_suggestions else 0)]
        ]
        t = Table(summary_data, colWidths=[200, 200])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t)
        story.append(Spacer(1, 20))

        # Visual Analytics
        if chart_paths:
            story.append(Paragraph("Visual Analytics", self.styles['Header1']))
            for path in chart_paths:
                if os.path.exists(path):
                    try:
                        img = Image(path, width=400, height=250)
                        story.append(img)
                        story.append(Spacer(1, 10))
                    except:
                        pass
            story.append(PageBreak())

        # Security Risks Summary
        if security_risks:
            story.append(Paragraph("Security Risks Summary", self.styles['Header1']))
            risk_data = [["Filename", "Type", "Severity"]]
            for r in security_risks[:20]: # Limit to top 20
                for risk in r['risks']:
                    risk_data.append([os.path.basename(r['file']['path']), risk['type'], risk['severity']])
            
            t = Table(risk_data, colWidths=[200, 100, 100])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#6C63FF")),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ]))
            story.append(t)

        # Recommendations
        story.append(Paragraph("Top Recommendations", self.styles['Header1']))
        recs = [
            "1. Review and delete identified junk files to free up space.",
            "2. Encrypt or move files containing sensitive information.",
            "3. Archive old projects to the suggested cloud backup destination.",
            "4. Run the generated backup script for critical documents.",
            "5. Schedule a weekly scan to maintain an organized file system."
        ]
        for r in recs:
            story.append(Paragraph(r, self.styles['Normal']))

        # Build
        doc.build(story)
        return self.output_path
