
import os
import json
import re
import pandas as pd

from dotenv import load_dotenv
from google import genai


# --------------------------------------------------
# 1. GEMINI CONNECTION
# --------------------------------------------------

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError(
        "GEMINI_API_KEY not found. Please check your .env file."
    )

client = genai.Client(api_key=API_KEY)

MODEL_NAME = "gemini-3.5-flash-lite"

MAX_DETAIL_ROWS = 200


# --------------------------------------------------
# 2. HELPER FUNCTIONS
# --------------------------------------------------

def revenue_summary(df, column):

    if column not in df.columns:
        return {}

    result = (
        df.groupby(column, dropna=False)["Revenue"]
        .sum()
        .sort_values(ascending=False)
    )

    return {
        str(key): round(float(value), 2)
        for key, value in result.items()
    }


def prepare_records(df):

    records = df.copy()

    records["Revenue"] = (
        records["Units"] * records["Price"]
    )

    if "Order_Date" in records.columns:
        records["Order_Date"] = pd.to_datetime(
            records["Order_Date"],
            errors="coerce"
        )

    return records


def safe_records(df, limit=MAX_DETAIL_ROWS):

    output = df.head(limit).copy()

    output = output.astype(object).where(
        pd.notna(output), None
    )

    for column in output.columns:

        if pd.api.types.is_datetime64_any_dtype(
            output[column]
        ):
            output[column] = output[column].astype(str)

    return output.to_dict(orient="records")


# --------------------------------------------------
# 3. MAIN BUSINESS ASSISTANT
# --------------------------------------------------

