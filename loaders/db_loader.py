import sqlite3
import pandas as pd
from config import DB_PATH

def save(df: pd.DataFrame, table_name: str):
    if df.empty:
        print(f"  [SKIP] {table_name} — no data")
        return
    conn = sqlite3.connect(DB_PATH)
    df.to_sql(table_name, conn, if_exists="replace", index=False)
    conn.close()
    print(f"  [OK] {table_name:<20} → {len(df)} rows")