# ============================================================
# SUPERSTORE SELF-SERVICE BI
# STEP 3 - SQLITE DATABASE / DATA WAREHOUSE
# ============================================================

from pathlib import Path
import sqlite3

from data_processing import load_and_validate_data

# ============================================================
# 1. DATABASE PATH
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DATABASE_DIR = BASE_DIR / "database"

DATABASE_FILE = DATABASE_DIR / "superstore.db"


# ============================================================
# 2. CREATE DATABASE DIRECTORY
# ============================================================

def create_database_directory():
    DATABASE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


# ============================================================
# 3. CREATE DATABASE CONNECTION
# ============================================================

def get_connection():
    create_database_directory()

    connection = sqlite3.connect(
        DATABASE_FILE
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    return connection


# ============================================================
# 4. CREATE SUPERSTORE TABLE
# ============================================================

def create_table(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS superstore
        (

            id
            INTEGER
            PRIMARY
            KEY
            AUTOINCREMENT,

            order_id
            TEXT,
            order_date
            TEXT,
            ship_date
            TEXT,
            ship_mode
            TEXT,

            customer_id
            TEXT,
            customer_name
            TEXT,
            segment
            TEXT,

            country
            TEXT,
            city
            TEXT,
            state
            TEXT,
            postal_code
            TEXT,
            region
            TEXT,

            product_id
            TEXT,
            category
            TEXT,
            sub_category
            TEXT,
            product_name
            TEXT,

            sales
            REAL,
            quantity
            INTEGER,
            discount
            REAL,
            profit
            REAL,

            profit_loss
            INTEGER
        )
        """
    )

    connection.commit()


# ============================================================
# 5. INSERT DATA INTO DATABASE
# ============================================================

def insert_data(connection, dataframe):
    connection.execute(
        "DELETE FROM superstore"
    )

    for _, row in dataframe.iterrows():
        connection.execute(
            """
            INSERT INTO superstore
            (order_id,
             order_date,
             ship_date,
             ship_mode,
             customer_id,
             customer_name,
             segment,
             country,
             city,
             state,
             postal_code,
             region,
             product_id,
             category,
             sub_category,
             product_name,
             sales,
             quantity,
             discount,
             profit,
             profit_loss)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(row.get("Order ID", "")),
                str(row.get("Order Date", "")),
                str(row.get("Ship Date", "")),
                str(row.get("Ship Mode", "")),

                str(row.get("Customer ID", "")),
                str(row.get("Customer Name", "")),
                str(row.get("Segment", "")),

                str(row.get("Country", "")),
                str(row.get("City", "")),
                str(row.get("State", "")),
                str(row.get("Postal Code", "")),
                str(row.get("Region", "")),

                str(row.get("Product ID", "")),
                str(row.get("Category", "")),
                str(row.get("Sub-Category", "")),
                str(row.get("Product Name", "")),

                float(row.get("Sales", 0)),
                int(row.get("Quantity", 0)),
                float(row.get("Discount", 0)),
                float(row.get("Profit", 0)),

                int(row.get("Profit_Loss", 0))
            )
        )

    connection.commit()


# ============================================================
# 6. VERIFY DATABASE
# ============================================================

def verify_database(connection):
    cursor = connection.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM superstore"
    )

    row_count = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(DISTINCT category) FROM superstore"
    )

    category_count = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(DISTINCT region) FROM superstore"
    )

    region_count = cursor.fetchone()[0]

    return {
        "rows": row_count,
        "categories": category_count,
        "regions": region_count
    }


# ============================================================
# 7. BUILD DATABASE
# ============================================================

def build_database():
    print("=" * 60)
    print("SUPERSTORE DATABASE BUILD")
    print("=" * 60)

    print("\n[1/4] Loading validated dataset...")

    dataframe, validation_report = (
        load_and_validate_data()
    )

    print(
        f"      {len(dataframe):,} records ready."
    )

    print("\n[2/4] Creating SQLite database...")

    connection = get_connection()

    create_table(
        connection
    )

    print(
        f"      Database: {DATABASE_FILE}"
    )

    print("\n[3/4] Loading records into database...")

    insert_data(
        connection,
        dataframe
    )

    print("      Data successfully loaded.")

    print("\n[4/4] Verifying database...")

    database_report = verify_database(
        connection
    )

    print("\n" + "=" * 60)
    print("DATABASE VALIDATION")
    print("=" * 60)

    print(
        f"Records     : {database_report['rows']:,}"
    )

    print(
        f"Categories  : {database_report['categories']}"
    )

    print(
        f"Regions     : {database_report['regions']}"
    )

    print("=" * 60)

    connection.close()

    print("\nDATABASE READY.")
    print(
        "Next stage: Semantic Layer + Governed Metrics."
    )


# ============================================================
# 8. RUN DATABASE BUILD
# ============================================================

if __name__ == "__main__":

    try:

        build_database()

    except Exception as error:

        print("\nDATABASE BUILD FAILED")
        print("-" * 60)
        print(error)