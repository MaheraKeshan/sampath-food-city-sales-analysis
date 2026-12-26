# Windows clean-install, update, and data-retention release checklist

The GitHub Actions workflow builds the portable `SampathSalesDesk` on Windows and checks that the packaged executable starts its argument parser. A release owner should also run this end-to-end checklist on a clean Windows 10/11 VM or a fresh standard-user profile; Qt GUI interactions and user-profile retention are not exercised by the headless CI smoke test.

## Clean install

- [ ] Start from a clean Windows VM with no Python installation and no Sampath profile data.
- [ ] Download and extract the entire `SampathSalesDesk` package folder; confirm the executable runs without a Python runtime installed.
- [ ] Launch the application. Confirm the first-run administrator form appears, accepts a valid 12–128 character password, and rejects mismatched/weak passwords.
- [ ] Create the first administrator and sign in. Confirm there are no default usernames/passwords and no public registration path.
- [ ] Verify persistent files are created under `%LOCALAPPDATA%\Sampath Food City\Sales Desk`, not beside the executable.
- [ ] Create a manager and staff user, a branch, a product, and a sale. Restart and confirm all persist.
- [ ] Verify staff cannot add/edit data or create accounts; manager can create staff only; admin can provision all roles.

## Backup, restore, and import

- [ ] Create a backup in a separate folder and verify it contains the selected backend's full data set.
- [ ] Use **Preview & restore backup**; inspect the row count and findings before confirming. Verify canceled restore leaves current data untouched.
- [ ] Restore the backup and confirm users, branch/product catalogs, and transactions match the backup.
- [ ] Preview/import a valid CSV backup into SQLite (when testing SQLite mode); verify malformed headers/row shapes are rejected before data is replaced.
- [ ] Confirm audit events are appended to `audit.jsonl` and contain no password values or password hashes.

## Update and retention

- [ ] Back up the data directory before updating.
- [ ] Close the application, replace the complete portable package folder with the new build, and do not delete the `%LOCALAPPDATA%\Sampath Food City\Sales Desk` folder.
- [ ] Launch the updated build and verify the same users can sign in and all catalogs/transactions remain present.
- [ ] Repeat with SQLite selected and confirm the `.sqlite3` database is retained.
- [ ] Restore the pre-update backup and verify successful recovery.

## Release evidence

Record the tested Windows version, package artifact SHA-256, app version, storage backend, test date, and pass/fail notes with the release. Do not distribute test credentials or a populated user database in the portable package.
