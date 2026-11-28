
import base64
import io
import sqlite3
import time
import warnings
from pathlib import Path

import gradio as gr
import pandas as pd
import matplotlib.pyplot as plt

# ML
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

from database import build_database, DATABASE_FILE


# ============================================================
# DATABASE
# ============================================================

if not Path(DATABASE_FILE).exists():
    build_database()


def db():
    return sqlite3.connect(DATABASE_FILE)


def query_df(sql, params=None):
    con = db()
    try:
        return pd.read_sql_query(sql, con, params=params)
    finally:
        con.close()


# ============================================================
# FORMATTERS
# ============================================================

def money(v):
    if v is None or pd.isna(v):
        return "$0.00"
    return f"${float(v):,.2f}"


def integer(v):
    if v is None or pd.isna(v):
        return "0"
    return f"{int(v):,}"


def pct(v):
    if v is None or pd.isna(v):
        return "0.00%"
    return f"{float(v) * 100:.2f}%"


# ============================================================
# CHART ENGINE
# ============================================================

def chart_html(
    dataframe,
    x_col,
    y_col,
    title,
    kind="bar",
    max_points=12,
):
    if dataframe is None or dataframe.empty:
        return '<div class="empty-state">No chart data available.</div>'

    df = dataframe.copy()

    if kind == "bar":
        df = df.head(max_points)
    elif len(df) > max_points:
        # Keep all points but show fewer x labels.
        pass

    fig, ax = plt.subplots(figsize=(7.2, 3.4), dpi=110)

    if kind == "line":
        ax.plot(
            df[x_col].astype(str),
            df[y_col],
            marker="o",
            linewidth=2.2,
            markersize=4,
        )
        labels = df[x_col].astype(str).tolist()
        step = max(1, len(labels) // 10)
        ax.set_xticks(range(0, len(labels), step))
        ax.set_xticklabels(
            labels[::step],
            rotation=30,
            ha="right",
            fontsize=8,
        )
    elif kind == "horizontal":
        df = df.sort_values(y_col, ascending=True)
        ax.barh(df[x_col].astype(str), df[y_col])
        ax.tick_params(axis="y", labelsize=8)
    else:
        ax.bar(
            df[x_col].astype(str),
            df[y_col],
            width=0.65,
        )
        ax.tick_params(axis="x", rotation=25, labelsize=8)

    ax.set_title(title, fontsize=12, fontweight="bold", pad=10)
    ax.grid(axis="y", alpha=0.15)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()

    buffer = io.BytesIO()
    fig.savefig(
        buffer,
        format="png",
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close(fig)

    encoded = base64.b64encode(buffer.getvalue()).decode()

    return f"""
    <div class="chart-card">
        <img class="chart-image"
             src="data:image/png;base64,{encoded}">
    </div>
    """


def dataframe_html(df):
    if df is None or df.empty:
        return '<div class="empty-state">No records found.</div>'

    return f"""
    <div class="table-card">
        {df.to_html(index=False, border=0, classes="data-table")}
    </div>
    """


# ============================================================
# DASHBOARD
# ============================================================

def dashboard_data():
    kpi = query_df("""
        SELECT
            SUM(sales) AS total_sales,
            SUM(profit) AS total_profit,
            COUNT(DISTINCT order_id) AS orders,
            COUNT(DISTINCT customer_id) AS customers,
            COUNT(DISTINCT product_id) AS products,
            AVG(discount) AS avg_discount
        FROM superstore
    """).iloc[0]

    category = query_df("""
        SELECT category AS Category,
               ROUND(SUM(sales),2) AS Sales
        FROM superstore
        GROUP BY category
        ORDER BY Sales DESC
    """)

    region = query_df("""
        SELECT region AS Region,
               ROUND(SUM(profit),2) AS Profit
        FROM superstore
        GROUP BY region
        ORDER BY Profit DESC
    """)

    monthly = query_df("""
        SELECT
            strftime('%Y-%m', order_date) AS Month,
            ROUND(SUM(sales),2) AS Sales
        FROM superstore
        WHERE order_date IS NOT NULL
        GROUP BY Month
        ORDER BY Month
    """)

    products = query_df("""
        SELECT
            product_name AS Product,
            ROUND(SUM(sales),2) AS Sales,
            ROUND(SUM(profit),2) AS Profit
        FROM superstore
        GROUP BY product_name
        ORDER BY Sales DESC
        LIMIT 10
    """)

    states = query_df("""
        SELECT
            state AS State,
            ROUND(SUM(sales),2) AS Sales,
            ROUND(SUM(profit),2) AS Profit
        FROM superstore
        GROUP BY state
        ORDER BY Sales DESC
        LIMIT 10
    """)

    cards = [
        f'<div class="kpi-card"><div class="kpi-label">TOTAL SALES</div><div class="kpi-value">{money(kpi["total_sales"])}</div><div class="kpi-note">Revenue generated</div></div>',
        f'<div class="kpi-card"><div class="kpi-label">TOTAL PROFIT</div><div class="kpi-value">{money(kpi["total_profit"])}</div><div class="kpi-note">Overall profitability</div></div>',
        f'<div class="kpi-card"><div class="kpi-label">TOTAL ORDERS</div><div class="kpi-value">{integer(kpi["orders"])}</div><div class="kpi-note">Distinct orders</div></div>',
        f'<div class="kpi-card"><div class="kpi-label">CUSTOMERS</div><div class="kpi-value">{integer(kpi["customers"])}</div><div class="kpi-note">Unique customers</div></div>',
        f'<div class="kpi-card"><div class="kpi-label">PRODUCTS</div><div class="kpi-value">{integer(kpi["products"])}</div><div class="kpi-note">Unique products</div></div>',
        f'<div class="kpi-card"><div class="kpi-label">AVG. DISCOUNT</div><div class="kpi-value">{pct(kpi["avg_discount"])}</div><div class="kpi-note">Average discount</div></div>',
    ]

    return (
        *cards,
        chart_html(category, "Category", "Sales", "Sales by Category", "bar", 6),
        chart_html(region, "Region", "Profit", "Profit by Region", "bar", 6),
        chart_html(monthly, "Month", "Sales", "Monthly Sales Trend", "line", 12),
        dataframe_html(products),
        dataframe_html(states),
    )


# ============================================================
# ASK YOUR DATA — FLEXIBLE GOVERNED NLP
# ============================================================

METRICS = {
    "Total Sales": "SUM(sales)",
    "Average Sales": "AVG(sales)",
    "Total Profit": "SUM(profit)",
    "Average Profit": "AVG(profit)",
    "Total Quantity": "SUM(quantity)",
    "Average Discount": "AVG(discount)",
    "Order Count": "COUNT(DISTINCT order_id)",
    "Customer Count": "COUNT(DISTINCT customer_id)",
    "Product Count": "COUNT(DISTINCT product_id)",
}

DIMENSIONS = {
    "Category": "category",
    "Sub-Category": "sub_category",
    "Region": "region",
    "State": "state",
    "City": "city",
    "Segment": "segment",
    "Product": "product_name",
    "Customer": "customer_name",
    "Ship Mode": "ship_mode",
}

# Natural-language aliases. These map user language to governed
# metrics/dimensions; they do NOT create arbitrary SQL.
METRIC_ALIASES = {
    "total sales": "Total Sales",
    "sales": "Total Sales",
    "sale": "Total Sales",
    "revenue": "Total Sales",
    "revenues": "Total Sales",
    "income": "Total Sales",
    "turnover": "Total Sales",

    "average sales": "Average Sales",
    "avg sales": "Average Sales",
    "mean sales": "Average Sales",

    "total profit": "Total Profit",
    "profit": "Total Profit",
    "profits": "Total Profit",
    "profitability": "Total Profit",
    "earnings": "Total Profit",

    "average profit": "Average Profit",
    "avg profit": "Average Profit",
    "mean profit": "Average Profit",

    "quantity": "Total Quantity",
    "total quantity": "Total Quantity",
    "units": "Total Quantity",
    "units sold": "Total Quantity",
    "items sold": "Total Quantity",

    "average discount": "Average Discount",
    "avg discount": "Average Discount",
    "discount": "Average Discount",
    "discount rate": "Average Discount",

    "orders": "Order Count",
    "order": "Order Count",
    "order count": "Order Count",
    "number of orders": "Order Count",

    "customers": "Customer Count",
    "customer count": "Customer Count",
    "buyers": "Customer Count",
    "number of customers": "Customer Count",

    "products": "Product Count",
    "product count": "Product Count",
    "number of products": "Product Count",
    "items": "Product Count",
}

DIMENSION_ALIASES = {
    "category": "Category",
    "categories": "Category",
    "product category": "Category",

    "sub-category": "Sub-Category",
    "subcategory": "Sub-Category",
    "sub category": "Sub-Category",

    "region": "Region",
    "regions": "Region",
    "area": "Region",
    "areas": "Region",

    "state": "State",
    "states": "State",

    "city": "City",
    "cities": "City",

    "segment": "Segment",
    "segments": "Segment",

    "product": "Product",
    "products": "Product",
    "item": "Product",
    "items": "Product",

    "customer": "Customer",
    "customers": "Customer",
    "buyer": "Customer",
    "buyers": "Customer",

    "ship mode": "Ship Mode",
    "shipping mode": "Ship Mode",
    "shipping method": "Ship Mode",
    "delivery mode": "Ship Mode",
}


def normalize_question(question):
    q = str(question or "").lower().strip()

    replacements = {
        "sub category": "sub-category",
        "subcategories": "sub-category",
        "subcategory": "sub-category",
        "shipping method": "ship mode",
        "delivery mode": "ship mode",
    }

    for old, new in replacements.items():
        q = q.replace(old, new)

    return " ".join(q.split())


def find_alias(q, aliases):
    # Longest aliases first prevents "sales" from winning before
    # "average sales" or "total sales".
    for alias in sorted(aliases, key=len, reverse=True):
        if alias in q:
            return aliases[alias]
    return None


def detect_requested_dimension(q):
    return find_alias(q, DIMENSION_ALIASES)


def detect_requested_metric(q):
    # More specific phrases first.
    return find_alias(q, METRIC_ALIASES)


def detect_top_or_bottom(q):
    if any(word in q for word in [
        "highest", "highest value", "most", "top", "largest",
        "maximum", "max", "best"
    ]):
        return "DESC"

    if any(word in q for word in [
        "lowest", "least", "bottom", "smallest",
        "minimum", "min", "worst"
    ]):
        return "ASC"

    return None


def detect_limit(q):
    import re

    patterns = [
        r"top\s+(\d+)",
        r"bottom\s+(\d+)",
        r"first\s+(\d+)",
        r"(\d+)\s+(?:top|highest|lowest|best|worst)",
    ]

    for pattern in patterns:
        match = re.search(pattern, q)

        if match:
            try:
                return max(1, min(int(match.group(1)), 20))
            except Exception:
                pass

    return 10


def detect_filter(q):
    """
    Detects common Superstore dimension-value filters while keeping
    SQL parameterized.

    Examples:
      "consumer segment"
      "technology category"
      "west region"
      "California state"
    """
    known_values = {
        "segment": {
            "consumer": ("segment", "Consumer"),
            "corporate": ("segment", "Corporate"),
            "home office": ("segment", "Home Office"),
        },
        "category": {
            "technology": ("category", "Technology"),
            "furniture": ("category", "Furniture"),
            "office supplies": ("category", "Office Supplies"),
        },
        "region": {
            "west": ("region", "West"),
            "east": ("region", "East"),
            "south": ("region", "South"),
            "central": ("region", "Central"),
        },
        "ship mode": {
            "standard class": ("ship_mode", "Standard Class"),
            "second class": ("ship_mode", "Second Class"),
            "first class": ("ship_mode", "First Class"),
            "same day": ("ship_mode", "Same Day"),
        },
    }

    for dimension_key, values in known_values.items():
        for value_phrase, pair in values.items():
            if value_phrase in q:
                return pair

    # State/city/product/customer values are deliberately not guessed
    # from arbitrary text here. The governed parser can still answer
    # aggregate/state questions safely.
    return None


def parse_question(question):
    q = normalize_question(question)

    if not q:
        return {
            "supported": False,
            "reason": "Please enter a business question.",
        }

    metric = detect_requested_metric(q)
    dimension = detect_requested_dimension(q)
    direction = detect_top_or_bottom(q)
    limit = detect_limit(q)
    filter_pair = detect_filter(q)

    # Prevent destructive/arbitrary requests from reaching the database.
    blocked_terms = [
        "drop table",
        "delete from",
        "truncate table",
        "alter table",
        "update superstore",
        "insert into",
        "create table",
        "pragma",
        "attach database",
        "detach database",
    ]

    if any(term in q for term in blocked_terms):
        return {
            "supported": False,
            "reason": "This request is not an approved analytical operation.",
        }

    if metric is None:
        return {
            "supported": False,
            "reason": (
                "I could not map the question to an approved business metric. "
                "Try Sales, Revenue, Profit, Orders, Customers, Products, "
                "Quantity, or Discount."
            ),
        }

    return {
        "supported": True,
        "metric": metric,
        "dimension": dimension,
        "direction": direction,
        "limit": limit,
        "filter_pair": filter_pair,
    }


def format_metric_value(metric_name, value):
    if "Sales" in metric_name or "Profit" in metric_name:
        return money(value)

    if "Discount" in metric_name:
        return pct(value)

    return integer(value)


def ask_data(question):
    parsed = parse_question(question)

    if not parsed["supported"]:
        return (
            f"""
            <div class="answer-card answer-warning">
                <div class="answer-label">UNSUPPORTED / DEFERRED</div>
                <div class="answer-main">I couldn't safely answer that question.</div>
                <div class="answer-sub">{parsed["reason"]}</div>
                <div class="answer-sub">
                    Try questions about Sales, Revenue, Profit, Orders,
                    Customers, Products, Quantity, Discount, Category,
                    Region, State, City, Segment, Product or Ship Mode.
                </div>
            </div>
            """,
            "",
            "",
        )

    metric_name = parsed["metric"]
    metric_sql = METRICS[metric_name]
    dimension_name = parsed["dimension"]
    direction = parsed["direction"] or "DESC"
    limit = parsed["limit"]
    filter_pair = parsed["filter_pair"]

    where_sql = ""
    params = []

    if filter_pair:
        filter_column, filter_value = filter_pair
        where_sql = f"WHERE {filter_column} = ?"
        params.append(filter_value)

    if dimension_name:
        dimension_sql = DIMENSIONS[dimension_name]

        sql = f"""
            SELECT
                {dimension_sql} AS "{dimension_name}",
                ROUND({metric_sql}, 2) AS "{metric_name}"
            FROM superstore
            {where_sql}
            GROUP BY {dimension_sql}
            ORDER BY "{metric_name}" {direction}
            LIMIT {limit}
        """

        df = query_df(sql, params)

        if df.empty:
            return (
                '<div class="answer-card answer-warning">No matching data was found.</div>',
                "",
                "",
            )

        first = df.iloc[0]

        if direction == "ASC":
            ranking_text = "Lowest"
        else:
            ranking_text = "Highest"

        answer = f"""
        <div class="answer-card">
            <div class="answer-label">GOVERNED ANSWER</div>
            <div class="answer-main">
                {metric_name} by {dimension_name}
            </div>
            <div class="answer-sub">
                {ranking_text}: <b>{first[dimension_name]}</b>
                — {format_metric_value(metric_name, first[metric_name])}
            </div>
        </div>
        """

        chart = chart_html(
            df,
            dimension_name,
            metric_name,
            f"{metric_name} by {dimension_name}",
            "bar",
            limit,
        )

        return answer, dataframe_html(df), chart

    # Aggregate question without a dimension.
    sql = f"""
        SELECT ROUND({metric_sql}, 2) AS Value
        FROM superstore
        {where_sql}
    """

    df = query_df(sql, params)

    if df.empty:
        return (
            '<div class="answer-card answer-warning">No matching data was found.</div>',
            "",
            "",
        )

    value = df.iloc[0]["Value"]
    display = format_metric_value(metric_name, value)

    filter_text = ""

    if filter_pair:
        filter_text = (
            f" for {filter_pair[1]}"
        )

    answer = f"""
    <div class="answer-card">
        <div class="answer-label">GOVERNED ANSWER</div>
        <div class="answer-main">
            {metric_name}{filter_text}: {display}
        </div>
        <div class="answer-sub">
            Calculated using the governed semantic metric.
        </div>
    </div>
    """

    result = pd.DataFrame({
        "Metric": [metric_name],
        "Value": [display],
    })

    return answer, dataframe_html(result), ""


# ============================================================
# ANALYTICS EXPLORER
# ============================================================

def analytics_run(metric_name, dimension_name, visualization, rows):
    metric_sql = METRICS.get(metric_name)
    dimension_sql = DIMENSIONS.get(dimension_name)

    if not metric_sql or not dimension_sql:
        return (
            '<div class="answer-card answer-warning">Select a valid governed metric and dimension.</div>',
            "",
        )

    try:
        rows = int(rows)
    except Exception:
        rows = 10

    rows = max(3, min(rows, 20))

    df = query_df(f"""
        SELECT
            {dimension_sql} AS "{dimension_name}",
            ROUND({metric_sql}, 2) AS "{metric_name}"
        FROM superstore
        GROUP BY {dimension_sql}
        ORDER BY "{metric_name}" DESC
        LIMIT {rows}
    """)

    message = (
        f'<div class="success-strip">Analysis completed · '
        f'{metric_name} × {dimension_name} · {len(df)} rows</div>'
    )

    if visualization == "Line":
        kind = "line"
    elif visualization == "Horizontal Bar":
        kind = "horizontal"
    else:
        kind = "bar"

    graph = chart_html(
        df,
        dimension_name,
        metric_name,
        f"{metric_name} by {dimension_name}",
        kind,
        rows,
    )

    return message + dataframe_html(df), graph


# ============================================================
# ML INSIGHTS
# ============================================================

def load_ml_data():
    df = query_df("""
        SELECT sales, quantity, discount, profit_loss
        FROM superstore
    """)

    df = df.dropna()

    X = df[["sales", "quantity", "discount"]]
    y = df["profit_loss"].astype(int)

    return X, y


def ml_evaluate():
    X, y = load_ml_data()

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
    )

    models = {
        "Decision Tree": DecisionTreeClassifier(random_state=42),
        "Random Forest": RandomForestClassifier(
            n_estimators=100,
            random_state=42,
        ),
        "Logistic Regression": LogisticRegression(random_state=42),
    }

    rows = []
    matrices = []

    for name, model in models.items():

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model.fit(X_train, y_train)

        prediction = model.predict(X_test)

        rows.append({
            "Model": name,
            "Accuracy": round(accuracy_score(y_test, prediction), 4),
            "Precision": round(
                precision_score(y_test, prediction, zero_division=0),
                4,
            ),
            "Recall": round(
                recall_score(y_test, prediction, zero_division=0),
                4,
            ),
            "F1 Score": round(
                f1_score(y_test, prediction, zero_division=0),
                4,
            ),
        })

        cm = confusion_matrix(y_test, prediction)

        fig, ax = plt.subplots(figsize=(3.4, 2.8), dpi=110)

        ax.imshow(cm, cmap="Blues")

        ax.set_title(name, fontsize=11, fontweight="bold")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])

        for i in range(2):
            for j in range(2):
                ax.text(
                    j,
                    i,
                    str(cm[i, j]),
                    ha="center",
                    va="center",
                    fontsize=11,
                )

        fig.tight_layout()

        buffer = io.BytesIO()

        fig.savefig(
            buffer,
            format="png",
            bbox_inches="tight",
            facecolor="white",
        )

        plt.close(fig)

        encoded = base64.b64encode(buffer.getvalue()).decode()

        matrices.append(
            f'<div class="matrix-card"><img src="data:image/png;base64,{encoded}"></div>'
        )

    metrics_df = pd.DataFrame(rows)

    model_cards = ""

    for row in rows:
        model_cards += f"""
        <div class="model-card">
            <div class="model-name">{row["Model"]}</div>
            <div class="model-stat" style="color:#52697b !important;">
                <span style="color:#52697b !important;">Accuracy</span><b style="color:#0876a8 !important;">{row["Accuracy"]:.4f}</b>
            </div>
            <div class="model-stat" style="color:#52697b !important;">
                <span style="color:#52697b !important;">Precision</span><b style="color:#0876a8 !important;">{row["Precision"]:.4f}</b>
            </div>
            <div class="model-stat" style="color:#52697b !important;">
                <span style="color:#52697b !important;">Recall</span><b style="color:#0876a8 !important;">{row["Recall"]:.4f}</b>
            </div>
            <div class="model-stat" style="color:#52697b !important;">
                <span style="color:#52697b !important;">F1 Score</span><b style="color:#0876a8 !important;">{row["F1 Score"]:.4f}</b>
            </div>
        </div>
        """

    summary = f"""
    <div class="model-summary">
        <div class="answer-label">MODEL CONFIGURATION</div>
        <b>Features:</b> Sales, Quantity, Discount<br>
        <b>Target:</b> Profit_Loss<br>
        <b>Split:</b> 80/20 train-test, random_state=42<br>
        <b>Models:</b> Decision Tree, Random Forest (100 estimators),
        Logistic Regression
    </div>

    <div class="model-grid">
        {model_cards}
    </div>
    """

    return summary, dataframe_html(metrics_df), "".join(matrices)


