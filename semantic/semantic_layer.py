# ============================================================
# SUPERSTORE SELF-SERVICE BI
# STEP 4 - SEMANTIC LAYER
# ============================================================

"""
Semantic Layer

Purpose:
    Provides governed definitions for business metrics and
    dimensions used by the Natural Language -> SQL system.

Architecture:

    User Question
          |
          v
    Query Parser
          |
          v
    Semantic Layer
          |
          v
    SQL Generator
          |
          v
    SQL Validator
          |
          v
    SQLite Database
"""


# ============================================================
# 1. GOVERNED METRICS
# ============================================================

METRICS = {

    "total_sales": {
        "label": "Total Sales",
        "column": "sales",
        "aggregation": "SUM",
        "sql_expression": "SUM(sales)",
        "description": (
            "Total sales amount across the selected records."
        )
    },

    "average_sales": {
        "label": "Average Sales",
        "column": "sales",
        "aggregation": "AVG",
        "sql_expression": "AVG(sales)",
        "description": (
            "Average sales value per record."
        )
    },

    "total_profit": {
        "label": "Total Profit",
        "column": "profit",
        "aggregation": "SUM",
        "sql_expression": "SUM(profit)",
        "description": (
            "Total profit across the selected records."
        )
    },

    "average_profit": {
        "label": "Average Profit",
        "column": "profit",
        "aggregation": "AVG",
        "sql_expression": "AVG(profit)",
        "description": (
            "Average profit per record."
        )
    },

    "total_quantity": {
        "label": "Total Quantity",
        "column": "quantity",
        "aggregation": "SUM",
        "sql_expression": "SUM(quantity)",
        "description": (
            "Total quantity across the selected records."
        )
    },

    "average_discount": {
        "label": "Average Discount",
        "column": "discount",
        "aggregation": "AVG",
        "sql_expression": "AVG(discount)",
        "description": (
            "Average discount applied to the selected records."
        )
    },

    "order_count": {
        "label": "Order Count",
        "column": "order_id",
        "aggregation": "COUNT_DISTINCT",
        "sql_expression": "COUNT(DISTINCT order_id)",
        "description": (
            "Number of distinct orders."
        )
    },

    "customer_count": {
        "label": "Customer Count",
        "column": "customer_id",
        "aggregation": "COUNT_DISTINCT",
        "sql_expression": "COUNT(DISTINCT customer_id)",
        "description": (
            "Number of distinct customers."
        )
    },

    "product_count": {
        "label": "Product Count",
        "column": "product_id",
        "aggregation": "COUNT_DISTINCT",
        "sql_expression": "COUNT(DISTINCT product_id)",
        "description": (
            "Number of distinct products."
        )
    }
}


# ============================================================
# 2. GOVERNED DIMENSIONS
# ============================================================

DIMENSIONS = {

    "category": {
        "label": "Category",
        "column": "category",
        "description": "Product category."
    },

    "sub_category": {
        "label": "Sub-Category",
        "column": "sub_category",
        "description": "Product sub-category."
    },

    "region": {
        "label": "Region",
        "column": "region",
        "description": "Sales region."
    },

    "state": {
        "label": "State",
        "column": "state",
        "description": "Customer or sales state."
    },

    "city": {
        "label": "City",
        "column": "city",
        "description": "Customer or sales city."
    },

    "segment": {
        "label": "Segment",
        "column": "segment",
        "description": "Customer segment."
    },

    "product": {
        "label": "Product",
        "column": "product_name",
        "description": "Product name."
    },

    "customer": {
        "label": "Customer",
        "column": "customer_name",
        "description": "Customer name."
    },

    "ship_mode": {
        "label": "Ship Mode",
        "column": "ship_mode",
        "description": "Shipping mode."
    }
}


# ============================================================
# 3. DIMENSION ALIASES
# ============================================================

DIMENSION_ALIASES = {

    "category": "category",
    "categories": "category",

    "sub category": "sub_category",
    "sub-category": "sub_category",
    "subcategory": "sub_category",
    "subcategories": "sub_category",

    "region": "region",
    "regions": "region",

    "state": "state",
    "states": "state",

    "city": "city",
    "cities": "city",

    "segment": "segment",
    "segments": "segment",

    "product": "product",
    "products": "product",

    "customer": "customer",
    "customers": "customer",

    "ship mode": "ship_mode",
    "shipping mode": "ship_mode"
}


# ============================================================
# 4. METRIC ALIASES
# ============================================================

