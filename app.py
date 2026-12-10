
import streamlit as st
import pandas as pd
import pytesseract
import re
import os
import json

from datetime import datetime
from xml.sax.saxutils import escape
from PIL import Image
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

# ==================================================
# 1. PAGE SETTINGS
# ==================================================

st.set_page_config(
    page_title="EcoReceipt AI",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# 2. PROJECT PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

HISTORY_FILE = os.path.join(
    BASE_DIR,
    "receipt_history.json"
)

# ==================================================
# 3. PREMIUM CSS THEME
# ==================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

.stApp {
    background: #F5F7F2;
    font-family: 'Inter', sans-serif;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1250px;
}

[data-testid="stSidebar"] {
    background: #123D2B;
}

[data-testid="stSidebar"] * {
    color: white;
}

h1, h2, h3 {
    color: #173F2D !important;
    font-weight: 700 !important;
}

[data-testid="stMetric"] {
    background: white;
    border: 1px solid #E5EBE3;
    padding: 20px;
    border-radius: 16px;
    box-shadow: 0 3px 12px rgba(20,60,35,0.05);
}

.stButton > button,
.stDownloadButton > button {
    background: #198754;
    color: white !important;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    padding: 0.6rem 1.2rem;
    transition: 0.2s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #126B40;
    color: white !important;
}

[data-testid="stDataFrame"] {
    border: 1px solid #E5EBE3;
    border-radius: 12px;
}

[data-testid="stFileUploader"] {
    background: white;
    border: 1px dashed #198754;
    border-radius: 14px;
    padding: 15px;
}

[data-testid="stExpander"] {
    background: white;
    border: 1px solid #E5EBE3;
    border-radius: 12px;
}

[data-testid="stProgressBar"] > div > div {
    background: #198754;
}

.stTextInput input,
.stNumberInput input,
.stTextArea textarea {
    border-radius: 9px;
}

hr {
    border-color: #E3EAE2;
}

@media screen and (max-width: 768px) {
    .block-container {
        padding: 1rem;
    }
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 4. PRODUCT DATABASE
# ==================================================

products = {
    "Product": [
        "Plastic Water Bottle",
        "Milk Packet",
        "Rice",
        "Chips Packet",
        "Apple",
        "Banana",
        "Paper Bag",
        "Plastic Bag",
        "Organic Vegetables",
        "Bread",
        "Eggs",
        "Tomatoes",
        "Onion",
        "Biscuits",
        "Cooking Oil"
    ],

    "Price": [
        20, 30, 60, 20, 100,
        40, 10, 5, 80, 35,
        60, 40, 35, 40, 180
    ],

    "Carbon_kg": [
        0.15, 0.20, 0.30, 0.10, 0.08,
        0.12, 0.02, 0.03, 0.12, 0.20,
        0.30, 0.10, 0.08, 0.12, 0.25
    ],

    "Packaging_Waste_g": [
        15, 5, 10, 8, 2,
        5, 5, 5, 3, 8,
        3, 5, 5, 8, 15
    ],

    "Eco_Alternative": [
        "Reusable Water Bottle",
        "Reusable Milk Container",
        "Local Organic Rice",
        "Bulk Snacks",
        "Local Seasonal Fruits",
        "Local Grown Bananas",
        "Reusable Cloth Bag",
        "Cloth Bag",
        "Locally Grown Vegetables",
        "Fresh Local Bakery Bread",
        "Reusable Egg Container",
        "Locally Grown Tomatoes",
        "Local Loose Onions",
        "Homemade Snacks",
        "Refillable Cooking Oil"
    ]
}

df = pd.DataFrame(products)


# ==================================================
# 5. PRODUCT ALIASES
# ==================================================

aliases = {
    "plastic water bottle": "Plastic Water Bottle",
    "water bottle": "Plastic Water Bottle",
    "milk": "Milk Packet",
    "rice": "Rice",
    "chips": "Chips Packet",
    "apple": "Apple",
    "banana": "Banana",
    "bananas": "Banana",
    "paper bag": "Paper Bag",
    "plastic bag": "Plastic Bag",
    "organic vegetables": "Organic Vegetables",
    "bread": "Bread",
    "eggs": "Eggs",
    "egg": "Eggs",
    "tomatoes": "Tomatoes",
    "tomato": "Tomatoes",
    "onion": "Onion",
    "biscuit": "Biscuits",
    "biscuits": "Biscuits",
    "cooking oil": "Cooking Oil"
}


# ==================================================
# 6. SESSION STATE
# ==================================================

if "receipt_items" not in st.session_state:
    st.session_state["receipt_items"] = pd.DataFrame(
        columns=["Product", "Quantity", "Unit Price"]
    )

if "ocr_text" not in st.session_state:
    st.session_state["ocr_text"] = ""

if "confirm_delete_history" not in st.session_state:
    st.session_state["confirm_delete_history"] = False

if "next_page" not in st.session_state:
    st.session_state["next_page"] = "Home"


# ==================================================
# 7. RECEIPT HISTORY FUNCTIONS
# ==================================================

def load_receipt_history():

    if os.path.exists(HISTORY_FILE):

        try:

            with open(
                HISTORY_FILE,
                "r",
                encoding="utf-8"
            ) as file:

                history = json.load(file)

            return history if isinstance(history, list) else []

        except (json.JSONDecodeError, OSError):

            return []

    return []


def save_receipt_history(history):

    with open(
        HISTORY_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            history,
            file,
            indent=4
        )


# ==================================================
# 8. OCR FUNCTION
# ==================================================

def scan_receipt(image):

    tesseract_path = (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )

    if os.path.exists(tesseract_path):

        pytesseract.pytesseract.tesseract_cmd = (
            tesseract_path
        )

    return pytesseract.image_to_string(
        image,
        lang="eng"
    )


# ==================================================
# 9. PRODUCT EXTRACTION
# ==================================================

def extract_products(text):

    rows = []

    for line in text.splitlines():

        lower = line.lower()

        matched = None
        matched_alias = None

        for alias in sorted(
            aliases,
            key=len,
            reverse=True
        ):

            if re.search(
                r"\b" + re.escape(alias) + r"\b",
                lower
            ):

                matched = aliases[alias]
                matched_alias = alias
                break

        if not matched:
            continue

        tail = lower.split(
            matched_alias,
            1
        )[-1]

        numbers = re.findall(
            r"\d+(?:[.,]\d{1,2})?",
            tail
        )

        if not numbers:
            continue

        amount = float(
            numbers[-1].replace(",", ".")
        )

        quantity = 1

        if len(numbers) >= 2:

            possible_qty = float(
                numbers[-2].replace(",", ".")
            )

            if (
                1 <= possible_qty <= 50
                and possible_qty.is_integer()
            ):

                quantity = int(possible_qty)

        if amount < 0:
            continue

        rows.append({
            "Product": matched,
            "Quantity": quantity,
            "Unit Price": round(
                amount / quantity,
                2
            )
        })

    return rows


# ==================================================
# 10. PDF REPORT GENERATION
# ==================================================

def create_pdf_report(
    analysis,
    spending,
    carbon,
    waste,
    green_score
):

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=30,
        leftMargin=30,
        topMargin=45,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "EcoTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=30,
        textColor=colors.HexColor("#176B3A"),
        alignment=TA_CENTER,
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        "EcoSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        leading=14,
        textColor=colors.HexColor("#56745F"),
        alignment=TA_CENTER,
        spaceAfter=8
    )

    heading_style = ParagraphStyle(
        "EcoHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        textColor=colors.HexColor("#176B3A"),
        spaceBefore=16,
        spaceAfter=9
    )

    normal_style = ParagraphStyle(
        "EcoNormal",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        textColor=colors.HexColor("#334155")
    )

    cell_style = ParagraphStyle(
        "EcoCell",
        parent=styles["BodyText"],
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#334155")
    )

    story = []

    story.append(
        Paragraph(
            "ECORECEIPT AI",
            title_style
        )
    )

    story.append(
        Paragraph(
            "Smart Receipt Analysis for Environmental Impact Assessment",
            subtitle_style
        )
    )

    story.append(
        Paragraph(
            "<b>SUSTAINABILITY REPORT</b>",
            ParagraphStyle(
                "ReportLabel",
                parent=styles["Normal"],
                alignment=TA_CENTER,
                fontSize=12,
                textColor=colors.HexColor("#166534"),
                spaceAfter=8
            )
        )
    )

    report_date = datetime.now().strftime(
        "%d-%m-%Y | %I:%M %p"
    )

    story.append(
        Paragraph(
            f"Generated on: {report_date}",
            subtitle_style
        )
    )

    story.append(Spacer(1, 18))

    story.append(
        Paragraph(
            "1. Sustainability Overview",
            heading_style
        )
    )

    total_products = int(
        analysis["Quantity"].sum()
    )

    unique_products = analysis["Product"].nunique()

    summary_data = [
        [
            "Total Product Units",
            str(total_products),
            "Unique Products",
            str(unique_products)
        ],
        [
            "Total Spending",
            f"INR {spending:.2f}",
            "Green Score",
            f"{green_score}/100"
        ],
        [
            "Carbon Footprint",
            f"{carbon:.2f} kg CO2e",
            "Packaging Waste",
            f"{waste:.1f} g"
        ]
    ]

    summary_table = Table(
        summary_data,
        colWidths=[130, 95, 130, 150]
    )

    summary_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                colors.HexColor("#F0FDF4")
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, -1),
                colors.HexColor("#14532D")
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                8
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#BBF7D0")
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                9
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            )
        ])
    )

    story.append(summary_table)

    story.append(
        Paragraph(
            "2. Product-wise Sustainability Analysis",
            heading_style
        )
    )

    table_data = [[
        "Product",
        "Qty",
        "Total Price",
        "Carbon (kg)",
        "Waste (g)",
        "Eco Alternative"
    ]]

    for _, row in analysis.iterrows():

        table_data.append([
            Paragraph(
                escape(str(row["Product"])),
                cell_style
            ),
            str(row["Quantity"]),
            f"{row['Total Price']:.2f}",
            f"{row['Carbon Impact']:.2f}",
            f"{row['Packaging Waste']:.1f}",
            Paragraph(
                escape(str(row["Eco_Alternative"])),
                cell_style
            )
        ])

    product_table = Table(
        table_data,
        colWidths=[85, 30, 65, 65, 60, 195],
        repeatRows=1
    )

    product_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#176B3A")
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                7
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#D1D5DB")
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                6
            ),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#F0FDF4")
                ]
            )
        ])
    )

    story.append(product_table)

    story.append(
        Paragraph(
            "3. EcoSwap Recommendations",
            heading_style
        )
    )

    for _, row in analysis.iterrows():

        product_name = escape(
            str(row["Product"])
        )

        alternative = escape(
            str(row["Eco_Alternative"])
        )

        story.append(
            Paragraph(
                f"<b>{product_name}</b> - {alternative}",
                normal_style
            )
        )

        story.append(Spacer(1, 5))

    story.append(
        Paragraph(
            "4. Sustainability Summary",
            heading_style
        )
    )

    if green_score >= 80:

        score_message = (
            "Excellent! Your shopping list has a high Green Score. "
            "Continue choosing products with lower estimated impact."
        )

    elif green_score >= 60:

        score_message = (
            "Good effort! Explore EcoSwap recommendations to improve "
            "your shopping sustainability."
        )

    elif green_score >= 40:

        score_message = (
            "There is room to improve your shopping sustainability. "
            "Consider alternatives with lower estimated impact."
        )

    else:

        score_message = (
            "Review the suggested EcoSwap alternatives and consider "
            "more sustainable shopping choices."
        )

    story.append(
        Paragraph(
            score_message,
            normal_style
        )
    )

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "<b>YOUR SHOPPING CHOICES CAN MAKE A DIFFERENCE!</b>",
            ParagraphStyle(
                "FinalMessage",
                parent=styles["Normal"],
                alignment=TA_CENTER,
                fontSize=11,
                textColor=colors.HexColor("#166534")
            )
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "<i>Note: Carbon footprint, packaging waste and Green Score "
            "are illustrative demo estimates based on the project's "
            "product database. They are not verified product-specific "
            "environmental measurements.</i>",
            styles["Italic"]
        )
    )

    def add_footer(canvas, document):

        canvas.saveState()

        canvas.setStrokeColor(
            colors.HexColor("#BBF7D0")
        )

        canvas.line(
            30,
            30,
            A4[0] - 30,
            30
        )

        canvas.setFont(
            "Helvetica",
            8
        )

        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawString(
            30,
            18,
            "EcoReceipt AI | Sustainability Report"
        )

        canvas.drawRightString(
            A4[0] - 30,
            18,
            f"Page {document.page}"
        )

        canvas.restoreState()

    doc.build(
        story,
        onFirstPage=add_footer,
        onLaterPages=add_footer
    )

    pdf_data = buffer.getvalue()

    buffer.close()

    return pdf_data