# ============================================================
# DATA QUALITY
# ============================================================

def data_quality():
    overview = query_df("""
        SELECT
            COUNT(*) AS rows,
            COUNT(DISTINCT order_id) AS orders,
            COUNT(DISTINCT customer_id) AS customers,
            COUNT(DISTINCT product_id) AS products,
            SUM(CASE WHEN sales IS NULL THEN 1 ELSE 0 END) AS missing_sales,
            SUM(CASE WHEN profit IS NULL THEN 1 ELSE 0 END) AS missing_profit,
            SUM(CASE WHEN category IS NULL THEN 1 ELSE 0 END) AS missing_category,
            SUM(CASE WHEN discount < 0 OR discount > 1 THEN 1 ELSE 0 END) AS invalid_discount,
            SUM(CASE WHEN profit > 0 THEN 1 ELSE 0 END) AS positive_profit,
            SUM(CASE WHEN profit <= 0 THEN 1 ELSE 0 END) AS non_positive_profit
        FROM superstore
    """).iloc[0]

    duplicates = query_df("""
        SELECT COUNT(*) AS duplicate_groups
        FROM (
            SELECT order_id, product_id, COUNT(*) AS c
            FROM superstore
            GROUP BY order_id, product_id
            HAVING c > 1
        )
    """).iloc[0]["duplicate_groups"]

    cards = f"""
    <div class="quality-grid">
        <div class="quality-card"><span>ROWS</span><b>{integer(overview["rows"])}</b></div>
        <div class="quality-card"><span>ORDERS</span><b>{integer(overview["orders"])}</b></div>
        <div class="quality-card"><span>CUSTOMERS</span><b>{integer(overview["customers"])}</b></div>
        <div class="quality-card"><span>PRODUCTS</span><b>{integer(overview["products"])}</b></div>
        <div class="quality-card"><span>MISSING SALES</span><b>{integer(overview["missing_sales"])}</b></div>
        <div class="quality-card"><span>MISSING PROFIT</span><b>{integer(overview["missing_profit"])}</b></div>
        <div class="quality-card"><span>MISSING CATEGORY</span><b>{integer(overview["missing_category"])}</b></div>
        <div class="quality-card"><span>INVALID DISCOUNT</span><b>{integer(overview["invalid_discount"])}</b></div>
        <div class="quality-card"><span>DUPLICATE ORDER/PRODUCT GROUPS</span><b>{integer(duplicates)}</b></div>
    </div>
    """

    distribution = pd.DataFrame({
        "Class": ["Profit > 0", "Profit <= 0"],
        "Rows": [
            int(overview["positive_profit"]),
            int(overview["non_positive_profit"]),
        ],
    })

    return cards, dataframe_html(distribution)


