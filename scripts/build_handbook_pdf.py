from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Flowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


SOURCE = Path("docs/JUNIOR-CLOUD-GUIDE.md")
OUTPUT = Path("docs/Junior-Cloud-Chaos-Platform-Guide.pdf")


class ArchitectureDiagram(Flowable):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.width = 174 * mm
        self.height = 92 * mm if kind == "overview" else 65 * mm

    def box(self, canvas, x, y, width, height, text, fill="#eaf2f8", stroke="#1f6f8b"):
        canvas.setFillColor(colors.HexColor(fill))
        canvas.setStrokeColor(colors.HexColor(stroke))
        canvas.roundRect(x, y, width, height, 5, fill=1, stroke=1)
        canvas.setFillColor(colors.HexColor("#14213d"))
        canvas.setFont("Helvetica-Bold", 7.5)
        lines = text.split("\n")
        for index, line in enumerate(lines):
            canvas.drawCentredString(x + width / 2, y + height / 2 + 3 - index * 9, line)

    def arrow(self, canvas, x1, y1, x2, y2, label=""):
        canvas.setStrokeColor(colors.HexColor("#52616b"))
        canvas.setFillColor(colors.HexColor("#52616b"))
        canvas.setLineWidth(1.1)
        canvas.line(x1, y1, x2, y2)
        angle_x = -4 if x2 >= x1 else 4
        canvas.line(x2, y2, x2 + angle_x, y2 + 2.5)
        canvas.line(x2, y2, x2 + angle_x, y2 - 2.5)
        if label:
            canvas.setFont("Helvetica", 6.5)
            canvas.drawCentredString((x1 + x2) / 2, (y1 + y2) / 2 + 3, label)

    def draw(self):
        canvas = self.canv
        if self.kind == "overview":
            canvas.setFont("Helvetica-Bold", 10)
            canvas.setFillColor(colors.HexColor("#16324f"))
            canvas.drawString(0, self.height - 10, "Complete AWS and Kubernetes architecture")
            self.box(canvas, 0, 102, 28 * mm, 13 * mm, "Synthetic\nusers", "#fff3cd", "#d5a000")
            self.box(canvas, 146 * mm, 102, 28 * mm, 13 * mm, "Operator /\nDashboard", "#fce8ef", "#c2185b")
            canvas.setFillColor(colors.HexColor("#f7f9fb"))
            canvas.setStrokeColor(colors.HexColor("#52616b"))
            canvas.roundRect(32 * mm, 3, 110 * mm, 115, 8, fill=1, stroke=1)
            canvas.setFillColor(colors.HexColor("#16324f"))
            canvas.setFont("Helvetica-Bold", 8)
            canvas.drawString(35 * mm, 108, "AWS eu-north-1 / VPC")
            self.box(canvas, 37 * mm, 72, 47 * mm, 30, "AZ A\nK3s control plane\nEC2 + EBS", "#e8f5e9", "#2e7d32")
            self.box(canvas, 90 * mm, 72, 47 * mm, 30, "AZ B\nK3s worker\nEC2 + EBS", "#e8f5e9", "#2e7d32")
            self.box(canvas, 37 * mm, 39, 30 * mm, 24, "Application\n12 services", "#e3f2fd", "#1565c0")
            self.box(canvas, 72 * mm, 39, 30 * mm, 24, "Chaos system\nController\nWatchdog", "#fce4ec", "#ad1457")
            self.box(canvas, 107 * mm, 39, 30 * mm, 24, "Monitoring\nPrometheus\nGrafana / Jaeger", "#fff3e0", "#ef6c00")
            self.box(canvas, 58 * mm, 9, 58 * mm, 19, "PostgreSQL / Redis / Persistent history", "#ede7f6", "#5e35b1")
            self.arrow(canvas, 28 * mm, 108, 37 * mm, 90, "shop")
            self.arrow(canvas, 146 * mm, 108, 102 * mm, 54, "control")
            self.arrow(canvas, 67 * mm, 51, 72 * mm, 51)
            self.arrow(canvas, 102 * mm, 51, 107 * mm, 51)
            self.arrow(canvas, 52 * mm, 39, 72 * mm, 27)
            self.arrow(canvas, 87 * mm, 39, 87 * mm, 28)
        elif self.kind == "experiment":
            labels = ["Operator", "Controller", "Prometheus", "Watchdog", "All Workers", "Target"]
            xs = [0, 29, 58, 87, 116, 145]
            for x, label in zip(xs, labels):
                self.box(canvas, x * mm, 48, 25 * mm, 14 * mm, label)
            for x in xs:
                canvas.setStrokeColor(colors.HexColor("#c2c9d1"))
                canvas.line((x + 12.5) * mm, 47, (x + 12.5) * mm, 4)
            self.arrow(canvas, 12.5 * mm, 43, 41.5 * mm, 43, "submit")
            self.arrow(canvas, 41.5 * mm, 35, 70.5 * mm, 35, "check SLO")
            self.arrow(canvas, 41.5 * mm, 27, 99.5 * mm, 27, "3 s lease")
            self.arrow(canvas, 41.5 * mm, 19, 128.5 * mm, 19, "inject")
            self.arrow(canvas, 128.5 * mm, 11, 157.5 * mm, 11, "fault")
            canvas.setFont("Helvetica", 7)
            canvas.drawString(0, 0, "Then: renew lease -> monitor burn rate -> clean every worker -> verify recovery")
        elif self.kind == "observability":
            self.box(canvas, 0, 35, 35 * mm, 18 * mm, "Services and\nKubernetes")
            self.box(canvas, 47 * mm, 35, 35 * mm, 18 * mm, "Prometheus\nTime series", "#fff3e0", "#ef6c00")
            self.box(canvas, 94 * mm, 35, 35 * mm, 18 * mm, "Grafana\nDashboards", "#fff3e0", "#ef6c00")
            self.box(canvas, 47 * mm, 5, 35 * mm, 18 * mm, "OpenTelemetry\nCollector", "#e8f5e9", "#2e7d32")
            self.box(canvas, 94 * mm, 5, 35 * mm, 18 * mm, "Jaeger\nTraces", "#e8f5e9", "#2e7d32")
            self.arrow(canvas, 35 * mm, 44, 47 * mm, 44, "/metrics")
            self.arrow(canvas, 82 * mm, 44, 94 * mm, 44, "PromQL")
            self.arrow(canvas, 35 * mm, 14, 47 * mm, 14, "OTLP")
            self.arrow(canvas, 82 * mm, 14, 94 * mm, 14, "spans")
        elif self.kind == "recovery":
            self.box(canvas, 0, 38, 28 * mm, 15 * mm, "Controller")
            self.box(canvas, 37 * mm, 38, 28 * mm, 15 * mm, "Watchdog")
            self.box(canvas, 74 * mm, 38, 28 * mm, 15 * mm, "EndpointSlices")
            self.box(canvas, 111 * mm, 38, 28 * mm, 15 * mm, "All Workers")
            self.box(canvas, 148 * mm, 38, 26 * mm, 15 * mm, "Kubernetes")
            self.arrow(canvas, 28 * mm, 46, 37 * mm, 46, "lease")
            canvas.setStrokeColor(colors.HexColor("#c62828"))
            canvas.setLineWidth(2)
            canvas.line(4 * mm, 27, 24 * mm, 17)
            canvas.line(4 * mm, 17, 24 * mm, 27)
            canvas.setFont("Helvetica-Bold", 7)
            canvas.setFillColor(colors.HexColor("#c62828"))
            canvas.drawString(0, 9, "Controller deleted")
            self.arrow(canvas, 51 * mm, 34, 88 * mm, 34, "discover")
            self.arrow(canvas, 102 * mm, 28, 125 * mm, 28, "clean each")
            self.arrow(canvas, 161 * mm, 20, 14 * mm, 20, "replacement")
            canvas.setFillColor(colors.HexColor("#14213d"))
            canvas.setFont("Helvetica", 7)
            canvas.drawString(38 * mm, 9, "Worker local deadline remains the final fallback")