# ==================================================
# 11. APPLICATION HEADER
# ==================================================

st.html("""
<div style="
    display:flex;
    align-items:center;
    gap:12px;
    margin-bottom:8px;
">
    <span style="font-size:32px;">🌱</span>

    <span style="
        font-size:27px;
        font-weight:800;
        color:#176B3A;
    ">
        EcoReceipt AI
    </span>
</div>

<p style="
    color:#64748B;
    font-size:14px;
    margin-top:0;
">
    Smart Receipt Analysis for Environmental Impact Assessment
    and Sustainable Shopping Recommendations
</p>
""")

st.divider()


# ==================================================
# 12. SIDEBAR NAVIGATION
# ==================================================

pages = [
    "Home",
    "Receipt Scanner",
    "Green Dashboard",
    "Receipt History",
    "About"
]

if st.session_state["next_page"] not in pages:
    st.session_state["next_page"] = "Home"

page = st.sidebar.radio(
    "Navigation",
    pages,
    index=pages.index(
        st.session_state["next_page"]
    )
)

st.session_state["next_page"] = page


# ==================================================
# 13. HOME PAGE
# ==================================================

if page == "Home":

    # HERO SECTION

    st.html("""
    <div style="
        background:linear-gradient(120deg,#123D2B,#247A4B);
        padding:55px 40px;
        border-radius:22px;
        margin-bottom:30px;
    ">

        <p style="
            color:#B9E7C8;
            font-size:14px;
            font-weight:600;
            letter-spacing:2px;
        ">
            SMART • GREEN • SUSTAINABLE
        </p>

        <h1 style="
            color:#FFFFFF;
            font-size:42px;
            line-height:1.2;
            margin:15px 0;
        ">
            Shop Smart.<br>
            Live Green.
        </h1>

        <p style="
            color:#E0F2E6;
            font-size:17px;
            max-width:650px;
            line-height:1.7;
        ">
            Understand the environmental impact of your
            shopping and discover sustainable alternatives
            with EcoReceipt AI.
        </p>

    </div>
    """)

    # FEATURES

    st.markdown(
        "## Your Sustainable Shopping Assistant"
    )

    col1, col2, col3 = st.columns(3)

    features = [
        (
            "♻️",
            "Receipt Analysis",
            "Scan shopping receipts and identify purchased products."
        ),
        (
            "🌍",
            "Impact Analysis",
            "Explore estimated carbon footprint and packaging waste."
        ),
        (
            "🌱",
            "EcoSwap",
            "Discover greener alternatives for everyday products."
        )
    ]

    for column, feature in zip(
        [col1, col2, col3],
        features
    ):

        with column:

            st.html(f"""
            <div style="
                background:white;
                padding:25px;
                border-radius:16px;
                border:1px solid #E5EBE3;
                min-height:190px;
                box-shadow:0 3px 12px rgba(20,60,35,0.05);
            ">

                <div style="font-size:32px;">
                    {feature[0]}
                </div>

                <h3 style="color:#173F2D;">
                    {feature[1]}
                </h3>

                <p style="
                    color:#64748B;
                    line-height:1.6;
                ">
                    {feature[2]}
                </p>

            </div>
            """)

    st.write("")

    # HOW IT WORKS

    st.markdown("## How EcoReceipt AI Works")

    step1, step2, step3 = st.columns(3)

    with step1:

        st.markdown("### 01 — Upload")

        st.write(
            "Upload your shopping receipt."
        )

    with step2:

        st.markdown("### 02 — Analyze")

        st.write(
            "Calculate estimated environmental impact."
        )

    with step3:

        st.markdown("### 03 — Improve")

        st.write(
            "Explore sustainable alternatives using EcoSwap."
        )

    st.divider()

    # CALL TO ACTION

    st.html("""
    <div style="
        background:#E8F5E9;
        padding:25px;
        border-radius:16px;
        text-align:center;
    ">

        <h2 style="color:#176B3A;">
            Make Every Purchase Count!
        </h2>

        <p style="color:#56745F;">
            Start your sustainable shopping journey today.
        </p>

    </div>
    """)

    st.write("")

    if st.button(
        "Open Receipt Scanner →",
        type="primary",
        width="stretch"
    ):

        st.session_state["next_page"] = "Receipt Scanner"

        st.rerun()