METRIC_ALIASES = {

    "sales": "total_sales",
    "sale": "total_sales",
    "revenue": "total_sales",
    "total sales": "total_sales",
    "sales amount": "total_sales",

    "average sales": "average_sales",
    "avg sales": "average_sales",
    "mean sales": "average_sales",

    "profit": "total_profit",
    "profits": "total_profit",
    "total profit": "total_profit",

    "average profit": "average_profit",
    "avg profit": "average_profit",
    "mean profit": "average_profit",

    "quantity": "total_quantity",
    "total quantity": "total_quantity",
    "units": "total_quantity",
    "units sold": "total_quantity",

    "discount": "average_discount",
    "average discount": "average_discount",
    "avg discount": "average_discount",

    "orders": "order_count",
    "order count": "order_count",
    "number of orders": "order_count",

    "customers": "customer_count",
    "customer count": "customer_count",
    "number of customers": "customer_count",

    "products": "product_count",
    "product count": "product_count",
    "number of products": "product_count"
}


# ============================================================
# 5. GET METRIC
# ============================================================

def get_metric(metric_name):

    metric_name = metric_name.lower().strip()

    if metric_name in METRIC_ALIASES:

        metric_name = METRIC_ALIASES[
            metric_name
        ]

    if metric_name not in METRICS:

        return None

    return METRICS[metric_name]


# ============================================================
# 6. GET DIMENSION
# ============================================================

def get_dimension(dimension_name):

    dimension_name = dimension_name.lower().strip()

    if dimension_name in DIMENSION_ALIASES:

        dimension_name = DIMENSION_ALIASES[
            dimension_name
        ]

    if dimension_name not in DIMENSIONS:

        return None

    return DIMENSIONS[dimension_name]


# ============================================================
# 7. GET METRIC NAME
# ============================================================

def get_metric_key(metric_name):

    metric_name = metric_name.lower().strip()

    return METRIC_ALIASES.get(
        metric_name,
        metric_name
    )


# ============================================================
# 8. GET DIMENSION NAME
# ============================================================

def get_dimension_key(dimension_name):

    dimension_name = dimension_name.lower().strip()

    return DIMENSION_ALIASES.get(
        dimension_name,
        dimension_name
    )


# ============================================================
# 9. CHECK VALID METRIC
# ============================================================

def is_valid_metric(metric_name):

    metric_key = get_metric_key(
        metric_name
    )

    return metric_key in METRICS


# ============================================================
# 10. CHECK VALID DIMENSION
# ============================================================

def is_valid_dimension(dimension_name):

    dimension_key = get_dimension_key(
        dimension_name
    )

    return dimension_key in DIMENSIONS


# ============================================================
# 11. GET SQL EXPRESSION
# ============================================================

def get_metric_sql(metric_name):

    metric = get_metric(
        metric_name
    )

    if metric is None:

        raise ValueError(
            f"Unknown metric: {metric_name}"
        )

    return metric["sql_expression"]


# ============================================================
# 12. GET DIMENSION SQL COLUMN
# ============================================================

def get_dimension_sql(dimension_name):

    dimension = get_dimension(
        dimension_name
    )

    if dimension is None:

        raise ValueError(
            f"Unknown dimension: {dimension_name}"
        )

    return dimension["column"]


# ============================================================
# 13. GET ALL METRICS
# ============================================================

def get_all_metrics():

    return METRICS


# ============================================================
# 14. GET ALL DIMENSIONS
# ============================================================

def get_all_dimensions():

    return DIMENSIONS


# ============================================================
# 15. SEMANTIC LAYER DESCRIPTION
# ============================================================

def get_semantic_summary():

    return {
        "metrics": len(METRICS),
        "dimensions": len(DIMENSIONS),
        "metric_aliases": len(METRIC_ALIASES),
        "dimension_aliases": len(DIMENSION_ALIASES)
    }


# ============================================================
# 16. TEST SEMANTIC LAYER
# ============================================================

if __name__ == "__main__":

    print("=" * 60)
    print("SUPERSTORE SEMANTIC LAYER")
    print("=" * 60)

    summary = get_semantic_summary()

    print(
        f"\nGoverned metrics    : {summary['metrics']}"
    )

    print(
        f"Governed dimensions : {summary['dimensions']}"
    )

    print(
        f"Metric aliases     : {summary['metric_aliases']}"
    )

    print(
        f"Dimension aliases  : {summary['dimension_aliases']}"
    )

    print("\nGOVERNED METRICS")
    print("-" * 60)

    for key, metric in METRICS.items():

        print(
            f"{key:20} -> "
            f"{metric['sql_expression']}"
        )

    print("\nGOVERNED DIMENSIONS")
    print("-" * 60)

    for key, dimension in DIMENSIONS.items():

        print(
            f"{key:20} -> "
            f"{dimension['column']}"
        )

    print("\nSEMANTIC LAYER READY.")