# ============================================================
# SUPERSTORE SELF-SERVICE BI
# STEP 2 - DATA INGESTION AND VALIDATION
# ============================================================

from pathlib import Path
import pandas as pd


# ============================================================
# 1. PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DATA_FILE = BASE_DIR / "data" / "samplesuperstore (1).csv"


# ============================================================
# 2. REQUIRED BUSINESS COLUMNS
# ============================================================

REQUIRED_COLUMNS = [
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
    "Category",
    "Sub-Category",
    "Region",
    "State",
    "Product Name"
]


# ============================================================
# 3. COLUMN NAME STANDARDIZATION
# ============================================================

def standardize_column_names(dataframe):
    """
    Standardizes column names and maps common Superstore
    column-name variations to the names used by the BI system.
    """

    dataframe.columns = [
        str(column).strip()
        for column in dataframe.columns
    ]

    column_mapping = {
        "State/Province": "State",
        "State / Province": "State",
        "State Province": "State",
        "Country/Region": "Country",
        "Country / Region": "Country",
        "Sub-Category": "Sub-Category",
        "Product Name": "Product Name"
    }

    dataframe = dataframe.rename(
        columns=column_mapping
    )

    return dataframe




# ============================================================
# 4. VALIDATE REQUIRED COLUMNS
# ============================================================

def validate_required_columns(dataframe):
    """
    Checks whether all columns required by the BI system
    are present in the dataset.
    """

    missing_columns = []

    for column in REQUIRED_COLUMNS:

        if column not in dataframe.columns:
            missing_columns.append(column)

    if len(missing_columns) > 0:

        raise ValueError(
            "Dataset validation failed.\n"
            "Missing required columns: "
            + ", ".join(missing_columns)
        )

    return True


# ============================================================
# 5. CLEAN NUMERIC COLUMNS
# ============================================================

def clean_numeric_columns(dataframe):

    numeric_columns = [
        "Sales",
        "Quantity",
        "Discount",
        "Profit"
    ]

    for column in numeric_columns:

        dataframe[column] = pd.to_numeric(
            dataframe[column],
            errors="coerce"
        )

    return dataframe


# ============================================================
# 6. CLEAN DATE COLUMNS
# ============================================================

def clean_date_columns(dataframe):

    possible_date_columns = [
        "Order Date",
        "Ship Date"
    ]

    for column in possible_date_columns:

        if column in dataframe.columns:

            dataframe[column] = pd.to_datetime(
                dataframe[column],
                errors="coerce"
            )

    return dataframe


# ============================================================
# 7. HANDLE MISSING VALUES
# ============================================================

def handle_missing_values(dataframe):

    numeric_columns = [
        "Sales",
        "Quantity",
        "Discount",
        "Profit"
    ]

    text_columns = [
        "Category",
        "Sub-Category",
        "Region",
        "State",
        "Product Name"
    ]

    for column in numeric_columns:

        if column in dataframe.columns:

            median_value = dataframe[column].median()

            if pd.isna(median_value):
                median_value = 0

            dataframe[column] = dataframe[column].fillna(
                median_value
            )

    for column in text_columns:

        if column in dataframe.columns:

            dataframe[column] = dataframe[column].fillna(
                "Unknown"
            )

    return dataframe


# ============================================================
# 8. REMOVE DUPLICATE RECORDS
# ============================================================

def remove_duplicates(dataframe):

    before_count = len(dataframe)

    dataframe = dataframe.drop_duplicates()

    after_count = len(dataframe)

    removed_count = before_count - after_count

    return dataframe, removed_count


# ============================================================
# 9. CREATE PROFIT/LOSS TARGET
# ============================================================

def create_profit_loss_target(dataframe):

    dataframe["Profit_Loss"] = (
        dataframe["Profit"] > 0
    ).astype(int)

    return dataframe


# ============================================================
# 10. DATA QUALITY CHECKS
# ============================================================

