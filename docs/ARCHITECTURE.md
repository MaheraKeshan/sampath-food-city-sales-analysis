# Architecture

## Layers

1. **Interface** (`cli.py`): login, menu, argument parsing. Contains no business logic.
2. **Commands** (`commands.py`): one class per menu action. Each reads input through the injected `AppContext`, calls the analysis layer, prints results and optionally draws a chart.
3. **Analysis** (`analysis.py`): pure functions that take an iterable of `Sale` objects and return summaries for branches, products, weekly and total sales, product revenue rankings, day/month trends, and branch totals. No printing, plotting or file access, so they are straightforward to unit-test.
4. **Data access** (`data_loader.py`, `storage.py`): reading through the `DataLoader` hierarchy; creating/appending records with `append_rows`; and atomically replacing a unique product row for catalog renames.

## Design patterns

### Factory and Singleton: `DataLoaderFactory`
`create_loader(path)` looks the file extension up in a registry and returns the matching `DataLoader`. The factory is a singleton, so the registry is shared across the program. Supporting JSON or a database later means writing one new loader and calling `DataLoaderFactory.register(...)`; no existing code changes.

### Command: `Command` and its subclasses
Each menu entry builds a `Command` and calls `execute()`. The menu is a dictionary (`cli.MENU`), so adding a feature does not require editing the menu loop (open/closed).

### Dependency injection: `AppContext`
Commands receive their file paths, `input` function, `print` function, clock and plotting switch from one `AppContext`. In production these are the real thing; in tests they are scripted lists and a fixed date. This is the main reason the application can be tested end to end without patching built-ins.

## Data structures and large files

- `iter_rows()` is a generator, so a CSV is read one row at a time.
- `load_data_in_chunks(n)` yields lists of `n` rows using `itertools.islice`, for work that needs batches.
- Analyses are single-pass over a stream. Only the amounts for the *selected* branch or product are kept in a list (needed for the median and the charts). Branch totals use a `dict`.
- `Sale` is a frozen dataclass: immutable, typed, and hashable.

## Testing strategy

| Level | Tool | Examples |
|-------|------|----------|
| Unit | `pytest` | analysis functions, loaders, factory, password hashing |
| Integration | `pytest` with temporary CSV files | commands reading and writing real files |
| End to end | `pytest` driving `cli.main()` with scripted input | login, menu, add data, analyse, log out |
| Regression | `pytest` | one test per fixed bug (see CLEANUP_NOTES.md) |
| Performance | `pytest` | 100,000-row streaming test |

Run `pytest` from the project root. The charts are tested by replacing the plot functions with recorders, and a separate test draws each chart on matplotlib's non-interactive `Agg` backend.

## Extending the system

- **New analysis**: add a pure function to `analysis.py`, a `Command` subclass to `commands.py`, and one entry in `cli.MENU`.
- **New file format**: subclass `DataLoader`, implement `iter_rows()`, register it with the factory.
- **New product management screen**: add an `AddProductCommand` modelled on `AddBranchCommand`.
