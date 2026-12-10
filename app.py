
import streamlit as st
import pandas as pd
import pytesseract
import re
import os
import json

from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

try:
    import fitz
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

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


# ==========================================================
# 1. PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="EcoReceipt AI | Sustainable Shopping",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================================
# 2. PROJECT PATHS
# ==========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

HISTORY_FILE = os.path.join(
    BASE_DIR,
    "receipt_history.json"
)


# ==========================================================
# 3. TESSERACT CONFIGURATION
# ==========================================================

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# ==========================================================
# 4. PROFESSIONAL DESIGN
# ==========================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --primary: #176B45;
    --dark: #103D2C;
    --light: #F3F8F4;
    --accent: #DDF3E4;
    --text: #193B2B;
    --muted: #718477;
}

.stApp {
    background: #F4F7F4;
    font-family: 'Inter', sans-serif;
    color: var(--text);
}

.block-container {
    max-width: 1350px;
    padding-top: 1.8rem;
    padding-bottom: 3rem;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #103D2C 0%, #176B45 100%);
}

[data-testid="stSidebarNav"] {
    display: none !important;
}

[data-testid="stSidebar"] * {
    color: white;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #D6E9DC;
}

h1, h2, h3 {
    color: #173F2D !important;
    font-weight: 750 !important;
}

[data-testid="stMetric"] {
    background: white;
    padding: 21px;
    border: 1px solid #E2EDE4;
    border-radius: 17px;
    box-shadow: 0 5px 18px rgba(20,60,35,0.045);
}

[data-testid="stMetricLabel"] {
    color: #718477 !important;
}

[data-testid="stMetricValue"] {
    color: #176B45 !important;
    font-weight: 800;
}