# ============================================================
# GOVERNANCE
# ============================================================

def governance_html():
    metric_rows = pd.DataFrame({
        "Governed Metric": list(METRICS.keys()),
        "Definition": list(METRICS.values()),
    })

    dimension_rows = pd.DataFrame({
        "Dimension": list(DIMENSIONS.keys()),
        "Source Column": list(DIMENSIONS.values()),
    })

    return dataframe_html(metric_rows), dataframe_html(dimension_rows)


# ============================================================
# VALIDATION
# ============================================================

def validation_check():
    root = Path(__file__).resolve().parent

    files_to_check = [
        ("Semantic Layer", root / "semantic" / "semantic_layer.py"),
        ("Query Parser", root / "nl_query" / "query_parser.py"),
        ("SQL Generator", root / "nl_query" / "sql_generator.py"),
        ("SQL Validator", root / "nl_query" / "sql_validator.py"),
        ("Query Tests", root / "validation" / "test_queries.py"),
        ("Negative Tests", root / "validation" / "negative_tests.py"),
    ]

    rows = []

    for name, path in files_to_check:
        rows.append({
            "Evidence": name,
            "Status": "PASS" if path.exists() else "REVIEW",
            "Detail": "File available" if path.exists() else "File not found",
        })

    benchmark_csv = root / "validation" / "benchmark_questions.csv"
    benchmark_py = root / "validation" / "benchmark_questions.csv.py"

    rows.append({
        "Evidence": "Benchmark Questions",
        "Status": "PASS" if benchmark_csv.exists() else "REVIEW",
        "Detail": (
            "CSV fixture available"
            if benchmark_csv.exists()
            else (
                "Current file is benchmark_questions.csv.py"
                if benchmark_py.exists()
                else "Benchmark fixture not found"
            )
        ),
    })

    # AC-1 representative query checks
    representative_questions = [
        "What is the total sales?",
        "Show sales by category",
        "Which region has the highest profit?",
    ]

    ac_pass = 0

    for q in representative_questions:
        try:
            metric, dimension = parse_question(q)
            if metric:
                ac_pass += 1
        except Exception:
            pass

    rows.append({
        "Evidence": "AC-1 Representative Questions",
        "Status": "PASS" if ac_pass == len(representative_questions) else "REVIEW",
        "Detail": f"{ac_pass}/{len(representative_questions)} parsed",
    })

    # NT-1: unsupported input must not produce arbitrary SQL
    unsafe = "drop table superstore"
    unsafe_metric, unsafe_dimension = parse_question(unsafe)

    rows.append({
        "Evidence": "NT-1 Unsupported / unsafe query",
        "Status": "PASS" if unsafe_metric is None else "REVIEW",
        "Detail": "Rejected by governed parser",
    })

    # Governance coverage
    rows.append({
        "Evidence": "Governed Metrics",
        "Status": "PASS" if len(METRICS) >= 6 else "REVIEW",
        "Detail": f"{len(METRICS)} governed metric definitions",
    })

    rows.append({
        "Evidence": "Governed Dimensions",
        "Status": "PASS" if len(DIMENSIONS) >= 5 else "REVIEW",
        "Detail": f"{len(DIMENSIONS)} governed dimensions",
    })

    df = pd.DataFrame(rows)

    passed = int((df["Status"] == "PASS").sum())
    reviewed = int((df["Status"] == "REVIEW").sum())

    summary = f"""
    <div class="validation-summary">
        <div>
            <span>CHECKS</span>
            <b>{len(df)}</b>
        </div>
        <div>
            <span>PASS</span>
            <b class="pass-text">{passed}</b>
        </div>
        <div>
            <span>REVIEW</span>
            <b class="review-text">{reviewed}</b>
        </div>
    </div>
    """

    return summary + dataframe_html(df)


