# Supermarket

## Overview

Kivy-based supermarket desktop/mobile interface prototype.

## Tech Stack

- Python
- Kivy

## Repository Contents

- D:\Amd\repos_sync\Supermarket\.gitignore
- D:\Amd\repos_sync\Supermarket\KGPrimaryPenmanship.ttf
- D:\Amd\repos_sync\Supermarket\main.py
- D:\Amd\repos_sync\Supermarket\mainscreen.kv
- D:\Amd\repos_sync\Supermarket\no.jpg
- D:\Amd\repos_sync\Supermarket\README.md

## Quick Start

python -m venv .venv
.venv\\Scripts\\activate   # Windows
pip install -r requirements.txt

python main.py

## Configuration

Database and admin credentials are read from environment variables, not from
source code. Create a local `.env` file from the template and fill in your own
values:

```
cp .env.example .env
```

| Variable | Description | Default |
| --- | --- | --- |
| `DB_HOST` | MySQL host | `localhost` |
| `DB_USER` | MySQL user | `root` |
| `DB_PASSWORD` | MySQL password (required) | - |
| `DB_NAME` | Database name | `supermarket` |
| `ADMIN_USER` | In-app admin username | `admin` |
| `ADMIN_PASSWORD` | In-app admin password | - |

`.env` is gitignored. Never commit real credentials.

## Data & Assets

- D:\Amd\repos_sync\Supermarket\no.jpg

## Notes

- README refreshed and standardized on March 2026.
- Keep this file aligned with actual implementation updates.