def header_footer(canvas, document):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#52616b"))
    canvas.drawString(18 * mm, 10 * mm, "Hypothesis-Driven Chaos Engineering Platform")
    canvas.drawRightString(192 * mm, 10 * mm, f"Page {document.page}")
    canvas.restoreState()


def flush_table(rows, story, body_style):
    if not rows:
        return
    parsed = [[Paragraph(cell.strip(), body_style) for cell in row.strip("|").split("|")] for row in rows]
    if len(parsed) > 1 and all(set(cell.getPlainText()) <= {"-", ":"} for cell in parsed[1]):
        del parsed[1]
    table = Table(parsed, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16324f")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9aa6b2")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.extend([table, Spacer(1, 4 * mm)])


def build():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="TitleCenter",
            parent=styles["Title"],
            alignment=TA_CENTER,
            textColor=colors.HexColor("#16324f"),
            fontSize=24,
            leading=29,
            spaceAfter=10 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="GuideH1",
            parent=styles["Heading1"],
            textColor=colors.HexColor("#16324f"),
            fontSize=17,
            leading=21,
            spaceBefore=7 * mm,
            spaceAfter=3 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="GuideH2",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#1f6f8b"),
            fontSize=13,
            leading=16,
            spaceBefore=4 * mm,
            spaceAfter=2 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="GuideBody",
            parent=styles["BodyText"],
            fontSize=9.5,
            leading=14,
            spaceAfter=2.5 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="GuideCode",
            parent=styles["Code"],
            fontName="Courier",
            fontSize=7.8,
            leading=10,
            backColor=colors.HexColor("#f1f4f6"),
            borderPadding=5,
            spaceAfter=3 * mm,
        )
    )

    story = [
        Spacer(1, 32 * mm),
        Paragraph("Beginner's Guide to the Hypothesis-Driven Chaos Platform", styles["TitleCenter"]),
        Paragraph(
            "AWS, Kubernetes, distributed-systems safety, observability, experiments, and measured results",
            ParagraphStyle(name="Subtitle", parent=styles["Normal"], alignment=TA_CENTER, fontSize=13, leading=18),
        ),
        Spacer(1, 12 * mm),
        Paragraph("Generated from the repository's verified implementation and live campaign evidence.", styles["GuideBody"]),
        PageBreak(),
    ]

    lines = SOURCE.read_text(encoding="utf-8").splitlines()[1:]
    in_code = False
    mermaid = False
    code_lines = []
    table_rows = []
    for raw in lines:
        line = raw.rstrip()
        if line.startswith("```"):
            flush_table(table_rows, story, styles["GuideBody"])
            table_rows = []
            if in_code:
                if mermaid:
                    content = "\n".join(code_lines)
                    if "Complete AWS" in content or "subgraph AWS" in content:
                        story.append(ArchitectureDiagram("overview"))
                    elif "sequenceDiagram" in content and "Submit experiment" in content:
                        story.append(ArchitectureDiagram("experiment"))
                    elif "Prometheus" in content and "Grafana" in content and "OpenTelemetry" in content:
                        story.append(ArchitectureDiagram("observability"))
                    elif "sequenceDiagram" in content and "EndpointSlices" in content:
                        story.append(ArchitectureDiagram("recovery"))
                else:
                    story.append(Paragraph("<br/>".join(item.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") for item in code_lines), styles["GuideCode"]))
                code_lines = []
                mermaid = False
            else:
                mermaid = line.startswith("```mermaid")
            in_code = not in_code
            continue
        if in_code:
            code_lines.append(line)
            continue
        if line.startswith("|") and line.endswith("|"):
            table_rows.append(line)
            continue
        flush_table(table_rows, story, styles["GuideBody"])
        table_rows = []
        if not line:
            continue
        if line.startswith("## "):
            story.append(Paragraph(line[3:], styles["GuideH1"]))
        elif line.startswith("### "):
            story.append(Paragraph(line[4:], styles["GuideH2"]))
        elif line.startswith("- "):
            story.append(Paragraph(line[2:], styles["GuideBody"], bulletText="•"))
        elif len(line) > 2 and line[0].isdigit() and ". " in line[:4]:
            story.append(Paragraph(line.split(". ", 1)[1], styles["GuideBody"], bulletText=line.split(". ", 1)[0] + "."))
        else:
            escaped = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(escaped, styles["GuideBody"]))
    flush_table(table_rows, story, styles["GuideBody"])

    document = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=18 * mm,
        title="Beginner's Guide to the Hypothesis-Driven Chaos Platform",
        author="Epochry Lab",
    )
    document.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(OUTPUT)


if __name__ == "__main__":
    build()