# ==================================================
# 14. RECEIPT SCANNER
# ==================================================

elif page == "Receipt Scanner":

    st.title("📸 Receipt Scanner")

    st.write(
        "Upload your shopping receipt or add products manually."
    )

    uploaded_file = st.file_uploader(
        "Upload Receipt Image",
        type=["jpg", "jpeg", "png"],
        key="receipt_uploader"
    )

    if uploaded_file:

        try:

            image = Image.open(
                uploaded_file
            ).convert("RGB")

            st.image(
                image,
                caption="Uploaded Receipt",
                width=450
            )

            if st.button(
                "Scan Receipt",
                type="primary"
            ):

                with st.spinner(
                    "Scanning receipt..."
                ):

                    extracted_text = scan_receipt(image)

                    st.session_state["ocr_text"] = extracted_text

                    detected = extract_products(
                        extracted_text
                    )

                    if detected:

                        st.session_state["receipt_items"] = (
                            pd.DataFrame(detected).reindex(
                                columns=[
                                    "Product",
                                    "Quantity",
                                    "Unit Price"
                                ]
                            )
                        )

                        st.success(
                            f"{len(detected)} product(s) detected successfully!"
                        )

                    else:

                        st.warning(
                            "No known products detected. "
                            "Please add products manually."
                        )

        except Exception as e:

            st.error(
                f"Receipt scanning error: {e}"
            )

    if st.session_state["ocr_text"]:

        with st.expander(
            "View Extracted Receipt Text"
        ):

            st.text(
                st.session_state["ocr_text"]
            )

    st.divider()

    # MANUAL ENTRY

    st.subheader("🛒 Add Products Manually")

    col1, col2 = st.columns(2)

    with col1:

        selected_product = st.selectbox(
            "Select Product",
            df["Product"].tolist()
        )

    with col2:

        quantity = st.number_input(
            "Quantity",
            min_value=1,
            max_value=100,
            value=1,
            step=1
        )

    price = float(
        df.loc[
            df["Product"] == selected_product,
            "Price"
        ].iloc[0]
    )

    st.write(
        f"Unit Price: ₹{price:.2f}"
    )

    if st.button("Add Product"):

        new_row = pd.DataFrame([{
            "Product": selected_product,
            "Quantity": quantity,
            "Unit Price": price
        }])

        st.session_state["receipt_items"] = pd.concat(
            [
                st.session_state["receipt_items"],
                new_row
            ],
            ignore_index=True
        )

        st.success(
            "Product added successfully!"
        )

    st.divider()

    # RECEIPT VERIFICATION

    st.subheader("🧾 Verify Receipt Items")

    if not st.session_state["receipt_items"].empty:

        edited = st.data_editor(
            st.session_state["receipt_items"],
            num_rows="dynamic",
            width="stretch",
            hide_index=True,
            key="receipt_editor"
        )

        st.session_state["receipt_items"] = edited

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "Update Receipt",
                width="stretch"
            ):

                st.session_state["receipt_items"] = edited

                st.success(
                    "Receipt updated successfully!"
                )

        with col2:

            if st.button(
                "Clear Receipt",
                width="stretch"
            ):

                st.session_state["receipt_items"] = pd.DataFrame(
                    columns=[
                        "Product",
                        "Quantity",
                        "Unit Price"
                    ]
                )

                st.session_state["ocr_text"] = ""

                st.rerun()

    else:

        st.info(
            "Upload a receipt or add products manually."
        )


