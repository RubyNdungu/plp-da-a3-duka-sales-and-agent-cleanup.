Markdown

# Nairobi Analytics Consultancy — H1 2026 Client Engagements

## Summary of Both Engagements

- **Engagement 1 (Duka Electronics):** Explored 1,000 half-year orders (January–June 2026, seed 2026), created derived revenue, date, weekend, and price-band fields, ranked branches and products, compared weekday vs. weekend and monthly revenue performance, exported filtered Premium Online orders for Nairobi and Mombasa (`outputs/premium_online_coast_capital.csv`), and built `excel/duka_branch_summary.xlsx` using `SUMIFS`, `XLOOKUP`, and a PivotTable.
- **Engagement 2 (Mobile Money Agent Network):** Audited raw transaction (`agent_transactions.csv`, 612 rows) and agent register (`agents.csv`, 20 rows, seed 44) files, built a reusable `clean_agent_data(txns, agents)` pipeline in `cleaning_pipeline.py`, deduplicated to 600 transactions, standardised `txn_type` to `"Deposit"` and `"Withdrawal"`, parsed amounts and ISO dates, imputed and flagged missing/invalid amounts (`amount_imputed`), flagged IQR outliers (`is_outlier`), merged county metadata (`outputs/agent_transactions_clean.csv`), and summarised results by county and week alongside a six-dimension Data Quality Report and Kenya Data Protection Act (2019) privacy guidance.

## How to Regenerate the Data and Run Each Notebook

1. Install dependencies:
   ```bash
   pip install -r requirements.txt

   Run Engagement 2 notebook (agent_cleanup.ipynb):

Bash
jupyter nbconvert --to notebook --execute agent_cleanup.ipynb --inplace
Duka Electronics Executive Summary
Duka Electronics generated KES 71,792,500 in total revenue across 1,000 orders between January 1, 2026 and June 29, 2026.

Nairobi leads all branches with KES 26,106,100 in revenue and 376 orders, while Eldoret ranks fifth with KES 8,844,200 across 117 orders.

Laptop is the top product by revenue at KES 41,535,000 (639 units sold), whereas Tablet leads by unit volume with 691 units sold (KES 19,348,000 in revenue).

Weekday orders generated KES 51,856,200 across 723 orders compared to KES 19,936,300 across 277 weekend orders, with average order values of KES 71,724 and KES 71,972 respectively.

April was the best revenue month at KES 13,518,300 and June was the worst at KES 10,903,400 (23.98% higher than June), while Premium online orders in Nairobi and Mombasa totaled 83 orders and KES 10,218,000.

Agent Network Data Before-and-After Row Count
Before cleaning / merge: agent_transactions.csv had 612 rows (including 12 duplicate txn_id entries) and agents.csv had 20 agent rows.

After cleaning / merge: outputs/agent_transactions_clean.csv has 600 unique transaction rows (12 duplicate rows removed; 20 amounts imputed; 53 IQR outliers flagged; 593 rows matched to known counties and 7 deduplicated rows for unknown agent AG099 set to "Unknown").

[cite: 4, 9]

---

### 2. What `generate_data.py` is and how to submit it

`generate_data.py` is a **Python script** that recreates the raw CSV datasets from scratch using the exact random seeds from the coursework so anyone running your repo gets the same starting data (`duka_sales.csv` with `seed 2026`, and `agents.csv` + `agent_transactions.csv` with `seed 44`).

**How to create it on GitHub:** Click **Add file** → **Create new file**, name the file `generate_data.py`, paste the following into the editor, and commit it:

```python
import numpy as np
import pandas as pd


def generate_duka_sales():
    rng = np.random.default_rng(2026)
    n = 1000
    products = {"Phone": 15000, "Laptop": 65000, "Headphones": 2500,
                "Tablet": 28000, "Charger": 1200}

    sales = pd.DataFrame({
        "order_id": range(1001, 1001 + n),
        "order_date": pd.to_datetime("2026-01-01")
                      + pd.to_timedelta(rng.integers(0, 180, n), unit="D"),
        "branch": rng.choice(["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret"], n,
                             p=[0.4, 0.2, 0.15, 0.15, 0.1]),
        "product": rng.choice(list(products), n),
        "quantity": rng.integers(1, 6, n),
        "channel": rng.choice(["In-store", "Online", "Phone order"], n,
                              p=[0.55, 0.35, 0.10]),
    })
    sales["unit_price"] = sales["product"].map(products)
    sales.to_csv("duka_sales.csv", index=False)
    return sales


def generate_agent_network():
    rng = np.random.default_rng(44)
    n = 600
    agents = pd.DataFrame({
        "agent_id": [f"AG{i:03d}" for i in range(1, 21)],
        "county": rng.choice(["Nairobi", "Kiambu", "Nakuru", "Mombasa", "Kisumu"], 20),
        "onboarded": pd.date_range("2024-01-01", periods=20, freq="MS")
                       .strftime("%Y-%m-%d"),
    })

    txns = pd.DataFrame({
        "txn_id": [f"TX{i:05d}" for i in range(1, n + 1)],
        "agent_id": rng.choice(agents["agent_id"], n),
        "txn_type": rng.choice(["Deposit", "withdrawal", "DEPOSIT ",
                                "Withdrawal", "deposit"], n),
        "amount": rng.lognormal(7.5, 0.8, n).round(0).astype(str),
        "txn_date": (pd.to_datetime("2026-03-01")
                     + pd.to_timedelta(rng.integers(0, 60, n), unit="D"))
                    .strftime("%Y-%m-%d"),
    })

    idx = rng.choice(n, 30, replace=False)
    txns.loc[idx[:15], "amount"] = np.nan
    txns.loc[idx[15:20], "amount"] = "N/A"
    txns.loc[idx[20:25], "amount"] = "250000"
    txns.loc[idx[25:], "txn_date"] = txns.loc[idx[25:], "txn_date"].str.replace("-", "/")

    txns = pd.concat([txns, txns.sample(12, random_state=1)], ignore_index=True)
    txns.loc[rng.choice(len(txns), 8, replace=False), "agent_id"] = "AG099"

    agents.to_csv("agents.csv", index=False)
    txns.to_csv("agent_transactions.csv", index=False)
    return agents, txns


if __name__ == "__main__":
    generate_duka_sales()
    generate_agent_network()

   ```
# plp-da-a3-duka-sales-and-agent-cleanup.