def perform_quality_checks(dataframe):

    checks = {}

    checks["row_count"] = len(dataframe)

    checks["column_count"] = len(dataframe.columns)

    checks["missing_values"] = int(
        dataframe.isnull().sum().sum()
    )

    checks["duplicate_rows"] = int(
        dataframe.duplicated().sum()
    )

    checks["negative_sales"] = int(
        (dataframe["Sales"] < 0).sum()
    )

    checks["negative_quantity"] = int(
        (dataframe["Quantity"] < 0).sum()
    )

    checks["discount_out_of_range"] = int(
        (
            (dataframe["Discount"] < 0)
            |
            (dataframe["Discount"] > 1)
        ).sum()
    )

    checks["profit_loss_classes"] = (
        dataframe["Profit_Loss"]
        .value_counts()
        .to_dict()
    )

    return checks


# ============================================================
# 11. LOAD AND VALIDATE DATASET
# ============================================================

def load_and_validate_data():

    print("=" * 60)
    print("SUPERSTORE DATA INGESTION")
    print("=" * 60)

    # --------------------------------------------------------
    # Check whether file exists
    # --------------------------------------------------------

    if not DATA_FILE.exists():

        raise FileNotFoundError(
            "\nDataset not found.\n\n"
            "Expected file:\n"
            f"{DATA_FILE}\n\n"
            "Make sure the CSV is inside the data folder."
        )

    print("\n[1/8] Loading CSV dataset...")

    dataframe = pd.read_csv(
        DATA_FILE,
        encoding="utf-8",
        low_memory=False
    )

    print(
        f"      Loaded {len(dataframe):,} records."
    )


    # --------------------------------------------------------
    # Standardize columns
    # --------------------------------------------------------

    print("[2/8] Standardizing column names...")

    dataframe = standardize_column_names(
        dataframe
    )


    # --------------------------------------------------------
    # Validate schema
    # --------------------------------------------------------

    print("[3/8] Validating dataset schema...")

    validate_required_columns(
        dataframe
    )

    print("      Required columns validated.")


    # --------------------------------------------------------
    # Numeric cleaning
    # --------------------------------------------------------

    print("[4/8] Cleaning numeric fields...")

    dataframe = clean_numeric_columns(
        dataframe
    )


    # --------------------------------------------------------
    # Date cleaning
    # --------------------------------------------------------

    print("[5/8] Processing date fields...")

    dataframe = clean_date_columns(
        dataframe
    )


    # --------------------------------------------------------
    # Missing values
    # --------------------------------------------------------

    print("[6/8] Handling missing values...")

    dataframe = handle_missing_values(
        dataframe
    )


    # --------------------------------------------------------
    # Duplicate records
    # --------------------------------------------------------

    print("[7/8] Removing duplicate records...")

    dataframe, removed_duplicates = remove_duplicates(
        dataframe
    )

    print(
        f"      Removed {removed_duplicates:,} duplicate rows."
    )


    # --------------------------------------------------------
    # ML target
    # --------------------------------------------------------

    print("[8/8] Creating Profit_Loss target...")

    dataframe = create_profit_loss_target(
        dataframe
    )


    # --------------------------------------------------------
    # Quality checks
    # --------------------------------------------------------

    quality_report = perform_quality_checks(
        dataframe
    )


    print("\n" + "=" * 60)
    print("DATA VALIDATION REPORT")
    print("=" * 60)

    print(
        f"Rows              : {quality_report['row_count']:,}"
    )

    print(
        f"Columns           : {quality_report['column_count']}"
    )

    print(
        f"Missing values    : {quality_report['missing_values']:,}"
    )

    print(
        f"Duplicate rows    : {quality_report['duplicate_rows']:,}"
    )

    print(
        f"Negative sales    : {quality_report['negative_sales']:,}"
    )

    print(
        f"Negative quantity : {quality_report['negative_quantity']:,}"
    )

    print(
        "Invalid discounts : "
        f"{quality_report['discount_out_of_range']:,}"
    )

    print(
        "Profit/Loss classes: "
        f"{quality_report['profit_loss_classes']}"
    )

    print("=" * 60)

    return dataframe, quality_report


# ============================================================
# 12. TEST THE MODULE
# ============================================================

if __name__ == "__main__":

    try:

        data, report = load_and_validate_data()

        print("\nDATASET READY FOR NEXT STAGE.")

        print("\nAvailable columns:")

        for column in data.columns:
            print(f"  - {column}")

        print("\nFirst 5 records:")

        print(
            data.head().to_string(index=False)
        )

    except Exception as error:

        print("\nDATA VALIDATION FAILED")
        print("-" * 60)
        print(error)