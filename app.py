import streamlit as st
import pandas as pd
import plotly.express as px
import hashlib
import re
from io import BytesIO
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether
)

from data_cleaner import (
    clean_ecommerce_data,
    get_data_profile,
    suggest_column_mapping,
    apply_column_mapping,
)
from gemini_assistant import ask_gemini_about_business
from database import save_to_database, run_read_only_query

st.set_page_config(
    page_title="AI E-commerce Analytics Copilot",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- THEME SWITCH ----------------
if "app_theme" not in st.session_state:
    st.session_state["app_theme"] = "Light"

theme = st.sidebar.radio(
    "Choose dashboard theme",
    ["Light", "Dark"],
    horizontal=True,
    key="app_theme"
)

DARK = theme == "Dark"

C = {
    "bg": "#0F172A" if DARK else "#F5F7FB",
    "surface": "#1E293B" if DARK else "#FFFFFF",
    "sidebar": "#111827" if DARK else "#14213D",
    "text": "#F1F5F9" if DARK else "#14213D",
    "muted": "#CBD5E1" if DARK else "#64748B",
    "border": "#334155" if DARK else "#E2E8F0",
    "accent": "#60A5FA" if DARK else "#2563EB",
    "tab": "#273449" if DARK else "#E8F1FF",
    "plot": "#1E293B" if DARK else "#FFFFFF",
    "grid": "#334155" if DARK else "#E2E8F0"
}

# ---------------- FRONTEND CSS ----------------
st.markdown(f"""
<style>

.stApp {{
    background-color: {C["bg"]};
    color: {C["text"]};
}}

.block-container {{
    padding-top: 1.8rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}}

[data-testid="stSidebar"] {{
    background-color: {C["sidebar"]};
}}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] .stCaption {{
    color: #F8FAFC !important;
}}

[data-testid="stSidebar"] hr {{
    border-color: {C["border"]};
}}

[data-testid="stSidebar"] input {{
    background-color: {C["surface"]} !important;
    color: {C["text"]} !important;
    -webkit-text-fill-color: {C["text"]} !important;
}}

[data-testid="stSidebar"] [data-baseweb="select"] {{
    background-color: {C["surface"]} !important;
}}

[data-testid="stSidebar"] [data-baseweb="select"] * {{
    color: {C["text"]} !important;
}}

[data-testid="stSidebar"] [data-testid="stDateInput"] {{
    background-color: {C["surface"]};
    border-radius: 9px;
    padding: 7px;
}}

[data-testid="stSidebar"] [data-testid="stDateInput"] label {{
    color: {C["text"]} !important;
}}

[data-testid="stSidebar"] [data-testid="stFileUploader"] {{
    background-color: {C["surface"]};
    border: 1px dashed {C["border"]};
    border-radius: 10px;
    padding: 12px;
}}

[data-testid="stSidebar"] [data-testid="stFileUploader"] label,
[data-testid="stSidebar"] [data-testid="stFileUploader"] p,
[data-testid="stSidebar"] [data-testid="stFileUploader"] span {{
    color: {C["text"]} !important;
}}

.stApp p,
.stApp label,
.stApp li {{
    color: {C["text"]};
}}

h1, h2, h3, h4 {{
    color: {C["text"]};
    font-weight: 700;
}}

.hero {{
    padding: 32px;
    border-radius: 18px;
    background: linear-gradient(120deg, #14213D, #274C77);
    color: white;
    margin-bottom: 28px;
    box-shadow: 0 8px 24px rgba(20,33,61,.12);
}}

.hero h1 {{
    color: white !important;
    font-size: 34px;
    font-weight: 750;
    margin-bottom: 10px;
}}

.hero p {{
    color: #DBEAFE !important;
    font-size: 15px;
    margin-bottom: 0;
}}

div[data-testid="stMetric"] {{
    background: {C["surface"]};
    border: 1px solid {C["border"]};
    padding: 19px 18px;
    border-radius: 14px;
    box-shadow: 0 3px 12px rgba(0,0,0,.045);
}}

div[data-testid="stMetric"]:hover {{
    border-color: {C["accent"]};
}}

div[data-testid="stMetricLabel"] {{
    color: {C["muted"]} !important;
    font-size: 14px;
    font-weight: 600;
}}

div[data-testid="stMetricValue"] {{
    color: {C["text"]} !important;
    font-size: 25px;
    font-weight: 700;
}}

.stTabs [data-baseweb="tab-list"] {{
    gap: 8px;
    background: {C["surface"]};
    padding: 9px;
    border-radius: 12px;
    border: 1px solid {C["border"]};
}}

.stTabs [data-baseweb="tab"] {{
    border-radius: 8px;
    padding: 10px 15px;
    color: {C["muted"]};
    font-weight: 600;
}}

.stTabs [aria-selected="true"] {{
    background: {C["tab"]};
    color: {C["accent"]} !important;
}}

.stButton > button,
.stDownloadButton > button {{
    border-radius: 9px;
    font-weight: 600;
    padding: 9px 18px;
    border: 1px solid {C["border"]};
}}

div[data-testid="stDataFrame"] {{
    border: 1px solid {C["border"]};
    border-radius: 12px;
    overflow: hidden;
}}

.stTextInput input,
.stTextArea textarea {{
    border-radius: 9px;
    background: {C["surface"]};
    color: {C["text"]};
}}

div[data-testid="stExpander"] {{
    background: transparent !important;
    border: 1px solid {C["border"]} !important;
    border-radius: 12px !important;
    overflow: hidden;
}}

div[data-testid="stExpander"] details {{
    background: transparent !important;
}}

div[data-testid="stExpander"] summary {{
    background: {C["surface"]} !important;
    border-radius: 12px !important;
}}

div[data-testid="stExpander"] summary:hover {{
    background: {C["tab"]} !important;
}}

div[data-testid="stExpander"] [data-testid="stExpanderDetails"] {{
    background: {C["bg"]} !important;
    border-top: 1px solid {C["border"]} !important;
}}

div[data-testid="stExpander"] [data-testid="stVerticalBlock"] {{
    background: transparent !important;
}}

.footer {{
    text-align: center;
    color: {C["muted"]};
    padding: 25px;
    font-size: 13px;
    line-height: 1.8;
}}

div[data-testid="stAlert"] {{
    border-radius: 10px !important;
    opacity: 1 !important;
    visibility: visible !important;
}}

div[data-testid="stAlert"][kind="success"] {{
    background-color: #DCFCE7 !important;
    border: 1px solid #86EFAC !important;
}}

div[data-testid="stAlert"][kind="success"] p,
div[data-testid="stAlert"][kind="success"] span {{
    color: #166534 !important;
    -webkit-text-fill-color: #166534 !important;
    font-weight: 700 !important;
}}

div[data-testid="stAlert"] p {{
    font-weight: 600;
}}

</style>
""", unsafe_allow_html=True)


# ---------------- HELPERS ----------------
def format_currency(value):
    return f"₹{value:,.2f}"


def format_crore(value):
    return f"₹{value / 10000000:.2f} Cr"


def style_figure(fig):
    fig.update_layout(
        template="plotly_dark" if DARK else "plotly_white",
        paper_bgcolor=C["plot"],
        plot_bgcolor=C["plot"],
        font=dict(family="Arial", color=C["text"]),
        title_font=dict(color=C["text"], size=18),
        margin=dict(l=15, r=15, t=55, b=15)
    )

    fig.update_xaxes(
        gridcolor=C["grid"],
        zerolinecolor=C["grid"],
        tickfont=dict(color=C["muted"])
    )

    fig.update_yaxes(
        gridcolor=C["grid"],
        zerolinecolor=C["grid"],
        tickfont=dict(color=C["muted"])
    )

    return fig


def create_bar_chart(data, x, y, title):
    fig = px.bar(
        data,
        x=x,
        y=y,
        title=title,
        text_auto=".2s",
        template="plotly_dark" if DARK else "plotly_white",
        color=y,
        color_continuous_scale="Blues"
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title="",
        yaxis_title="Revenue (₹)"
    )

    return style_figure(fig)


def create_ai_report_pdf(question, answer, record_count, completed_orders=None, completed_customers=None):
    """Create a visual PDF dashboard while retaining all AI answer text and exact figures."""
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics.charts.barcharts import HorizontalBarChart
    from reportlab.graphics.charts.linecharts import HorizontalLineChart

    buffer = BytesIO()
    navy = colors.HexColor("#14213D")
    blue = colors.HexColor("#2563EB")
    light = colors.HexColor("#F4F7FB")
    ink = colors.HexColor("#1E293B")
    muted = colors.HexColor("#64748B")
    border = colors.HexColor("#D8E1ED")

    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=16 * mm, leftMargin=16 * mm,
        topMargin=22 * mm, bottomMargin=19 * mm,
        title="AI E-commerce Business Intelligence Report",
        author="AI E-commerce Analytics Copilot"
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("DashTitle2", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=19, leading=23, textColor=colors.white, alignment=TA_LEFT, spaceAfter=4)
    subtitle_style = ParagraphStyle("DashSub2", parent=styles["Normal"], fontSize=8,
        leading=11, textColor=colors.HexColor("#DCE8FF"))
    section_style = ParagraphStyle("DashSection2", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=11, leading=14, textColor=navy, spaceBefore=11, spaceAfter=6)
    body_style = ParagraphStyle("DashBody2", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=8, leading=11, textColor=ink, spaceAfter=4, wordWrap="CJK")
    small_style = ParagraphStyle("DashSmall2", parent=body_style, fontSize=7, leading=9, textColor=muted)
    bullet_style = ParagraphStyle("DashBullet2", parent=body_style, leftIndent=10, firstLineIndent=-7)
    cell_style = ParagraphStyle("DashCell2", parent=body_style, fontSize=6.8, leading=8.5, spaceAfter=0)
    head_style = ParagraphStyle("DashHead2", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white)

    answer_text = str(answer or "")
    lines = answer_text.splitlines()
    story = []

    banner = Table([[[Paragraph("AI Business Intelligence Report", title_style),
                      Paragraph("DYNAMIC E-COMMERCE ANALYSIS", subtitle_style)]]], colWidths=[doc.width])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0,0),(-1,-1),navy), ("LEFTPADDING",(0,0),(-1,-1),14),
        ("RIGHTPADDING",(0,0),(-1,-1),14), ("TOPPADDING",(0,0),(-1,-1),12),
        ("BOTTOMPADDING",(0,0),(-1,-1),12)
    ]))
    story += [banner, Spacer(1,7), Paragraph(
        f"Generated {datetime.now().strftime('%d %B %Y, %I:%M %p')}  |  {int(record_count):,} records analysed", small_style)]
    story += [Paragraph("Business question", section_style), Paragraph(escape(str(question)), body_style)]

    # Extract useful KPI figures from the answer when explicitly stated.
    def find_metric(pattern):
        match = re.search(pattern, answer_text, flags=re.IGNORECASE)
        if not match:
            return None
        raw = match.group(1).replace(",", "").strip()
        try:
            return float(raw)
        except ValueError:
            return None

    completed_revenue = find_metric(
        r"(?:total|overall)\s+(?:completed\s+)?revenue(?:\s+was|\s+is|:)?\s*₹?\s*([0-9][0-9,]*(?:\.\d+)?)"
    )
    aov_from_answer = find_metric(
        r"(?:average\s+order\s+value|AOV)(?:\s+is|\s+was|:)?\s*₹?\s*([0-9][0-9,]*(?:\.\d+)?)"
    )
    kpis = [("RECORDS ANALYSED", f"{int(record_count):,}")]
    if completed_orders is not None:
        kpis.append(("COMPLETED ORDERS", f"{int(completed_orders):,}"))
    if completed_customers is not None:
        kpis.append(("COMPLETED CUSTOMERS", f"{int(completed_customers):,}"))
    if completed_revenue is not None:
        kpis.append(("COMPLETED REVENUE", f"₹{completed_revenue:,.2f}"))
    if aov_from_answer is not None:
        kpis.append(("AVERAGE ORDER VALUE", f"₹{aov_from_answer:,.2f}"))

    kpi_cells = []
    for label, value in kpis:
        kpi_cells.append([Paragraph(f'<font color="#64748B" size="6"><b>{label}</b></font>', small_style),
                          Paragraph(f'<font color="#14213D" size="12"><b>{escape(value)}</b></font>', body_style)])
    kpi = Table([kpi_cells], colWidths=[doc.width / len(kpi_cells)] * len(kpi_cells))
    kpi.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,-1),light), ("BOX",(0,0),(-1,-1),0.5,border),
        ("INNERGRID",(0,0),(-1,-1),0.4,border), ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("LEFTPADDING",(0,0),(-1,-1),7), ("RIGHTPADDING",(0,0),(-1,-1),5),
        ("TOPPADDING",(0,0),(-1,-1),7), ("BOTTOMPADDING",(0,0),(-1,-1),7)
    ]))
    story += [Paragraph("Dataset snapshot", section_style), kpi]

    # Convert Markdown tables to real PDF tables, retaining every cell value.
    table_blocks, consumed = [], set()
    i = 0
    while i < len(lines):
        if "|" in lines[i] and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i+1]):
            block, j = [lines[i]], i + 1
            while j < len(lines) and "|" in lines[j]:
                block.append(lines[j]); j += 1
            parsed = []
            for row in block:
                cells = [c.strip() for c in row.strip().strip("|").split("|")]
                if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells):
                    continue
                parsed.append(cells)
            if len(parsed) >= 2:
                table_blocks.append(parsed)
                consumed.update(range(i, j))
                i = j
                continue
        i += 1

    if table_blocks:
        story.append(Paragraph("Detailed data tables", section_style))
    for rows in table_blocks:
        ncols = max(len(r) for r in rows)
        rows = [r + [""] * (ncols-len(r)) for r in rows]
        data = [[Paragraph(escape(c.replace("**", "")), head_style) for c in rows[0]]]
        data += [[Paragraph(escape(c.replace("**", "")), cell_style) for c in row] for row in rows[1:]]
        tbl = Table(data, colWidths=[doc.width/ncols]*ncols, repeatRows=1, hAlign="LEFT")
        tbl.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),navy), ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,light]),
            ("GRID",(0,0),(-1,-1),0.35,border), ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("LEFTPADDING",(0,0),(-1,-1),5), ("RIGHTPADDING",(0,0),(-1,-1),5),
            ("TOPPADDING",(0,0),(-1,-1),5), ("BOTTOMPADDING",(0,0),(-1,-1),5)
        ]))
        story += [tbl, Spacer(1,7)]

    # Detect consecutive label:value bullet/numbered lines (e.g. monthly revenue,
    # city totals, category totals) and add a chart. Original text remains below.
    series_groups = []
    current_group = []
    label_value = re.compile(
        r"^\s*(?:[•*]\s*|\d+[.)]\s*)?(.{2,45}?)\s*:\s*₹?\s*([0-9][0-9,]*(?:\.\d+)?)\s*(?:INR|₹)?\s*$",
        re.IGNORECASE
    )
    for line in lines:
        m = label_value.match(line)
        if m:
            label = re.sub(r"\*\*", "", m.group(1)).strip()
            try:
                value = float(m.group(2).replace(",", ""))
                current_group.append((label, value))
            except ValueError:
                if len(current_group) >= 2:
                    series_groups.append(current_group)
                current_group = []
        else:
            # Gemini often inserts blank lines between bullet points.
            # Ignore those blanks so a 12-month series remains one chartable group.
            if not line.strip():
                continue
            if len(current_group) >= 2:
                series_groups.append(current_group)
            current_group = []
    if len(current_group) >= 2:
        series_groups.append(current_group)

    # Avoid duplicate charts for identical series and chart only small readable groups.
    seen_groups = set()
    chart_count = 0
    for group in series_groups:
        signature = tuple((a, round(v, 2)) for a, v in group)
        if signature in seen_groups or not (2 <= len(group) <= 15):
            continue
        seen_groups.add(signature)
        labels = [a[:22] for a, _ in group]
        values = [v for _, v in group]
        drawing = Drawing(doc.width, max(115, 19 * len(group) + 30))
        chart = HorizontalBarChart()
        chart.x, chart.y = 115, 12
        chart.width = doc.width - 135
        chart.height = max(80, 19 * len(group))
        chart.data = [values]
        chart.categoryAxis.categoryNames = labels
        chart.categoryAxis.labels.fontName = "Helvetica"
        chart.categoryAxis.labels.fontSize = 6
        chart.valueAxis.labels.fontName = "Helvetica"
        chart.valueAxis.labels.fontSize = 6
        chart.valueAxis.valueMin = 0
        chart.valueAxis.valueMax = max(values) * 1.15 if max(values) else 1
        chart.valueAxis.valueStep = chart.valueAxis.valueMax / 4
        chart.bars[0].fillColor = blue
        chart.bars[0].strokeColor = blue
        chart.barWidth = min(10, max(5, chart.height / len(values) * 0.55))
        drawing.add(chart)
        chart_count += 1
        story += [Paragraph(f"Visual comparison {chart_count}", small_style), drawing, Spacer(1,6)]

    # Preserve all answer content, including figures, recommendations and narrative.
    story.append(Paragraph("AI analysis and business interpretation", section_style))
    for idx, raw in enumerate(lines):
        if idx in consumed:
            continue
        line = raw.strip()
        if not line:
            story.append(Spacer(1,2)); continue
        heading = re.match(r"^#{1,4}\s+(.+)", line)
        if heading:
            story.append(Paragraph(escape(heading.group(1).replace("**","")), section_style))
            continue
        if line.startswith(("- ", "* ", "• ")):
            content = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", escape(line[2:] if not line.startswith("• ") else line[2:]))
            story.append(Paragraph("• " + content, bullet_style))
            continue
        if line.startswith("|"):
            continue
        content = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", escape(line))
        story.append(Paragraph(content, body_style))

    story += [Spacer(1,10), Paragraph(
        "Note: KPI values are calculated from the selected dataset where available. Other findings and figures are reproduced from the AI response; charts are visual summaries and do not replace the exact figures in the analysis.", small_style)]

    def page_chrome(canvas, document):
        canvas.saveState()
        w, h = A4
        if document.page > 1:
            canvas.setStrokeColor(border); canvas.line(16*mm,h-15*mm,w-16*mm,h-15*mm)
            canvas.setFont("Helvetica-Bold",7); canvas.setFillColor(muted)
            canvas.drawString(16*mm,h-11*mm,"AI E-COMMERCE ANALYTICS COPILOT")
        canvas.setStrokeColor(border); canvas.line(16*mm,13*mm,w-16*mm,13*mm)
        canvas.setFont("Helvetica",7); canvas.setFillColor(muted)
        canvas.drawString(16*mm,8*mm,"Business intelligence report")
        canvas.drawRightString(w-16*mm,8*mm,f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=page_chrome, onLaterPages=page_chrome)
    buffer.seek(0)
    return buffer.getvalue()


