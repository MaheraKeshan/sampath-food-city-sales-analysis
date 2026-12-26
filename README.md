# 🛒 Sampath Food City Sales Analysis

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/CLI-Command--Line%20App-black?style=flat-square" alt="Command-line application"/>
  <img src="https://img.shields.io/badge/Matplotlib-Charts-11557C?style=flat-square" alt="Matplotlib"/>
  <img src="https://img.shields.io/badge/PBKDF2-Password%20Hashing-6BA81E?style=flat-square" alt="PBKDF2 password hashing"/>
  <img src="https://img.shields.io/badge/CSV%20%2B%20SQLite-Storage-orange?style=flat-square" alt="CSV and SQLite storage"/>
  <img src="https://img.shields.io/badge/Tests-Pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white" alt="Pytest"/>
  <img src="https://github.com/MaheraKeshan/sampath-food-city-sales-analysis/actions/workflows/tests.yml/badge.svg" alt="Tests workflow status"/>
  <img src="https://github.com/MaheraKeshan/sampath-food-city-sales-analysis/actions/workflows/windows-package.yml/badge.svg" alt="Windows package workflow status"/>
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT license"/>
</p>

A login-protected sales analysis application for a supermarket network, with a **Python command-line interface and an optional PySide6 desktop application**, built on CSV/SQLite storage and Matplotlib. The GUI is a native Qt Widgets application: it calls Python services in-process (there is no web API or browser-based interface).

Users can record sales and manage the product/branch catalogs according to their role, then produce branch, product, weekly, date-filtered, trend, and network-wide analyses. CSV rows are streamed for analysis; the sales browser deliberately shows only a bounded recent snapshot. The shipped sample data contains no user accounts or default passwords.

**Focus areas:** object-oriented design, SOLID principles, design patterns (Factory, Singleton, Command), clean code, large-file processing, input validation, password security, and automated testing.

---

## 📑 Table of Contents

