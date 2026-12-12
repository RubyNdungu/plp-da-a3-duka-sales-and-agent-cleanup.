"""Reusable data cleaning pipeline for mobile money agent network transactions."""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd


def clean_agent_data(
    txns: pd.DataFrame,
    agents: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Audit, clean, enrich, and validate mobile money agent transaction records.

    Parameters
    ----------
    txns : pd.DataFrame
        Raw transaction records containing ``txn_id``, ``agent_id``,
        ``txn_type``, ``amount``, and ``txn_date``.
    agents : pd.DataFrame
        Agent register containing ``agent_id``, ``county``, and ``onboarded``.

    Returns
    -------
    tuple[pd.DataFrame, dict[str, Any]]
        A tuple of ``(clean_df, log)`` where ``clean_df`` is the cleaned and
        merged transaction DataFrame and ``log`` records row counts, rule
        actions, and summary metrics.
    """
    raw_df = txns.copy()
    reg_df = agents.copy()

    initial_rows = len(raw_df)
    initial_agents = len(reg_df)

    # Identify anomalies before mutating data
    dup_txn_id_mask = raw_df.duplicated(subset=["txn_id"], keep="first")
    dup_exact_mask = raw_df.duplicated(keep="first")

    cleaned_type_series = (
        raw_df["txn_type"]
        .astype("string")
        .str.strip()
        .str.lower()
        .map({"deposit": "Deposit", "withdrawal": "Withdrawal"})
    )
    inconsistent_type_mask = (
        raw_df["txn_type"].astype("string").str.strip()
        != cleaned_type_series
    )

    amt_numeric_raw = pd.to_numeric(raw_df["amount"], errors="coerce")
    missing_or_invalid_amt_mask = amt_numeric_raw.isna()

    date_str = raw_df["txn_date"].astype("string").str.strip()
    slash_date_mask = date_str.str.contains("/", na=False)
    parsed_date_raw = pd.to_datetime(date_str, format="mixed", errors="coerce")
    invalid_date_mask = parsed_date_raw.isna()

    unknown_agent_pre_mask = ~raw_df["agent_id"].isin(reg_df["agent_id"])

    audit_records = [
        {
            "issue": "Duplicate txn_id entries in transaction log",
            "dimension": "Uniqueness",
            "column": "txn_id",
            "rows_affected": int(dup_txn_id_mask.sum()),
        },
        {
            "issue": "Non-standard casing or trailing whitespace in transaction type",
            "dimension": "Consistency",
            "column": "txn_type",
            "rows_affected": int(inconsistent_type_mask.sum()),
        },
        {
            "issue": "Missing (NaN) or non-numeric ('N/A') transaction amounts",
            "dimension": "Completeness",
            "column": "amount",
            "rows_affected": int(missing_or_invalid_amt_mask.sum()),
        },
        {
            "issue": "Inconsistent slash date delimiter ('YYYY/MM/DD' vs 'YYYY-MM-DD')",
            "dimension": "Validity",
            "column": "txn_date",
            "rows_affected": int(slash_date_mask.sum()),
        },
        {
            "issue": "Transaction references agent_id ('AG099') absent from agent register",
            "dimension": "Accuracy",
            "column": "agent_id",
            "rows_affected": int(unknown_agent_pre_mask.sum()),
        },
    ]
    audit_df = pd.DataFrame(audit_records)

    # Step 1: Deduplicate by txn_id (keep first occurrence)
    df = raw_df.drop_duplicates(subset=["txn_id"], keep="first").copy()
    rows_after_dedup = len(df)
    duplicates_removed = initial_rows - rows_after_dedup

    # Step 2: Standardise txn_type to "Deposit" and "Withdrawal"
    df["txn_type"] = (
        df["txn_type"]
        .astype("string")
        .str.strip()
        .str.lower()
        .map({"deposit": "Deposit", "withdrawal": "Withdrawal"})
    )

    # Step 3: Parse amount to numeric and txn_date to ISO datetime
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df["txn_date"] = pd.to_datetime(
        df["txn_date"].astype("string").str.strip(),
        format="mixed",
        errors="coerce",
    )

    # Step 4: Flag and impute missing/invalid amounts using group median by txn_type
    df["amount_imputed"] = df["amount"].isna()
    group_medians = df.groupby("txn_type")["amount"].transform("median")
    overall_median = df["amount"].median()
    df["amount"] = df["amount"].fillna(group_medians).fillna(overall_median)
    imputed_count = int(df["amount_imputed"].sum())

    # Step 5: Flag statistical outliers via IQR (1.5 * IQR rule)
    q1 = df["amount"].quantile(0.25)
    q3 = df["amount"].quantile(0.75)
    iqr = q3 - q1
    lower_fence = q1 - 1.5 * iqr
    upper_fence = q3 + 1.5 * iqr
    df["is_outlier"] = (df["amount"] < lower_fence) | (df["amount"] > upper_fence)
    outlier_count = int(df["is_outlier"].sum())

    # Step 6: Merge with agent register (left join preserves valid transactions)
    reg_clean = reg_df.drop_duplicates(subset=["agent_id"], keep="first").copy()
    reg_clean["onboarded"] = pd.to_datetime(reg_clean["onboarded"], errors="coerce")

    pre_merge_rows = len(df)
    unknown_agents_before_merge = int((~df["agent_id"].isin(reg_clean["agent_id"])).sum())

    merged = df.merge(
        reg_clean[["agent_id", "county", "onboarded"]],
        on="agent_id",
        how="left",
        suffixes=("", "_agent"),
    )

    unknown_agents_after_merge = int(merged["county"].isna().sum())
    merged["county"] = merged["county"].fillna("Unknown")

    # Format txn_date as ISO string ("YYYY-MM-DD") while keeping clean column order
    merged["txn_date"] = merged["txn_date"].dt.strftime("%Y-%m-%d")

    clean_cols = [
        "txn_id",
        "agent_id",
        "county",
        "txn_type",
        "amount",
        "txn_date",
        "amount_imputed",
        "is_outlier",
        "onboarded",
    ]
    # Keep required core columns cleanly ordered; drop helper onboarded from final flat export if preferred or keep
    clean_df = merged[
        [
            "txn_id",
            "agent_id",
            "county",
            "txn_type",
            "amount",
            "txn_date",
            "amount_imputed",
            "is_outlier",
        ]
    ].copy()

    log: dict[str, Any] = {
        "initial_txn_rows": initial_rows,
        "initial_agent_rows": initial_agents,
        "duplicates_removed": duplicates_removed,
        "exact_duplicates_in_raw": int(dup_exact_mask.sum()),
        "rows_after_dedup": rows_after_dedup,
        "final_txn_rows": len(clean_df),
        "imputed_count": imputed_count,
        "imputation_method": "median by txn_type (fallback overall median)",
        "iqr_stats": {
            "q1": float(q1),
            "q3": float(q3),
            "iqr": float(iqr),
            "lower_fence": float(lower_fence),
            "upper_fence": float(upper_fence),
        },
        "outlier_count": outlier_count,
        "pre_merge_rows": pre_merge_rows,
        "unknown_agent_txns_raw": int(unknown_agent_pre_mask.sum()),
        "unknown_agent_txns_deduped": unknown_agents_before_merge,
        "unknown_agent_txns_post_merge": unknown_agents_after_merge,
        "audit_table": audit_df,
    }
    return clean_df, log
