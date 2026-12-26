# 🛒 Sampath Food City Sales Analysis

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/CLI-Command--Line%20App-black?style=flat-square" alt="Command-line application"/>
  <img src="https://img.shields.io/badge/Matplotlib-Charts-11557C?style=flat-square" alt="Matplotlib"/>
  <img src="https://img.shields.io/badge/PBKDF2-Password%20Hashing-6BA81E?style=flat-square" alt="PBKDF2 password hashing"/>
  <img src="https://img.shields.io/badge/CSV%20%2B%20SQLite-Storage-orange?style=flat-square" alt="CSV and SQLite storage"/>
  <img src="https://img.shields.io/badge/Tests-Pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white" alt="Pytest"/>
  <img src="https://github.com/MaheraKeshan/sampath-food-city-sales-analysis/actions/workflows/tests.yml/badge.svg" alt="Tests workflow status"/>
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT license"/>
</p>

A secure, login-protected sales analysis application for a supermarket network, with a **Python command-line interface and an optional PySide6 desktop GUI**, built on CSV/SQLite storage and Matplotlib.

Managers can record branches and sales, then produce branch, product, weekly and network-wide analyses with charts. Data is streamed from disk, so the same code handles a 200-row demo file and a million-row dataset in a few megabytes of memory.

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
- [🚧 Development Roadmap](#-development-roadmap)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)
- [👨‍💻 Author](#-author)

---

## 🚀 Project Overview

Sampath Food City is modelled on a Sri Lankan supermarket chain whose branches record every transaction at a point-of-sale system. At the end of each month the data is analysed to support management decisions. Doing that on paper is slow and error-prone, so this project provides a small, reliable tool that does it automatically.

Users log in, add branches and sales, and run analyses from a numbered menu. Every result is printed as text, and most are also drawn as a chart.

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
- Dashboard date ranges compare revenue and transaction totals with the immediately preceding equal-length period.
- Sales browsing supports text filtering and paging over the latest 5,000 valid rows; analytical reports stream the full dataset.
- Leave either date bound blank for an open-ended range; leave both blank to include all dates.
- Export branch, product, network-total, or all-branch summaries to a new CSV file.
- Admin-only data audits flag malformed rows, duplicate IDs, unknown sales references, and legacy/invalid account roles.
- Create timestamped backups and preview/restore validated CSV or SQLite backups; malformed schemas/row shapes are rejected before replacement.
- A metadata-only `audit.jsonl` records account provisioning, password changes, role/status changes, catalog/sale maintenance, backups, and restores.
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
- Optional PySide6 desktop workspace with dashboard, sales/catalog screens, reports, charts, audits, and backups.
- Dependency injection for easy testing.
- 148 automated tests with pytest.
- GitHub Actions workflow running the tests on Python 3.10 to 3.13.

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
| Continuous Integration | GitHub Actions |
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
| `src/sampath_sales/maintenance.py` | Data integrity audit and timestamped CSV backup creation |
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
├── .github/workflows/tests.yml   CI: runs pytest on Python 3.10-3.13
├── src/sampath_sales/            application package
├── tests/                        pytest suite
├── scripts/generate_sample_data.py
├── data/                         sample CSV files
├── docs/                         architecture, cleanup notes, original design artifacts
├── examples/clean_code/          before/after clean-code examples
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

---

## 🔧 Installation and Setup

### Requirements

- Python 3.10 or newer (tested locally on 3.11, 3.12 and 3.13; CI also covers 3.10)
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

The desktop app accepts the same storage options, for example `sampath-sales-desktop --storage sqlite`. The bundled CSV data contains **no login accounts**. On first launch with an empty user store, the desktop presents a first-administrator setup form. From a terminal, the equivalent hidden-input bootstrap is `sampath-sales-desktop --setup-admin` (or `sampath-sales --setup-admin` for CLI users):

```bash
sampath-sales-desktop --setup-admin
```

This setup is allowed only while the selected user store is empty. There is no public registration or built-in/demo password. After setup, admins provision manager, admin, and staff accounts from the signed-in application.

### Windows Portable Desktop Package

On Windows with Python installed, build the portable onedir application from the repository:

```powershell
.\scripts\build_windows.ps1
```

Distribute the complete `dist/SampathSalesDesk/` folder (usually as a ZIP), not only the executable. On a packaged Windows launch, application data defaults to `%LOCALAPPDATA%\Sampath Food City\Sales Desk`; it is outside the package folder so replacing the application directory during an update does not remove users, catalogs, or sales. The app opens the first-admin setup form when this persistent store is empty. Users can override the storage directory with `--data-dir` or `SAMPATH_DATA_DIR`.

A Windows CI workflow builds the package and smoke-tests the executable. Before each release, follow the clean-machine install, update, and data-retention procedure in [`docs/WINDOWS_RELEASE_CHECKLIST.md`](docs/WINDOWS_RELEASE_CHECKLIST.md).

### 5. Generate Fresh Data (Optional)

The shipped sample ends on 15 December 2024, so the weekly analysis will show zero for the current week. Generate data ending today:

```bash
python scripts/generate_sample_data.py --rows 200
```

---

## 🔩 Configuration

### Command-Line Options

| Option | Description |
|---|---|
| `--data-dir PATH` | Folder containing the four CSV files (default: `$SAMPATH_DATA_DIR`, otherwise `./data`) |
| `--storage csv` or `--storage sqlite` | Storage backend (default: `csv`, preserving existing behavior) |
| `--database PATH` | SQLite database path (only with `--storage sqlite`; default: `<data-dir>/sampath_sales.sqlite3`) |
| `--no-plots` | Print results only; do not open chart windows |
| `--setup-admin` | Interactively create the first administrator on an empty user store |
| `--version` | Show the version and exit |
| `-h`, `--help` | Show help |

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
sampath-sales --data-dir large_data --no-plots
```

Each analysis takes a few seconds and peaks at roughly 30 MB of memory, because rows are streamed rather than loaded into a list. The `large_data/` folder is ignored by Git.

---

## 📖 Using the Application

After logging in, users see only the menu actions allowed for their role. The full admin menu is:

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

CSV is the default backend: data lives in four CSV files in the data folder, and missing files are created automatically with the correct header row. SQLite is available as an opt-in backend using the command-line options above. Its four tables mirror these CSV schemas; the first run seeds the database from CSV once, and subsequent reads and writes use SQLite.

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

New branch, product, and sales records are appended to the end of their files. Product renames use an atomic replacement of `products.csv`; if an update fails, the previous catalog remains intact. Sales rows are never changed when a product is renamed.

### Adding Users

There is no public registration portal. A user must already be signed in to manage accounts: admins can create `staff`, `manager`, and `admin` accounts, while managers can create `staff` accounts only. Staff users cannot access account provisioning. The UI limits the available roles and the service layer checks the acting user's role independently, so hiding or altering the UI is not sufficient to grant account-creation permissions. Usernames must be unique and match the documented format; passwords must be at least 12 characters and are PBKDF2-hashed before storage. Legacy two-column rows and invalid role names are treated as read-only `staff` accounts.

When SQLite is selected, changing the CSV after its one-time import does not change database accounts.

**Important:** back up your CSV files before bulk edits. The format is simple text, so any spreadsheet program can open them, but saving from some programs can change quoting or dates.

---

## 🔒 Security

### Password Security

- Passwords are hashed with PBKDF2-HMAC-SHA256, 200,000 iterations and a random 16-byte salt per user.
- Plain-text passwords are never stored.
- Hashes are compared in constant time.
- Malformed stored hashes never match.
- Password entry is hidden in the terminal and desktop app.
- Login allows three attempts, then exits.

### Role-Based Access

- `admin` can add branches, products, and sales, run analyses, export reports, and create users of any supported role.
- `manager` can add sales, run analyses, export reports, and create `staff` accounts; managers cannot create managers or admins.
- `staff` can run analyses and export reports, but cannot change source data or create user accounts.
- There is no public registration portal; account creation is limited to authenticated admins and managers with the role limits above.
- Legacy two-column user rows and unrecognized role values default to `staff` permissions.
- The CLI hides unavailable actions and rejects attempts to select them directly.

### Input Handling

- Every user-supplied value is validated before it is written.
- Data files are parsed with the `csv` module, never evaluated.
- Malformed rows are skipped rather than trusted.

### Known Limitations

- The first administrator is created locally with `sampath-sales-desktop --setup-admin`; protect the machine and data directory because local file access can bypass application controls.
- Roles are stored in the local selected data store. This is suitable for a local desktop application, not a trusted authorization boundary when users can edit the data files.
- CSV files are not encrypted. A metadata-only audit log records account changes and maintenance actions; do not treat it as tamper-proof against users with filesystem access.
- CSV storage is intended for a single active writer. SQLite transactions are preferable when more than one local application instance may write, but the application remains local rather than a hosted multi-user service.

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
|---|---|---|
| `tests/test_commands.py` | 45 | Branch/product/sale entry, analyses, validation, CSV exports, detail reports, charts |
| `tests/test_cli.py` | 24 | Login, roles, password hashing, menu, full start-to-finish runs including SQLite persistence |
| `tests/test_data_loader.py` | 31 | Factory, singleton, CSV loading, chunking, ranking/trends, catalog updates, date and amount validation |
| `tests/test_reporting.py` | 3 | CSV serialization, spreadsheet-safe text, and overwrite protection |
| `tests/test_maintenance.py` | 6 | CSV headers, integrity findings, capped issue details, and backup copying |
| `tests/test_stores.py` | 7 | CSV/SQLite user insertion and uniqueness plus import, persistence, backup, and path safety |
| `tests/test_desktop_service.py` | 16 | Registration role limits, admin provisioning, password hashing, CRUD permissions, reports, and persistence |
| `tests/test_desktop_cli.py` | 3 | Desktop launcher storage and database arguments |

### Test Coverage Areas

- Login success, failure, lock-out and the header-row regression.
- Password hashing, salting and malformed hashes.
- Adding branches and sales, including every invalid-input case.
- Branch, product, weekly, total, all-branches, and detailed ranking/trend reports.
- Month filtering, inclusive date boundaries, and unknown branch or product handling.
- Skipped malformed rows and legacy date formats.
- Persistence across sessions.
- Chart functions (drawn on the non-interactive `Agg` backend, and checked to run only when enabled).
- Factory extensibility and singleton behaviour.
- Data audits for malformed rows, duplicate keys, and unknown references; backup integrity.
- Streaming over 100,000 rows.

Tests run against temporary folders with scripted input and a fixed date, so they never touch your real data, need no display, and give the same result every day.

The test files and coverage areas above document the current test plan and regression coverage.

---

## 📚 Further Documentation

| Document | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layers, data structures, large-file strategy, how to extend |
| [docs/CLEANUP_NOTES.md](docs/CLEANUP_NOTES.md) | History: what each original file became and which bugs were fixed |
| [examples/clean_code/](examples/clean_code/README.md) | Runnable before/after clean-code examples |

---

## 🚧 Development Roadmap

| Milestone | Status |
|---|---|
| Branch, product, weekly, total and all-branches analyses | Completed |
| Add branch and add sale with validation | Completed |
| Salted password hashing and login | Completed |
| Streaming and chunked CSV loading | Completed |
| Factory, Singleton and Command patterns | Completed |
| Automated test suite (135 tests) | Completed |
| Sample and large-dataset generator | Completed |
| GitHub Actions CI | Completed |
| Add and update product catalog through the menu | Completed |
| Add-user menu option | Idea |
| Export filtered summaries to CSV | Completed |
| Inclusive date-range filters for sales analyses | Completed |
| Role-based access for admin, manager, and read-only staff | Completed |
| Product revenue rankings, sales trends, and branch comparisons | Completed |
| CSV data audits and timestamped backups | Completed |
| Optional SQLite storage backend behind the row-store interface | Completed |
| PySide6 desktop GUI with in-process service layer | In progress |

"Idea" items are possible next steps and have not been started.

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