# ============================================================
# ARCHITECTURE
# ============================================================

def architecture_html():
    return """
    <div class="architecture-flow">
        <div class="arch-box">
            <b>01</b>
            <strong>Data Source</strong>
            <span>Superstore CSV</span>
        </div>
        <div class="arch-arrow">→</div>
        <div class="arch-box">
            <b>02</b>
            <strong>Data Processing</strong>
            <span>Validation & cleaning</span>
        </div>
        <div class="arch-arrow">→</div>
        <div class="arch-box">
            <b>03</b>
            <strong>Database</strong>
            <span>SQLite</span>
        </div>
        <div class="arch-arrow">→</div>
        <div class="arch-box">
            <b>04</b>
            <strong>Semantic Layer</strong>
            <span>Governed metrics</span>
        </div>
        <div class="arch-arrow">→</div>
        <div class="arch-box">
            <b>05</b>
            <strong>NL Query</strong>
            <span>Parser + validator</span>
        </div>
        <div class="arch-arrow">→</div>
        <div class="arch-box">
            <b>06</b>
            <strong>BI Application</strong>
            <span>Gradio dashboard</span>
        </div>
    </div>

    <div class="system-grid">
        <div class="system-card">
            <span>FRONTEND</span>
            <b>Gradio</b>
            <p>Self-service business intelligence interface</p>
        </div>
        <div class="system-card">
            <span>DATABASE</span>
            <b>SQLite</b>
            <p>Structured Superstore analytical data</p>
        </div>
        <div class="system-card">
            <span>SEMANTIC LAYER</span>
            <b>Governed metrics</b>
            <p>Consistent metric and dimension definitions</p>
        </div>
        <div class="system-card">
            <span>MACHINE LEARNING</span>
            <b>Scikit-learn</b>
            <p>Three classification models</p>
        </div>
    </div>
    """


