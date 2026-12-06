# Backup and restore

The production database lives on Render (PostgreSQL). Backups are taken from a
laptop with `pg_dump` and stored OUTSIDE the repo, in `Documents\schoolhub-backups`.
Never commit a backup file or the database URL. Both contain private data.

## Take a backup

1. In Render, open the database and copy the **External Database URL**.
2. In PowerShell, from the backend folder:

   ```powershell
   $env:BACKUP_DATABASE_URL = "paste-the-url-here"
   .\scripts\backup_db.ps1
   ```

3. The script prints the path of the new `.dump` file.
4. Close the PowerShell window afterwards so the URL is forgotten.

Take a backup before every upgrade and at least once a week once real data exists.

## Restore into a new Render database

```powershell
pg_restore --no-owner --no-acl --dbname="NEW_EXTERNAL_DATABASE_URL" "path\to\backup.dump"
```

Then point the backend service's `DATABASE_URL` at the new database and redeploy.

## Restore into a normal local PostgreSQL (for testing)

Render adds a setting called `pg_attver` to table columns. Standard PostgreSQL
does not know it and refuses to create the tables. Remove those lines first:

```powershell
$dump  = "path\to\backup.dump"
$raw   = "$env:TEMP\restore_full.sql"
$clean = "$env:TEMP\restore_clean.sql"
createdb -U postgres schoolhub_restore_test
pg_restore --no-owner --no-acl -f $raw $dump
$lines = [System.IO.File]::ReadAllLines($raw, [System.Text.Encoding]::UTF8)
$kept  = $lines | Where-Object { $_ -notmatch 'pg_attver' }
[System.IO.File]::WriteAllLines($clean, $kept, (New-Object System.Text.UTF8Encoding $false))
psql -U postgres -d schoolhub_restore_test -v ON_ERROR_STOP=1 -q -f $clean
psql -U postgres -d schoolhub_restore_test -c "select count(*) from accounts_user;"
dropdb -U postgres schoolhub_restore_test
```

A restore is only proven when the row counts look right (users, students, results).

## Free database limits

The free Render database expires 30 days after creation (plus a short grace
period) and has no automatic backups. Upgrade it, or restore a backup into a
new database, before the expiry date. Take a fresh backup first.