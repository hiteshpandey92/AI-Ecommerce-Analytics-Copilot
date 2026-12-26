# AI E-commerce Analytics Copilot

An interactive data analytics dashboard that helps businesses understand their e-commerce performance using Python, SQL, interactive visualizations, and Google Gemini AI.

## Project Overview

The AI E-commerce Analytics Copilot analyzes e-commerce data and converts raw business data into meaningful insights.

It helps users monitor sales performance, understand customer behavior, identify top-performing products, and ask business questions using AI.

## Key Features

- **Data Upload:** Upload CSV and Excel files.
- **Data Cleaning:** Clean and validate e-commerce datasets.
- **Interactive Dashboard:** Track important business KPIs.
- **Sales Analytics:** Analyze revenue, orders, and average order value.
- **Customer Analytics:** Identify repeat customers and customer segments.
- **Product Analytics:** Find top-performing products and categories.
- **City Analytics:** Compare business performance across cities.
- **SQL Analysis:** Run read-only analytical SQL queries.
- **SQL Chart Builder:** Convert SQL query results into interactive charts.
- **AI Business Assistant:** Ask business questions using Google Gemini AI.
- **Data Quality Report:** Identify data quality issues.
- **PDF Reports:** Generate downloadable business reports.

## Technology Stack

- Python
- Streamlit
- Pandas
- Plotly
- SQLite
- SQL
- Google Gemini AI

## Project Structure

```text
AI-Ecommerce-Analytics-Copilot/
│
├── app.py
├── database.py
├── data_cleaner.py
├── gemini_assistant.py
├── business_qa.py
├── list_gemini_models.py
├── test_gemini.py
├── test_sql.py
├── requirements.txt
├── .gitignore
├── README.md
├── dashboard.png
├── sample_sales.csv
└── ecommerce_sample_10000_rows.csv

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/hiteshpandey92/AI-Ecommerce-Analytics-Copilot.git
```

### 2. Open the project folder

```bash
cd AI-Ecommerce-Analytics-Copilot
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the environment

**Windows:**

```bash
.venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure your Gemini API key

Create a `.env` file in the project folder and add your API key:

```text
GEMINI_API_KEY=your_api_key_here
```

**Important:** Never upload your actual API key or `.env` file to GitHub.

### 7. Run the application

```bash
streamlit run app.py
```

## Business Value

This project demonstrates how data analytics and AI can help e-commerce businesses:

- Monitor business performance.
- Identify revenue trends.
- Understand customer purchasing behavior.
- Improve product and category decisions.
- Explore business data using SQL.
- Get faster answers to business questions.
- Generate useful analytical reports.

## Future Improvements

- Company registration and login.
- Admin and Employee roles.
- Company-wise data management.
- Controlled data editing.
- Audit logs and user activity tracking.
- Cloud deployment.

## Author

**Aspiring Data Analyst**

Skills: Python | SQL | Excel | Power BI | Data Visualization | AI Analytics
