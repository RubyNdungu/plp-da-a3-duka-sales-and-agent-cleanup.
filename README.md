Markdown

# Nairobi Analytics Consultancy — H1 2026 Client Engagements

## Summary of Both Engagements

- **Engagement 1 (Duka Electronics):** Explored 1,000 half-year orders (January–June 2026, seed 2026), created derived revenue, date, weekend, and price-band fields, ranked branches and products, compared weekday vs. weekend and monthly revenue performance, exported filtered Premium Online orders for Nairobi and Mombasa (`outputs/premium_online_coast_capital.csv`), and built `excel/duka_branch_summary.xlsx` using `SUMIFS`, `XLOOKUP`, and a PivotTable.
- **Engagement 2 (Mobile Money Agent Network):** Audited raw transaction (`agent_transactions.csv`, 612 rows) and agent register (`agents.csv`, 20 rows, seed 44) files, built a reusable `clean_agent_data(txns, agents)` pipeline in `cleaning_pipeline.py`, deduplicated to 600 transactions, standardised `txn_type` to `"Deposit"` and `"Withdrawal"`, parsed amounts and ISO dates, imputed and flagged missing/invalid amounts (`amount_imputed`), flagged IQR outliers (`is_outlier`), merged county metadata (`outputs/agent_transactions_clean.csv`), and summarised results by county and week alongside a six-dimension Data Quality Report and Kenya Data Protection Act (2019) privacy guidance.

## How to Regenerate the Data and Run Each Notebook

1. Install dependencies:
   ```bash
   pip install -r requirements.txt

   ```
# plp-da-a3-duka-sales-and-agent-cleanup.