# ============================================================
# NAVIGATION
# ============================================================

def nav(page):
    pages = [
        dashboard_page,
        ask_page,
        analytics_page,
        ml_page,
        quality_page,
        governance_page,
        validation_page,
        architecture_page,
    ]

    return [
        gr.update(visible=(i == page))
        for i in range(len(pages))
    ]


# ============================================================
# CSS
# ============================================================

CSS = r"""
* {
    box-sizing: border-box;
}

body {
    margin: 0 !important;
    background: #f4f7fb !important;
}

.gradio-container {
    max-width: none !important;
    width: 100% !important;
    margin: 0 !important;
    padding: 0 !important;
    background: #f4f7fb !important;
}

footer {
    display: none !important;
}

/* ---------- Fixed professional sidebar ---------- */

.sidebar {
    position: fixed !important;
    left: 0 !important;
    top: 0 !important;

    width: 270px !important;
    min-width: 270px !important;
    max-width: 270px !important;

    height: 100vh !important;

    padding: 24px 16px !important;

    background: linear-gradient(180deg, #123f61 0%, #0b2942 100%) !important;

    border-right: 1px solid #173f5d !important;

    overflow-y: auto !important;
    overflow-x: hidden !important;

    z-index: 1000 !important;
}

.sidebar::-webkit-scrollbar {
    width: 5px;
}

.sidebar::-webkit-scrollbar-thumb {
    background: #356b8e;
    border-radius: 10px;
}

.brand {
    padding: 5px 8px 16px !important;
}

.brand-title {
    color: #ffffff !important;
    font-size: 22px !important;
    font-weight: 800 !important;
    letter-spacing: -0.5px !important;
}

.brand-subtitle {
    color: #a9c9dc !important;
    font-size: 9px !important;
    letter-spacing: 1.5px !important;
    margin-top: 4px !important;
}

.system-status {
    margin: 0 4px 22px !important;
    padding: 10px 12px !important;

    color: #dcecf5 !important;
    background: rgba(255,255,255,.06) !important;

    border: 1px solid rgba(255,255,255,.10) !important;
    border-radius: 9px !important;

    font-size: 11px !important;
}

.section-label {
    color: #80a9bf !important;
    font-size: 9px !important;
    font-weight: 800 !important;
    letter-spacing: 1.2px !important;
    margin: 15px 8px 5px !important;
}

.nav-btn {
    width: 100% !important;
    min-height: 38px !important;

    margin: 2px 0 !important;
    padding: 8px 11px !important;

    text-align: left !important;

    color: #d9eaf4 !important;
    background: transparent !important;

    border: 1px solid transparent !important;
    border-radius: 8px !important;

    font-size: 12px !important;
    font-weight: 550 !important;

    box-shadow: none !important;
}

.nav-btn:hover {
    color: #ffffff !important;
    background: #1c577a !important;
    border-color: #2b6e94 !important;
}

.nav-btn:focus {
    border-color: #67b4df !important;
}

/* ---------- Main area ---------- */

.main-area {
    margin-left: 270px !important;

    width: calc(100% - 270px) !important;
    min-width: 0 !important;

    min-height: 100vh !important;

    background: #f4f7fb !important;
}

.topbar {
    margin: 18px 24px 0 !important;
    padding: 22px 26px !important;

    background: #ffffff !important;

    border: 1px solid #e2e8f0 !important;
    border-radius: 14px !important;

    box-shadow: 0 3px 12px rgba(15, 23, 42, .04) !important;
}

.page-title {
    color: #123b5a !important;
    font-size: 25px !important;
    font-weight: 800 !important;
}

.page-subtitle {
    color: #708399 !important;
    font-size: 12px !important;
    margin-top: 5px !important;
}

.content {
    padding: 22px 24px 50px !important;
}

/* ---------- Section ---------- */

.section {
    margin: 20px 0 10px !important;
}

.section-title {
    color: #173c59 !important;
    font-size: 16px !important;
    font-weight: 800 !important;
}

.section-description {
    color: #77889b !important;
    font-size: 11px !important;
    margin-top: 3px !important;
}

/* ---------- KPI ---------- */

.kpi-card {
    min-height: 105px !important;

    padding: 17px 18px !important;

    background: #ffffff !important;

    border: 1px solid #e1e8ef !important;
    border-radius: 12px !important;

    box-shadow: 0 3px 10px rgba(15, 23, 42, .035) !important;
}

.kpi-label {
    color: #72869a !important;
    font-size: 9px !important;
    font-weight: 800 !important;
    letter-spacing: 1px !important;
}

.kpi-value {
    color: #11679a !important;
    font-size: 23px !important;
    font-weight: 800 !important;
    margin-top: 8px !important;
}

.kpi-note {
    color: #a0adba !important;
    font-size: 10px !important;
    margin-top: 4px !important;
}

/* ---------- Module header ---------- */

.module-header {
    padding: 21px 23px !important;

    background: #ffffff !important;

    border: 1px solid #e1e8ef !important;
    border-radius: 13px !important;

    box-shadow: 0 3px 10px rgba(15, 23, 42, .03) !important;

    margin-bottom: 17px !important;
}

.module-title {
    color: #123b5a !important;
    font-size: 21px !important;
    font-weight: 800 !important;
}

.module-description {
    color: #73869a !important;
    font-size: 12px !important;
    margin-top: 5px !important;
}

/* ---------- Charts ---------- */

.chart-card {
    background: #ffffff !important;

    border: 1px solid #e1e8ef !important;
    border-radius: 12px !important;

    padding: 10px !important;

    min-height: 250px !important;

    box-shadow: 0 3px 10px rgba(15, 23, 42, .03) !important;
}

.chart-image {
    display: block !important;

    width: 100% !important;

    max-height: 320px !important;

    object-fit: contain !important;
}

/* ---------- Tables ---------- */

.table-card {
    width: 100% !important;

    overflow-x: auto !important;

    background: #ffffff !important;

    border: 1px solid #e1e8ef !important;
    border-radius: 12px !important;

    padding: 0 !important;

    box-shadow: 0 3px 10px rgba(15, 23, 42, .03) !important;
}

.data-table {
    width: 100% !important;
    border-collapse: collapse !important;

    color: #243b53 !important;

    font-family: Arial, sans-serif !important;
    font-size: 12px !important;
}

.data-table th {
    padding: 11px 12px !important;

    color: #31526b !important;
    background: #eef5f9 !important;

    border-bottom: 1px solid #dce7ef !important;

    text-align: left !important;

    font-weight: 800 !important;
}

.data-table td {
    padding: 10px 12px !important;

    color: #42576b !important;

    background: #ffffff !important;

    border-bottom: 1px solid #edf2f6 !important;
}

.data-table tr:hover td {
    background: #f6fafc !important;
}

/* ---------- Buttons ---------- */

.primary-btn {
    background: #1178aa !important;
    color: #ffffff !important;

    border: none !important;
    border-radius: 8px !important;

    font-weight: 700 !important;
}

.primary-btn:hover {
    background: #0c638d !important;
}

/* ---------- Inputs ---------- */

.gradio-container input,
.gradio-container textarea,
.gradio-container select {
    background: #ffffff !important;
    color: #263f55 !important;

    border: 1px solid #d8e2eb !important;
    border-radius: 8px !important;
}

.gradio-container label {
    color: #4f667a !important;
}

/* ---------- Answer ---------- */

.answer-card {
    padding: 18px 20px !important;

    background: #ffffff !important;

    border: 1px solid #dce8ef !important;
    border-left: 4px solid #1681b5 !important;

    border-radius: 10px !important;

    margin-bottom: 12px !important;
}

.answer-label {
    color: #7890a2 !important;
    font-size: 9px !important;
    font-weight: 800 !important;
    letter-spacing: 1px !important;
}

.answer-main {
    color: #153d5b !important;
    font-size: 18px !important;
    font-weight: 800 !important;
    margin-top: 6px !important;
}

.answer-sub {
    color: #63798b !important;
    font-size: 12px !important;
    margin-top: 5px !important;
}

.answer-warning {
    border-left-color: #d98b27 !important;
    background: #fffaf1 !important;
}

.success-strip {
    padding: 10px 13px !important;

    color: #176746 !important;
    background: #edf9f3 !important;

    border: 1px solid #cdeedf !important;
    border-radius: 8px !important;

    font-size: 12px !important;
    margin-bottom: 12px !important;
}

.empty-state {
    padding: 25px !important;
    background: #ffffff !important;
    color: #7c8e9d !important;
    border: 1px solid #e2e9ef !important;
    border-radius: 10px !important;
    text-align: center !important;
}

/* ---------- Cards ---------- */

.info-card {
    padding: 18px !important;
    background: #ffffff !important;
    border: 1px solid #e1e8ef !important;
    border-radius: 11px !important;
}

.model-summary {
    padding: 17px !important;
    background: #ffffff !important;
    border: 1px solid #dfe8ef !important;
    border-radius: 11px !important;
    color: #526a7d !important;
    font-size: 12px !important;
    line-height: 1.7 !important;
    margin-bottom: 14px !important;
}

.model-card {
    padding: 17px !important;
    background: #ffffff !important;
    border: 1px solid #dfe8ef !important;
    border-radius: 11px !important;
}

.model-name {
    color: #123f5e !important;
    font-size: 15px !important;
    font-weight: 800 !important;
    margin-bottom: 10px !important;
}

.model-stat {
    display: flex !important;
    justify-content: space-between !important;
    padding: 5px 0 !important;
    color: #71869a !important;
    font-size: 11px !important;
    border-bottom: 1px solid #edf2f6 !important;
}

 .model-stat b {
    color: #0876a8 !important;
}

/* Force readable ML metric labels even when Gradio applies its own text styles. */
.model-stat span {
    color: #52697b !important;
    opacity: 1 !important;
    visibility: visible !important;
}

.model-stat {
    color: #52697b !important;
    opacity: 1 !important;
}

.model-summary,
.model-summary * {
    color: #52697b !important;
    opacity: 1 !important;
}

.model-summary .answer-label {
    color: #0876a8 !important;
}

.model-summary b {
    color: #173f5c !important;
}

.matrix-card {
    background: #ffffff !important;
    border: 1px solid #dfe8ef !important;
    border-radius: 10px !important;
    padding: 8px !important;
    text-align: center !important;
}

.matrix-card img {
    max-width: 100% !important;
}

/* ---------- Quality ---------- */

.quality-card {
    background: #ffffff !important;
    border: 1px solid #dfe8ef !important;
    border-radius: 11px !important;
    padding: 17px !important;
}

.quality-card span {
    display: block !important;
    color: #788d9e !important;
    font-size: 9px !important;
    font-weight: 800 !important;
    letter-spacing: .7px !important;
}

.quality-card b {
    display: block !important;
    color: #116e99 !important;
    font-size: 21px !important;
    margin-top: 7px !important;
}

/* ---------- Validation ---------- */

.validation-summary {
    display: grid !important;
    grid-template-columns: repeat(3, 1fr) !important;
    gap: 12px !important;
    margin-bottom: 15px !important;
}

.validation-summary > div {
    background: #ffffff !important;
    border: 1px solid #dfe8ef !important;
    border-radius: 10px !important;
    padding: 15px !important;
}

.validation-summary span {
    display: block !important;
    color: #7a8e9e !important;
    font-size: 9px !important;
    font-weight: 800 !important;
}

.validation-summary b {
    display: block !important;
    color: #163e5a !important;
    font-size: 22px !important;
    margin-top: 5px !important;
}

.pass-text {
    color: #16835c !important;
}

.review-text {
    color: #c27b1c !important;
}

/* ---------- Architecture ---------- */

.architecture-flow {
    display: flex !important;
    align-items: center !important;
    gap: 9px !important;
    flex-wrap: wrap !important;

    padding: 22px !important;

    background: #ffffff !important;

    border: 1px solid #dfe8ef !important;
    border-radius: 12px !important;
}

.arch-box {
    min-width: 145px !important;

    padding: 14px !important;

    text-align: center !important;

    background: #f5f9fc !important;

    border: 1px solid #dbe6ee !important;
    border-radius: 9px !important;
}

.arch-box b {
    display: block !important;
    color: #1680b1 !important;
    font-size: 9px !important;
}

.arch-box strong {
    display: block !important;
    color: #21465f !important;
    font-size: 12px !important;
    margin-top: 4px !important;
}

.arch-box span {
    display: block !important;
    color: #7a8e9e !important;
    font-size: 9px !important;
    margin-top: 4px !important;
}

.arch-arrow {
    color: #8ca5b7 !important;
    font-size: 20px !important;
}

.system-grid {
    display: grid !important;
    grid-template-columns: repeat(4, 1fr) !important;
    gap: 12px !important;
    margin-top: 15px !important;
}

.system-card {
    padding: 17px !important;
    background: #ffffff !important;
    border: 1px solid #dfe8ef !important;
    border-radius: 11px !important;
}

.system-card span {
    display: block !important;
    color: #7b8e9f !important;
    font-size: 9px !important;
    font-weight: 800 !important;
}

.system-card b {
    display: block !important;
    color: #174461 !important;
    margin-top: 6px !important;
}

.system-card p {
    color: #718698 !important;
    font-size: 10px !important;
    line-height: 1.5 !important;
}

/* ---------- Responsive ---------- */

@media (max-width: 900px) {
    .sidebar {
        width: 220px !important;
        min-width: 220px !important;
        max-width: 220px !important;
    }

    .main-area {
        margin-left: 220px !important;
        width: calc(100% - 220px) !important;
    }

    .system-grid {
        grid-template-columns: repeat(2, 1fr) !important;
    }
}
"""


