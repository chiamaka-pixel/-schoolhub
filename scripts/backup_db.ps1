# Backs up the SchoolHub database to a file on this computer.
#
# How to use (PowerShell):
#   1. In Render, open the database and copy the "External Database URL".
#   2. Run:   $env:BACKUP_DATABASE_URL = "paste-the-url-here"
#   3. Run:   .\scripts\backup_db.ps1
#
# Never save the URL in a file or commit it. It contains the password.

$url = $env:BACKUP_DATABASE_URL
if (-not $url) {
  Write-Host "BACKUP_DATABASE_URL is not set. See the steps at the top of this file."
  exit 1
}

if (-not (Get-Command pg_dump -ErrorAction SilentlyContinue)) {
  Write-Host "pg_dump was not found. Install PostgreSQL tools first."
  exit 1
}

$folder = Join-Path $HOME "Documents\schoolhub-backups"
New-Item -ItemType Directory -Force -Path $folder | Out-Null

$stamp = Get-Date -Format "yyyy-MM-dd_HH-mm"
$target = Join-Path $folder "schoolhub_$stamp.dump"

pg_dump --dbname="$url" --format=custom --no-owner --no-acl --file="$target"
if ($LASTEXITCODE -ne 0) {
  Write-Host "Backup failed. Check the URL and your internet, then try again."
  if (Test-Path $target) { Remove-Item $target -Force }
  exit 1
}

$size = [math]::Round((Get-Item $target).Length / 1KB, 1)
Write-Host "Backup saved: $target ($size KB)"