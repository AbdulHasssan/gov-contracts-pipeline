from clean import (load_data, drop_columns, rename_columns, clean_dates,
                   clean_numbers, fill_missing_ids, latest_version, standardize_vendors,
                   add_fiscal_year, add_flags, split_rejects,
                   PATH, REQUIRED_COLUMNS)


# Run every check; stop the pipeline if any fail
def run_checks(contracts):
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

    # Print every result, then stop if anything failed
    for name, passed, detail in results:
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: {detail}")

    failed = [name for name, passed, detail in results if not passed]
    if failed:
        raise ValueError(f"Quality checks failed: {failed}")


if __name__ == "__main__":
    df = load_data(PATH)
    df = drop_columns(df)
    df = rename_columns(df)
    df = clean_dates(df)
    df = clean_numbers(df)
    df = fill_missing_ids(df)
    contracts = latest_version(df)
    contracts = standardize_vendors(contracts)
    contracts = add_fiscal_year(contracts)
    contracts = add_flags(contracts)
    contracts, rejects = split_rejects(contracts)
    run_checks(contracts)