# ==================================================
# 15. GREEN DASHBOARD
# ==================================================

elif page == "Green Dashboard":

    st.title("🌿 Environmental Impact Dashboard")

    receipt_items = st.session_state["receipt_items"]

    if receipt_items.empty:

        st.warning(
            "No receipt data available. "
            "Please scan a receipt or add products first."
        )

    else:

        receipt = receipt_items.copy()

        receipt["Quantity"] = pd.to_numeric(
            receipt["Quantity"],
            errors="coerce"
        )

        receipt["Unit Price"] = pd.to_numeric(
            receipt["Unit Price"],
            errors="coerce"
        )

        receipt = receipt.dropna(
            subset=[
                "Product",
                "Quantity",
                "Unit Price"
            ]
        )

        receipt = receipt[
            (receipt["Quantity"] > 0)
            & (receipt["Unit Price"] >= 0)
            & (receipt["Product"].isin(df["Product"]))
        ]

        if receipt.empty:

            st.warning(
                "Please enter valid products, quantities and prices."
            )

        else:

            # PRODUCT ANALYSIS

            analysis = receipt.merge(
                df,
                on="Product",
                how="left"
            )

            analysis["Total Price"] = (
                analysis["Quantity"]
                * analysis["Unit Price"]
            )

            analysis["Carbon Impact"] = (
                analysis["Quantity"]
                * analysis["Carbon_kg"]
            )

            analysis["Packaging Waste"] = (
                analysis["Quantity"]
                * analysis["Packaging_Waste_g"]
            )

            carbon = float(
                analysis["Carbon Impact"].sum()
            )

            waste = float(
                analysis["Packaging Waste"].sum()
            )

            spending = float(
                analysis["Total Price"].sum()
            )

            # GREEN SCORE

            max_carbon = df["Carbon_kg"].max()

            max_waste = df["Packaging_Waste_g"].max()

            scores = (
                100
                - (
                    analysis["Carbon_kg"]
                    / max_carbon * 60
                )
                - (
                    analysis["Packaging_Waste_g"]
                    / max_waste * 40
                )
            ).clip(0, 100)

            green_score = (
                scores * analysis["Quantity"]
            ).sum() / analysis["Quantity"].sum()

            green_score = round(
                float(green_score),
                1
            )

            # METRICS

            st.subheader("Your Shopping Impact")

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Total Spending",
                f"₹{spending:.2f}"
            )

            c2.metric(
                "Carbon Footprint",
                f"{carbon:.2f} kg CO₂e"
            )

            c3.metric(
                "Packaging Waste",
                f"{waste:.1f} g"
            )

            c4.metric(
                "Green Score",
                f"{green_score}/100"
            )

            st.divider()

            # GREEN SCORE VISUAL

            st.subheader("🌱 Green Score")

            st.progress(
                int(green_score)
            )

            st.caption(
                f"Your estimated Green Score is {green_score}/100."
            )

            st.divider()

            # CHARTS

            col1, col2 = st.columns(2)

            with col1:

                st.subheader("Carbon Footprint")

                carbon_chart = analysis.groupby(
                    "Product"
                )["Carbon Impact"].sum()

                st.bar_chart(
                    carbon_chart
                )

            with col2:

                st.subheader("Packaging Waste")

                waste_chart = analysis.groupby(
                    "Product"
                )["Packaging Waste"].sum()

                st.bar_chart(
                    waste_chart
                )

            st.divider()

            # PURCHASE SUMMARY

            st.subheader("🧾 Purchase Summary")

            display_df = analysis[
                [
                    "Product",
                    "Quantity",
                    "Unit Price",
                    "Total Price",
                    "Carbon Impact",
                    "Packaging Waste"
                ]
            ].copy()

            st.dataframe(
                display_df,
                width="stretch",
                hide_index=True
            )

            # ECOSWAP

            st.subheader("🌱 EcoSwap Recommendations")

            recommendations = analysis[
                [
                    "Product",
                    "Eco_Alternative"
                ]
            ].drop_duplicates()

            recommendations.columns = [
                "Current Product",
                "Sustainable Alternative"
            ]

            st.dataframe(
                recommendations,
                width="stretch",
                hide_index=True
            )

            st.divider()

            # DOWNLOAD REPORTS

            st.subheader(
                "📄 Download Sustainability Reports"
            )

            pdf_report = create_pdf_report(
                analysis,
                spending,
                carbon,
                waste,
                green_score
            )

            st.download_button(
                "📥 Download PDF Report",
                data=pdf_report,
                file_name="EcoReceipt_Sustainability_Report.pdf",
                mime="application/pdf",
                type="primary"
            )

            csv_report = analysis.to_csv(
                index=False
            ).encode("utf-8-sig")

            st.download_button(
                "📊 Download CSV Report",
                data=csv_report,
                file_name="EcoReceipt_Report.csv",
                mime="text/csv"
            )

            st.divider()

            # SAVE RECEIPT HISTORY

            if st.button(
                "💾 Save This Receipt to History",
                type="primary"
            ):

                receipt_record = {
                    "date": datetime.now().strftime(
                        "%d-%m-%Y %I:%M %p"
                    ),

                    "spending": spending,

                    "carbon": carbon,

                    "waste": waste,

                    "green_score": green_score,

                    "products": json.loads(
                        analysis[
                            [
                                "Product",
                                "Quantity",
                                "Unit Price",
                                "Total Price",
                                "Carbon Impact",
                                "Packaging Waste",
                                "Eco_Alternative"
                            ]
                        ].to_json(
                            orient="records"
                        )
                    )
                }

                history = load_receipt_history()

                history.append(
                    receipt_record
                )

                save_receipt_history(
                    history
                )

                st.success(
                    "Receipt saved successfully!"
                )

            st.caption(
                "Environmental factors and Green Score are illustrative "
                "demo estimates, not verified product-specific measurements."
            )


