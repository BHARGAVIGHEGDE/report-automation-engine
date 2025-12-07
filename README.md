# Report Processor – Automated SQL-Based Report Generator

A Python application that runs SQL scripts, reads files from configured physical paths, generates timestamped CSV reports, zips multiple CSVs (if present), and emails the final ZIP to recipients defined in `config.py`.

You can run this project in two ways:

- Automatic (recommended): use Windows Task Scheduler to run the processor on a schedule (for example, at the start of each month).
- Manual (GUI): launch `run_report_processor.bat` and use the Tkinter interface to choose paths and trigger processing.

## What the application does

1. Runs the configured SQL script(s) against the database specified in `config.py`.
2. Reads files and/or input data from all physical paths listed in `config.py`.
3. For each path, saves SQL output / results to a timestamped CSV file.
4. If multiple CSVs are generated in a run, they are zipped together into a single archive.
5. Sends an email with the ZIP attached to the recipients listed in `config.py`. The email subject and body use `EMAIL_SUBJECT` and `EMAIL_BODY` from `config.py`.

## Quick usage

Manual (GUI):

```powershell
.\run_report_processor.bat
```

Automatic (Task Scheduler): create a task that runs the batch file (example below).

## Configuration (edit `config.py`)

| Setting | Purpose |
|---|---|
| `DEFAULT_CONNECTION_STRING` | ODBC connection string for your SQL Server / DB |
| `DEFAULT_PHYSICAL_PATHS` | List (or comma/semicolon-separated entries) of folders to process |
| `DEFAULT_EMAIL_ADDRESS` | Recipient email(s) (comma/semicolon-separated) |
| `EMAIL_FROM` | Sender email address |
| `EMAIL_SUBJECT` | Email subject template (supports placeholders) |
| `EMAIL_BODY` | Email body template (supports placeholders) |
| `SENDGRID_API_KEY` or SMTP details | API key or SMTP settings used to send email |
| `OUTPUT_FOLDER_PREFIX` | Prefix used for generated report folders |

> Security note: do not commit secrets (API keys, passwords) to source control. Prefer environment variables or a secrets manager.

## Installation

Install dependencies automatically with the helper, or use pip:

```powershell
.\install_packages_fast.bat
# or
python -m pip install -r requirements.txt
```

Then run the app:

```powershell
.\run_report_processor.bat
```

`run_report_processor.bat` validates Python and required packages, runs `test_installation.py`, and starts `main.py`.

## Scheduling with Windows Task Scheduler

To run the processor automatically (for example, at the start of each month):

1. Open Task Scheduler → Create Task.
2. On the General tab, give it a name (e.g., " Auto - Monthly Report"). Choose "Run whether user is logged on or not" if desired.
3. On the Triggers tab, add a new trigger (Monthly → Day 1, or your preferred schedule).
4. On the Actions tab, add an action:

   - Program/script: `cmd.exe`
   - Add arguments: `/c "C:\Path\To\run_report_processor.bat"`
   - Start in (optional): `C:\Path\To\auto`

5. Adjust Conditions/Settings as needed (e.g., retry, stop if runs longer than...).

This will: run the SQL, create CSV(s), zip them, and send the zipped report by email automatically.

## Output

Each run produces:

- One or more CSV files (one per configured path or result set).
- A ZIP file containing all CSVs (if multiple CSVs exist).
- An email sent to `DEFAULT_EMAIL_ADDRESS` with the ZIP attached and the body text from `EMAIL_BODY`.

## Example: manual testing steps

1. Ensure `config.py` is configured (DB connection, `DEFAULT_PHYSICAL_PATHS`, email settings).
2. Install dependencies: `.\install_packages_fast.bat`.
3. Run: `.\run_report_processor.bat` and use the GUI to run a job.
4. Verify generated CSV(s) and ZIP in the repository folder and check `report_processor.log` for details.

## Summary

This tool automates SQL execution, file-based data processing, CSV export, zipping, and email delivery. Use Task Scheduler for hands-free scheduled runs (monthly or otherwise), or run manually via the GUI when you need ad-hoc reports.
