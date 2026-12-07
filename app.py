
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import pytesseract
import re
import os
from PIL import Image

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="EcoReceipt AI",
    page_icon="🌱",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #f4faf5;
}
.main-title {
    color: #176b3a;
    font-size: 38px;
    font-weight: bold;
}
.subtitle {
    color: #56745f;
    font-size: 16px;
}
div[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #dcefe0;
}
</style>
""", unsafe_allow_html=True)

# ---------------- PRODUCT DATABASE ----------------

products = {
    "Product": [
        "Plastic Water Bottle", "Milk Packet", "Rice",
        "Chips Packet", "Apple", "Paper Bag",
        "Plastic Bag", "Organic Vegetables", "Bread",
        "Eggs", "Tomatoes", "Onion", "Biscuits",
        "Cooking Oil"
    ],
    "Price": [
        20, 30, 60, 20, 100, 10, 5,
        80, 35, 60, 40, 35, 40, 180
    ],
    "Carbon_kg": [
        0.15, 0.20, 0.30, 0.10, 0.08, 0.02,
        0.03, 0.12, 0.20, 0.30, 0.10, 0.08,
        0.12, 0.25
    ],
    "Packaging_Waste_g": [
        15, 5, 10, 8, 2, 5, 5, 3,
        8, 3, 5, 5, 8, 15
    ],
    "Eco_Alternative": [
        "Reusable Water Bottle",
        "Reusable Milk Container",
        "Local Organic Rice",
        "Bulk Snacks",
        "Local Seasonal Fruits",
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

# Product aliases for OCR
aliases = {
    "plastic water bottle": "Plastic Water Bottle",
    "water bottle": "Plastic Water Bottle",
    "milk": "Milk Packet",
    "rice": "Rice",
    "chips": "Chips Packet",
    "apple": "Apple",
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
    "cooking oil": "Cooking Oil"
}

# ---------------- SESSION DATA ----------------

if "items" not in st.session_state:
    st.session_state.items = pd.DataFrame(
        columns=["Product", "Quantity", "Unit Price"]
    )

# ---------------- HEADER ----------------

st.markdown(
    '<div class="main-title">🌱 EcoReceipt AI</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Smart Receipt Analysis for Environmental Impact Assessment and Sustainable Shopping Recommendations</div>',
    unsafe_allow_html=True
)

st.divider()

# ---------------- SIDEBAR ----------------

st.sidebar.title("🌿 EcoReceipt AI")
page = st.sidebar.radio(
    "Navigation",
    ["Home", "Receipt Scanner", "Green Dashboard", "About"]
)

# ---------------- OCR FUNCTION ----------------

def scan_receipt(image):

    tesseract_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

    if os.path.exists(tesseract_path):
        pytesseract.pytesseract.tesseract_cmd = tesseract_path

    return pytesseract.image_to_string(image, lang="eng")


def extract_products(text):

    rows = []

    for line in text.splitlines():

        lower = line.lower()

        matched = None
        matched_alias = None

        for alias in sorted(aliases, key=len, reverse=True):
            if re.search(r"\b" + re.escape(alias) + r"\b", lower):
                matched = aliases[alias]
                matched_alias = alias
                break

        if not matched:
            continue

        tail = lower.split(matched_alias, 1)[-1]

        numbers = re.findall(
            r"\d+(?:[.,]\d{1,2})?",
            tail
        )

        if not numbers:
            continue

        amount = float(numbers[-1].replace(",", "."))
        quantity = 1

        if len(numbers) >= 2:
            possible_qty = float(
                numbers[-2].replace(",", ".")
            )

            if 1 <= possible_qty <= 50 and possible_qty.is_integer():
                quantity = int(possible_qty)

        rows.append({
            "Product": matched,
            "Quantity": quantity,
            "Unit Price": round(amount / quantity, 2)
        })

    return rows


# ---------------- HOME PAGE ----------------

if page == "Home":

    st.subheader("Welcome to EcoReceipt AI 🌱")

    st.write(
        "Understand the environmental impact of your shopping "
        "and discover sustainable alternatives."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.success("📸 Automatic Receipt Scanning")
        st.success("🌍 Carbon Footprint Analysis")

    with col2:
        st.success("♻️ Packaging Waste Assessment")
        st.success("💡 Eco-Friendly Recommendations")

    st.info(
        "Upload your shopping receipt to begin environmental analysis."
    )

    st.image(
        "https://images.unsplash.com/photo-1542601906990-b4d3fb778b09?w=1200",
        use_container_width=True
    )


# ---------------- RECEIPT SCANNER ----------------

elif page == "Receipt Scanner":

    st.subheader("📸 Upload Your Shopping Receipt")

    uploaded_file = st.file_uploader(
        "Choose receipt image",
        type=["jpg", "jpeg", "png"]
    )

    if uploaded_file:

        image = Image.open(uploaded_file).convert("RGB")

        st.image(image, caption="Uploaded Receipt", width=450)

        if st.button("Scan Receipt", type="primary"):

            try:
                extracted_text = scan_receipt(image)

                st.session_state.ocr_text = extracted_text

                detected = extract_products(extracted_text)

                st.session_state.items = pd.DataFrame(
                    detected,
                    columns=["Product", "Quantity", "Unit Price"]
                )

                if detected:
                    st.success("Receipt scanned successfully!")
                else:
                    st.warning(
                        "No known products detected. "
                        "Please enter products manually."
                    )

            except Exception as e:
                st.error(f"OCR Error: {e}")

    if "ocr_text" in st.session_state:

        with st.expander("View extracted receipt text"):
            st.text(st.session_state.ocr_text)

    st.divider()

    st.subheader("🛒 Add Products Manually")

    product_names = df["Product"].tolist()

    col1, col2 = st.columns(2)

    with col1:
        selected_product = st.selectbox(
            "Select Product",
            product_names
        )

    with col2:
        quantity = st.number_input(
            "Quantity",
            min_value=1,
            max_value=100,
            value=1
        )

    price = float(
        df.loc[
            df["Product"] == selected_product,
            "Price"
        ].iloc[0]
    )

    st.write(f"Unit Price: ₹{price:.2f}")

    if st.button("Add Product"):

        new_row = pd.DataFrame([{
            "Product": selected_product,
            "Quantity": quantity,
            "Unit Price": price
        }])

        st.session_state.items = pd.concat(
            [st.session_state.items, new_row],
            ignore_index=True
        )

        st.success("Product added successfully!")

    st.divider()

    st.subheader("🧾 Verify Receipt Items")

    if not st.session_state.items.empty:

        edited = st.data_editor(
            st.session_state.items,
            num_rows="dynamic",
            use_container_width=True
        )

        st.session_state.items = edited

        if st.button("Clear Receipt"):
            st.session_state.items = pd.DataFrame(
                columns=["Product", "Quantity", "Unit Price"]
            )
            st.rerun()

    else:
        st.info("Upload a receipt or add products manually.")


# ---------------- GREEN DASHBOARD ----------------

elif page == "Green Dashboard":

    st.subheader("🌿 Environmental Impact Dashboard")

    if st.session_state.items.empty:

        st.warning(
            "No receipt data available. "
            "Please scan a receipt or add products first."
        )

    else:

        receipt = st.session_state.items.copy()

        receipt["Quantity"] = pd.to_numeric(
            receipt["Quantity"], errors="coerce"
        )

        receipt["Unit Price"] = pd.to_numeric(
            receipt["Unit Price"], errors="coerce"
        )

        receipt = receipt.dropna(
            subset=["Product", "Quantity", "Unit Price"]
        )

        receipt = receipt[
            receipt["Product"].isin(df["Product"])
        ]

        if receipt.empty:
            st.warning("Please enter valid products.")
        else:

            analysis = receipt.merge(
                df,
                on="Product",
                how="left"
            )

            analysis["Total Price"] = (
                analysis["Quantity"] * analysis["Unit Price"]
            )

            analysis["Carbon Impact"] = (
                analysis["Quantity"] * analysis["Carbon_kg"]
            )

            analysis["Packaging Waste"] = (
                analysis["Quantity"] *
                analysis["Packaging_Waste_g"]
            )

            carbon = analysis["Carbon Impact"].sum()
            waste = analysis["Packaging Waste"].sum()
            spending = analysis["Total Price"].sum()

            max_carbon = df["Carbon_kg"].max()
            max_waste = df["Packaging_Waste_g"].max()

            scores = (
                100
                - (analysis["Carbon_kg"] / max_carbon * 60)
                - (analysis["Packaging_Waste_g"] / max_waste * 40)
            ).clip(0, 100)

            green_score = (
                scores * analysis["Quantity"]
            ).sum() / analysis["Quantity"].sum()

            green_score = round(green_score, 1)

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Total Spending", f"₹{spending:.2f}")
            c2.metric("Carbon Footprint", f"{carbon:.2f} kg CO₂e")
            c3.metric("Packaging Waste", f"{waste:.1f} g")
            c4.metric("Green Score", f"{green_score}/100")

            st.divider()

            st.subheader("📊 Carbon Footprint Analysis")

            carbon_chart = analysis.set_index("Product")[
                "Carbon Impact"
            ]

            st.bar_chart(carbon_chart)

            st.subheader("♻️ Packaging Waste Analysis")

            waste_chart = analysis.set_index("Product")[
                "Packaging Waste"
            ]

            st.bar_chart(waste_chart)

            st.subheader("🧾 Purchase Summary")

            display_df = analysis[
                ["Product", "Quantity", "Unit Price",
                 "Total Price", "Carbon Impact", "Packaging Waste"]
            ]

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("🌱 Smart Eco Recommendations")

            recommendations = analysis[
                ["Product", "Eco_Alternative"]
            ].drop_duplicates()

            st.dataframe(
                recommendations,
                use_container_width=True,
                hide_index=True
            )

            report = analysis.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Environmental Report",
                report,
                file_name="EcoReceipt_Report.csv",
                mime="text/csv"
            )

            st.caption(
                "Environmental factors and Green Score are illustrative "
                "demo estimates. Replace them with documented "
                "product-specific data before real-world use."
            )


# ---------------- ABOUT PAGE ----------------

elif page == "About":

    st.subheader("About EcoReceipt AI")

    st.write(
        "EcoReceipt AI is a Python-based sustainability project "
        "that analyses shopping receipts and estimates the "
        "environmental impact of purchased products."
    )

    st.markdown("""
    **Main Features**

    - Automatic receipt text extraction using OCR
    - Product identification
    - Carbon footprint estimation
    - Packaging waste analysis
    - Green Score calculation
    - Eco-friendly recommendations

    **Technologies Used**

    - Python
    - Streamlit
    - Pandas
    - Tesseract OCR
    - Matplotlib
    """)

    st.success("Building a greener shopping future!")