- [🚀 Project Overview](#-project-overview)
- [✨ Features](#-features)
- [🧰 Technology Stack](#-technology-stack)
- [🧱 Architecture](#-architecture)
- [🔧 Installation and Setup](#-installation-and-setup)
- [🔩 Configuration](#-configuration)
- [📖 Using the Application](#-using-the-application)
- [💾 Data Management](#-data-management)
- [🔒 Security](#-security)
- [🧪 Testing](#-testing)
- [📚 Further Documentation](#-further-documentation)
- [🚧 Project Status](#-project-status)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)
- [👨‍💻 Author](#-author)

---

## 🚀 Project Overview

Sampath Food City is modelled on a Sri Lankan supermarket chain whose branches record every transaction at a point-of-sale system. At the end of each month the data is analysed to support management decisions. Doing that on paper is slow and error-prone, so this project provides a small, reliable tool that does it automatically.

In the CLI, users log in and choose actions from a numbered, role-filtered menu; results are printed as text and some analyses also open charts. The desktop provides a visual dashboard, tables, forms, reports, and maintenance pages for the same in-process services.

The application emphasizes:

- Clear separation between data access, analysis, presentation and the menu.
- Design patterns applied where they solve a real problem, not for decoration.
- Streaming file handling that scales to very large CSV files.
- Defensive input validation: bad data is rejected with a clear message and never saved.
- Secure credential handling with salted password hashes.
- A thorough automated test suite that needs no display and never touches real data.

I built it as a personal project to practise object-oriented design and testing in Python.

## ✨ Features

### 📊 Sales Analysis

- **Branch analysis:** total and average sales for one branch over an inclusive date range, with a histogram.
- **Product analysis:** average, maximum, minimum and median sale amount over an optional date range, with a box plot.
- **Weekly analysis:** network sales for the current Monday-to-Sunday week, with total, average per day and average per sale.
- **Total sales:** number and combined value of sales over an optional date range.
- **All branches:** per-branch totals over an inclusive date range, including branches with no sales, with a bar chart.
- **Detailed reports:** rank products by revenue within a branch, view daily/monthly network trends, and compare branches by sales total.
- Dashboard date ranges show selected-period revenue and transaction counts, plus revenue change against the immediately preceding equal-length period.
- Sales browsing supports text filtering and paging over the latest 5,000 valid rows; analytical reports stream the full dataset.
- Common entry/report flows provide validation and success/error feedback, empty-search states, and accessible names for key tables and filters.
- Leave either date bound blank for an open-ended range; leave both blank to include all dates.
- Export branch, product, network-total, or all-branch summaries to a new CSV file.
- Admin-only data audits flag malformed rows, duplicate IDs, unknown sales references, and legacy/invalid account roles.
- Create timestamped backups and preview/restore validated CSV or SQLite backups; malformed schemas/row shapes are rejected before replacement.
- The desktop service writes metadata-only `audit.jsonl` events for account provisioning, password changes, role/status changes, catalog/sale maintenance, backups, and restores (CLI maintenance activity is not logged there).
- Optional SQLite storage persists data in one local database; on first use it imports the selected CSV files once, retaining CSV as the default backend.

### 📝 Data Entry

- Add new branches, products, and sales (blank fields and duplicate IDs rejected).
- Add sales only for known branches and products; amounts must be finite and positive, and dates are set automatically.
- New records are appended; product renames update the catalog atomically without changing historical sales rows.

### 🔐 Authentication

- Username and password login with three attempts.
- Only signed-in admins and managers can create accounts: admins can create staff, manager, or admin accounts; managers can create staff accounts only.
- There is no public/self-registration portal; staff and other users cannot create accounts.
- PBKDF2-HMAC-SHA256 salted password hashes; no plain-text passwords.
- Hidden password entry and self-service password change after current-password verification.
- Admin account enable/disable and role changes; the last active administrator cannot be disabled or demoted.
- Constant-time hash comparison.
- Role-based permissions for administrators, managers and read-only staff.

### 📦 Large Dataset Handling

- Generator-based CSV reading: one row at a time.
- Optional chunked loading for batch processing.
- Single-pass analyses that work on streams.
- Malformed rows are skipped with a logged warning instead of crashing a run.
- A data generator that creates files of any size.

### ⚙️ Development

- Layered, modular package under `src/`.
- PySide6 desktop workspace with dashboard, searchable/paginated sales, catalogs, reports/charts, account administration, audits, backup/restore, and first-run setup.
- Optional PyInstaller onedir Windows distribution with user data stored separately from the app folder.
- Dependency injection and a headless regression suite (149 pytest tests).
- GitHub Actions runs tests on Python 3.10–3.13 and builds/smoke-tests the Windows package.

---

## 🧰 Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python 3.10+ |
| Desktop GUI | PySide6 / Qt Widgets (optional install extra) |
| Charts | Matplotlib |
| Data Storage | CSV files by default; optional SQLite (`sqlite3`, standard library) |
| Statistics | Python `statistics` module |
| Password Hashing | PBKDF2-HMAC-SHA256 (`hashlib`) |
| Command-line Parsing | `argparse` |
| Testing | Pytest |
| Windows Packaging | PyInstaller onedir (`.[windows]` extra) |
| Continuous Integration | GitHub Actions (Python tests and Windows package smoke test) |
| Version Control | Git and GitHub |

Matplotlib is required for the analysis and charts; PySide6 is an optional dependency for the desktop GUI.

---

## 🧱 Architecture

The application is layered so that each part has one job and depends only on the layer beneath it.

```mermaid
flowchart LR
    CLI["cli.py<br/>terminal interface"] --> CMD["commands.py<br/>Command pattern"]
    GUI["desktop_ui.py<br/>PySide6 / Qt Widgets"] --> APP["desktop_service.py<br/>in-process services"]
    APP --> ANA["analysis.py<br/>pure functions"]
    APP --> STORE["stores.py<br/>RowStore"]
    APP --> AUTH["auth.py<br/>password hashing"]
    CLI --> AUTH
    CMD --> ANA
    CMD --> PLT["plots.py<br/>matplotlib charts"]
    CMD --> STORE["stores.py<br/>RowStore"]
    CMD --> RPT["reporting.py<br/>CSV exports"]
    AUTH --> STORE
    STORE --> CSV[("CSV files<br/>default")]
    STORE --> DB[("SQLite database<br/>optional")]
    LOAD["data_loader.py<br/>CSV loader"] --> STORE
```

```mermaid
classDiagram
    direction TB
    class DataLoader {
        <<abstract>>
        +file_path
        +iter_rows()* Iterator
        +load_data() list
        +load_data_in_chunks(chunk_size) Iterator
    }
    class CSVDataLoader {
        +iter_rows() Iterator
    }
    class DataLoaderFactory {
        <<singleton>>
        +register(extension, loader_class)$
        +create_loader(file_path) DataLoader
    }
    DataLoader <|-- CSVDataLoader
    DataLoaderFactory ..> DataLoader : creates
    class AppContext {
        +paths
        +show_plots
        +input_fn
        +output_fn
        +today_fn
        +rows(file_path)
        +sales() Iterator
    }
    AppContext --> DataLoaderFactory : uses
    class Command {
        <<abstract>>
        +context
        +execute()*
    }
    Command --> AppContext : receives
    Command <|-- AddBranchCommand
    Command <|-- AddSaleCommand
    Command <|-- MonthlySalesAnalysisCommand
    Command <|-- PriceAnalysisCommand
    Command <|-- WeeklySalesAnalysisCommand
    Command <|-- TotalSalesAmountAnalysisCommand
    Command <|-- AllBranchesMonthlySalesAnalysisCommand
```

### Main Application Components

| Component | Responsibility |
|---|---|
| `src/sampath_sales/cli.py` | Argument parsing, login loop and terminal menu |
| `src/sampath_sales/desktop.py` | PySide6 desktop application startup and storage selection |
| `src/sampath_sales/desktop_ui.py` | Qt Widgets, dialogs, tables, reports, charts, and navigation |
| `src/sampath_sales/desktop_service.py` | In-process use cases shared with desktop widgets, using existing analysis/storage/auth |
| `src/sampath_sales/commands.py` | `AppContext` and one `Command` class per terminal menu action |
| `src/sampath_sales/analysis.py` | Pure analysis functions and result objects (no I/O) |
| `src/sampath_sales/plots.py` | Matplotlib charts, imported lazily |
| `src/sampath_sales/data_loader.py` | `DataLoader`, `CSVDataLoader` and the singleton `DataLoaderFactory` |
| `src/sampath_sales/storage.py` | Safe CSV creation, appending, and atomic row updates |
| `src/sampath_sales/stores.py` | Shared row-store interface with CSV and optional SQLite implementations |
| `src/sampath_sales/reporting.py` | CSV report creation without overwrites, with spreadsheet-safe text |
| `src/sampath_sales/maintenance.py` | Data integrity audits, metadata-only JSONL audit events, CSV backup preview/restore, and timestamped backup creation |
| `src/sampath_sales/auth.py` | Password hashing, verification and authentication |
| `src/sampath_sales/config.py` | File locations and CSV headers |
| `scripts/generate_sample_data.py` | Sample and large-dataset generator |
| `tests/` | Automated test suite |
| `docs/` | Architecture and cleanup notes, plus original design artifacts |

### Design Patterns and Principles at a Glance

| Pattern / principle | Where it is used |
|---|---|
| **Factory** | `DataLoaderFactory.create_loader()` picks a loader from the file extension |
| **Singleton** | `DataLoaderFactory` has exactly one shared instance |
| **Command** | Every menu action is a `Command` subclass with `execute()` |
| **Single responsibility** | Analysis maths, charts, storage, login and menu are separate modules |
| **Open/closed** | New file type: `DataLoaderFactory.register(...)`. New menu action: one `Command` subclass and one `MENU` entry |
| **Liskov substitution** | Any `DataLoader` or `Command` subclass can replace its base class |
| **Interface segregation** | Loaders only read; writing lives separately in `storage.py` |
| **Dependency inversion** | Commands receive input, output, clock and paths through `AppContext` |

This README summarizes the principles and patterns used here; [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) describes the implementation and how to extend it.

### Project Structure

```text
.
├── .github/workflows/tests.yml          CI: pytest on Python 3.10-3.13
├── .github/workflows/windows-package.yml CI: build and smoke-test Windows app
├── src/sampath_sales/                   application package
├── tests/                               pytest suite
├── scripts/generate_sample_data.py      sample / performance data generator
├── scripts/build_windows.ps1            PyInstaller onedir package build
├── scripts/launch_desktop.py            frozen-app entry point
├── data/                                sample CSV files (no accounts)
├── docs/                                architecture and release checklists
├── examples/clean_code/          before/after clean-code examples
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

---

## 🔧 Installation and Setup

### Requirements

- Python 3.10 or newer (the GitHub Actions suite runs on Python 3.10, 3.11, 3.12, and 3.13)
- pip
- Git
- A desktop session if you want charts to open (otherwise use `--no-plots`)

### 1. Clone the Repository

```bash
git clone https://github.com/MaheraKeshan/sampath-food-city-sales-analysis.git

cd sampath-food-city-sales-analysis
```

### 2. Create a Virtual Environment

**Windows PowerShell**

```powershell
python -m venv .venv

.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again. In Command Prompt use `.venv\Scripts\activate`.

**macOS / Linux**

```bash
python -m venv .venv

source .venv/bin/activate
```

### 3. Install the Application

```bash
python -m pip install -e .
```

For development and testing:

```bash
python -m pip install -e ".[dev]"
```

To include the optional desktop GUI as well:

```bash
python -m pip install -e ".[gui]"
```

### 4. Start the Application

```bash
sampath-sales
```

If the command is not found, run it as a module:

```bash
python -m sampath_sales
```

Start the PySide6 desktop workspace (install `.[gui]` first):

```bash
sampath-sales-desktop
```

The desktop app accepts the storage options described below (for example, `sampath-sales-desktop --storage sqlite`). The shipped `data/users.csv` contains only its header. On the first desktop launch against an empty user store, a local first-administrator form asks you to choose a username and password.

For the CLI, bootstrap the first administrator from a terminal:

```bash
sampath-sales --setup-admin
```

The CLI asks for a username and prompts for the password twice without echoing it, then continues to the login prompt. First-admin setup is permitted only while the selected user store is empty. There is no built-in account/password and no public registration. Once signed in, admins can provision staff, managers, and admins; managers can provision staff only.

### Windows Portable Desktop Package

Build the portable onedir application on a Windows build machine with Python and internet access:

```powershell
.\scripts\build_windows.ps1
```

The script installs the `.[windows]` extra (PySide6 Essentials and PyInstaller) and writes `dist/SampathSalesDesk/`. Distribute the **entire folder**, usually as a ZIP; the target machine does not need Python, and copying only the `.exe` is not sufficient. This is a portable folder distribution, not an MSI installer, and it is not code-signed by this project.

When frozen, the app stores its CSV files or SQLite database under `%LOCALAPPDATA%\Sampath Food City\Sales Desk` by default—not beside the executable. Replacing the app folder during an update therefore leaves user data in place, provided the LocalAppData folder is not deleted. An explicit `--data-dir` takes precedence; otherwise `SAMPATH_DATA_DIR` overrides the packaged default. An empty selected user store opens first-admin setup.

The `Windows desktop package` GitHub Actions workflow builds the app, imports the packaged GUI modules in a smoke test, and uploads the artifact for 14 days. This is not a full interactive GUI or update-retention test. Use [`docs/WINDOWS_RELEASE_CHECKLIST.md`](docs/WINDOWS_RELEASE_CHECKLIST.md) for the clean-machine install, first-run, backup/restore, upgrade, and data-retention checks before a release.

### 5. Generate Fresh Data (Optional)

The shipped sales sample ends on 15 December 2024, so it has no sales for the current week. Generate separate fresh sample data with:

```bash
python scripts/generate_sample_data.py --rows 200 --output-dir fresh_data
```

The generator overwrites all four CSV files in its output directory and writes `users.csv` with a header only. **Do not point it at a data directory you need to keep**; use a new directory or back up the existing one first. To use this sample, launch the desktop with `sampath-sales-desktop --data-dir fresh_data` (first launch opens setup), or initialize it for the CLI with `sampath-sales --data-dir fresh_data --setup-admin`.

---

## 🔩 Configuration

### CLI Options (`sampath-sales`)

| Option | Description |
|---|---|
| `--data-dir PATH` | Data folder (default: `$SAMPATH_DATA_DIR`, otherwise `./data`) |
| `--storage` | Choose `csv` (default) or `sqlite` storage |
| `--database PATH` | SQLite file path; only valid with `--storage sqlite`, otherwise `<data-dir>/sampath_sales.sqlite3` |
| `--no-plots` | Print results without opening chart windows |
| `--setup-admin` | Prompt for the first admin on an empty user store, then proceed to login |
| `--version` | Print the application version and exit |
| `-h`, `--help` | Show help and exit |

### Desktop Launcher Options (`sampath-sales-desktop`)

| Option | Description |
|---|---|
| `--data-dir PATH` | Data folder override |
| `--storage` | Choose `csv` (default) or `sqlite` storage |
| `--database PATH` | SQLite file path; only valid with `--storage sqlite` |
| `--setup-admin` | Console bootstrap for an empty store when launched from an interactive terminal; normal desktop use opens a GUI setup form automatically |
| `-h`, `--help` | Show help and exit |

For terminal-first setup, prefer `sampath-sales --setup-admin`; it prompts securely and then offers the CLI login.

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `SAMPATH_DATA_DIR` | `data` | Folder holding the CSV files, used when `--data-dir` is not given |
| `MPLBACKEND` | Matplotlib default | Set to `Agg` to run on a machine with no display |

Use the existing CSV files by default, or opt into SQLite explicitly:

```bash
sampath-sales --no-plots
sampath-sales --storage sqlite --no-plots
sampath-sales --storage sqlite --database ./private/sales.sqlite3 --no-plots
```

On first SQLite launch, the four CSV files in `--data-dir` (or the configured default directory) are imported once. Thereafter, SQLite is authoritative: additions and product updates are saved in the database, and later CSV edits are not re-imported. Backups from the SQLite maintenance menu contain a consistent database copy; CSV mode continues to back up the four CSV files. Keep database files private because they contain user credential hashes. The default local database path is Git-ignored.

### Data Generator Options

```bash
python scripts/generate_sample_data.py [options]
```

| Option | Default | Description |
|---|---|---|
| `--rows N` | `200` | Number of sales rows to create |
| `--output-dir PATH` | `data` | Where to write the CSV files |
| `--seed N` | random | Seed for repeatable data |
| `--end-date YYYY-MM-DD` | today | Latest sale date |
| `--days N` | `30` | Spread sales across this many days |

Example: create a one-million-row dataset in a separate folder and analyse it:

```bash
python scripts/generate_sample_data.py --rows 1000000 --output-dir large_data
sampath-sales --data-dir large_data --setup-admin --no-plots  # first run only; prompts for first admin, then login
sampath-sales --data-dir large_data --no-plots                # later runs
```

CSV rows are streamed rather than loaded into a single list. Memory use depends on the selected analysis and the number of distinct groups/periods it aggregates. The `large_data/` folder is ignored by Git.

---

## 📖 Using the Application

### Desktop Workspace

Start `sampath-sales-desktop` after installing `.[gui]`. Sign in with an account created during first-run setup or provisioned by an admin/manager. The desktop is a Qt Widgets application; it uses model/view tables and calls service methods in-process rather than communicating with a server.

- **Dashboard:** choose inclusive start/end dates to view revenue and transaction counts; the revenue percentage is compared with the immediately preceding interval of the same length. The current Monday–Sunday week and up to eight recent valid sales are also shown.
- **Sales:** search branch/product/amount/date and page through a bounded snapshot of the latest 5,000 valid transactions (50, 100, or 250 rows per page). Reports use the full dataset, not just this snapshot. Staff can browse but cannot add sales.
- **Catalogs:** admins add branches/products and rename products. Renaming changes the catalog name, not historical sale rows.
- **Reports:** run a network total, branch comparison, daily or monthly trend, or product ranking for a branch. Choose inclusive date filters where supported and export the displayed results to a new CSV file; exports refuse to overwrite an existing file.
- **User accounts:** admins can create staff/manager/admin users, managers can create staff only. Admins can change roles and enable/disable accounts; the last active admin cannot be demoted or disabled. Staff do not see account administration.
- **Data maintenance (admins):** audit the selected store, create a timestamped backup, or preview a CSV import/backup restore before confirming. A restore replaces current users, catalogs, and sales. Sign out and back in after a restore so the active account state is reloaded.
- **Account/session:** use **Change password** to rotate your password after verifying the current one; use **Sign out** to return to login. The workspace refresh button reloads the current page.

### CLI Menu

After logging in, CLI users see only the menu actions allowed for their role. The full admin menu is:

```text
===== Main Menu (admin) =====
1. Add a New Branch
2. Add a New Sale
3. Sales Analysis of a Specific Branch
4. Product Sales Analysis
5. Weekly Sales Analysis of Supermarket Network
6. Total Sales Analysis
7. Sales Analysis of All Branches
8. Export a Sales Report to CSV
9. Add a New Product
10. Update a Product
11. Detailed Sales Reports
12. Data Audit and Backup
13. Log out
```

Close a chart window to return to the menu.

### Menu Reference

| Option | Prompts | Output | Chart |
|---|---|---|---|
| 1 Add a New Branch | Branch ID, name, location | Confirmation | None |
| 2 Add a New Sale | Branch ID, product ID, amount | Confirmation (date set to today) | None |
| 3 Branch analysis | Branch ID, start date, end date | Total and average sales | Histogram |
| 4 Product analysis | Product ID, start date, end date | Average, maximum, minimum, median | Box plot |
| 5 Weekly analysis | None | Week range, total, average per day, average per sale | None |
| 6 Total sales | Start date, end date | Number of sales and total value | None |
| 7 All branches | Start date, end date | Total per branch | Bar chart |
| 8 Export report | Report type, optional ID, start date, end date, new CSV path | Writes a summary without overwriting existing files | None |
| 9 Add a New Product | Product ID, product name | Confirmation | None |
| 10 Update a Product | Product ID, new product name | Confirmation | None |
| 11 Detailed reports | Report type, relevant ID/granularity, date range | Ranked product sales, daily/monthly trends, or branch comparison | None |
| 12 Data audit and backup | Audit or backup; backup destination if selected | Data-quality findings or timestamped backup location | None |
| 13 Log out | None | Ends the session | None |

### Example: Branch Analysis

Date filters are inclusive. Leave either bound blank for an open-ended range, or leave both blank for all dates.

```text
Enter your choice (1-13): 3
Enter Branch ID: B001
Enter start date YYYY-MM-DD (blank for no lower bound): 2024-12-01
Enter end date YYYY-MM-DD (blank for no upper bound): 2024-12-31

===== Sales Analysis - Branch B001 (2024-12-01 to 2024-12-31) =====
Total Sales: 243,496.54 LKR
Average Sales: 12,815.61 LKR
```

### Example: Product Analysis

```text
===== Price Analysis - Product P001 =====
Average Price: 13,728.75 LKR
Maximum Price: 24,848.56 LKR
Minimum Price: 188.29 LKR
Median Price: 14,467.83 LKR
```

### Example: Export a Network Total CSV

```text
Enter your choice (1-13): 8
===== Export Sales Report =====
1. One branch summary
2. One product summary
3. Network total summary
4. Totals for all branches
Choose report type (1-4): 3
Enter start date YYYY-MM-DD (blank for no lower bound): 2024-12-01
Enter end date YYYY-MM-DD (blank for no upper bound): 2024-12-31
Enter new .csv report path: reports/december-total.csv
Report exported to reports/december-total.csv
```

Exports create a new CSV file and refuse to overwrite an existing file.

### Example: Product Revenue Ranking

```text
Enter your choice (1-13): 11
===== Detailed Sales Reports =====
1. Product revenue by branch
2. Network sales trend
3. Branch comparison
Choose report type (1-3): 1
Enter Branch ID: B001
Enter start date YYYY-MM-DD (blank for no lower bound): 2024-12-01
Enter end date YYYY-MM-DD (blank for no upper bound): 2024-12-31

===== Product Revenue: Branch B001 (2024-12-01 to 2024-12-31) =====
1. P001 - Rice: 30,000.00 LKR revenue, 4 sales, 7,500.00 LKR average
2. P005 - Tea: 20,000.00 LKR revenue, 3 sales, 6,666.67 LKR average
```

### Example: Audit and Back Up Data

The example below shows the CLI in CSV mode. With SQLite selected, the CLI uses the same maintenance action but creates a consistent SQLite database backup even though the legacy menu label says “CSV”.

```text
Enter your choice (1-13): 12
===== Data Maintenance =====
1. Audit CSV data
2. Back up all CSV data
Choose an action (1-2): 1
Rows scanned: 212
Data audit passed. No issues found.

Enter your choice (1-13): 12
Choose an action (1-2): 2
Backup folder [backups]:
Backup created at backups/backup-20261226T000000000000Z
```

Backups include password hashes and other business data. Store them in a private, protected location.

### Example: Weekly Analysis

```text
===== Weekly Sales Analysis - Supermarket Network =====
Week: 2026-12-14 to 2026-12-20
Total Sales for the Week: 102,318.48 LKR
Average Daily Sales: 14,616.93 LKR
Average Sale Value: 10,231.85 LKR
```

The week runs Monday to Sunday and includes both end dates. "Average Daily Sales" is the week's total divided by 7; "Average Sale Value" is the mean of a single sale.

### Example: All Branches

```text
===== Sales Analysis of All Branches =====
Branch ID: B001, Total Sales: 653,767.36 LKR
Branch ID: B002, Total Sales: 484,302.45 LKR
Branch ID: B003, Total Sales: 597,381.26 LKR
Branch ID: B004, Total Sales: 641,261.90 LKR
```

The figures above come from the shipped sample data (weekly figures from freshly generated data) and will differ with your own data.

### Example: Rejected Input

```text
===== Add New Sale =====
Enter Branch ID: B001
Enter Product ID: P999
Enter Amount Sold (LKR): 100
Unknown Product ID 'P999'. Nothing was saved.
```

---

## 💾 Data Management

CSV is the default backend: the four CSV files live in the selected data directory (source installs default to `./data`), and missing files are created with their headers. SQLite is an opt-in backend; its `users`, `branches`, `products`, and `sales` tables mirror these schemas. On first use, SQLite imports the configured CSVs once; after that, SQLite is authoritative and later CSV edits are not synchronized automatically.

On a frozen Windows package, the default data directory is `%LOCALAPPDATA%\Sampath Food City\Sales Desk` so updates to the application folder do not overwrite user data. An explicit `--data-dir` overrides this, otherwise `SAMPATH_DATA_DIR` overrides the packaged default.

| File | Columns |
|---|---|
| `users.csv` | `Username, Password, Role` (PBKDF2-SHA256 hash and role: `admin`, `manager`, or `staff`) |
| `branches.csv` | `Branch ID, Branch Name, Location` |
| `products.csv` | `Product ID, Product Name` |
| `sales.csv` | `Branch ID, Product ID, Amount Sold, Date` |

`Amount Sold` is the value of the sale in LKR. Dates are `YYYY-MM-DD` (the older `MM/DD/YYYY` form is also read).

### Validation Rules

**Adding a branch**

- Branch ID, name and location are all required.
- Branch IDs must be unique.

**Adding a sale**

- The branch must already exist.
- The product must exist in `products.csv`.
- The amount must be a finite number greater than zero (`abc`, `nan`, `inf`, `0` and negatives are rejected).
- The date is set automatically to today.

**Reading data**

- Blank lines and header rows are ignored.
- Rows with the wrong number of columns, non-numeric or negative amounts, or unreadable dates are skipped, and a warning is logged.
- A missing or empty file yields no rows instead of an error.

### How Writes Work

New branch, product, and sales records are appended in CSV mode. Product renames replace the catalog row atomically; historical sale rows keep their product IDs. SQLite uses transactions for writes and has the additional atomic safeguards used for first-admin setup and last-admin role/status changes.

### Backups, Restore, and CSV Import

Only admins can run data audits and create backups. The CLI maintenance menu supports audit and backup; the desktop maintenance page additionally supports preview/restore and CSV import into SQLite. Backups are written to a new timestamped subfolder and do not overwrite older backups:

- CSV mode: the folder contains `users.csv`, `branches.csv`, `products.csv`, and `sales.csv`.
- SQLite mode: the folder contains a consistent copy of the selected database file made with SQLite's backup API.

Choose **Preview import / restore** to validate the source before replacing current data. A CSV bundle must contain all four files with supported headers and structurally valid rows. Structural/schema errors are rejected; the preview also shows data-audit findings such as duplicate IDs or unknown references, which an admin should review before proceeding. Audit screens show up to 100 issue details at a time while retaining the full finding count and indicating when details were truncated. In CSV mode, the bundle restores the four CSV files. In SQLite mode, a SQLite backup restores the database, while a CSV bundle imports/replaces its four tables in one transaction. Restore is destructive: back up current data first, review the preview, and cancel if the source is not the intended one. Sign out/in after a successful restore because the user store may have changed.

### Audit Log

The desktop service appends metadata-only JSON Lines events to `audit.jsonl` in the selected data directory. It records first-admin setup, account creation, password changes, account role/status changes, sale/catalog edits, audit runs, backup creation, and restore/import. Entries contain actor/target identifiers and action metadata, not passwords or password hashes. The terminal menu's ordinary data edits, audits, and backups are **not currently written** to this log. The log is **not included** in CSV/SQLite backups and is not replaced by restoring data; retain/copy it separately if required for operations or investigations. It is a plain local file, not tamper-proof against someone with filesystem access.

### Adding and Managing Users

There is no public/self-registration portal. First-admin setup is available only while the selected user store is empty: the desktop opens a local setup form, while `sampath-sales --setup-admin` is the terminal bootstrap. There are no shipped demo accounts. In the desktop account page, admins can create `staff`, `manager`, and `admin` accounts; managers can create `staff` accounts only; staff and signed-out users cannot provision accounts. The CLI has no general user-provisioning screen.

Usernames are normalized to lowercase and must be 3–32 characters, start with a letter or number, and then contain only letters, numbers, `.`, `_`, or `-`. Passwords must be 12–128 characters and not blank; no separate uppercase/symbol composition rule is enforced. They are PBKDF2-hashed before storage. Users can change their own password after verifying the current password. Admins can change roles and enable/disable accounts; they cannot disable themselves or disable/demote the last active admin. There is no password-reset or recovery flow. Legacy two-column user rows and unrecognized roles default to the read-only `staff` role.

When SQLite is selected, editing the CSV after its one-time import does not update database accounts. The CSV data generator resets the output `users.csv` to a header-only file; use a separate output directory and back up real data before generating sample files.

---

## 🔒 Security

### Password Security

- New passwords are stored as PBKDF2-HMAC-SHA256 hashes using 200,000 iterations and a random 16-byte salt per account (the verifier caps accepted iteration counts to limit hostile inputs).
- Plain-text passwords are never stored; hash comparison uses a constant-time comparison, and malformed/disabled-account hashes do not authenticate.
- Password entry is hidden in terminal prompts and GUI fields.
- CLI and desktop login allow three attempts per login dialog/session; after the third failed attempt, login closes.

### Role-Based Access

The table below describes the **desktop** workspace capabilities. The CLI has its own role-filtered numbered menu and supports only first-admin bootstrap for account setup; it has no account-management or password-change screen.

| Capability | Admin | Manager | Staff |
|---|---:|---:|---:|
| Browse sales, dashboard, and reports | Yes | Yes | Yes |
| Record sales | Yes | Yes | No |
| Add/edit branch and product catalogs | Yes | No | No |
| Provision accounts (desktop) | Any supported role | Staff only | No |
| Change other accounts' role/status (desktop) | Yes | No | No |
| Run audits and create backups | Yes | No | No |
| Restore/import data (desktop maintenance page) | Yes | No | No |
| Change own password after verifying current password (desktop) | Yes | Yes | Yes |

Admins cannot disable themselves or disable/demote the last active admin. There is no public registration portal. Permissions are checked in the service/command layer, not granted merely by hiding UI controls. Legacy two-column user rows and unrecognized roles default to `staff` permissions. The CLI shows only authorized menu actions and rejects direct attempts to select unavailable actions.

### Input Handling

- Every user-supplied value is validated before it is written.
- Data files are parsed with the `csv` module, never evaluated.
- Malformed rows are skipped rather than trusted.

### Known Limitations

- The first admin is set up locally on an empty user store (desktop form) or with `sampath-sales --setup-admin` (terminal). Protect the OS account and data directory: a person with filesystem access can alter local files and bypass application-level roles.
- CSV and SQLite files are not encrypted. Backups contain user password hashes and business data; store them in a restricted location and do not distribute populated test data.
- `audit.jsonl` is useful operational history, but is a plain local file, is not bundled into application backups, and can be edited/deleted by someone with filesystem permissions.
- CSV storage is intended for one active writer. SQLite transactions are preferable when more than one local application instance may write, but this remains a local application—not a hosted multi-user service.
- There is no supported account recovery/reset workflow. Keep at least one active administrator account and protect backups; an admin must sign in to provision accounts.

---

## 🧪 Testing

Install the development dependencies, then run the whole suite:

```bash
python -m pip install -e ".[dev]"
python -m pytest -v
```

Run one file:

```bash
python -m pytest tests/test_commands.py -v
```

On a machine with no display:

```bash
MPLBACKEND=Agg python -m pytest        # macOS / Linux
$env:MPLBACKEND="Agg"; python -m pytest  # Windows PowerShell
```

### Test Files

| File | Tests | Covers |
|---|---:|---|
| `tests/test_cli.py` | 25 | Authentication, hashing, disabled accounts, role menus, bootstrap path, CLI sessions, and SQLite persistence |
| `tests/test_commands.py` | 45 | Business entry, analyses, validation, exports, detailed reports, and chart behavior |
| `tests/test_data_loader.py` | 31 | CSV loading/chunking, factory, streaming, date/amount validation, and large datasets |
| `tests/test_desktop_cli.py` | 4 | Desktop launcher options and package smoke switch parsing |
| `tests/test_desktop_service.py` | 25 | Provisioning policy, password changes, last-admin protection, dashboard comparisons, backups/imports, and CSV/SQLite persistence |
| `tests/test_maintenance.py` | 8 | Audit findings, CSV backup preview/restore, and header/shape validation |
| `tests/test_reporting.py` | 3 | CSV serialization, spreadsheet-safe text, and overwrite protection |
| `tests/test_sample_data_generator.py` | 1 | Generator creates no default login accounts |
| `tests/test_stores.py` | 7 | CSV/SQLite uniqueness, import, persistence, backup, and path safety |
| **Total** | **149** |

### Test Coverage Areas

- Login success/failure/three-attempt behavior, first-admin bootstrap, role limits, disabled-account rejection, and password-hash validation.
- Password rotation, account enable/disable/role changes, and protection of the final active admin in both CSV and SQLite stores.
- Branch/product/sale validation, date-range analyses, rankings/trends, and role-appropriate CLI menus.
- CSV reporting, spreadsheet-safe export values, and overwrite protection.
- CSV/SQLite seeding, transaction persistence, uniqueness, backup/restore, and validated CSV imports.
- Data audits for malformed rows, duplicate keys, invalid accounts, and unknown sales references.
- Dashboard period comparisons and fixed-date analysis logic.
- Chart functions (drawn on the non-interactive `Agg` backend) and streaming over 100,000 rows.
- Factory extensibility and singleton behavior.

Tests run against temporary folders with scripted input and a fixed date, so they never touch your real data, need no display, and give the same result every day.

The test files and coverage areas above document the current test plan and regression coverage.

---

## 📚 Further Documentation

| Document | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layers, data structures, large-file strategy, how to extend |
| [docs/WINDOWS_RELEASE_CHECKLIST.md](docs/WINDOWS_RELEASE_CHECKLIST.md) | Clean-install, first-run, backup/restore, update, and data-retention release checks |
| [docs/CLEANUP_NOTES.md](docs/CLEANUP_NOTES.md) | History: what each original file became and which bugs were fixed |
| [examples/clean_code/](examples/clean_code/README.md) | Runnable before/after clean-code examples |

---

## 🚧 Project Status

The repository currently includes the CLI, PySide6 desktop application, CSV and SQLite stores, role-based provisioning, reporting, data-maintenance tools, and the Windows portable build workflow. The repository's headless suite contains 149 pytest tests; CI runs it on Python 3.10–3.13 and builds/smoke-tests the Windows onedir app.

The Windows workflow verifies that the packaged app builds and that GUI modules can import in the packaged environment. It does **not** automate first-run dialog interactions or a full user-profile update/retention test; release owners should complete the manual procedure in [`docs/WINDOWS_RELEASE_CHECKLIST.md`](docs/WINDOWS_RELEASE_CHECKLIST.md).

User provisioning is available in the desktop account page and through the one-time empty-store CLI bootstrap; there is intentionally no public/self-registration flow and no general CLI user-management menu.

---

## 🤝 Contributing

Contributions, suggestions and improvements are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Add or update tests.
5. Run the test suite.
6. Submit a pull request with a clear description.

Please keep changes focused and include tests for new functionality.

---

## 📄 License

This project is released under the MIT License. See the [LICENSE](./LICENSE) file for details.

---

## 👨‍💻 Author

**Mahera Keshan**

- GitHub: [@MaheraKeshan](https://github.com/MaheraKeshan)
- Repository: [sampath-food-city-sales-analysis](https://github.com/MaheraKeshan/sampath-food-city-sales-analysis)

If you find this project useful, consider giving the repository a ⭐.
