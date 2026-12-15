# Cleanup notes

This repository was produced from the original working folder (`Sampath Food City - Copy`). This file records which original file became what, and every behavioural change.

## Which original file was the real project?

`sale.py` (last edited 16 Dec 2024) is the final application: it is the only version that matches the intended design (`DataLoader`, `CSVDataLoader`, `DataLoaderFactory` as singleton, and the seven `Command` classes). `sale1.py` and `real.py` are earlier versions of it.

## File map

| Original file(s) | Now | Notes |
|------------------|-----|-------|
| `sale.py` | `src/sampath_sales/` | Split into modules and bug-fixed |
| `sale.test.py` | `tests/` | Rewritten; the original could not run (see below) |
| `sale_gen.py`, `gen.py` | `scripts/generate_sample_data.py` | One generator that also produces large files |
| `branch.csv`, `product.csv`, `user.csv`, `sale.csv` | `data/*.csv` | Regenerated consistently; passwords hashed |
| `class diagram.drawio`, `uml.txt` | `docs/original-design/class-diagram.drawio` | Kept as originally drawn. The implementation evolved; the README diagrams show the current code |
| `bad.py`/`good.py`, `nameB.py`/`nameG.py`, `poor.py`/`poorG.py`, `repeatB.py`/`repeatG.py`, `sep.py`/`sepG.py`, `errorB.py`/`errorG.py` | `examples/clean_code/` | Renamed with numbered topics |
| `ori.py`, `original.py`, `sales.py`, `sampath.py`, `saleAnalyse.py`, `sale1.py`, `real.py` | not included | Earlier drafts and experiments superseded by `sale.py` |
| `SalesDataAnalysis.java`, `.class` files | not included | Early Java prototype; the brief requires Python |
| `sales_data.csv` (50 MB, 1,000,000 rows) | not included | Too large for a normal repository (GitHub warns at 50 MB) and uses a different column layout. Regenerate with `scripts/generate_sample_data.py --rows 1000000` |
| `sales1.csv` | not included | Output of the old `gen.py` in the different layout |
| `sale.html`, `test1.py`, `login_test.py` | not included | `sale.html` is a mock page whose buttons only show alerts, and it never calls the Python code. `test1.py` has a hard-coded `D:/` path, and `login_test.py` is a template with placeholder paths and a page that does not exist. They can be kept with the written report as evidence of the Selenium exercise |
| `chromedriver*`, `myenv/`, `.idea/`, `__pycache__/`, `.pytest_cache/`, `*.drawio.bkp` | not included | Tools, environments and caches; listed in `.gitignore` |

## Bugs fixed

| # | Original behaviour | Fix |
|---|--------------------|-----|
| 1 | Choosing menu option **8 (Log out) crashed** with `AttributeError`; the code checked for `'9'` | Logout handled correctly |
| 2 | Weekly analysis **excluded Monday's sales**: the week start included the current time of day, so a sale dated Monday 00:00 fell before it | Compares dates, not timestamps |
| 3 | "Average Daily Sales" was really the average per sale | Now shows true daily average (total / 7) and a separate "Average Sale Value" |
| 4 | **Login accepted the CSV header** (`Username` / `Password`) as valid credentials, and passwords were stored as plain text | Header skipped; PBKDF2-SHA256 salted hashes; 3 attempts; hidden input |
| 5 | `load_data_in_chunks` used `self.file_path`, which did not exist | Fixed, and no longer needs pandas |
| 6 | Empty CSV file crashed the loader with `StopIteration` | Handled |
| 7 | All-branches analysis raised `KeyError` for a sale whose branch was missing from `branch.csv` | Such sales are still counted, so totals add up |
| 8 | Adding a branch or sale **deleted and rewrote the whole file** (data loss if interrupted) | Rows are appended |
| 9 | No input validation: any text accepted as an amount, duplicate branch IDs, unknown branches | Validated, including `nan`/`inf`/negative/zero amounts; clear messages, nothing saved |
| 10 | Decimal amounts crashed (`int()` was used) | Amounts are parsed as decimals |
| 11 | "Monthly" analyses covered all dates | Optional `YYYY-MM` filter added (blank keeps the old behaviour) |
| 12 | Importing `sale.py` started the program (no `if __name__ == "__main__"` guard), so the tests could not import it; the test file's name `sale.test.py` is not collected by pytest or importable; the tests' attempt to swap file paths had no effect on `sale.py` | Tests rewritten against injected paths |
| 13 | Stray text in a comment (`prpip install matplotliboduct`), Windows CRLF line endings, an unreachable `'9'` menu branch | Cleaned |

## Behaviour that intentionally differs from the original version

- Output amounts are formatted with thousands separators and two decimals (`1,500.50 LKR`).
- `pandas` and `numpy` are no longer dependencies: the standard library (`csv`, `statistics`, `itertools`) does the same job with far less memory.
- The box plot is vertical.
- Add Sale also checks that the product exists in `products.csv`. There is no "add product" command, so add products by editing that file.