def ask_gemini_about_business(df, question=None):

    # FIX: Support both argument orders:
    # ask_gemini_about_business(df, question)
    # ask_gemini_about_business(question, df)

    if isinstance(df, str) and isinstance(question, pd.DataFrame):
        df, question = question, df

    # Validate dataset
    if not isinstance(df, pd.DataFrame):
        return (
            "Error: Business data is not in the correct format. "
            "Please check the arguments passed from app.py."
        )

    if df.empty:
        return "No business data is available."

    # Validate question
    if not isinstance(question, str) or not question.strip():
        return "Please enter a valid business question."

    data = df.copy()

    required_columns = [
        "Order_ID",
        "Product",
        "Category",
        "Units",
        "Price",
        "City",
        "Payment_Status"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:
        return (
            "The dataset is missing these columns: "
            + ", ".join(missing_columns)
        )

    # --------------------------------------------------
    # 4. CLEAN AND PREPARE DATA
    # --------------------------------------------------

    data["Units"] = pd.to_numeric(
        data["Units"], errors="coerce"
    )

    data["Price"] = pd.to_numeric(
        data["Price"], errors="coerce"
    )

    data["Payment_Status"] = (
        data["Payment_Status"]
        .astype("string")
        .str.strip()
        .str.casefold()
    )

    data = data.dropna(
        subset=["Order_ID", "Units", "Price"]
    ).copy()

    data = data[
        (data["Units"] > 0) &
        (data["Price"] >= 0)
    ].copy()

    data = prepare_records(data)

    completed = data[
        data["Payment_Status"] == "completed"
    ].copy()

    cancelled = data[
        data["Payment_Status"] == "cancelled"
    ].copy()

    pending = data[
        data["Payment_Status"] == "pending"
    ].copy()

    returned = data[
        data["Payment_Status"] == "returned"
    ].copy()

    # --------------------------------------------------
    # 5. BUSINESS METRICS
    # --------------------------------------------------

    total_revenue = float(completed["Revenue"].sum())

    completed_order_count = len(completed)

    business_summary = {

        "total_valid_order_rows": int(len(data)),

        "completed_order_rows": int(len(completed)),

        "cancelled_order_rows": int(len(cancelled)),

        "pending_order_rows": int(len(pending)),

        "returned_order_rows": int(len(returned)),

        "completed_revenue_inr": round(
            total_revenue, 2
        ),

        "average_completed_order_value_inr": round(
            total_revenue / completed_order_count, 2
        ) if completed_order_count else 0,

        "revenue_definition": (
            "Units multiplied by Price, using completed orders only."
        )
    }

    # --------------------------------------------------
    # 6. PRODUCT, CATEGORY AND CITY ANALYSIS
    # --------------------------------------------------

    business_summary["revenue_by_product_inr"] = (
        revenue_summary(completed, "Product")
    )

    business_summary["revenue_by_category_inr"] = (
        revenue_summary(completed, "Category")
    )

    business_summary["revenue_by_city_inr"] = (
        revenue_summary(completed, "City")
    )

    # Status-level totals are kept separate from completed-sales revenue.
    business_summary["rows_by_payment_status"] = {
        str(status): int(count)
        for status, count in data["Payment_Status"].value_counts(
            dropna=False
        ).items()
    }

    # --------------------------------------------------
    # 7. CUSTOMER ANALYSIS
    # --------------------------------------------------

    if "Customer_ID" in data.columns:

        business_summary["unique_customers_all_orders"] = int(
            data["Customer_ID"].nunique()
        )

        completed_customers = completed.dropna(
            subset=["Customer_ID"]
        )

        customer_summary = (
            completed_customers.groupby("Customer_ID")["Revenue"]
            .sum()
            .sort_values(ascending=False)
        )

        business_summary["unique_customers_with_completed_orders"] = int(
            customer_summary.index.nunique()
        )

        customer_order_counts = (
            completed_customers.groupby("Customer_ID")["Order_ID"]
            .nunique()
            .reindex(customer_summary.index)
            .fillna(0)
            .astype(int)
        )

        # Complete aggregate ranking: calculated locally from every valid
        # completed row, not from the 200-row detail sample.
        business_summary["all_customers_ranked_by_completed_revenue"] = [
            {
                "rank": int(rank),
                "customer_id": str(customer_id),
                "completed_revenue_inr": round(float(revenue), 2),
                "completed_orders": int(customer_order_counts.loc[customer_id])
            }
            for rank, (customer_id, revenue) in enumerate(
                customer_summary.items(), start=1
            )
        ]

        business_summary["top_20_customers_by_completed_revenue"] = {
            str(key): round(float(value), 2)
            for key, value in customer_summary.head(20).items()
        }

        business_summary["repeat_customers_with_completed_orders"] = int(
            (customer_order_counts > 1).sum()
        )

    # --------------------------------------------------
    # 8. DATE ANALYSIS
    # --------------------------------------------------

    if "Order_Date" in data.columns:

        valid_dates = completed.dropna(
            subset=["Order_Date"]
        ).copy()

        valid_dates["Order_Day"] = (
            valid_dates["Order_Date"].dt.strftime("%Y-%m-%d")
        )

        valid_dates["Order_Month"] = (
            valid_dates["Order_Date"].dt.strftime("%Y-%m")
        )

        daily_revenue = (
            valid_dates.groupby("Order_Day")["Revenue"].sum()
        )

        monthly_revenue = (
            valid_dates.groupby("Order_Month")["Revenue"].sum()
        )

        business_summary["daily_revenue_inr"] = {
            str(key): round(float(value), 2)
            for key, value in daily_revenue.items()
        }

        business_summary["monthly_revenue_inr"] = {
            str(key): round(float(value), 2)
            for key, value in monthly_revenue.items()
        }

    # --------------------------------------------------
    # 9. SEARCH RELEVANT RECORDS
    # --------------------------------------------------

    q = question.casefold()

    relevant_data = data.copy()

    filter_description = "No specific record filter applied."

    order_ids = re.findall(
        r"\bORD[\w-]*\d[\w-]*\b",
        question,
        flags=re.IGNORECASE
    )

    customer_ids = re.findall(
        r"\bCUST[\w-]*\d[\w-]*\b",
        question,
        flags=re.IGNORECASE
    )

    if order_ids:

        relevant_data = data[
            data["Order_ID"].astype(str).str.upper().isin(
                [item.upper() for item in order_ids]
            )
        ]

        filter_description = "Exact order ID search."

    elif customer_ids and "Customer_ID" in data.columns:

        relevant_data = data[
            data["Customer_ID"].astype(str).str.upper().isin(
                [item.upper() for item in customer_ids]
            )
        ]

        filter_description = "Exact customer ID search."

    else:

        detected_filters = []

        for column in ["City", "Product", "Category"]:

            if column not in data.columns:
                continue

            values = data[column].dropna().astype(str).unique()

            matches = [
                value for value in values
                if value.casefold() in q
            ]

            if matches:
                detected_filters.append((column, matches))

        for column, matches in detected_filters:

            relevant_data = relevant_data[
                relevant_data[column].astype(str).str.casefold().isin(
                    [value.casefold() for value in matches]
                )
            ]

        if detected_filters:
            filter_description = (
                "Filtered by matching city, product or category."
            )

        if "cancel" in q:

            relevant_data = relevant_data[
                relevant_data["Payment_Status"] == "cancelled"
            ]

            filter_description += " Cancelled status applied."

        elif "pending" in q:

            relevant_data = relevant_data[
                relevant_data["Payment_Status"] == "pending"
            ]

            filter_description += " Pending status applied."

        elif "return" in q:

            relevant_data = relevant_data[
                relevant_data["Payment_Status"] == "returned"
            ]

            filter_description += " Returned status applied."

    # --------------------------------------------------
    # 10. PREPARE RECORDS FOR GEMINI
    # --------------------------------------------------

    available_columns = [
        column for column in [
            "Order_ID",
            "Order_Date",
            "Product",
            "Category",
            "Units",
            "Price",
            "Revenue",
            "City",
            "Payment_Status",
            "Customer_ID"
        ]
        if column in relevant_data.columns
    ]

    relevant_data = relevant_data[available_columns].copy()

    records_to_send = safe_records(relevant_data)

    detail_context = {

        "filter_applied": filter_description,

        "matching_records_found": int(len(relevant_data)),

        "records_sent_to_gemini": len(records_to_send),

        "records_truncated": (
            len(relevant_data) > MAX_DETAIL_ROWS
        ),

        "matching_order_records": records_to_send
    }

    business_context = {

        "business_summary_calculated_from_all_valid_rows":
            business_summary,

        "question_specific_records": detail_context,

        "total_valid_rows_processed": int(len(data))
    }

    # --------------------------------------------------
    # 11. ACCURACY-FOCUSED GEMINI PROMPT
    # --------------------------------------------------

    prompt = f"""
You are a professional E-commerce Data Analyst.

Analyse the supplied business data and answer the user's question.

STRICT ACCURACY RULES:

1. Use the supplied business summary for overall business metrics.
2. Revenue = Units multiplied by Price.
3. Completed revenue includes completed orders only.
4. Cancelled, pending and returned orders are not completed sales.
5. All financial figures are in Indian Rupees (INR).
6. Clearly distinguish overall unique customers from customers
   who have completed orders.
7. For customer rankings, use
   all_customers_ranked_by_completed_revenue. It is calculated from
   every valid completed row and contains the full customer ranking.
   Do not calculate customer rankings from the limited detail records.
8. Never invent figures, customer IDs, order IDs or metrics.
9. Never claim that revenue is profit.
10. Do not calculate or claim profit margins because product costs
    and expenses are not available.
11. Do not claim customer lifetime value because historical
    lifetime-value information is not available.
12. Do not make inventory recommendations as factual conclusions
    because stock information is not available.
13. Clearly separate DATA FACTS from BUSINESS RECOMMENDATIONS.
14. Recommendations must be presented as suggestions, not proven
    business outcomes.
15. If a recommendation needs unavailable information, mention
    what additional data is required.
16. If matching_records_found is zero, say no matching records
    were found.
17. If records_truncated is true, explain that only the first 200
    matching transaction details were supplied. Do not describe the
    aggregate business summaries as sampled or truncated.
18. Do not assume missing information.
19. Use simple, professional English.
20. Use headings and bullet points where useful.

IMPORTANT:
All business summary metrics and grouped rankings are calculated
locally using ALL valid dataset rows before this request is sent.
Product, category, city, date and complete customer aggregates are
not limited to the transaction-detail sample.
Only individual matching transaction records may be limited to
200 rows. Use aggregates for totals, rankings and comparisons.

BUSINESS DATA:

{json.dumps(business_context, indent=2, default=str)}

USER QUESTION:

{question}

Provide an accurate, easy-to-understand answer with relevant figures.
"""

    # --------------------------------------------------
    # 12. SEND QUESTION TO GEMINI
    # --------------------------------------------------

    try:

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        if response.text:
            return response.text.strip()

        return (
            "Gemini could not generate an answer. "
            "Please try again."
        )

    except Exception as error:

        return (
            "Gemini API error. Please check your internet "
            "connection, model availability and API quota. "
            f"Technical details: {str(error)}"
        )
