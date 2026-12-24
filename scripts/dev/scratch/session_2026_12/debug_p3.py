import sqlite3
import sys

import pandas as pd

sys.path.insert(0, "codebase/modules/stock_analyser")

con = sqlite3.connect("file:data/bhav_copy.db?mode=ro", uri=True)
df = pd.read_sql_query("SELECT * FROM bhav_eq WHERE series='EQ' AND symbol='SUPREMEINF'", con,
                      parse_dates=["date"])
con.close()
df = df.sort_values("date").reset_index(drop=True)
from research.pattern_timeline import scan_symbol  # noqa: E402
for e in scan_symbol(df):
    if e["pattern"] == "P3":
        print(e)
        i = df.index[df["date"].dt.strftime("%Y-%m-%d") == e["date"]][0]
        j = df.index[df["date"].dt.strftime("%Y-%m-%d") == e["to_date"]][0]
        print("  date_idx", i, "to_idx", j, "gap", j - i)
print("rows", len(df))
