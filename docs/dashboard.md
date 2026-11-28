# RetailOne Analytics

Run `bash scripts/start_dashboard.sh` with the existing dashboard virtual environment and Analytics PostgreSQL available. Open http://localhost:8501. Stop the previous Streamlit process before starting a new one.

Six pages: executive, sales, finance, inventory, SCD2 and platform monitoring. CSV exports reflect displayed filters. Sales use UTC sale creation dates; finance uses payment creation cohorts with cumulative refunds, not settlement cash flow. Inventory balances are current across all dates; movement dates filter only movements. Product categories use current Gold attributes. Historical dimension coverage begins at observed CDC. Operational evidence comes from local audit.json and runs.jsonl, not live broker queries. No pipeline is triggered by the dashboard. Database reads use analytics_readonly and a read-only repeatable-read transaction. Gold rebuilds are not globally atomic; avoid reading during pipeline execution. Synthetic data only.

Validation: Python syntax checked in packaging environment; interactive UI and database queries require local acceptance. Existing dependencies retained.

## Presentation revision

UUID values are converted to canonical text at query ingestion. Technical identifiers remain in CSV and expandable tables. Business fields are prioritized, monetary values formatted for Brazilian readers, and raw monitoring JSON is expandable. A dark Streamlit theme is provided. No database or pipeline changes are required.