# ---------------- HEADER ----------------
st.markdown("""
<div class="hero">
    <h1>🛍️ AI E-commerce Analytics Copilot</h1>
    <p>Your intelligent business analytics platform. Clean data, explore performance,
    discover insights and ask Gemini AI business questions.</p>
</div>
""", unsafe_allow_html=True)


# ---------------- FILE UPLOAD ----------------
st.sidebar.divider()
st.sidebar.title("📂 Data Management")
st.sidebar.caption("Upload your business dataset to begin.")

uploaded_file = st.sidebar.file_uploader(
    "Upload your sales dataset",
    type=["csv", "xlsx"],
    key="sales_file_uploader"
)

if uploaded_file is None:
    st.info(
        "Welcome! Upload a CSV or Excel sales dataset from the sidebar "
        "to start analysing your business."
    )

    st.markdown("## What this dashboard can do")

    a, b, c = st.columns(3)

    a.metric("Feature 01", "Data Cleaning")
    a.caption("Remove duplicates and identify data-quality issues.")

    b.metric("Feature 02", "Business Analytics")
    b.caption("Analyse revenue, products, categories and cities.")

    c.metric("Feature 03", "Gemini AI")
    c.caption("Ask questions and receive AI-generated business analysis.")

    st.stop()


try:

    # ---------------- LOAD, PROFILE AND MAP COLUMNS ----------------
    if uploaded_file.name.lower().endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    if df.empty:
        st.error("The uploaded file is empty. Please upload a file containing data.")
        st.stop()

    st.markdown("## 🔎 Dataset Profile")
    profile = get_data_profile(df)
    profile_df = pd.DataFrame(profile["columns"])

    metric_col1, metric_col2 = st.columns(2)
    metric_col1.metric("Total Rows", profile["total_rows"])
    metric_col2.metric("Total Columns", profile["total_columns"])

    st.markdown("### Column Information")
    st.dataframe(
        profile_df[["name", "data_type", "missing_values", "unique_values"]],
        use_container_width=True,
        hide_index=True
    )

    # ---------------- AUTOMATIC COLUMN MAPPING ----------------
    required = [
        "Order_ID", "Product", "Category", "Units", "Price",
        "City", "Payment_Status", "Customer_ID"
    ]
    optional = ["Order_Date"]

    # Automatically match uploaded column names to the dashboard fields.
    mapping = suggest_column_mapping(df)
    mapping = {
        target: source
        for target, source in mapping.items()
        if source in df.columns
    }

    missing_mapping = [column for column in required if column not in mapping]
    if missing_mapping:
        st.error(
            "I could not automatically identify these required fields: "
            + ", ".join(missing_mapping)
            + ". Please check your file's column names. This dashboard currently "
            "supports e-commerce datasets."
        )
        st.stop()

    mapped_df = apply_column_mapping(df, mapping)

    st.success("Columns matched automatically. Your dataset is ready for analysis.")
    with st.expander("See automatic column matches"):
        mapping_rows = [
            {"Dashboard field": target, "Your file's column": source}
            for target, source in mapping.items()
        ]
        st.dataframe(mapping_rows, use_container_width=True, hide_index=True)
    cleaned_df, report = clean_ecommerce_data(mapped_df)

    missing = [
        col for col in required
        if col not in cleaned_df.columns
    ]

    if missing:
        st.error(f"Missing required columns: {missing}")
        st.stop()

    cleaned_df["Units"] = pd.to_numeric(
        cleaned_df["Units"],
        errors="coerce"
    )

    cleaned_df["Price"] = pd.to_numeric(
        cleaned_df["Price"],
        errors="coerce"
    )

    before_validation = len(cleaned_df)

    cleaned_df = cleaned_df.dropna(
        subset=required
    ).copy()

    cleaned_df = cleaned_df[
        (cleaned_df["Units"] > 0) &
        (cleaned_df["Price"] >= 0)
    ].copy()

    for col in [
        "Payment_Status", "City", "Category",
        "Product", "Customer_ID"
    ]:
        cleaned_df[col] = (
            cleaned_df[col].astype(str).str.strip()
        )

    cleaned_df["Payment_Status"] = (
        cleaned_df["Payment_Status"].str.lower()
    )

    removed_rows = before_validation - len(cleaned_df)

    if cleaned_df.empty:
        st.error("No valid data available for analysis.")
        st.stop()

    cleaned_df["Revenue"] = (
        cleaned_df["Units"] * cleaned_df["Price"]
    )

    if "Order_Date" in cleaned_df.columns:
        cleaned_df["Order_Date"] = pd.to_datetime(
            cleaned_df["Order_Date"],
            errors="coerce"
        )

    # ---------------- SQLITE INTEGRATION ----------------
    file_hash = hashlib.sha256(
        uploaded_file.getvalue()
    ).hexdigest()

    if st.session_state.get("last_saved_file_hash") != file_hash:

        try:
            saved_count = save_to_database(cleaned_df)

            st.session_state["last_saved_file_hash"] = file_hash
            st.session_state["sqlite_saved_count"] = saved_count
            st.session_state["sqlite_status"] = "success"

        except Exception as db_error:

            st.session_state["sqlite_status"] = "error"
            st.session_state["sqlite_error"] = str(db_error)

    if st.session_state.get("sqlite_status") == "success":

        st.sidebar.success(
            f"SQLite updated successfully: "
            f"{st.session_state['sqlite_saved_count']:,} records saved!"
        )

    elif st.session_state.get("sqlite_status") == "error":

        st.sidebar.error(
            f"Database saving failed: "
            f"{st.session_state['sqlite_error']}"
        )

    # ---------------- DATA QUALITY REPORT ----------------
    with st.expander("🧹 View Data Cleaning & Quality Report"):

        q1, q2, q3 = st.columns(3)

        q1.metric("Original Rows", f"{len(df):,}")
        q2.metric("Cleaned Rows", f"{len(cleaned_df):,}")

        q3.metric(
            "Duplicates Removed",
            report["Duplicate Rows Removed"]
        )

        if removed_rows:
            st.warning(
                f"{removed_rows:,} additional invalid or incomplete "
                "rows were excluded from analysis."
            )

        st.write("Missing Values")
        st.json(report["Missing Values"])

        st.write("Other Data Quality Checks")

        st.json({
            k: v for k, v in report.items()
            if k != "Missing Values"
        })

    # ---------------- FILTERS ----------------
    st.sidebar.divider()
    st.sidebar.title("🎛️ Dashboard Filters")

    analysis_df = cleaned_df.copy()

    if "Order_Date" in analysis_df.columns:

        valid_dates = analysis_df["Order_Date"].dropna()

        if not valid_dates.empty:

            min_date = valid_dates.min().date()
            max_date = valid_dates.max().date()

            date_choice = st.sidebar.date_input(
                "📅 Date Range",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                key="date_filter"
            )

            if isinstance(date_choice, (tuple, list)):

                if len(date_choice) == 2:

                    start_date, end_date = date_choice

                    analysis_df = analysis_df[
                        analysis_df["Order_Date"].dt.date.between(
                            start_date,
                            end_date
                        )
                    ].copy()

                else:
                    st.sidebar.info(
                        "Select both start and end dates."
                    )

            else:

                analysis_df = analysis_df[
                    analysis_df["Order_Date"].dt.date == date_choice
                ].copy()

    city_options = sorted(
        cleaned_df["City"].dropna().unique().tolist()
    )

    selected_cities = st.sidebar.multiselect(
        "🌍 Select Cities",
        city_options,
        default=city_options,
        key="city_filter"
    )

    if not selected_cities:
        st.warning("Please select at least one city.")
        st.stop()

    analysis_df = analysis_df[
        analysis_df["City"].isin(selected_cities)
    ].copy()

    category_options = sorted(
        cleaned_df["Category"].dropna().unique().tolist()
    )

    selected_categories = st.sidebar.multiselect(
        "📦 Select Categories",
        category_options,
        default=category_options,
        key="category_filter"
    )

    if not selected_categories:
        st.warning("Please select at least one category.")
        st.stop()

    analysis_df = analysis_df[
        analysis_df["Category"].isin(selected_categories)
    ].copy()

    if analysis_df.empty:
        st.warning(
            "No records match your selected filters. "
            "Please change your selections."
        )
        st.stop()

    st.sidebar.success(
        f"{len(analysis_df):,} records selected"
    )

    # ---------------- BUSINESS METRICS ----------------
    completed = analysis_df[
        analysis_df["Payment_Status"] == "completed"
    ].copy()

    cancelled = analysis_df[
        analysis_df["Payment_Status"] == "cancelled"
    ].copy()

    total_revenue = completed["Revenue"].sum()
    total_orders = len(analysis_df)
    completed_orders = len(completed)
    cancelled_orders = len(cancelled)

    cancellation_rate = (
        cancelled_orders / total_orders * 100
        if total_orders else 0
    )

    average_order_value = (
        total_revenue / completed_orders
        if completed_orders else 0
    )

    # ---------------- CUSTOMER ANALYTICS ----------------
    total_customers = analysis_df["Customer_ID"].nunique()

    customer_order_counts = (
        completed.groupby("Customer_ID")["Order_ID"].nunique()
    )

    repeat_customers = int(
        (customer_order_counts > 1).sum()
    )

    customers_with_completed_orders = len(
        customer_order_counts
    )

    repeat_customer_rate = (
        repeat_customers / customers_with_completed_orders * 100
        if customers_with_completed_orders else 0
    )

    customer_revenue = (
        completed.groupby("Customer_ID")
        .agg(
            Total_Revenue=("Revenue", "sum"),
            Total_Orders=("Order_ID", "nunique")
        )
        .reset_index()
        .sort_values("Total_Revenue", ascending=False)
    )

    # ---------------- CUSTOMER SEGMENTATION ----------------
    customer_count = len(customer_revenue)

    if customer_count >= 3:
        customer_revenue["Customer_Segment"] = pd.qcut(
            customer_revenue["Total_Revenue"].rank(method="first"),
            q=3,
            labels=["Low Value", "Regular", "High Value"]
        )
    elif customer_count == 2:
        customer_revenue["Customer_Segment"] = ["Low Value", "High Value"]
    elif customer_count == 1:
        customer_revenue["Customer_Segment"] = ["High Value"]
    else:
        customer_revenue["Customer_Segment"] = pd.Series(dtype="object")

    segment_summary = (
        customer_revenue.groupby(
            "Customer_Segment",
            observed=False
        )
        .agg(
            Customers=("Customer_ID", "count"),
            Revenue=("Total_Revenue", "sum")
        )
        .reset_index()
    )

    # ---------------- MAIN KPI SECTION ----------------
    st.markdown("## 📊 Business Performance Overview")

    k1, k2, k3, k4, k5 = st.columns(5)

    k1.metric(
        "Total Revenue",
        format_crore(total_revenue)
    )

    k2.metric(
        "Total Orders",
        f"{total_orders:,}"
    )

    k3.metric(
        "Completed Orders",
        f"{completed_orders:,}"
    )

    k4.metric(
        "Cancellation Rate",
        f"{cancellation_rate:.2f}%"
    )

    k5.metric(
        "Average Order Value",
        format_currency(average_order_value)
    )

    st.divider()

    # ---------------- CUSTOMER KPI SECTION ----------------
    st.markdown("## 👥 Customer Performance")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Customers",
        f"{total_customers:,}"
    )

    c2.metric(
        "Repeat Customers",
        f"{repeat_customers:,}"
    )

    c3.metric(
        "Repeat Customer Rate",
        f"{repeat_customer_rate:.2f}%"
    )

    st.divider()

    # ---------------- TABS ----------------
    tabs = st.tabs([
        "📈 Overview",
        "🛍️ Products",
        "📦 Categories",
        "🌍 Cities",
        "💡 Business Insights",
        "🤖 Gemini AI",
        "📋 Data",
        "💻 SQL Analysis",
        "👥 Customer Analytics"
    ])

    # =========================================================
    # TAB 1: OVERVIEW
    # =========================================================
    with tabs[0]:

        st.markdown("### Revenue and Order Trends")

        col1, col2 = st.columns(2)

        with col1:

            if not completed.empty:

                revenue_by_status = (
                    analysis_df.groupby("Payment_Status")["Revenue"]
                    .sum()
                    .reset_index()
                )

                fig = px.bar(
                    revenue_by_status,
                    x="Payment_Status",
                    y="Revenue",
                    title="Revenue by Payment Status",
                    text_auto=".2s",
                    color="Payment_Status"
                )

                st.plotly_chart(
                    style_figure(fig),
                    use_container_width=True
                )

        with col2:

            status_counts = (
                analysis_df["Payment_Status"]
                .value_counts()
                .reset_index()
            )

            status_counts.columns = [
                "Payment_Status",
                "Orders"
            ]

            fig = px.pie(
                status_counts,
                names="Payment_Status",
                values="Orders",
                title="Order Status Distribution",
                hole=0.45
            )

            st.plotly_chart(
                style_figure(fig),
                use_container_width=True
            )

        if "Order_Date" in completed.columns:

            monthly_revenue = completed.dropna(
                subset=["Order_Date"]
            ).copy()

            if not monthly_revenue.empty:

                monthly_revenue["Month"] = (
                    monthly_revenue["Order_Date"]
                    .dt.to_period("M")
                    .astype(str)
                )

                monthly_revenue = (
                    monthly_revenue.groupby("Month")["Revenue"]
                    .sum()
                    .reset_index()
                    .sort_values("Month")
                )

                fig = px.line(
                    monthly_revenue,
                    x="Month",
                    y="Revenue",
                    title="Monthly Revenue Trend",
                    markers=True
                )

                st.plotly_chart(
                    style_figure(fig),
                    use_container_width=True
                )

        st.markdown("### Top 10 Customers")

        st.dataframe(
            customer_revenue.head(10),
            use_container_width=True,
            hide_index=True
        )

    # =========================================================
    # TAB 2: PRODUCTS
    # =========================================================
    with tabs[1]:

        st.markdown("### Product Performance Analysis")

        if completed.empty:

            st.info("No completed orders available for product analysis.")

        else:

            product_summary = (
                completed.groupby("Product")
                .agg(
                    Total_Revenue=("Revenue", "sum"),
                    Units_Sold=("Units", "sum"),
                    Total_Orders=("Order_ID", "nunique")
                )
                .reset_index()
                .sort_values("Total_Revenue", ascending=False)
            )

            p1, p2 = st.columns(2)

            with p1:

                fig = create_bar_chart(
                    product_summary.head(10),
                    "Product",
                    "Total_Revenue",
                    "Top Products by Revenue"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            with p2:

                fig = px.bar(
                    product_summary.sort_values(
                        "Units_Sold",
                        ascending=False
                    ).head(10),
                    x="Product",
                    y="Units_Sold",
                    title="Top Products by Units Sold",
                    text_auto=True
                )

                st.plotly_chart(
                    style_figure(fig),
                    use_container_width=True
                )

            st.markdown("### Product Performance Table")

            st.dataframe(
                product_summary,
                use_container_width=True,
                hide_index=True
            )

    # =========================================================
    # TAB 3: CATEGORIES
    # =========================================================
    with tabs[2]:

        st.markdown("### Category Performance Analysis")

        if completed.empty:

            st.info("No completed orders available for category analysis.")

        else:

            category_summary = (
                completed.groupby("Category")
                .agg(
                    Total_Revenue=("Revenue", "sum"),
                    Units_Sold=("Units", "sum"),
                    Total_Orders=("Order_ID", "nunique")
                )
                .reset_index()
                .sort_values("Total_Revenue", ascending=False)
            )

            col1, col2 = st.columns(2)

            with col1:

                fig = px.bar(
                    category_summary,
                    x="Category",
                    y="Total_Revenue",
                    title="Revenue by Category",
                    text_auto=".2s"
                )

                st.plotly_chart(
                    style_figure(fig),
                    use_container_width=True
                )

            with col2:

                fig = px.pie(
                    category_summary,
                    names="Category",
                    values="Total_Revenue",
                    title="Category Revenue Contribution",
                    hole=0.45
                )

                st.plotly_chart(
                    style_figure(fig),
                    use_container_width=True
                )

            st.dataframe(
                category_summary,
                use_container_width=True,
                hide_index=True
            )

    # =========================================================
    # TAB 4: CITIES
    # =========================================================
    with tabs[3]:

        st.markdown("### City Performance Analysis")

        if completed.empty:

            st.info("No completed orders available for city analysis.")

        else:

            city_summary = (
                completed.groupby("City")
                .agg(
                    Total_Revenue=("Revenue", "sum"),
                    Total_Orders=("Order_ID", "nunique"),
                    Units_Sold=("Units", "sum")
                )
                .reset_index()
                .sort_values("Total_Revenue", ascending=False)
            )

            col1, col2 = st.columns(2)

            with col1:

                fig = px.bar(
                    city_summary,
                    x="City",
                    y="Total_Revenue",
                    title="Revenue by City",
                    text_auto=".2s"
                )

                st.plotly_chart(
                    style_figure(fig),
                    use_container_width=True
                )

            with col2:

                fig = px.pie(
                    city_summary,
                    names="City",
                    values="Total_Revenue",
                    title="City Revenue Contribution",
                    hole=0.45
                )

                st.plotly_chart(
                    style_figure(fig),
                    use_container_width=True
                )

            st.markdown("### City Performance Table")

            st.dataframe(
                city_summary,
                use_container_width=True,
                hide_index=True
            )

    # =========================================================
    # TAB 5: BUSINESS INSIGHTS
    # =========================================================
    with tabs[4]:

        st.markdown("### 💡 Business Insights")

        if completed.empty:

            st.info("No completed orders available to generate insights.")

        else:

            best_product = (
                completed.groupby("Product")["Revenue"]
                .sum()
                .idxmax()
            )

            best_city = (
                completed.groupby("City")["Revenue"]
                .sum()
                .idxmax()
            )

            best_category = (
                completed.groupby("Category")["Revenue"]
                .sum()
                .idxmax()
            )

            highest_revenue = (
                completed.groupby("Product")["Revenue"]
                .sum()
                .max()
            )

            st.success(
                f"Your highest-revenue product is {best_product}, "
                f"generating {format_currency(highest_revenue)}."
            )

            st.info(
                f"{best_city} is your highest-revenue city."
            )

            st.info(
                f"{best_category} is your highest-revenue category."
            )

            st.markdown("### Customer Segmentation")

            col1, col2 = st.columns(2)

            with col1:

                fig = px.bar(
                    segment_summary,
                    x="Customer_Segment",
                    y="Customers",
                    title="Customers by Segment",
                    text_auto=True,
                    color="Customer_Segment"
                )

                st.plotly_chart(
                    style_figure(fig),
                    use_container_width=True
                )

            with col2:

                fig = px.pie(
                    segment_summary,
                    names="Customer_Segment",
                    values="Revenue",
                    title="Revenue by Customer Segment",
                    hole=0.4
                )

                st.plotly_chart(
                    style_figure(fig),
                    use_container_width=True
                )

            st.markdown("### Customer Segment Details")

            st.dataframe(
                segment_summary,
                use_container_width=True,
                hide_index=True
            )

    # =========================================================
    # TAB 9: CUSTOMER ANALYTICS
    # =========================================================
    with tabs[8]:

        st.markdown("### 👥 Customer Analytics Dashboard")
        st.caption("Understand customer value, buying frequency and revenue contribution.")

        if customer_revenue.empty:
            st.info("No completed customer orders are available for customer analytics.")
        else:
            one_time_customers = int((customer_order_counts == 1).sum())
            repeat_customer_count = int((customer_order_counts > 1).sum())
            average_customer_revenue = customer_revenue["Total_Revenue"].mean()

            ca1, ca2, ca3, ca4 = st.columns(4)
            ca1.metric("Customers with Completed Orders", f"{len(customer_revenue):,}")
            ca2.metric("Repeat Customers", f"{repeat_customer_count:,}")
            ca3.metric("One-time Customers", f"{one_time_customers:,}")
            ca4.metric("Avg. Revenue per Customer", format_currency(average_customer_revenue))

            st.markdown("#### Top 10 Customers by Revenue")
            st.dataframe(
                customer_revenue[["Customer_ID", "Total_Revenue", "Total_Orders", "Customer_Segment"]].head(10),
                use_container_width=True,
                hide_index=True
            )

            chart1, chart2 = st.columns(2)
            with chart1:
                st.markdown("#### Customers by Segment")
                segment_chart = px.bar(
                    segment_summary, x="Customer_Segment", y="Customers",
                    color="Customer_Segment", text_auto=True
                )
                st.plotly_chart(style_figure(segment_chart), use_container_width=True)

            with chart2:
                st.markdown("#### Revenue by Segment")
                revenue_chart = px.pie(
                    segment_summary, names="Customer_Segment", values="Revenue", hole=0.45
                )
                st.plotly_chart(style_figure(revenue_chart), use_container_width=True)

            st.markdown("#### Customer Order Frequency")
            frequency_df = customer_order_counts.value_counts().sort_index().rename_axis("Orders").reset_index(name="Customers")
            frequency_chart = px.bar(
                frequency_df, x="Orders", y="Customers", text_auto=True,
                title="Number of Customers by Completed Order Count"
            )
            st.plotly_chart(style_figure(frequency_chart), use_container_width=True)

            st.markdown("#### Full Customer Details")
            st.dataframe(
                customer_revenue[["Customer_ID", "Total_Revenue", "Total_Orders", "Customer_Segment"]],
                use_container_width=True,
                hide_index=True
            )

    # ---------------- GEMINI AI ----------------
    with tabs[5]:

        st.subheader("🤖 Gemini AI Business Assistant")
        st.write(
            "Ask questions about your sales, customers, products, "
            "cities and business performance."
        )
        st.info(
            f"Gemini will analyse the {len(analysis_df):,} records "
            "currently available after applying your filters."
        )

        st.markdown("### Try these business questions")
        examples = [
            "Which product generated the highest revenue?",
            "Which city has the highest revenue?",
            "Who are the top 5 customers?",
            "What are the top business recommendations?",
            "Can you calculate profit margin?"
        ]
        selected_example = st.selectbox(
            "Choose a sample question",
            ["Select a question"] + examples,
            key="gemini_examples"
        )

        if st.button(
            "Use selected sample question",
            key="use_gemini_example"
        ):
            if selected_example == "Select a question":
                st.warning("Please select a sample question first.")
            else:
                st.session_state["gemini_question"] = selected_example
                st.rerun()

        user_question = st.text_input(
            "Ask your business question",
            placeholder="Example: Which customer has the highest revenue?",
            key="gemini_question"
        )

        if st.button(
            "🤖 Analyse with Gemini AI",
            type="primary",
            key="ask_gemini"
        ):
            if user_question.strip():
                with st.spinner("Gemini is analysing your business data..."):
                    answer = ask_gemini_about_business(
                        analysis_df.copy(), user_question.strip()
                    )
                st.session_state["last_ai_answer"] = str(answer)
                st.session_state["last_ai_question"] = user_question.strip()
                st.session_state["last_ai_record_count"] = len(analysis_df)
            else:
                st.warning("Please enter your business question first.")

        # Keep the latest answer available across Streamlit reruns.
        if st.session_state.get("last_ai_answer"):
            st.markdown("### AI Business Analysis")
            st.markdown(st.session_state["last_ai_answer"])

            pdf_file = create_ai_report_pdf(
                st.session_state["last_ai_question"],
                st.session_state["last_ai_answer"],
                st.session_state["last_ai_record_count"],
                completed_orders=completed_orders,
                completed_customers=customers_with_completed_orders
            )
            st.download_button(
                label="📥 Download AI Business Report (PDF)",
                data=pdf_file,
                file_name="AI_Ecommerce_Business_Report.pdf",
                mime="application/pdf",
                key="download_ai_pdf"
            )


    # =========================================================
    # TAB 7: DATA
    # =========================================================
    with tabs[6]:

        st.markdown("### 📋 Cleaned Dataset")

        st.write(
            "This table contains the cleaned data used for your analysis."
        )

        st.dataframe(
            cleaned_df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "⬇️ Download Cleaned Dataset",
            data=cleaned_df.to_csv(index=False).encode("utf-8"),
            file_name="cleaned_ecommerce_data.csv",
            mime="text/csv",
            key="download_cleaned_data"
        )

    # =========================================================
    # TAB 8: SQL ANALYSIS
    # =========================================================
    with tabs[7]:

        st.markdown("## 💻 SQL Analysis Workspace")

        st.write(
            "Write and run read-only SQL queries on your uploaded "
            "e-commerce dataset."
        )

        st.info(
            "Only read-only analytical SQL queries are allowed. "
            "Commands that modify or delete database records are blocked."
        )

        sample_queries = {
            "1. Select first 10 orders": """
SELECT *
FROM orders
LIMIT 10;
""",

            "2. Count total orders": """
SELECT COUNT(*) AS Total_Orders
FROM orders;
""",

            "3. Find completed orders": """
SELECT *
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
LIMIT 100;
""",

            "4. Revenue by city": """
SELECT
    City,
    ROUND(SUM(Revenue), 2) AS Total_Revenue
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
GROUP BY City
ORDER BY Total_Revenue DESC;
""",

            "5. Top 5 products by revenue": """
SELECT
    Product,
    ROUND(SUM(Revenue), 2) AS Total_Revenue
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
GROUP BY Product
ORDER BY Total_Revenue DESC
LIMIT 5;
""",

            "6. Orders by payment status": """
SELECT
    Payment_Status,
    COUNT(*) AS Total_Orders
FROM orders
GROUP BY Payment_Status
ORDER BY Total_Orders DESC;
""",

            "7. Average order value": """
SELECT
    ROUND(AVG(Revenue), 2) AS Average_Order_Value
FROM orders
WHERE LOWER(Payment_Status) = 'completed';
""",

            "8. Revenue by category": """
SELECT
    Category,
    ROUND(SUM(Revenue), 2) AS Total_Revenue
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
GROUP BY Category
ORDER BY Total_Revenue DESC;
""",

            "9. Top 10 customers": """
SELECT
    Customer_ID,
    ROUND(SUM(Revenue), 2) AS Total_Revenue,
    COUNT(DISTINCT Order_ID) AS Total_Orders
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
GROUP BY Customer_ID
ORDER BY Total_Revenue DESC
LIMIT 10;
""",

            "10. Monthly revenue": """
SELECT
    strftime('%Y-%m', Order_Date) AS Month,
    ROUND(SUM(Revenue), 2) AS Monthly_Revenue
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
GROUP BY Month
ORDER BY Month;
""",

            "11. Top products by quantity sold": """
SELECT
    Product,
    SUM(Units) AS Total_Units_Sold
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
GROUP BY Product
ORDER BY Total_Units_Sold DESC
LIMIT 10;
""",

            "12. Repeat customer analysis": """
SELECT
    Customer_ID,
    COUNT(DISTINCT Order_ID) AS Total_Orders,
    ROUND(SUM(Revenue), 2) AS Total_Revenue
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
GROUP BY Customer_ID
HAVING COUNT(DISTINCT Order_ID) > 1
ORDER BY Total_Orders DESC;
""",

            "13. Product ranking using RANK": """
SELECT
    Product,
    ROUND(SUM(Revenue), 2) AS Total_Revenue,
    RANK() OVER (
        ORDER BY SUM(Revenue) DESC
    ) AS Product_Rank
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
GROUP BY Product
ORDER BY Product_Rank;
""",

            "14. Cancellation analysis by city": """
SELECT
    City,
    COUNT(*) AS Total_Orders,
    SUM(
        CASE
            WHEN LOWER(Payment_Status) = 'cancelled'
            THEN 1
            ELSE 0
        END
    ) AS Cancelled_Orders,
    ROUND(
        100.0 * SUM(
            CASE
                WHEN LOWER(Payment_Status) = 'cancelled'
                THEN 1
                ELSE 0
            END
        ) / COUNT(*),
        2
    ) AS Cancellation_Rate
FROM orders
GROUP BY City
ORDER BY Cancellation_Rate DESC;
""",

            "15. Revenue contribution by category": """
SELECT
    Category,
    ROUND(SUM(Revenue), 2) AS Category_Revenue,
    ROUND(
        100.0 * SUM(Revenue) /
        (SELECT SUM(Revenue)
         FROM orders
         WHERE LOWER(Payment_Status) = 'completed'),
        2
    ) AS Revenue_Percentage
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
GROUP BY Category
ORDER BY Category_Revenue DESC;
"""
        }

        st.markdown("### Try an example query")

        selected_sql_example = st.selectbox(
            "Choose a sample SQL query",
            list(sample_queries.keys()),
            key="sql_example_selector"
        )

        if st.button(
            "Load Example Query",
            key="load_sql_example"
        ):

            st.session_state["sql_query_editor"] = (
                sample_queries[selected_sql_example]
            )

        sql_query = st.text_area(
            "Write your SQL query here",
            height=180,
            key="sql_query_editor",
            placeholder="SELECT * FROM orders LIMIT 10;"
        )

        if st.button(
            "▶️ Run SQL Query",
            type="primary",
            key="run_sql_query"
        ):

            if not sql_query.strip():

                st.warning("Please enter a SQL query.")

            else:

                try:

                    with st.spinner("Running your SQL query..."):

                        sql_result = run_read_only_query(sql_query)

                    st.session_state["sql_query_result"] = sql_result
                    st.session_state["sql_last_query"] = sql_query
                    st.session_state["sql_query_error"] = None

                except Exception as sql_error:

                    st.session_state["sql_query_error"] = str(sql_error)
                    st.session_state.pop("sql_query_result", None)

        if st.session_state.get("sql_query_error"):

            st.error(
                f"SQL Error: {st.session_state['sql_query_error']}"
            )

        if "sql_query_result" in st.session_state:

            result = st.session_state["sql_query_result"]

            st.divider()

            st.markdown("### 📊 SQL Query Results")

            st.success(
                f"Query executed successfully! "
                f"{len(result):,} rows returned."
            )

            st.dataframe(
                result,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "⬇️ Download SQL Results as CSV",
                data=result.to_csv(index=False).encode("utf-8"),
                file_name="sql_query_results.csv",
                mime="text/csv",
                key="download_sql_results"
            )

            # ---------------- INTERACTIVE SQL CHART BUILDER ----------------
            st.divider()

            st.markdown("## 📊 Interactive SQL Chart Builder")

            st.write(
                "Create charts from your SQL query results. "
                "Choose a chart type and select the columns you want to analyse."
            )

            if result.empty:

                st.warning(
                    "Your SQL query returned no rows. "
                    "Run another query to create a chart."
                )

            elif len(result.columns) < 1:

                st.warning("No columns are available for chart creation.")

            else:

                chart_data = result.copy()

                # Identify numeric and categorical columns
                numeric_columns = chart_data.select_dtypes(
                    include="number"
                ).columns.tolist()

                categorical_columns = [
                    col for col in chart_data.columns
                    if col not in numeric_columns
                    and not pd.api.types.is_datetime64_any_dtype(
                        chart_data[col]
                    )
                ]

                chart_type = st.selectbox(
                    "Choose Chart Type",
                    [
                        "Bar Chart",
                        "Line Chart",
                        "Pie Chart",
                        "Scatter Plot",
                        "Histogram"
                    ],
                    key="sql_chart_type"
                )

                chart_title = st.text_input(
                    "Chart Title",
                    value="SQL Query Data Visualisation",
                    key="sql_chart_title"
                )

                # HISTOGRAM
                if chart_type == "Histogram":

                    if not numeric_columns:

                        st.warning(
                            "Your SQL result does not contain "
                            "a numeric column for a histogram."
                        )

                    else:

                        selected_column = st.selectbox(
                            "Select Numeric Column",
                            numeric_columns,
                            key="sql_histogram_column"
                        )

                        fig = px.histogram(
                            chart_data,
                            x=selected_column,
                            title=chart_title,
                            nbins=20,
                            color_discrete_sequence=["#2563EB"]
                        )

                        fig.update_layout(
                            xaxis_title=selected_column,
                            yaxis_title="Frequency"
                        )

                        st.plotly_chart(
                            style_figure(fig),
                            use_container_width=True,
                            key="sql_histogram_chart"
                        )

                # PIE CHART
                elif chart_type == "Pie Chart":

                    if not numeric_columns or not categorical_columns:

                        st.warning(
                            "Pie charts need at least one categorical "
                            "column and one numeric column."
                        )

                    else:

                        p1, p2 = st.columns(2)

                        with p1:

                            pie_names = st.selectbox(
                                "Select Category Column",
                                categorical_columns,
                                key="sql_pie_names"
                            )

                        with p2:

                            pie_values = st.selectbox(
                                "Select Numeric Value Column",
                                numeric_columns,
                                key="sql_pie_values"
                            )

                        fig = px.pie(
                            chart_data,
                            names=pie_names,
                            values=pie_values,
                            title=chart_title,
                            hole=0.4
                        )

                        fig.update_traces(
                            textposition="inside",
                            textinfo="percent+label"
                        )

                        st.plotly_chart(
                            style_figure(fig),
                            use_container_width=True,
                            key="sql_pie_chart"
                        )

                # BAR, LINE AND SCATTER
                else:

                    if not categorical_columns or not numeric_columns:

                        st.warning(
                            "This chart needs at least one categorical "
                            "column and one numeric column."
                        )

                    else:

                        x1, x2 = st.columns(2)

                        with x1:

                            x_column = st.selectbox(
                                "Select X-Axis Column",
                                categorical_columns,
                                key="sql_chart_x"
                            )

                        with x2:

                            y_column = st.selectbox(
                                "Select Y-Axis Column",
                                numeric_columns,
                                key="sql_chart_y"
                            )

                        if chart_type == "Bar Chart":

                            fig = px.bar(
                                chart_data,
                                x=x_column,
                                y=y_column,
                                title=chart_title,
                                text_auto=".2s",
                                color=x_column,
                                color_discrete_sequence=px.colors.qualitative.Set2
                            )

                        elif chart_type == "Line Chart":

                            fig = px.line(
                                chart_data,
                                x=x_column,
                                y=y_column,
                                title=chart_title,
                                markers=True
                            )

                        else:

                            fig = px.scatter(
                                chart_data,
                                x=x_column,
                                y=y_column,
                                title=chart_title,
                                color=x_column
                            )

                        fig.update_layout(
                            xaxis_title=x_column,
                            yaxis_title=y_column
                        )

                        st.plotly_chart(
                            style_figure(fig),
                            use_container_width=True,
                            key="sql_dynamic_chart"
                        )

except Exception as e:

    st.error(f"Something went wrong: {e}")


# ---------------- FOOTER ----------------
st.divider()

st.markdown("""
<div class="footer">
    <b>AI E-commerce Analytics Copilot</b><br>
    Built with Python | Streamlit | Pandas | Plotly | Google Gemini AI | SQLite
    <br>
    E-commerce Data Analytics & Business Intelligence Portfolio Project
</div>
""", unsafe_allow_html=True)