.stButton > button,
.stDownloadButton > button {
    background: linear-gradient(120deg, #176B45, #238653);
    color: white !important;
    border: none;
    border-radius: 11px;
    font-weight: 650;
    padding: 0.65rem 1.3rem;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #104E32;
    border: none;
}

[data-testid="stFileUploader"] {
    background: white;
    border: 1.5px dashed #78B991;
    border-radius: 16px;
    padding: 18px;
}

[data-testid="stDataFrame"] {
    border: 1px solid #E2EDE4;
    border-radius: 13px;
}

[data-testid="stExpander"] {
    background: white;
    border: 1px solid #E2EDE4;
    border-radius: 13px;
}

hr {
    border-color: #E2EDE4;
}

</style>
""", unsafe_allow_html=True)


# ==========================================================
# 5. PRODUCT DATABASE
# ==========================================================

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


# ==========================================================
# 6. PRODUCT ALIASES
# ==========================================================

aliases = {
    "plastic water bottle": "Plastic Water Bottle",
    "water bottle": "Plastic Water Bottle",
    "milk packet": "Milk Packet",
    "milk": "Milk Packet",
    "rice": "Rice",
    "chips packet": "Chips Packet",
    "chips": "Chips Packet",
    "apple": "Apple",
    "apples": "Apple",
    "banana": "Banana",
    "bananas": "Banana",
    "paper bag": "Paper Bag",
    "plastic bag": "Plastic Bag",
    "organic vegetables": "Organic Vegetables",
    "vegetables": "Organic Vegetables",
    "bread": "Bread",
    "eggs": "Eggs",
    "egg": "Eggs",
    "tomatoes": "Tomatoes",
    "tomato": "Tomatoes",
    "onion": "Onion",
    "onions": "Onion",
    "biscuit": "Biscuits",
    "biscuits": "Biscuits",
    "cooking oil": "Cooking Oil"
}


# ==========================================================
# 7. SESSION STATE
# ==========================================================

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

if "editor_version" not in st.session_state:
    st.session_state["editor_version"] = 0


# ==========================================================
# 8. RECEIPT HISTORY FUNCTIONS
# ==========================================================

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


# ==========================================================
# 9. IMAGE PREPROCESSING
# ==========================================================

def preprocess_receipt(image):

    image = image.convert("RGB")

    width, height = image.size

    image = image.resize(
        (width * 2, height * 2)
    )

    image = ImageOps.grayscale(image)

    image = ImageEnhance.Contrast(
        image
    ).enhance(2.0)

    image = image.filter(
        ImageFilter.SHARPEN
    )

    return image


# ==========================================================
# 10. OCR SCANNING FUNCTION
# ==========================================================

def scan_receipt(image):

    processed_image = preprocess_receipt(image)

    # Preserve line breaks.
    # Product extraction needs individual receipt lines.
    line_text = pytesseract.image_to_string(
        processed_image,
        lang="eng",
        config="--oem 3 --psm 6"
    )

    return line_text


# ==========================================================
# 11. PDF RECEIPT OCR
# ==========================================================

def scan_pdf_receipt(uploaded_file):

    if not PDF_AVAILABLE:

        raise ImportError(
            "PDF scanning requires PyMuPDF. "
            "Install it using: pip install pymupdf"
        )

    pdf_bytes = uploaded_file.getvalue()

    document = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    all_text = []

    for page_number in range(len(document)):

        page = document.load_page(page_number)

        page_text = page.get_text("text")

        if len(page_text.strip()) >= 15:

            all_text.append(page_text)

        else:

            pix = page.get_pixmap(
                matrix=fitz.Matrix(2, 2),
                alpha=False
            )

            image = Image.frombytes(
                "RGB",
                [pix.width, pix.height],
                pix.samples
            )

            page_text = scan_receipt(image)

            all_text.append(page_text)

    document.close()

    return "\n".join(all_text)


# ==========================================================
# 12. CORRECTED PRODUCT EXTRACTION FUNCTION
# ==========================================================

def extract_products(text):

    rows = []

    if not text:
        return rows

    # Important:
    # Do NOT remove line breaks.
    # Each receipt line must be checked separately.

    receipt_lines = text.splitlines()

    sorted_aliases = sorted(
        aliases.keys(),
        key=len,
        reverse=True
    )

    ignored_words = [
        "subtotal",
        "grand total",
        "total amount",
        "total",
        "gst",
        "cgst",
        "sgst",
        "igst",
        "tax",
        "discount",
        "cash",
        "change",
        "balance",
        "payment",
        "invoice",
        "receipt",
        "date",
        "time",
        "phone",
        "mobile",
        "address",
        "cashier",
        "customer",
        "amount paid",
        "gstin",
        "transaction",
        "thank you",
        "order no",
        "bill no",
        "invoice no",
        "upi",
        "pin code"
    ]

    number_pattern = r"\d+(?:[.,]\d{1,2})?"

    for line in receipt_lines:

        line = line.strip()

        if not line:
            continue

        lower_line = line.lower()

        # Ignore receipt headers and totals
        if any(
            word in lower_line
            for word in ignored_words
        ):
            continue

        # --------------------------------------
        # Find product name in THIS line only
        # --------------------------------------

        matched_product = None
        matched_end = None

        for alias in sorted_aliases:

            pattern = (
                r"(?<![a-z])"
                + re.escape(alias)
                + r"(?![a-z])"
            )

            match = re.search(
                pattern,
                lower_line
            )

            if match:

                matched_product = aliases[alias]
                matched_end = match.end()
                break

        # Ignore lines without known products
        if matched_product is None:
            continue

        # --------------------------------------
        # Extract numbers from the same line
        # after the product name
        # --------------------------------------

        remaining_text = line[matched_end:]

        numbers = re.findall(
            number_pattern,
            remaining_text
        )

        try:

            values = [
                float(value.replace(",", "."))
                for value in numbers
            ]

        except ValueError:
            continue

        quantity = 1
        unit_price = 0.0

        # --------------------------------------
        # Three values: Quantity, Rate, Amount
        # Example: Rice 2 50 100
        # --------------------------------------

        if len(values) >= 3:

            possible_qty = values[0]
            possible_rate = values[-2]
            possible_amount = values[-1]

            if (
                possible_qty > 0
                and possible_qty.is_integer()
                and possible_qty <= 100
            ):

                quantity = int(possible_qty)

                if abs(
                    quantity * possible_rate
                    - possible_amount
                ) <= max(
                    2,
                    possible_amount * 0.05
                ):

                    unit_price = possible_rate

                else:

                    unit_price = round(
                        possible_amount / quantity,
                        2
                    )

            else:

                # Product line may contain package size
                # before its actual price.
                quantity = 1
                unit_price = possible_amount

        # --------------------------------------
        # Two values: Quantity and Amount
        # Example: Milk 2 60
        # --------------------------------------

        elif len(values) == 2:

            possible_qty = values[0]
            amount = values[1]

            if (
                possible_qty > 0
                and possible_qty.is_integer()
                and possible_qty <= 100
            ):

                quantity = int(possible_qty)

                unit_price = round(
                    amount / quantity,
                    2
                )

            else:

                quantity = 1
                unit_price = amount

        # --------------------------------------
        # One value: Amount only
        # Example: Bread 40
        # --------------------------------------

        elif len(values) == 1:

            quantity = 1
            unit_price = values[0]

        else:

            # No price found.
            # Do not create an incorrect row.
            continue

        if unit_price < 0:
            continue

        # --------------------------------------
        # Store each product line separately
        # --------------------------------------

        rows.append({
            "Product": matched_product,
            "Quantity": quantity,
            "Unit Price": round(unit_price, 2)
        })

    return rows


# ==========================================================
# 13. PDF REPORT GENERATION
# ==========================================================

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
        textColor=colors.HexColor("#176B45"),
        alignment=TA_CENTER,
        spaceAfter=8
    )

    normal_style = ParagraphStyle(
        "EcoNormal",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14
    )

    cell_style = ParagraphStyle(
        "EcoCell",
        parent=styles["BodyText"],
        fontSize=7,
        leading=9
    )

    heading_style = ParagraphStyle(
        "EcoHeading",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#176B45"),
        spaceBefore=16,
        spaceAfter=9
    )

    story = []

    story.append(
        Paragraph("ECORECEIPT AI", title_style)
    )

    story.append(
        Paragraph(
            "Smart Receipt Analysis for Environmental Impact Assessment",
            ParagraphStyle(
                "Subtitle",
                parent=styles["Normal"],
                alignment=TA_CENTER,
                fontSize=9,
                textColor=colors.HexColor("#56745F")
            )
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "Generated on: " +
            datetime.now().strftime("%d-%m-%Y %I:%M %p"),
            normal_style
        )
    )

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
        colWidths=[120, 90, 110, 150]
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
                8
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
        "Carbon",
        "Waste",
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
        colWidths=[85, 30, 65, 55, 55, 175],
        repeatRows=1
    )

    product_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#176B45")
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
                5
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

        story.append(
            Paragraph(
                f"<b>{escape(str(row['Product']))}</b> - "
                f"{escape(str(row['Eco_Alternative']))}",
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

    story.append(
        Paragraph(
            "Your estimated Green Score is "
            f"<b>{green_score}/100</b>. "
            "Review the EcoSwap recommendations to explore "
            "lower-impact shopping alternatives.",
            normal_style
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "<i>Note: Carbon footprint, packaging waste and Green Score "
            "are illustrative demo estimates based on the project's "
            "product database. They are not verified product-specific "
            "environmental measurements.</i>",
            normal_style
        )
    )

    doc.build(story)

    pdf_data = buffer.getvalue()

    buffer.close()

    return pdf_data


# ==========================================================
# 14. APPLICATION HEADER
# ==========================================================

st.html("""
<div style="
    display:flex;
    justify-content:space-between;
    align-items:center;
    flex-wrap:wrap;
    gap:15px;
    padding:8px 0 18px 0;
">

    <div style="display:flex;align-items:center;gap:12px;">

        <div style="
            width:48px;
            height:48px;
            border-radius:14px;
            background:linear-gradient(135deg,#176B45,#35A76A);
            display:flex;
            align-items:center;
            justify-content:center;
            font-size:27px;
        ">
            🌱
        </div>

        <div>

            <div style="
                color:#153F2C;
                font-size:25px;
                font-weight:800;
            ">
                EcoReceipt AI
            </div>

            <div style="
                color:#718477;
                font-size:11px;
                letter-spacing:1px;
            ">
                SMART SUSTAINABLE SHOPPING
            </div>

        </div>

    </div>

    <div style="
        background:#E4F4E9;
        padding:9px 15px;
        border-radius:30px;
        color:#176B45;
        font-size:12px;
        font-weight:700;
    ">
        ♻️ SHOP SMART • LIVE GREEN
    </div>

</div>
""")

st.divider()


# ==========================================================
# 15. SIDEBAR NAVIGATION
# ==========================================================

with st.sidebar:

    st.markdown(
        "<h2 style='color:white;text-align:center;'>🌱 EcoReceipt AI</h2>",
        unsafe_allow_html=True
    )

    st.markdown("---")

    pages = [
        "Home",
        "Receipt Scanner",
        "Green Dashboard",
        "Receipt History",
        "About"
    ]

    if st.session_state["next_page"] not in pages:
        st.session_state["next_page"] = "Home"

    page = st.radio(
        "Navigation",
        pages,
        index=pages.index(
            st.session_state["next_page"]
        ),
        label_visibility="collapsed"
    )

    st.session_state["next_page"] = page

    st.markdown("---")

    st.caption("🌍 Small choices. Greener future.")
    st.caption("EcoReceipt AI | Project Edition")


# ==========================================================
# 16. HOME PAGE
# ==========================================================

if page == "Home":

    st.html("""
    <div style="
        background:linear-gradient(120deg,#103D2C,#176B45,#268A55);
        padding:55px 45px;
        border-radius:24px;
        margin-bottom:30px;
    ">

        <div style="
            color:#BDE9CB;
            font-size:12px;
            font-weight:700;
            letter-spacing:3px;
        ">
            SMART • GREEN • SUSTAINABLE
        </div>

        <h1 style="
            color:white !important;
            font-size:46px;
            line-height:1.15;
        ">
            Shop Smart.<br>
            Live Green.
        </h1>

        <p style="
            color:#E0F2E6;
            font-size:16px;
            line-height:1.8;
            max-width:650px;
        ">
            Understand the environmental impact of everyday
            purchases and discover better shopping choices
            with EcoReceipt AI.
        </p>

    </div>
    """)

    st.markdown("## Your Sustainable Shopping Assistant")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.info(
            "📸 **Receipt Analysis**\n\n"
            "Scan receipts and identify purchased products."
        )

    with col2:
        st.info(
            "🌍 **Impact Analysis**\n\n"
            "Understand estimated carbon footprint and packaging waste."
        )

    with col3:
        st.info(
            "♻️ **EcoSwap**\n\n"
            "Discover sustainable product alternatives."
        )

    st.divider()

    st.markdown("## How It Works")

    step1, step2, step3 = st.columns(3)

    with step1:
        st.success("01 — Upload\n\nUpload your receipt.")

    with step2:
        st.info("02 — Analyze\n\nUnderstand product impact.")

    with step3:
        st.success("03 — Improve\n\nExplore greener alternatives.")

    st.divider()

    st.markdown("### 🌿 Make Every Purchase Count!")

    st.write(
        "Small shopping choices can contribute to a greener future."
    )

    if st.button(
        "Start Analyzing My Receipt →",
        type="primary",
        width="stretch"
    ):

        st.session_state["next_page"] = "Receipt Scanner"
        st.rerun()


# ==========================================================
# 17. RECEIPT SCANNER
# ==========================================================

elif page == "Receipt Scanner":

    st.title("📸 Receipt Scanner")

    st.caption(
        "Upload your shopping receipt and extract product details automatically."
    )

    st.info(
        "Upload a receipt image or PDF. "
        "You can also add products manually."
    )

    uploaded_file = st.file_uploader(
        "Upload Receipt Image or PDF",
        type=["jpg", "jpeg", "png", "pdf"],
        key="receipt_uploader"
    )

    if uploaded_file:

        try:

            is_pdf = uploaded_file.name.lower().endswith(".pdf")

            if is_pdf:

                if not PDF_AVAILABLE:

                    st.error(
                        "PDF scanning requires PyMuPDF. "
                        "Run: pip install pymupdf"
                    )

                else:

                    if st.button(
                        "🔍 Scan PDF Receipt",
                        type="primary"
                    ):

                        with st.spinner("Reading PDF pages..."):

                            extracted_text = scan_pdf_receipt(
                                uploaded_file
                            )

                            st.session_state["ocr_text"] = extracted_text

                            detected = extract_products(
                                extracted_text
                            )

                            if detected:

                                st.session_state["receipt_items"] = (
                                    pd.DataFrame(detected)
                                )

                                st.session_state["editor_version"] += 1

                                st.success(
                                    f"{len(detected)} product line(s) detected!"
                                )

                            else:

                                st.session_state["receipt_items"] = pd.DataFrame(
                                    columns=[
                                        "Product",
                                        "Quantity",
                                        "Unit Price"
                                    ]
                                )

                                st.warning(
                                    "No known product lines detected. "
                                    "Check the OCR text or add products manually."
                                )

            else:

                image = Image.open(
                    uploaded_file
                ).convert("RGB")

                st.image(
                    image,
                    caption="Uploaded Receipt",
                    width=450
                )

                if st.button(
                    "🔍 Scan Receipt",
                    type="primary"
                ):

                    with st.spinner("Analyzing your receipt..."):

                        extracted_text = scan_receipt(image)

                        st.session_state["ocr_text"] = extracted_text

                        detected = extract_products(
                            extracted_text
                        )

                        if detected:

                            st.session_state["receipt_items"] = (
                                pd.DataFrame(detected)
                            )

                            st.session_state["editor_version"] += 1

                            st.success(
                                f"{len(detected)} product line(s) detected!"
                            )

                        else:

                            st.session_state["receipt_items"] = pd.DataFrame(
                                columns=[
                                    "Product",
                                    "Quantity",
                                    "Unit Price"
                                ]
                            )

                            st.warning(
                                "No known product lines detected. "
                                "Check the OCR text or add products manually."
                            )

        except Exception as e:

            st.error(
                f"Receipt scanning error: {e}"
            )

    if st.session_state["ocr_text"]:

        with st.expander(
            "📄 View Extracted Receipt Text",
            expanded=False
        ):

            st.text_area(
                "OCR Output",
                st.session_state["ocr_text"],
                height=250
            )

    st.divider()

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

    st.info(
        f"Selected product unit price: ₹{price:.2f}"
    )

    if st.button(
        "➕ Add Product",
        type="primary"
    ):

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

        st.session_state["editor_version"] += 1

        st.success("Product added successfully!")

    st.divider()

    st.subheader("🧾 Verify Receipt Items")

    if not st.session_state["receipt_items"].empty:

        editor_key = (
            f"receipt_editor_{st.session_state['editor_version']}"
        )

        edited = st.data_editor(
            st.session_state["receipt_items"],
            num_rows="dynamic",
            width="stretch",
            hide_index=True,
            key=editor_key
        )

        st.session_state["receipt_items"] = edited

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "Update Receipt",
                width="stretch"
            ):

                st.session_state["receipt_items"] = edited

                st.success("Receipt updated successfully!")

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

                st.session_state["editor_version"] += 1

                st.rerun()

    else:

        st.info(
            "No products added yet. Upload a receipt or add products manually."
        )


# ==========================================================
# 18. GREEN DASHBOARD
# ==========================================================

elif page == "Green Dashboard":

    st.title("🌿 Environmental Impact Dashboard")

    st.caption(
        "Explore the estimated environmental impact of your purchases."
    )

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
        ]

        if receipt.empty:

            st.warning(
                "Please enter valid products, quantities and prices."
            )

        else:

            analysis = receipt.merge(
                df,
                on="Product",
                how="left"
            )

            analysis["Carbon_kg"] = (
                analysis["Carbon_kg"].fillna(0.15)
            )

            analysis["Packaging_Waste_g"] = (
                analysis["Packaging_Waste_g"].fillna(5)
            )

            analysis["Eco_Alternative"] = (
                analysis["Eco_Alternative"].fillna(
                    "Choose a reusable or low-packaging alternative"
                )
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

            max_carbon = float(
                df["Carbon_kg"].max()
            )

            max_waste = float(
                df["Packaging_Waste_g"].max()
            )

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

            total_quantity = analysis["Quantity"].sum()

            if total_quantity > 0:

                green_score = (
                    scores * analysis["Quantity"]
                ).sum() / total_quantity

            else:

                green_score = 0

            green_score = round(
                float(green_score),
                1
            )

            st.markdown("### Your Shopping Overview")

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "💰 Total Spending",
                f"₹{spending:.2f}"
            )

            c2.metric(
                "🌍 Carbon Footprint",
                f"{carbon:.2f} kg CO₂e"
            )

            c3.metric(
                "📦 Packaging Waste",
                f"{waste:.1f} g"
            )

            c4.metric(
                "🌱 Green Score",
                f"{green_score}/100"
            )

            st.divider()

            st.subheader("🌱 Your Green Score")

            st.progress(
                int(max(0, min(100, green_score)))
            )

            st.caption(
                f"Your estimated Green Score is {green_score}/100."
            )

            if green_score >= 80:

                st.success(
                    "Excellent! Your shopping list has a high estimated Green Score."
                )

            elif green_score >= 60:

                st.info(
                    "Good effort! Explore sustainable alternatives to improve your score."
                )

            else:

                st.warning(
                    "Consider exploring more sustainable alternatives."
                )

            st.divider()

            st.subheader("📊 Environmental Impact Analysis")

            col1, col2 = st.columns(2)

            with col1:

                st.markdown("#### Carbon Footprint")

                carbon_chart = analysis.groupby(
                    "Product"
                )["Carbon Impact"].sum()

                st.bar_chart(
                    carbon_chart,
                    color="#238653"
                )

            with col2:

                st.markdown("#### Packaging Waste")

                waste_chart = analysis.groupby(
                    "Product"
                )["Packaging Waste"].sum()

                st.bar_chart(
                    waste_chart,
                    color="#77B98C"
                )

            st.divider()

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

            st.divider()

            st.subheader("♻️ EcoSwap Recommendations")

            st.caption(
                "Discover sustainable alternatives for your purchased products."
            )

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

            st.subheader("📄 Download Sustainability Reports")

            pdf_report = create_pdf_report(
                analysis,
                spending,
                carbon,
                waste,
                green_score
            )

            col1, col2 = st.columns(2)

            with col1:

                st.download_button(
                    "📥 Download PDF Report",
                    data=pdf_report,
                    file_name="EcoReceipt_Sustainability_Report.pdf",
                    mime="application/pdf",
                    type="primary",
                    width="stretch"
                )

            with col2:

                csv_report = analysis.to_csv(
                    index=False
                ).encode("utf-8-sig")

                st.download_button(
                    "📊 Download CSV Report",
                    data=csv_report,
                    file_name="EcoReceipt_Report.csv",
                    mime="text/csv",
                    width="stretch"
                )

            st.divider()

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

                history.append(receipt_record)

                save_receipt_history(history)

                st.success(
                    "Receipt saved successfully!"
                )

            st.caption(
                "Environmental factors and Green Score are illustrative "
                "demo estimates, not verified product-specific measurements."
            )


# ==========================================================
# 19. RECEIPT HISTORY
# ==========================================================

elif page == "Receipt History":

    st.title("🧾 Receipt History")

    st.caption(
        "View and manage your previously saved shopping receipts."
    )

    history = load_receipt_history()

    if not history:

        st.info(
            "No saved receipts yet. Save a receipt from Green Dashboard."
        )

    else:

        st.success(
            f"{len(history)} saved receipt(s) found."
        )

        csv_rows = []

        for receipt_index, receipt in enumerate(
            history,
            start=1
        ):

            for product in receipt.get("products", []):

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

            history_df = pd.DataFrame(csv_rows)

            csv_data = history_df.to_csv(
                index=False
            ).encode("utf-8-sig")

            st.download_button(
                "📥 Download History as CSV",
                data=csv_data,
                file_name="EcoReceipt_History.csv",
                mime="text/csv"
            )

        st.divider()

        for index, item in enumerate(
            reversed(history)
        ):

            original_index = len(history) - 1 - index

            with st.expander(
                f"Receipt {original_index + 1} | "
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

                    st.subheader("Complete Receipt Details")

                    st.dataframe(
                        receipt_details,
                        width="stretch",
                        hide_index=True
                    )

                    st.subheader("EcoSwap Suggestions")

                    for _, product_row in receipt_details.iterrows():

                        st.write(
                            f"**{product_row['Product']}** → "
                            f"{product_row['Eco_Alternative']}"
                        )

        st.divider()

        st.subheader("🗑️ Manage Receipt History")

        if st.button("Delete All Receipt History"):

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


# ==========================================================
# 20. ABOUT PAGE
# ==========================================================

elif page == "About":

    st.title("🌱 About EcoReceipt AI")

    st.caption(
        "Technology for smarter and more sustainable shopping decisions."
    )

    st.markdown("""
    ### Building a Greener Shopping Future

    EcoReceipt AI analyses shopping receipts and helps users
    understand estimated environmental impact while exploring
    more sustainable shopping alternatives.

    It encourages informed purchasing decisions through
    technology and environmental awareness.
    """)

    st.divider()

    st.subheader("✨ Main Features")

    feature_list = [
        "Automatic receipt text extraction using OCR",
        "Product identification",
        "Carbon footprint estimation",
        "Packaging waste analysis",
        "Green Score calculation",
        "Eco-friendly recommendations",
        "Downloadable PDF Sustainability Report",
        "CSV Report Download",
        "Receipt History Management",
        "Individual Receipt Details",
        "Download Receipt History as CSV",
        "Image and PDF receipt support"
    ]

    col1, col2 = st.columns(2)

    for index, feature in enumerate(feature_list):

        with (col1 if index % 2 == 0 else col2):

            st.markdown(f"✓ {feature}")

    st.divider()

    st.subheader("💻 Technology Stack")

    tech1, tech2, tech3 = st.columns(3)

    with tech1:
        st.info("🐍 **Python**\n\nCore Programming")

    with tech2:
        st.info("📊 **Streamlit**\n\nWeb Application")

    with tech3:
        st.info("🤖 **Tesseract OCR**\n\nReceipt Text Extraction")

    st.markdown("""
    **Additional Technologies**

    - Pandas – Data Processing
    - ReportLab – PDF Report Generation
    - JSON – Receipt History Storage
    - Pillow – Image Processing
    - PyMuPDF – PDF Reading
    """)

    st.divider()

    st.markdown("### 🌱 Shop Smart. Live Green.")

    st.write(
        "EcoReceipt AI – Smart Receipt Analysis for a Sustainable Future."
    )


# ==========================================================
# 21. APPLICATION FOOTER
# ==========================================================

st.divider()

st.markdown("""
<div style="
    text-align:center;
    padding:10px;
    color:#718477;
    font-size:12px;
">
    🌱 <b>EcoReceipt AI</b> | Shop Smart. Live Green.
    <br>
    Making shopping choices more environmentally aware.
</div>
""", unsafe_allow_html=True)
