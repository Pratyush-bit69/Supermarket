# Supermarket

Kivy / KivyMD desktop application for managing supermarket inventory, employees, customers, promotions, and point-of-sale billing backed by MySQL.

## Features

- Admin login screen with constant-time credential verification and locked navigation drawer prior to authentication
- Product catalog CRUD (add, update MRP, delete, filter by department, list all)
- Employee management (add, update, delete, list all, lookup by customer)
- Customer registration and purchase tracking
- Promo code management (create, update, delete, filter by department)
- Transaction billing using product MRP with optional promo code discounts and cumulative customer spending

## Project Structure

- `main.py` — Application logic, billing/auth helpers, and lazy MySQL database integration
- `mainscreen.kv` — KivyMD screen definitions and navigation layout
- `schema.sql` — MySQL schema and seed departments/suppliers
- `.env.example` — Environment variable template
- `requirements.txt` — Python dependencies (pinned to `kivymd<2.0.0`)
- `tests/test_smoke.py` — Automated syntax, KV sanity, billing, and auth verification

## Setup

### 1. Database Setup

Create the MySQL tables and seed lookup rows:

```bash
mysql -u root -p < schema.sql
```

### 2. Environment Configuration

Copy `.env.example` to `.env` and fill in your credentials (`.env` is gitignored):

```bash
cp .env.example .env
```

| Variable | Description | Default |
| --- | --- | --- |
| `DB_HOST` | MySQL host | `localhost` |
| `DB_USER` | MySQL user | `root` |
| `DB_PASSWORD` | MySQL password (required) | - |
| `DB_NAME` | Database name | `supermarket` |
| `ADMIN_USER` | In-app admin username | `admin` |
| `ADMIN_PASSWORD` | In-app admin password (required) | - |

### 3. Install & Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

## Running Tests

```bash
pip install pytest
pytest
```

## License

[MIT](LICENSE)
