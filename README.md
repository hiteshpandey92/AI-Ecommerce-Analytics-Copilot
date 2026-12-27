# AI E-commerce Analytics Copilot

An interactive AI-powered e-commerce analytics dashboard built using Python, SQL, Streamlit, and Google Gemini AI.

The project transforms raw e-commerce data into meaningful business insights through interactive dashboards, customer analytics, SQL analysis, and AI-powered business recommendations.

## Dashboard Preview

![AI E-commerce Analytics Copilot Dashboard](Screenshot%202026-12-26%20013719.png)

## Project Overview

The AI E-commerce Analytics Copilot helps businesses understand their sales performance, customer behavior, product performance, and revenue trends.

It combines traditional data analytics with Generative AI to make business data easier to explore and understand.

## Key Features

- **Data Upload:** Upload CSV and Excel datasets.
- **Data Cleaning:** Clean and validate e-commerce data.
- **Interactive Dashboard:** Monitor important business KPIs.
- **Sales Analytics:** Analyze revenue, orders, and average order value.
- **Customer Analytics:** Analyze customer behavior and segments.
- **Product Analytics:** Identify top-performing and low-performing products.
- **City Analytics:** Compare sales performance across cities.
- **SQL Analysis:** Execute read-only SQL queries on business data.
- **SQL Chart Builder:** Create interactive charts from SQL query results.
- **Automatic Business Insights:** Generate key observations and recommendations from chart data.
- **AI Business Assistant:** Ask business questions using Google Gemini AI.
- **Data Quality Report:** Identify potential data quality issues.
- **PDF Reports:** Generate downloadable business reports.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data analysis and application logic |
| Streamlit | Interactive web dashboard |
| Pandas | Data cleaning and manipulation |
| Plotly | Interactive data visualizations |
| SQLite | Database and SQL analysis |
| SQL | Business data querying |
| Google Gemini AI | AI-powered business insights |
| ReportLab | PDF report generation |
| OpenPyXL | Excel file support |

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
├── Screenshot 2026-12-26 013719.png
├── Screenshot 2026-12-26 013919.png
├── Screenshot 2026-12-26 014126.png
├── sample_sales.csv
└── ecommerce_sample_10000_rows.csv
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/hiteshpandey92/AI-Ecommerce-Analytics-Copilot.git
```

### 2. Navigate to the project folder

```bash
cd AI-Ecommerce-Analytics-Copilot
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the virtual environment

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Google Gemini API

Create a `.env` file in the project folder and add your Gemini API key:

```text
GEMINI_API_KEY=your_api_key_here
```

**Security:** Never upload your actual API key or `.env` file to GitHub.

### 7. Run the application

```bash
streamlit run app.py
```

The dashboard will open in your web browser.

## Business Value

This project demonstrates how data analytics and AI can help e-commerce businesses:

- Monitor sales and revenue performance.
- Identify high-performing products.
- Understand customer purchasing behavior.
- Compare business performance across cities.
- Discover trends using SQL queries.
- Generate actionable business insights.
- Create analytical reports for decision-making.

## Skills Demonstrated

- Python Programming
- Data Cleaning and Data Manipulation
- SQL Queries and Data Analysis
- Exploratory Data Analysis (EDA)
- KPI Analysis
- Customer Segmentation
- Data Visualization
- Dashboard Development
- Generative AI Integration
- Business Problem Solving

## Future Improvements

- User registration and login.
- Admin and employee roles.
- Company-wise data management.
- Controlled data editing.
- Audit logs and user activity tracking.
- Cloud deployment.

## Author

**Aspiring Data Analyst**

GitHub: https://github.com/hiteshpandey92

**Technologies:** Python | SQL | Excel | Power BI | Streamlit | Pandas | Plotly | Generative AI