# ==================================================
# 16. RECEIPT HISTORY
# ==================================================

elif page == "Receipt History":

    st.title("🧾 Receipt History")

    history = load_receipt_history()

    if not history:

        st.info(
            "No saved receipts yet. "
            "Save a receipt from Green Dashboard."
        )

    else:

        st.success(
            f"{len(history)} saved receipt(s) found."
        )

        # HISTORY CSV

        csv_rows = []

        for receipt_index, receipt in enumerate(
            history,
            start=1
        ):

            for product in receipt.get(
                "products",
                []
            ):

                row = {
                    "Receipt No": receipt_index,
                    "Date": receipt.get("date", ""),
                    "Total Spending": receipt.get("spending", 0),
                    "Green Score": receipt.get("green_score", 0),
                    "Carbon Footprint": receipt.get("carbon", 0),
                    "Packaging Waste": receipt.get("waste", 0)
                }

                row.update(product)

                csv_rows.append(row)

        if csv_rows:

            history_df = pd.DataFrame(
                csv_rows
            )

            csv_data = history_df.to_csv(
                index=False
            ).encode("utf-8-sig")

            st.download_button(
                "📥 Download History as CSV",
                data=csv_data,
                file_name="EcoReceipt_History.csv",
                mime="text/csv",
                width="stretch"
            )

        st.divider()

        # INDIVIDUAL RECEIPTS

        for index, item in enumerate(
            reversed(history)
        ):

            original_index = len(history) - 1 - index

            with st.expander(
                f"Receipt {original_index + 1} - "
                f"{item.get('date', 'Unknown date')}"
            ):

                col1, col2 = st.columns(2)

                col1.metric(
                    "Total Spending",
                    f"₹{float(item.get('spending', 0)):.2f}"
                )

                col2.metric(
                    "Green Score",
                    f"{item.get('green_score', 0)}/100"
                )

                col3, col4 = st.columns(2)

                col3.metric(
                    "Carbon Footprint",
                    f"{float(item.get('carbon', 0)):.2f} kg"
                )

                col4.metric(
                    "Packaging Waste",
                    f"{float(item.get('waste', 0)):.1f} g"
                )

                receipt_details = pd.DataFrame(
                    item.get("products", [])
                )

                if not receipt_details.empty:

                    st.subheader(
                        "Complete Receipt Details"
                    )

                    st.dataframe(
                        receipt_details,
                        width="stretch",
                        hide_index=True
                    )

                    st.subheader(
                        "EcoSwap Suggestions"
                    )

                    for _, product_row in receipt_details.iterrows():

                        st.write(
                            f"**{product_row['Product']}** → "
                            f"{product_row['Eco_Alternative']}"
                        )

        st.divider()

        # DELETE HISTORY

        st.subheader(
            "🗑️ Manage Receipt History"
        )

        if st.button(
            "Delete All Receipt History"
        ):

            st.session_state[
                "confirm_delete_history"
            ] = True

        if st.session_state["confirm_delete_history"]:

            st.warning(
                "Are you sure you want to delete all saved receipts?"
            )

            col1, col2 = st.columns(2)

            with col1:

                if st.button("Yes, Delete All"):

                    save_receipt_history([])

                    st.session_state[
                        "confirm_delete_history"
                    ] = False

                    st.success(
                        "All receipt history deleted."
                    )

                    st.rerun()

            with col2:

                if st.button("Cancel"):

                    st.session_state[
                        "confirm_delete_history"
                    ] = False

                    st.rerun()


