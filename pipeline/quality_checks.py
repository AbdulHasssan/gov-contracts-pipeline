from clean import clean_file, PATH, REQUIRED_COLUMNS

MIN_ROW_RATIO = 0.90  # fail if a new file has under 90% of the last load's contracts


# Run every check; stop the pipeline if any fail
def run_checks(contracts, last_count=None):
    results = []

    # 1. The file actually has data
    n = len(contracts)
    results.append(("has_rows", n > 0, f"{n:,} contracts"))

    # 2. No contract appears twice
    dupes = contracts.duplicated(subset=["department", "procurement_id"]).sum()
    results.append(("no_duplicate_contracts", dupes == 0, f"{dupes:,} duplicates"))

    # 3. Required fields are never empty
    nulls = contracts[REQUIRED_COLUMNS].isna().sum()
    bad = nulls[nulls > 0]
    results.append(("required_fields_filled", len(bad) == 0, f"empty: {bad.to_dict() or 'none'}"))

    # 4. Contract dates are inside the project scope
    out_of_scope = (~contracts["contract_date"].between("2019-01-01", "2025-12-31")).sum()
    results.append(("dates_in_scope", out_of_scope == 0, f"{out_of_scope:,} outside 2019-2025"))

    # 5. Negative totals stay rare (under 0.1% of contracts)
    neg_share = contracts["negative_total"].mean()
    results.append(("few_negative_totals", neg_share < 0.001, f"{neg_share:.3%} negative"))

    # 6. Row count didn't suddenly drop compared with the last successful load
    if last_count:
        ratio = n / last_count
        results.append(("row_count_stable", ratio >= MIN_ROW_RATIO,
                        f"{n:,} vs {last_count:,} last run ({ratio:.0%})"))

    # Print every result, then stop if anything failed
    for name, passed, detail in results:
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: {detail}")

    failed = [name for name, passed, detail in results if not passed]
    if failed:
        raise ValueError(f"Quality checks failed: {failed}")


if __name__ == "__main__":
    contracts, rejects, rows_read = clean_file(PATH)
    run_checks(contracts)