# Private Google Sheets export setup

1. Create a Google Cloud service account with read-only Google Sheets API access.
2. Enable the Google Sheets API for that project.
3. Share the source spreadsheet with the service account email as **Viewer** (not Editor).
4. In GitHub, open Settings → Secrets and variables → Actions and add a repository secret named `GOOGLE_SERVICE_ACCOUNT_JSON` containing the full service-account JSON key.
5. Keep the spreadsheet set to **Restricted**. Never put the key in the repository or browser.

The exporter fails closed when the secret is missing. It publishes detailed study, exercise, podcast and movie records; sleep and health values are reduced to monthly aggregates. Exercise notes, exact sleep start/end times, article/blog URLs and unused spreadsheet columns are excluded.

Replacing the current JSON does not erase earlier copies from Git history, forks, caches or downloads. Those require a separately approved history-cleanup plan.
