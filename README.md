# Smart Business Manager 📊

A Python-based business management and data analytics application built using Streamlit, SQLite, Pandas and Plotly.

## 🚀 Project Overview

Smart Business Manager helps small businesses monitor sales, manage inventory, track customers and expenses, and understand their financial performance through an interactive dashboard.

The application transforms business records into meaningful insights to support better decision-making.

## 📸 Application Preview

### Main Dashboard
![Dashboard](assets/Dashboard.png)

### Dashboard Analytics
![Dashboard Analytics](assets/Dashboard1.png)

### Sales Analytics
![Sales Analytics](assets/plot-image.png)

### Business Analytics
![Business Analytics](assets/plot-image%20(1).png)

## ✨ Key Features

### 📊 Business Dashboard
- Total revenue, orders and units sold.
- Interactive sales performance charts.
- Date-based sales filtering.
- Business performance summary.
- Estimated net profit and profit margin.

### 📦 Inventory Management
- Add and update products.
- Manage stock quantities.
- Automatic stock deduction after sales.
- Low-stock alerts.
- Inventory performance analysis.

### 💳 Sales Management
- Record new sales.
- Maintain sales history.
- Track customer details.
- Export sales reports.

### 👥 Customer Analytics
- Customer purchase analysis.
- Top customer identification.
- New vs. repeat customer analysis.
- Customer segmentation.
- Customer retention analysis.

### 📈 Advanced Business Analytics
- Sales forecasting using linear regression.
- Monthly sales trend analysis.
- Product profitability analysis.
- Sales performance analysis.

### 💰 Expense Management
- Record and manage business expenses.
- Categorise operating expenses.
- Analyse estimated net profit.

## 🛠️ Technologies Used

- Python
- Streamlit
- SQLite
- Pandas
- NumPy
- Plotly
- OpenPyXL

## 📁 Project Structure

```text
smart-business-manager/
│
├── app.py
├── database.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── pages/
│   ├── 7_Sales_Forecasting.py
│   ├── 8_Sales_Performance.py
│   ├── 9_Customer_Segmentation.py
│   └── 10_Customer_Retention.py
│
├── assets/
└── data/
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/AKANKSHASUBHASHPAWAR/smart-business-manager.git
```

### 2. Open the project folder

```bash
cd smart-business-manager
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the environment

Windows:

```bash
venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the application

```bash
streamlit run app.py
```

## 📊 Business Insights

The application provides insights into:
- Revenue and order performance.
- Best-selling products.
- Customer purchasing behaviour.
- Inventory availability.
- Estimated business profitability.

**Note:** Profitability calculations use current product cost prices for historical sales. Therefore, financial results are estimates rather than audited accounting figures.

## 🎯 Project Objective

The objective of this project is to apply Python, SQL, data analysis and data visualization skills to develop a practical business analytics solution.

---

**Developed by Akanksha Pawar**

Aspiring Data Analyst | Python | SQL | Excel | Power BI
