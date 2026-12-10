# Expense Tracker API

A RESTful personal finance and expense tracking backend built with **FastAPI**, **SQLAlchemy**, and **PostgreSQL**. It features JWT-based user authentication, per-user data isolation, full CRUD operations for income and expense transactions, multi-parameter filtering, and automated integration tests with **Pytest**.

---

## Live Deployment

* **API Base URL:** https://expense-tracker-fastapi-7jpu.onrender.com
* **Interactive Swagger Docs:** https://expense-tracker-fastapi-7jpu.onrender.com/docs
* **Alternative ReDoc:** https://expense-tracker-fastapi-7jpu.onrender.com/redoc

*(Note: Hosted on Render's Free tier—the first request after 15 minutes of inactivity may take ~30–50 seconds while the container spins up.)*

---

## Tech Stack

* **Framework:** FastAPI (Python 3.12+)
* **ORM & Database:** SQLAlchemy 2.0, PostgreSQL (`psycopg` / `psycopg2-binary`)
* **Validation:** Pydantic v2
* **Authentication & Security:** OAuth2 Password Flow, JWT (`python-jose`), Bcrypt password hashing (`passlib`)
* **Testing:** Pytest & HTTPX (`TestClient` with isolated SQLite test database)
* **Deployment:** Render (Web Service + Managed PostgreSQL)

---

## Project Structure

```text
Expense-Tracker-FastAPI/
├── main.py                  # FastAPI app initialization, root health check, and router registration
├── database.py              # SQLAlchemy engine, SessionLocal, Base, and get_db dependency
├── models.py                # SQLAlchemy ORM models (User, Transaction)
├── schemas.py               # Pydantic request/response schemas and enum/amount validation
├── router/
│   ├── auth.py              # User registration, JWT login, and get_current_user dependency
│   └── transactions.py      # Protected transaction CRUD and filtering endpoints
├── test/
│   └── test_api.py          # Automated Pytest suite covering auth, CRUD, filtering & isolation
├── requirements.txt         # Python dependencies
├── .gitignore               # Ignores .env, __pycache__, virtual environments, and test DBs
└── README.md                # Project documentation
```

---

## API Endpoints

### Health Check
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Verify that the API service is running |

### Authentication (`/auth`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | Public | Register a new user account (`username`, `email`, `password`) |
| `POST` | `/auth/login` | Public | Authenticate with OAuth2 form data and receive a Bearer JWT |

### Transactions (`/transactions`)
*All transaction routes require a valid `Authorization: Bearer <token>` header and restrict access strictly to the authenticated user's own records.*

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/transactions` | Bearer JWT | Create a new `income` or `expense` transaction (`amount > 0`) |
| `GET` | `/transactions` | Bearer JWT | Retrieve all transactions belonging to the current user |
| `GET` | `/transactions/filter` | Bearer JWT | Filter transactions by `type`, `category`, `start_date`, and/or `end_date` |
| `GET` | `/transactions/{id}` | Bearer JWT | Retrieve a single transaction by ID |
| `PUT` | `/transactions/{id}` | Bearer JWT | Partially or fully update a transaction |
| `DELETE` | `/transactions/{id}` | Bearer JWT | Delete a transaction by ID |

---

## Local Setup & Installation

### 1. Clone the Repository
```bash
git clone https://github.com/Anikx01/Expense-Tracker-FastAPI.git
cd Expense-Tracker-FastAPI
```

### 2. Create and Activate a Virtual Environment
```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a `.env` file in the root directory and add your local PostgreSQL connection string and JWT settings:

```env
DATABASE_URL=postgresql://<username>:<password>@localhost:5432/expense_tracker
SECRET_KEY=your_generated_hex_secret_key
ALGORITHM=HS256
```

*(You can generate a secure `SECRET_KEY` with `python -c "import secrets; print(secrets.token_hex(32))"`.)*

### 5. Run the Development Server
```bash
uvicorn main:app --reload
```
Open **http://127.0.0.1:8000/docs** in your browser to interact with the local Swagger UI. Database tables (`users` and `transactions`) are created automatically on startup.

---

## Running Automated Tests

The test suite in `test/test_api.py` overrides the database dependency with an isolated SQLite test database so your local or cloud PostgreSQL data is never modified.

```bash
python -m pytest -v
```

### Covered Scenarios
* User registration and JWT token login (`POST /auth/register`, `POST /auth/login`)
* Blocking unauthenticated requests (`401 Unauthorized`)
* Creating transactions and rejecting invalid amounts or types (`422 Unprocessable Entity`)
* Retrieving and filtering transactions by type, category, and date range
* Updating and deleting transactions (`PUT`, `DELETE`)
* Cross-user isolation (ensuring users cannot read, modify, or delete another user's records)