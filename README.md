# CareerOS

**A Python backend API for managing job applications and organizing the job search.**

CareerOS is a REST API that helps users track job applications, manage application details, and organize their job search.

The project is built using Python, FastAPI, and PostgreSQL, with an emphasis on backend engineering fundamentals, database integrity, API validation, authentication, and automated testing.

**Tech Stack:** Python · FastAPI · PostgreSQL · SQLAlchemy · Pydantic · Alembic · pwdlib · PyJWT · pytest

[GitHub Repository](https://github.com/purna9101/CareerOS)

## Current Features

### Application Management

- Create, retrieve, update (`PUT` and `PATCH`), and delete job applications.
- Retrieve applications using case-insensitive `company`, `position`, and `status` filters.
- Validate incoming application data and reject empty/whitespace-only or oversized values.
- Normalize application status values to lowercase.

> **Work in progress:** The `applications` table now enforces a non-nullable `user_id` foreign key, but application endpoints are not yet protected by JWT authentication and `POST /applications` does not yet assign `user_id`.

### User Registration & Authentication

- Register users (`POST /users/register`, HTTP `201`) with a username, email, and password.
- Validate email addresses and password requirements (8–255 characters) using Pydantic.
- Prevent duplicate usernames and email addresses (HTTP `409`).
- Hash passwords using Argon2 through `pwdlib` and store only `hashed_password`.
- Return a dedicated `UserResponse` schema that excludes passwords and password hashes.
- Authenticate users via `POST /login` using OAuth2 form data (`username` accepts either username or email) and return signed HS256 JWT bearer tokens via `PyJWT`.

### Database and Reliability

- PostgreSQL persistence using SQLAlchemy ORM.
- Shared `get_db()` FastAPI session dependency in `app/database.py`.
- Database-level constraints (NOT NULL, UNIQUE, CHECK, and FOREIGN KEY with ORM cascade delete).
- Version-controlled database migrations using Alembic.
- CORS middleware configured for local development (`http://127.0.0.1:5500`).
- Global exception handling that logs internally and avoids exposing error details.
- Automated API test suite using pytest and a dedicated PostgreSQL test database.

## Project Structure

```text
CareerOS/
├── app/
│   ├── database.py      # Env loading, SQLAlchemy engine, SessionLocal, Base, get_db()
│   ├── main.py          # FastAPI app, middleware, exception handler, API routes
│   ├── models.py        # SQLAlchemy ORM models (Application, User)
│   ├── schemas.py       # Pydantic request/response schemas and validators
│   └── security.py      # Argon2 password hashing and JWT token creation
├── alembic/
│   ├── env.py           # Uses DATABASE_URL from app.database
│   └── versions/        # Database migration scripts
├── test/
│   ├── __init__.py
│   └── test_applications.py
├── .gitignore
├── alembic.ini
├── requirements.txt
└── README.md
```

## Architecture

CareerOS follows a layered backend architecture that separates request validation, API logic, security helpers, database access, and persistence.

### Application request flow

```mermaid
flowchart TD
    A["Client Request"] --> B["FastAPI Router"]
    B --> C{"Pydantic Validation"}

    C -->|Invalid| D["HTTP 422 Response"]
    C -->|Valid| E["API Endpoint"]

    E --> F["get_db() Dependency (app/database.py)"]
    F --> G["SQLAlchemy Session"]
    G <--> H[("PostgreSQL")]

    E -->|Record Not Found| I["HTTP 404 Response"]
    E -->|Unexpected Error| J["Exception Handler"]
    J --> K["HTTP 500 Response"]

    E --> L["Response Serialization"]
    L --> M["HTTP Response"]
```

### User registration flow

```mermaid
flowchart TD
    A["POST /users/register"] --> B["UserCreate Schema"]
    B --> C{"Input Valid?"}

    C -->|No| D["HTTP 422 Response"]
    C -->|Yes| E["Check Existing Username / Email"]

    E -->|Already Exists| F["HTTP 409 Conflict"]
    E -->|Available| G["Hash Password (Argon2)"]

    G --> H["Create User ORM Object"]
    H --> I["SQLAlchemy Session"]
    I --> J[("PostgreSQL")]

    J --> K["UserResponse Schema (HTTP 201)"]
    K --> L["Return User Details"]
```

### User login flow

```mermaid
flowchart TD
    A["POST /login (Form Data)"] --> B["get_db() Dependency (app/database.py)"]
    B --> C["Query User by Email or Username"]
    C --> D{"User Found & verify_password()?"}

    D -->|No| E["HTTP 401 Unauthorized (WWW-Authenticate: Bearer)"]
    D -->|Yes| F["create_access_token() (HS256 JWT)"]
    F --> G["Return Bearer Token"]
```

### Component responsibilities

| Component         | Responsibility                                                    |
| ----------------- | ----------------------------------------------------------------- |
| FastAPI           | HTTP routing, endpoint execution, CORS, and dependency injection  |
| Uvicorn           | ASGI server for running the FastAPI application                   |
| Pydantic          | Request validation, field constraints, and response serialization |
| SQLAlchemy        | ORM models, database sessions, and database operations            |
| PostgreSQL        | Persistent storage and database-level integrity                   |
| Alembic           | Version-controlled database schema changes                        |
| pwdlib (Argon2)   | Password hashing and verification                                 |
| PyJWT             | Signing JWT access tokens                                         |
| python-multipart  | Parsing `OAuth2PasswordRequestForm` form data on `POST /login`    |
| python-dotenv     | Loading environment variables from `.env`                         |
| pytest / httpx    | Automated API and application testing                             |

> **Note:** `PyJWT` and `python-multipart` are used by the authentication code in `app/security.py` and `app/main.py` and should be installed in your environment (they are not yet listed in `requirements.txt`).

## Database Design and Integrity

CareerOS uses PostgreSQL for persistent storage and SQLAlchemy ORM for database interaction.

### Applications table

Stores job application records.

| Column     | Type / Constraints                                                               | Purpose                        |
| ---------- | -------------------------------------------------------------------------------- | ------------------------------ |
| `id`       | `INTEGER`, Primary Key, indexed                                                  | Unique application identifier  |
| `company`  | `VARCHAR(255)`, NOT NULL, indexed                                                | Company name                   |
| `position` | `VARCHAR(255)`, NOT NULL                                                         | Job position                   |
| `status`   | `VARCHAR`, NOT NULL, CHECK `valid_application_status`                            | Current application status     |
| `user_id`  | `INTEGER`, NOT NULL, Foreign Key → `users.id` (`fk_applications_user_id_users`)  | Owning user                    |

Supported application statuses:

`applied`, `interview`, `offer`, `selected`, `rejected`, `ghosted`

### Users table

Stores registered user information.

| Column            | Type / Constraints               | Purpose                                           |
| ----------------- | -------------------------------- | ------------------------------------------------- |
| `id`              | `INTEGER`, Primary Key, indexed  | Unique user identifier                            |
| `username`        | `VARCHAR(255)`, NOT NULL, unique | Unique username (indexed)                         |
| `email`           | `VARCHAR(255)`, NOT NULL, unique | Unique email address (indexed)                    |
| `hashed_password` | `VARCHAR(255)`, NOT NULL         | Argon2 password hash; never stores plaintext      |

### Relationships & data integrity

- One-to-many relationship between `User` and `Application` (`cascade="all, delete-orphan"` on `User.applications`).
- NOT NULL constraints prevent missing required values.
- Unique constraints prevent duplicate usernames and email addresses.
- A CHECK constraint restricts application statuses to supported values.
- Foreign key constraint (`fk_applications_user_id_users`) links every application to a user.
- Alembic migrations track schema history:
  1. `1bc05e082fc7` — create initial `applications` table
  2. `c4d3f78efe46` — add application database constraints
  3. `5f43537b1127` — add `users` table
  4. `79660e805f47` — add `user_id` foreign key to `applications` *(requires existing rows in `applications` to be empty or backfilled before upgrading, as `user_id` is `NOT NULL` with no default)*

`alembic/env.py` reads `DATABASE_URL` directly from `app.database`, overriding the placeholder `sqlalchemy.url` in `alembic.ini`.

## Validation and Error Handling

CareerOS validates incoming data before processing database operations.

### Request validation

- Required text fields reject non-string, empty, or whitespace-only values (after stripping).
- Company, position, username, and password fields enforce a maximum length of 255 characters.
- Application statuses are stripped, lowercased, and restricted to the `ApplicationStatus` enum.
- User email addresses are validated using `EmailStr`.
- Registration passwords require at least 8 characters (evaluated after stripping leading/trailing whitespace).
- Duplicate registration checks compare `email` and `username` using exact equality.

### HTTP status & error handling

| Status | Meaning                                      |
| ------ | -------------------------------------------- |
| `200`  | Successful request                           |
| `201`  | User successfully registered                 |
| `401`  | Incorrect username/email or password (`WWW-Authenticate: Bearer`) |
| `404`  | Requested application not found              |
| `409`  | Duplicate username or email                  |
| `422`  | Request validation failed                    |
| `500`  | Unexpected server error                      |

Unexpected errors are logged internally via Python `logging` without exposing exception details to API clients.

## Password Security & Authentication

- **Password hashing:** `app/security.py` uses `pwdlib` with its recommended Argon2 configuration (`hash_password()` and `verify_password()`).
- **Safe serialization:** Separate Pydantic schemas handle input (`UserCreate`) and output (`UserResponse`) so passwords and password hashes are never returned.
- **JWT tokens:** `create_access_token()` signs tokens using `PyJWT` with the configured `SECRET_KEY`, `ALGORITHM` (default `HS256`), and `ACCESS_TOKEN_EXPIRE_MINUTES` (default `30`).
  - The token `sub` claim stores `str(user.id)` and `exp` is set using UTC time.
  - Importing `app/security.py` raises a `RuntimeError` if `SECRET_KEY` is not set.

## Testing

CareerOS uses `pytest` and FastAPI's `TestClient`.

The test suite in `test/test_applications.py` uses a dedicated PostgreSQL test database (`TEST_DATABASE_URL`, loaded via `.env` when `app.main` is imported), wraps each test in a rolled-back transaction, and overrides FastAPI's `get_db` dependency. It covers:

- Application creation, retrieval, patching, and deletion
- Validation errors (invalid status, blank company, oversized company)
- Missing application (`404`) handling
- `global_exception_handler` (`500`) response format

> **Note:** `test/test_applications.py` does not create tables or run migrations automatically—the test database must already have the schema applied. In addition, the existing application tests predate the non-nullable `user_id` foreign key constraint and need to be updated once authentication and ownership are wired into `/applications`. Automated tests for `/users/register`, `/login`, `PUT`, and query filters have not yet been added.

Run automated tests:

```bash
pytest -v
```

## API Reference

Interactive API documentation is available through FastAPI Swagger UI at `/docs`.

### System endpoints

| Method | Endpoint  | Description                              |
| ------ | --------- | ---------------------------------------- |
| `GET`  | `/`       | Basic service status and version info    |
| `GET`  | `/health` | Health check response                    |

### User & authentication endpoints

| Method | Endpoint          | Description                                      |
| ------ | ----------------- | ------------------------------------------------ |
| `POST` | `/users/register` | Register a new user (HTTP `201`)                 |
| `POST` | `/login`          | Authenticate with username/email and get a JWT   |

### Application endpoints

| Method   | Endpoint                         | Description                                                                                              |
| -------- | -------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `POST`   | `/applications`                  | Create an application *(no `response_model` yet; see WIP note about `user_id`)*                          |
| `GET`    | `/applications`                  | List applications; optional filters: `company` (`ilike` substring), `position` (`ilike` substring), `status` (`ilike` exact) |
| `GET`    | `/applications/{application_id}` | Retrieve an application by ID (`ApplicationResponse`)                                                    |
| `PUT`    | `/applications/{application_id}` | Replace an application *(currently uses `response_model=ApplicationCreate`, omitting `id`, and passes enum object instead of `.value`)* |
| `PATCH`  | `/applications/{application_id}` | Partially update an application (`ApplicationResponse`)                                                  |
| `DELETE` | `/applications/{application_id}` | Delete an application (`{"message": "application deleted"}`)                                             |

### Registration example

**Request:**

`POST /users/register`

```json
{
  "username": "arjun",
  "email": "arjun@example.com",
  "password": "secret123"
}
```

**Successful response (`201 Created`):**

```json
{
  "id": 1,
  "username": "arjun",
  "email": "arjun@example.com"
}
```

### Login example

**Request:**

`POST /login` (`application/x-www-form-urlencoded`)

```text
username=arjun&password=secret123
```

*(You can pass either your `username` or `email` in the `username` field.)*

**Successful response (`200 OK`):**

```json
{
  "access_token": "<jwt-token>",
  "token_type": "bearer"
}
```

## Getting Started

### Prerequisites

- Python
- PostgreSQL
- Git

### 1. Clone the repository

```bash
git clone https://github.com/purna9101/CareerOS.git
cd CareerOS
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Activate it in Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

If not already present in your environment (until added to `requirements.txt`), also install:

```bash
python -m pip install PyJWT python-multipart
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/careeros
TEST_DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/careeros_test
SECRET_KEY=YOUR_SECRET_KEY
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Replace the placeholders with your local PostgreSQL credentials and a strong random secret key (for example: `python -c "import secrets; print(secrets.token_hex(32))"`). `ALGORITHM` defaults to `HS256` and `ACCESS_TOKEN_EXPIRE_MINUTES` defaults to `30` (parsed as an integer).

Never commit `.env` files, database credentials, or secret keys.

> **CORS:** Local development currently allows requests from `http://127.0.0.1:5500`.

### 5. Apply database migrations

```bash
alembic upgrade head
```

### 6. Start the development server

```bash
uvicorn app.main:app --reload
```

Open Swagger UI at:

`http://127.0.0.1:8000/docs`

## Engineering Focus

CareerOS is being developed incrementally using a practical backend engineering workflow:

**Understand → Reason → Implement → Test → Review → Commit → Explain**

The project focuses on:

- REST API design and HTTP semantics.
- Relational database design and integrity.
- Secure password hashing and JWT authentication.
- Request validation and error handling.
- Database migrations.
- Automated testing and maintainable code.

## Future Development

Planned improvements include:

- JWT verification dependency (`get_current_user`) and protected `/applications` endpoints.
- Wiring `user_id` into `POST /applications` and scoping all application operations to the authenticated user.
- Adding `response_model=ApplicationResponse` to `POST /applications` and fixing `PUT /applications/{application_id}` (`response_model` and `data.status.value`).
- Updating `test/test_applications.py` for user ownership and adding tests for registration, login, `PUT`, and filters.
- Pinning `PyJWT` and `python-multipart` in `requirements.txt`.
- Resume upload and association with job applications.
- Application analytics and job-search insights.
- Docker-based deployment and CI/CD automation.

---

**CareerOS — Building a practical foundation in Python backend engineering.**
