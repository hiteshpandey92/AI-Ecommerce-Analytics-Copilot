
import pandas as pd
import re


# Standard business fields and their possible alternative names
COLUMN_ALIASES = {
    "Order_ID": [
        "order_id", "orderid", "transaction_id",
        "transaction_no", "invoice_id", "order_number"
    ],
    "Order_Date": [
        "order_date", "date", "transaction_date",
        "purchase_date", "invoice_date"
    ],
    "Product": [
        "product", "product_name", "item",
        "item_name", "product_title"
    ],
    "Category": [
        "category", "product_category",
        "item_category", "product_type"
    ],
    "Units": [
        "units", "quantity", "qty",
        "units_sold", "item_quantity"
    ],
    "Price": [
        "price", "selling_price", "unit_price",
        "product_price", "amount_per_unit"
    ],
    "City": [
        "city", "location", "customer_city",
        "delivery_city", "region"
    ],
    "Payment_Status": [
        "payment_status", "order_status",
        "status", "transaction_status"
    ],
    "Customer_ID": [
        "customer_id", "customerid",
        "client_id", "buyer_id"
    ]
}


def normalize_column_name(name):
    """Convert a column name into a comparable format."""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def get_data_profile(df):
    """Create a simple profile of an uploaded dataset."""

    profile = {
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "columns": [],
        "duplicate_rows": int(df.duplicated().sum()),
        "total_missing_values": int(df.isna().sum().sum())
    }

    for column in df.columns:
        profile["columns"].append({
            "name": str(column),
            "data_type": str(df[column].dtype),
            "missing_values": int(df[column].isna().sum()),
            "unique_values": int(df[column].nunique()),
            "example_values": (
                df[column].dropna().head(3).astype(str).tolist()
            )
        })

    return profile


def suggest_column_mapping(df):
    """
    Suggest mappings between uploaded column names
    and standard e-commerce column names.
    """

    suggestions = {}

    uploaded_columns = {
        normalize_column_name(column): column
        for column in df.columns
    }

    for standard_name, aliases in COLUMN_ALIASES.items():

        possible_names = [standard_name] + aliases

        matched_column = None

        for possible_name in possible_names:

            normalized = normalize_column_name(possible_name)

            if normalized in uploaded_columns:
                matched_column = uploaded_columns[normalized]
                break

        suggestions[standard_name] = matched_column

    return suggestions


def apply_column_mapping(df, mapping):
    """
    Rename uploaded columns using user-confirmed mappings.

    mapping format:
    {
        "Price": "Selling_Price",
        "Units": "Quantity"
    }
    """

    cleaned_df = df.copy()

    rename_dictionary = {}

    for standard_name, uploaded_name in mapping.items():

        if uploaded_name is None:
            continue

        if uploaded_name in cleaned_df.columns:
            rename_dictionary[uploaded_name] = standard_name

    # Prevent two source columns from being mapped to one field
    if len(set(rename_dictionary.values())) != len(rename_dictionary):
        raise ValueError(
            "Two uploaded columns cannot be mapped to the same field."
        )

    cleaned_df = cleaned_df.rename(columns=rename_dictionary)

    return cleaned_df


def clean_ecommerce_data(df):

    cleaned_df = df.copy()

    report = {}

    # Clean column names
    cleaned_df.columns = cleaned_df.columns.astype(str).str.strip()

    # Remove exact duplicate rows
    original_rows = len(cleaned_df)

    cleaned_df = cleaned_df.drop_duplicates()

    report["Duplicate Rows Removed"] = (
        original_rows - len(cleaned_df)
    )

    # Remove extra spaces from text values
    text_columns = cleaned_df.select_dtypes(
        include=["object", "string"]
    ).columns

    for column in text_columns:
        cleaned_df[column] = (
            cleaned_df[column]
            .astype("string")
            .str.strip()
        )

    # Detect missing values
    missing_values = cleaned_df.isnull().sum()

    report["Missing Values"] = {
        column: int(value)
        for column, value in missing_values.items()
        if value > 0
    }

    # Detect duplicate order IDs
    if "Order_ID" in cleaned_df.columns:
        report["Duplicate Order IDs"] = int(
            cleaned_df["Order_ID"].duplicated().sum()
        )

    # Convert numeric columns
    for column in ["Units", "Price"]:
        if column in cleaned_df.columns:
            cleaned_df[column] = pd.to_numeric(
                cleaned_df[column],
                errors="coerce"
            )

    # Detect negative quantities
    if "Units" in cleaned_df.columns:
        report["Negative Quantities"] = int(
            (cleaned_df["Units"] < 0).sum()
        )

    # Detect negative prices
    if "Price" in cleaned_df.columns:
        report["Negative Prices"] = int(
            (cleaned_df["Price"] < 0).sum()
        )

    # Standardize payment status
    if "Payment_Status" in cleaned_df.columns:
        cleaned_df["Payment_Status"] = (
            cleaned_df["Payment_Status"].str.title()
        )

    return cleaned_df, report