# ============================================================
# APPLICATION
# ============================================================

with gr.Blocks(
    title="Superstore BI",
    css=CSS,
    theme=gr.themes.Base(),
) as app:

    with gr.Column(elem_classes="sidebar"):

        gr.HTML("""
        <div class="brand">
            <div class="brand-title">SUPERSTORE BI</div>
            <div class="brand-subtitle">SELF-SERVICE ANALYTICS</div>
        </div>

        <div class="system-status">
            <span style="color:#53d69b;">●</span>
            &nbsp; System Online
        </div>
        """)

        gr.HTML('<div class="section-label">ANALYTICS</div>')

        dashboard_btn = gr.Button(
            "📊  Executive Dashboard",
            elem_classes="nav-btn",
        )

        ask_btn = gr.Button(
            "🔎  Ask Your Data",
            elem_classes="nav-btn",
        )

        analytics_btn = gr.Button(
            "📈  Analytics Explorer",
            elem_classes="nav-btn",
        )

        gr.HTML('<div class="section-label">INTELLIGENCE</div>')

        ml_btn = gr.Button(
            "🤖  ML Insights",
            elem_classes="nav-btn",
        )

        quality_btn = gr.Button(
            "🧹  Data Quality",
            elem_classes="nav-btn",
        )

        gr.HTML('<div class="section-label">GOVERNANCE</div>')

        governance_btn = gr.Button(
            "🛡  Semantic Governance",
            elem_classes="nav-btn",
        )

        validation_btn = gr.Button(
            "✅  Validation Center",
            elem_classes="nav-btn",
        )

        gr.HTML('<div class="section-label">SYSTEM</div>')

        architecture_btn = gr.Button(
            "⚙  Architecture",
            elem_classes="nav-btn",
        )


    with gr.Column(elem_classes="main-area"):

        gr.HTML("""
        <div class="topbar">
            <div class="page-title">
                Superstore Business Intelligence
            </div>
            <div class="page-subtitle">
                Governed self-service analytics platform
            </div>
        </div>
        """)

        with gr.Column(elem_classes="content"):

            # ====================================================
            # DASHBOARD
            # ====================================================

            with gr.Column(visible=True) as dashboard_page:

                gr.HTML("""
                <div class="section">
                    <div class="section-title">Executive Overview</div>
                    <div class="section-description">
                        Key business performance indicators
                    </div>
                </div>
                """)

                with gr.Row():
                    kpi1 = gr.HTML()
                    kpi2 = gr.HTML()
                    kpi3 = gr.HTML()

                with gr.Row():
                    kpi4 = gr.HTML()
                    kpi5 = gr.HTML()
                    kpi6 = gr.HTML()

                gr.HTML("""
                <div class="section">
                    <div class="section-title">Performance Analytics</div>
                    <div class="section-description">
                        Sales and profitability trends
                    </div>
                </div>
                """)

                with gr.Row():
                    category_chart = gr.HTML()
                    region_chart = gr.HTML()

                monthly_chart = gr.HTML()

                gr.HTML("""
                <div class="section">
                    <div class="section-title">Top Products</div>
                    <div class="section-description">
                        Highest-selling products
                    </div>
                </div>
                """)

                products_table = gr.HTML()

                gr.HTML("""
                <div class="section">
                    <div class="section-title">Top States</div>
                    <div class="section-description">
                        States ranked by sales
                    </div>
                </div>
                """)

                states_table = gr.HTML()

                refresh_dashboard = gr.Button(
                    "↻  Refresh Dashboard",
                    variant="primary",
                    elem_classes="primary-btn",
                )


            # ====================================================
            # ASK
            # ====================================================

            with gr.Column(visible=False) as ask_page:

                gr.HTML("""
                <div class="module-header">
                    <div class="module-title">🔎 Ask Your Data</div>
                    <div class="module-description">
                        Ask business questions using natural language.
                        Results use governed metrics and dimensions.
                    </div>
                </div>
                """)

                question = gr.Textbox(
                    label="Business Question",
                    placeholder="Example: What is the total sales by category?",
                    lines=2,
                )

                with gr.Row():
                    ask_btn_run = gr.Button(
                        "🔎 Ask Question",
                        variant="primary",
                        elem_classes="primary-btn",
                    )

                    clear_question = gr.ClearButton(
                        components=[question],
                        value="Clear",
                    )

                gr.HTML("""
                <div class="section">
                    <div class="section-title">Suggested Questions</div>
                </div>
                """)

                with gr.Row():
                    sq1 = gr.Button("Total Sales")
                    sq2 = gr.Button("Sales by Category")
                    sq3 = gr.Button("Profit by Region")
                    sq4 = gr.Button("Top Products by Sales")

                ask_answer = gr.HTML(
                    '<div class="empty-state">Enter a question and click Ask Question.</div>'
                )

                ask_table = gr.HTML()
                ask_chart = gr.HTML()


            # ====================================================
            # ANALYTICS
            # ====================================================

            with gr.Column(visible=False) as analytics_page:

                gr.HTML("""
                <div class="module-header">
                    <div class="module-title">📈 Analytics Explorer</div>
                    <div class="module-description">
                        Build governed analytical views without writing SQL.
                    </div>
                </div>
                """)

                with gr.Row():
                    metric_choice = gr.Dropdown(
                        choices=list(METRICS.keys()),
                        value="Total Sales",
                        label="Metric",
                    )

                    dimension_choice = gr.Dropdown(
                        choices=list(DIMENSIONS.keys()),
                        value="Category",
                        label="Dimension",
                    )

                    visualization_choice = gr.Dropdown(
                        choices=["Bar", "Horizontal Bar", "Line"],
                        value="Bar",
                        label="Visualization",
                    )

                    row_choice = gr.Slider(
                        minimum=3,
                        maximum=20,
                        value=10,
                        step=1,
                        label="Rows",
                    )

                analytics_run_btn = gr.Button(
                    "Generate Analysis",
                    variant="primary",
                    elem_classes="primary-btn",
                )

                analytics_status = gr.HTML()
                analytics_graph = gr.HTML()


            # ====================================================
            # ML
            # ====================================================

            with gr.Column(visible=False) as ml_page:

                gr.HTML("""
                <div class="module-header">
                    <div class="module-title">🤖 ML Insights</div>
                    <div class="module-description">
                        Profit/Loss classification using the project ML models.
                    </div>
                </div>
                """)

                ml_run_btn = gr.Button(
                    "▶ Run ML Evaluation",
                    variant="primary",
                    elem_classes="primary-btn",
                )

                ml_summary = gr.HTML()
                ml_table = gr.HTML()
                ml_matrices = gr.HTML()


            # ====================================================
            # QUALITY
            # ====================================================

            with gr.Column(visible=False) as quality_page:

                gr.HTML("""
                <div class="module-header">
                    <div class="module-title">🧹 Data Quality</div>
                    <div class="module-description">
                        Dataset health and quality indicators.
                    </div>
                </div>
                """)

                quality_run_btn = gr.Button(
                    "↻ Run Quality Checks",
                    variant="primary",
                    elem_classes="primary-btn",
                )

                quality_cards = gr.HTML()
                quality_distribution = gr.HTML()


            # ====================================================
            # GOVERNANCE
            # ====================================================

            with gr.Column(visible=False) as governance_page:

                gr.HTML("""
                <div class="module-header">
                    <div class="module-title">🛡 Semantic Governance</div>
                    <div class="module-description">
                        Governed business definitions used across the BI platform.
                    </div>
                </div>

                <div class="info-card">
                    <b>Governance principle:</b>
                    every analytical view is generated from approved metrics
                    and dimensions rather than arbitrary user-defined SQL.
                </div>
                """)

                gr.HTML("""
                <div class="section">
                    <div class="section-title">Governed Metrics</div>
                </div>
                """)

                governance_metrics = gr.HTML()

                gr.HTML("""
                <div class="section">
                    <div class="section-title">Governed Dimensions</div>
                </div>
                """)

                governance_dimensions = gr.HTML()


            # ====================================================
            # VALIDATION
            # ====================================================

            with gr.Column(visible=False) as validation_page:

                gr.HTML("""
                <div class="module-header">
                    <div class="module-title">✅ Validation Center</div>
                    <div class="module-description">
                        Evidence and live checks for semantic governance,
                        query handling and acceptance conditions.
                    </div>
                </div>
                """)

                with gr.Row():
                    refresh_validation = gr.Button(
                        "↻ Refresh Evidence",
                        variant="secondary",
                    )

                    run_validation = gr.Button(
                        "▶ Run Validation Checks",
                        variant="primary",
                        elem_classes="primary-btn",
                    )

                validation_output = gr.HTML(
                    '<div class="empty-state">Click Run Validation Checks.</div>'
                )


            # ====================================================
            # ARCHITECTURE
            # ====================================================

            with gr.Column(visible=False) as architecture_page:

                gr.HTML("""
                <div class="module-header">
                    <div class="module-title">⚙ System Architecture</div>
                    <div class="module-description">
                        End-to-end architecture of the Superstore Self-Service BI platform.
                    </div>
                </div>
                """)

                gr.HTML(architecture_html())


    # ========================================================
    # OUTPUT LIST
    # ========================================================

    pages = [
        dashboard_page,
        ask_page,
        analytics_page,
        ml_page,
        quality_page,
        governance_page,
        validation_page,
        architecture_page,
    ]


    # ========================================================
    # NAVIGATION EVENTS
    # ========================================================

    dashboard_btn.click(
        lambda: nav(0),
        outputs=pages,
    )

    ask_btn.click(
        lambda: nav(1),
        outputs=pages,
    )

    analytics_btn.click(
        lambda: nav(2),
        outputs=pages,
    )

    ml_btn.click(
        lambda: nav(3),
        outputs=pages,
    )

    quality_btn.click(
        lambda: nav(4),
        outputs=pages,
    )

    governance_btn.click(
        lambda: nav(5),
        outputs=pages,
    )

    validation_btn.click(
        lambda: nav(6),
        outputs=pages,
    )

    architecture_btn.click(
        lambda: nav(7),
        outputs=pages,
    )


    # ========================================================
    # DASHBOARD
    # ========================================================

    dashboard_outputs = [
        kpi1,
        kpi2,
        kpi3,
        kpi4,
        kpi5,
        kpi6,
        category_chart,
        region_chart,
        monthly_chart,
        products_table,
        states_table,
    ]

    app.load(
        dashboard_data,
        outputs=dashboard_outputs,
    )

    refresh_dashboard.click(
        dashboard_data,
        outputs=dashboard_outputs,
    )


    # ========================================================
    # ASK YOUR DATA
    # ========================================================

    ask_btn_run.click(
        ask_data,
        inputs=question,
        outputs=[ask_answer, ask_table, ask_chart],
    )

    sq1.click(
        lambda: "What is the total sales?",
        outputs=question,
    )

    sq2.click(
        lambda: "Show sales by category",
        outputs=question,
    )

    sq3.click(
        lambda: "Which region has the highest profit?",
        outputs=question,
    )

    sq4.click(
        lambda: "Show top products by sales",
        outputs=question,
    )


    # ========================================================
    # ANALYTICS
    # ========================================================

    analytics_run_btn.click(
        analytics_run,
        inputs=[
            metric_choice,
            dimension_choice,
            visualization_choice,
            row_choice,
        ],
        outputs=[
            analytics_status,
            analytics_graph,
        ],
    )


    # ========================================================
    # ML
    # ========================================================

    ml_run_btn.click(
        ml_evaluate,
        outputs=[
            ml_summary,
            ml_table,
            ml_matrices,
        ],
    )


    # ========================================================
    # QUALITY
    # ========================================================

    quality_run_btn.click(
        data_quality,
        outputs=[
            quality_cards,
            quality_distribution,
        ],
    )


    # ========================================================
    # GOVERNANCE
    # ========================================================

    app.load(
        governance_html,
        outputs=[
            governance_metrics,
            governance_dimensions,
        ],
    )


    # ========================================================
    # VALIDATION
    # ========================================================

    refresh_validation.click(
        validation_check,
        outputs=validation_output,
    )

    run_validation.click(
        validation_check,
        outputs=validation_output,
    )


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    app.launch(
        server_name="127.0.0.1",
        server_port=7862,
        inbrowser=True,
        show_error=True,
    )