# ==================================================
# 17. ABOUT PAGE
# ==================================================

elif page == "About":

    st.title("🌱 About EcoReceipt AI")

    st.html("""
    <div style="
        background:linear-gradient(120deg,#123D2B,#247A4B);
        padding:30px;
        border-radius:18px;
        color:white;
    ">

        <h2 style="color:white;">
            Building a Greener Shopping Future
        </h2>

        <p style="
            color:#E0F2E6;
            line-height:1.7;
        ">
            EcoReceipt AI analyses shopping receipts and helps users
            understand estimated environmental impact while exploring
            more sustainable shopping alternatives.
        </p>

    </div>
    """)

    st.subheader("Main Features")

    st.markdown("""
    - Automatic receipt text extraction using OCR
    - Product identification
    - Carbon footprint estimation
    - Packaging waste analysis
    - Green Score calculation
    - Eco-friendly recommendations
    - Downloadable PDF Sustainability Report
    - CSV Report Download
    - Permanent Receipt History
    - Individual Receipt Details
    - Download Receipt History as CSV
    """)

    st.subheader("Technologies Used")

    st.markdown("""
    - Python
    - Streamlit
    - Pandas
    - Tesseract OCR
    - ReportLab
    - JSON
    """)

    st.success(
        "Building a greener shopping future!"
    )

    st.caption(
        "EcoReceipt AI – Shop Smart. Live Green."
    )
