
import pandas as pd
import re
from difflib import get_close_matches


def answer_business_question(df, question):

    if df.empty:
        return "No sales data is available."

    required = [
        "Product", "Category", "City",
        "Units", "Price", "Payment_Status"
    ]

    missing = [col for col in required if col not in df.columns]

    if missing:
        return f"Missing columns: {missing}"

    question = str(question).lower().strip()

    if not question:
        return "Please enter a question."

    data = df.copy()

    data["Units"] = pd.to_numeric(data["Units"], errors="coerce")
    data["Price"] = pd.to_numeric(data["Price"], errors="coerce")

    data = data.dropna(subset=required).copy()

    data = data[
        (data["Units"] > 0) & (data["Price"] >= 0)
    ].copy()

    data["Revenue"] = data["Units"] * data["Price"]

    for column in ["Product", "Category", "City"]:
        data[column] = data[column].astype(str).str.strip()

    data["Payment_Status"] = (
        data["Payment_Status"].astype(str).str.strip().str.lower()
    )

    completed = data[data["Payment_Status"] == "completed"].copy()
    cancelled = data[data["Payment_Status"] == "cancelled"].copy()

    total_orders = len(data)
    completed_orders = len(completed)
    cancelled_orders = len(cancelled)

    total_revenue = completed["Revenue"].sum()

    average_order_value = (
        total_revenue / completed_orders
        if completed_orders else 0
    )

    cancellation_rate = (
        cancelled_orders / total_orders * 100
        if total_orders else 0
    )

    def money(value):
        return f"₹{value:,.2f}"

    # Find exact city names first, then try spelling corrections.
    cities = data["City"].unique().tolist()
    matched_city = None

    for city in sorted(cities, key=len, reverse=True):
        if str(city).lower() in question:
            matched_city = city
            break

    if matched_city is None:
        words = re.findall(r"[a-z]+", question)

        for word in words:
            matches = get_close_matches(
                word,
                [str(city).lower() for city in cities],
                n=1,
                cutoff=0.75
            )

            if matches:
                matched_city = next(
                    city for city in cities
                    if str(city).lower() == matches[0]
                )
                break

    # Find exact product and category names.
    def find_value(column):
        values = data[column].unique().tolist()

        for value in sorted(values, key=len, reverse=True):
            if str(value).lower() in question:
                return value

        return None

    matched_product = find_value("Product")
    matched_category = find_value("Category")

    highest_words = ["highest", "best", "top", "most", "maximum"]
    lowest_words = ["lowest", "worst", "least", "minimum"]

    revenue_words = ["revenue", "sales", "sold", "performance"]

    improvement_words = [
        "increase", "improve", "grow", "boost",
        "how can", "what should", "suggest",
        "recommend", "more revenue", "more sales"
    ]

    # STEP 1: City-specific business improvement.
    if matched_city and any(
        word in question for word in improvement_words
    ):

        city_data = completed[
            completed["City"].str.lower() == matched_city.lower()
        ]

        if city_data.empty:
            return f"No completed orders were found in {matched_city}."

        city_revenue = city_data["Revenue"].sum()
        city_orders = len(city_data)

        city_products = (
            city_data.groupby("Product")["Revenue"]
            .sum()
            .sort_values(ascending=False)
        )

        all_city_sales = (
            completed.groupby("City")["Revenue"]
            .sum()
            .sort_values(ascending=False)
        )

        response = [
            f"BUSINESS IMPROVEMENT PLAN FOR {matched_city.upper()}",
            "",
            f"Revenue: {money(city_revenue)}",
            f"Completed orders: {city_orders}",
            f"Average revenue per order: {money(city_revenue / city_orders)}",
            "",
            "RECOMMENDED ACTIONS:"
        ]

        response.append(
            f"1. Study the performance of {city_products.index[0]}, "
            f"which generated {money(city_products.iloc[0])}."
        )

        if len(city_products) > 1:
            response.append(
                f"2. Review {city_products.index[-1]}, "
                f"which generated {money(city_products.iloc[-1])}."
            )

        response.extend([
            "3. Test targeted offers and local marketing campaigns.",
            "4. Try product bundles and cross-selling.",
            "5. Monitor completed orders and cancellations.",
            "",
            "Note: These are suggestions based on observed sales data."
        ])

        return "\n".join(response)

    # STEP 2: City-specific product ranking.
    if matched_city and "product" in question and any(
        word in question for word in highest_words + lowest_words
    ):

        city_data = completed[
            completed["City"].str.lower() == matched_city.lower()
        ]

        if city_data.empty:
            return f"No completed sales were found in {matched_city}."

        result = (
            city_data.groupby("Product")["Revenue"]
            .sum()
            .sort_values(ascending=False)
        )

        if any(word in question for word in lowest_words):
            return (
                f"In {matched_city}, the lowest revenue-generating "
                f"product is {result.index[-1]}, with "
                f"{money(result.iloc[-1])} from completed orders."
            )

        return (
            f"In {matched_city}, the highest revenue-generating "
            f"product is {result.index[0]}, with "
            f"{money(result.iloc[0])} from completed orders."
        )

    # STEP 3: Specific product, city or category revenue.
    # This comes BEFORE total revenue so specific questions are not
    # mistaken for overall revenue questions.
    if any(word in question for word in revenue_words):

        selected = completed.copy()

        if matched_city:
            selected = selected[
                selected["City"].str.lower() == matched_city.lower()
            ]

        if matched_product:
            selected = selected[
                selected["Product"].str.lower()
                == matched_product.lower()
            ]

        if matched_category:
            selected = selected[
                selected["Category"].str.lower()
                == matched_category.lower()
            ]

        if matched_product or matched_city or matched_category:
            return (
                f"Revenue from completed orders for your selection: "
                f"{money(selected['Revenue'].sum())}."
            )

    # STEP 4: Overall revenue.
    if any(word in question for word in [
        "total revenue", "overall revenue", "total sales",
        "overall sales", "how much revenue", "how much sales"
    ]):
        return f"Total revenue from completed orders: {money(total_revenue)}."

    # STEP 5: Average order value.
    if any(word in question for word in [
        "average order value", "average revenue per order",
        "average order", "average sales per order"
    ]):
        return f"Average revenue per completed order: {money(average_order_value)}."

    # STEP 6: Cancellation rate.
    if any(word in question for word in [
        "cancellation rate", "cancel rate", "percentage cancelled"
    ]):
        return f"Cancellation rate: {cancellation_rate:.2f}%."

    # STEP 7: Cancelled orders.
    if any(word in question for word in [
        "cancelled orders", "canceled orders",
        "how many cancelled", "how many canceled"
    ]):
        return f"You have {cancelled_orders} cancelled orders."

    # STEP 8: Completed orders.
    if any(word in question for word in [
        "completed orders", "successful orders",
        "how many completed"
    ]):
        return f"You have {completed_orders} completed orders."

    # STEP 9: Total orders.
    if any(word in question for word in [
        "total orders", "number of orders", "how many orders"
    ]):
        return f"Your dataset contains {total_orders} orders."

    # STEP 10: Global highest/lowest rankings.
    for keyword, column in [
        ("product", "Product"),
        ("city", "City"),
        ("category", "Category")
    ]:

        if keyword in question and any(
            word in question for word in highest_words + lowest_words
        ):

            result = (
                completed.groupby(column)["Revenue"]
                .sum()
                .sort_values(ascending=False)
            )

            if result.empty:
                return f"No completed sales data for {keyword}."

            if any(word in question for word in lowest_words):
                return (
                    f"Lowest revenue-generating {keyword}: "
                    f"{result.index[-1]}, with {money(result.iloc[-1])}."
                )

            return (
                f"Top-performing {keyword}: {result.index[0]}, "
                f"with {money(result.iloc[0])}."
            )

    return (
        "Sorry, I could not understand that question yet. "
        "Try asking about revenue, orders, cancellations, "
        "products, cities, categories or business improvement."
    )
