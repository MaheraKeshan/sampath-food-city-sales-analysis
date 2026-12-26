# Architecture

## Layers

1. **Interfaces** (`cli.py`, `desktop.py`, `desktop_ui.py`): the existing terminal app and the optional PySide6 Qt Widgets desktop app. Widgets contain presentation and event wiring, not sales calculations.
2. **Application services** (`desktop_service.py`): in-process use cases for authentication, role checks, validation, data entry, reports, audits, and backups. Both the desktop UI and tests call this service layer directly.
3. **Terminal commands** (`commands.py`): one class per terminal menu action, using the injected `AppContext` and shared analysis/storage modules.
4. **Analysis** (`analysis.py`): pure functions that take an iterable of `Sale` objects and return summaries for branches, products, weekly and total sales, product revenue rankings, day/month trends, and branch totals. No printing, plotting or file access, so they are straightforward to unit-test.
5. **Data access and maintenance** (`stores.py`, `data_loader.py`, `storage.py`, `maintenance.py`): a `RowStore` abstraction with CSV (default) and optional SQLite backends, streamed reads, row writes, structural/reference audits, and backend-appropriate timestamped backups.

## Design patterns

### Factory and Singleton: `DataLoaderFactory`
`create_loader(path)` looks the file extension up in a registry and returns the matching `DataLoader`. The factory is a singleton, so the registry is shared across the program. It supplies streamed CSV reads to the default store; storage backends are selected through the separate `RowStore` interface.

### Command: `Command` and its subclasses
Each menu entry builds a `Command` and calls `execute()`. The menu is a dictionary (`cli.MENU`), so adding a feature does not require editing the menu loop (open/closed).

### Dependency injection: `AppContext`
Terminal commands receive their file paths, selected `RowStore`, `input` function, `print` function, clock and plotting switch from one `AppContext`. Desktop widgets call `DesktopService`, which exposes direct in-process methods over the same analysis, auth, and store layers. The PySide6 UI uses Qt Widgets, signals/slots, and Qt's item models; there is no HTTP API. CSV remains the default, while the CLI and desktop launcher can opt into SQLite. SQLite mode imports CSV sources once and uses online backup for consistent database copies.

## Data structures and large files

- `iter_rows()` is a generator, so a CSV is read one row at a time.
- `load_data_in_chunks(n)` yields lists of `n` rows using `itertools.islice`, for work that needs batches.
- Analyses are single-pass over a stream. Only the amounts for the *selected* branch or product are kept in a list (needed for the median and the charts). Branch totals use a `dict`.
- `Sale` is a frozen dataclass: immutable, typed, and hashable.

## Testing strategy

| Level | Tool | Examples |
|-------|------|----------|
| Unit | `pytest` | analysis functions, loaders, factory, service validation and permissions |
| GUI smoke | `pytest` with an offscreen Qt platform | widget construction and navigation when Qt runtime libraries are available |
| Integration | `pytest` with temporary CSV files | commands reading and writing real files |
| End to end | `pytest` driving `cli.main()` with scripted input | login, menu, add data, analyse, log out |
| Regression | `pytest` | one test per fixed bug (see CLEANUP_NOTES.md) |
| Performance | `pytest` | 100,000-row streaming test |

Run `pytest` from the project root. The charts are tested by replacing the plot functions with recorders, and a separate test draws each chart on matplotlib's non-interactive `Agg` backend.

## Extending the system

- **New analysis**: add a pure function to `analysis.py`, expose it from `DesktopService` if the GUI needs it, and add a terminal `Command` or a desktop report view as appropriate.
- **New storage backend**: implement the `RowStore` protocol in `stores.py`, then expose it as an explicit CLI choice.
- **New read-only file format**: subclass `DataLoader`, implement `iter_rows()`, register it with the factory.
- **New product management screen**: add a `Command` modelled on `AddBranchCommand`.
