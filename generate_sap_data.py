"""
Generate SAP sample data in Excel format with multiple sheets.

Each sheet represents a SAP table with sample data for testing.
"""

import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

# Create data directory
data_dir = Path(__file__).parent.parent / "data"
data_dir.mkdir(parents=True, exist_ok=True)

# KNKK - Credit Management Data
knkk_data = pd.DataFrame([
    {
        "kunnr": "CUST001",
        "kkber": "0001",
        "ctlpc": "1",  # Allowed
        "sablt": 45000.00,
        "klimk": 50000.00,
    },
    {
        "kunnr": "CUST002",
        "kkber": "0001",
        "ctlpc": "2",  # Not Allowed
        "sablt": 10000.00,
        "klimk": 20000.00,
    },
    {
        "kunnr": "CUST003",
        "kkber": "0001",
        "ctlpc": "1",  # Allowed
        "sablt": 60000.00,  # Over limit
        "klimk": 50000.00,
    },
    {
        "kunnr": "CUST004",
        "kkber": "0001",
        "ctlpc": "Allowed",
        "sablt": 25000.00,
        "klimk": 30000.00,
    },
])

# MARA - Material Master Data
mara_data = pd.DataFrame([
    {
        "matnr": "MAT001",
        "mtart": "FERT",  # Finished Good
        "matkl": "001",
        "meins": "EA",
        "mbrsh": "M",
    },
    {
        "matnr": "MAT002",
        "mtart": "FERT",
        "matkl": "002",
        "meins": "EA",
        "mbrsh": "M",
    },
    {
        "matnr": "MAT003",
        "mtart": "HALB",  # Semi-finished
        "matkl": "003",
        "meins": "KG",
        "mbrsh": "M",
    },
    {
        "matnr": "MAT004",
        "mtart": "ROH",  # Raw material
        "matkl": "ROH",
        "meins": "KG",
        "mbrsh": "M",
    },
    {
        "matnr": "MAT005",
        "mtart": "FERT",
        "matkl": "INVALID",  # Invalid group
        "meins": "EA",
        "mbrsh": "M",
    },
])

# MBEW - Material Valuation Data
mbew_data = pd.DataFrame([
    {
        "matnr": "MAT001",
        "bwkey": "1000",
        "stprs": 150.00,
        "vprsv": "S",
    },
    {
        "matnr": "MAT002",
        "bwkey": "1000",
        "stprs": 200.00,
        "vprsv": "S",
    },
    {
        "matnr": "MAT003",
        "bwkey": "1000",
        "stprs": 75.00,
        "vprsv": "S",
    },
    {
        "matnr": "MAT004",
        "bwkey": "1000",
        "stprs": 25.00,
        "vprsv": "S",
    },
    {
        "matnr": "MAT005",
        "bwkey": "1000",
        "stprs": 0.00,  # Invalid price
        "vprsv": "S",
    },
    {
        "matnr": "MAT001",
        "bwkey": "2000",
        "stprs": 160.00,
        "vprsv": "S",
    },
])

# CRHD - Work Center Header Data
crhd_data = pd.DataFrame([
    {
        "objty": "A",
        "objid": "00000001",
        "arbpl": "WC001",
        "werks": "1000",
        "ktext": "Assembly Line 1",
    },
    {
        "objty": "A",
        "objid": "00000002",
        "arbpl": "WC002",
        "werks": "1000",
        "ktext": "Packaging Line 1",
    },
    {
        "objty": "A",
        "objid": "00000003",
        "arbpl": "WC003",
        "werks": "2000",
        "ktext": "Quality Control",
    },
    {
        "objty": "A",
        "objid": "00000004",
        "arbpl": "WC999",
        "werks": "1000",
        "ktext": "Blocked Work Center",
    },
])

# AFKO - Production Order Header Data
now = datetime.now()
afko_data = pd.DataFrame([
    {
        "aufnr": "ORD001",
        "werks": "1000",
        "gstrp": (now + timedelta(days=1)).isoformat(),
        "gltrp": (now + timedelta(days=5)).isoformat(),
    },
    {
        "aufnr": "ORD002",
        "werks": "1000",
        "gstrp": (now + timedelta(days=7)).isoformat(),
        "gltrp": (now + timedelta(days=10)).isoformat(),
    },
    {
        "aufnr": "ORD003",
        "werks": "2000",
        "gstrp": (now + timedelta(days=2)).isoformat(),
        "gltrp": (now + timedelta(days=6)).isoformat(),
    },
])

# AFVC - Operation Assignment Data
afvc_data = pd.DataFrame([
    {
        "aufpl": "ROUT001",
        "aplzl": "00000001",
        "vornr": "0010",
        "arbpl": "WC001",
    },
    {
        "aufpl": "ROUT001",
        "aplzl": "00000002",
        "vornr": "0020",
        "arbpl": "WC002",
    },
    {
        "aufpl": "ROUT002",
        "aplzl": "00000001",
        "vornr": "0010",
        "arbpl": "WC003",
    },
    {
        "aufpl": "ROUT003",
        "aplzl": "00000001",
        "vornr": "",  # No operation assigned
        "arbpl": "WC001",
    },
])

# Create Excel file with multiple sheets
excel_file = data_dir / "sap_tables.xlsx"

with pd.ExcelWriter(excel_file, engine="openpyxl") as writer:
    knkk_data.to_excel(writer, sheet_name="KNKK", index=False)
    mara_data.to_excel(writer, sheet_name="MARA", index=False)
    mbew_data.to_excel(writer, sheet_name="MBEW", index=False)
    crhd_data.to_excel(writer, sheet_name="CRHD", index=False)
    afko_data.to_excel(writer, sheet_name="AFKO", index=False)
    afvc_data.to_excel(writer, sheet_name="AFVC", index=False)

print(f"SAP sample data created: {excel_file}")
print("\nTables created:")
print(f"  - KNKK: {len(knkk_data)} records (Credit Management)")
print(f"  - MARA: {len(mara_data)} records (Material Master)")
print(f"  - MBEW: {len(mbew_data)} records (Material Valuation)")
print(f"  - CRHD: {len(crhd_data)} records (Work Center)")
print(f"  - AFKO: {len(afko_data)} records (Production Order)")
print(f"  - AFVC: {len(afvc_data)} records (Operation Assignment)")
print("\nTest Scenarios:")
print("  - CUST001: Valid credit (Allowed, within limit)")
print("  - CUST002: Invalid credit status (Not Allowed)")
print("  - CUST003: Over credit limit")
print("  - MAT001-004: Valid materials")
print("  - MAT005: Invalid (bad material group, zero price)")
print("  - WC001-003: Active work centers")
print("  - WC999: Blocked work center")
print("  - ROUT001-002: Valid routings with operations")
print("  - ROUT003: Invalid (no operations assigned)")
