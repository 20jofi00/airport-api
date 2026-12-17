# Airport API

A REST API for managing airports, flights and ticket bookings.

Built with Python, Django REST Framework, PostgreSQL and Docker.

## Features

- User registration with email and password.
- JWT authentication.
- Viewing and updating the current user's profile.
- Airport, airplane, crew and route management.
- Flight search by departure airport, arrival airport and departure date.
- Flight details with occupied seats.
- Available seat counts in flight lists.
- Creating orders with multiple tickets.
- Viewing and cancelling your own orders.
- Pagination.
- Swagger documentation.

Staff users can manage airport data. Regular authenticated users can
view airport data and manage their own orders.

Flights cannot be deleted through the API.

## Booking rules

- A seat can be booked only once for the same flight.
- Rows and seats must fit the airplane's seating layout.
- The same seat cannot appear twice in one order.
- Tickets cannot be booked for departed flights.
- Ticket prices are copied from the flights when an order is created.
- An invalid ticket prevents the entire order from being created.
- Cancelling an order deletes its tickets and releases the seats.
- Booked flights cannot have their route, airplane or flight times changed.
- The seating layout of an airplane with booked tickets cannot be changed.

## Requirements

- Git.
- Docker and Docker Compose.
- Python 3.10 or newer for secret generation and local development.
- uv for local development checks.

## Run with Docker

Clone the repository:

```powershell
git clone https://github.com/20jofi00/airport-api.git
cd airport-api
git switch develop
```

Create environment files on the first setup:

```powershell
Copy-Item .env.example .env
Copy-Item .env.db.example .env.db
```

Generate a secret key:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Paste the generated value into `DJANGO_SECRET_KEY` in `.env`.

Replace `POSTGRES_PASSWORD` in `.env.db` with your own password.

Keep `POSTGRES_HOST=db` when running the application through Docker Compose.

Start the project:

```powershell
docker compose up --build -d
```

Database migrations run automatically when the application starts.

Create an administrator:

```powershell
docker compose exec app python manage.py createsuperuser
```

The database starts without sample airport data. Add airports,
airplane types, airplanes, routes and flights through the admin panel
or the API using a staff account.

## URLs

- Browsable API login: http://localhost:8008/api-auth/login/
- Swagger: http://localhost:8008/api/docs/
- OpenAPI schema: http://localhost:8008/api/schema/
- Admin panel: http://localhost:8008/admin/

## Authentication

To use the Browsable API, sign in at
http://localhost:8008/api-auth/login/ with your email and password.

Register a user:

```http
POST /api/user/register/
Content-Type: application/json
```

```json
{
  "email": "user@example.com",
  "password": "Strong-pass-4827!"
}
```

Get tokens:

```http
POST /api/user/token/
Content-Type: application/json
```

```json
{
  "email": "user@example.com",
  "password": "Strong-pass-4827!"
}
```

Use the returned access token in requests:

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

In Swagger, click **Authorize** and paste only the access token,
without the `Bearer` prefix.

Refresh an access token:

```http
POST /api/user/token/refresh/
Content-Type: application/json
```

```json
{
  "refresh": "YOUR_REFRESH_TOKEN"
}
```

## Main endpoints

| Endpoint                       | Purpose                     |
| ------------------------------ | --------------------------- |
| `/api/user/register/`          | Register a user             |
| `/api/user/token/`             | Get JWT tokens              |
| `/api/user/token/refresh/`     | Refresh an access token     |
| `/api/user/token/verify/`      | Verify a token              |
| `/api/user/me/`                | View or update your profile |
| `/api/airport/airports/`       | Airports                    |
| `/api/airport/airplane-types/` | Airplane types              |
| `/api/airport/airplanes/`      | Airplanes                   |
| `/api/airport/crew/`           | Crew members                |
| `/api/airport/routes/`         | Routes                      |
| `/api/airport/flights/`        | Flights                     |
| `/api/airport/orders/`         | Your orders                 |

Individual resources use an ID, for example:
`/api/airport/flights/1/`.

## Flight filters

```http
GET /api/airport/flights/?source=1
GET /api/airport/flights/?destination=2
GET /api/airport/flights/?departure_date=2026-12-20
```

Filters can be combined:

```http
GET /api/airport/flights/?source=1&destination=2&departure_date=2026-12-20
```

`source` and `destination` are airport IDs.

Departure dates use the `YYYY-MM-DD` format and UTC.

## Pagination

Lists contain 10 records per page by default.

```http
GET /api/airport/flights/?page=2
GET /api/airport/flights/?page_size=20
```

The maximum page size is 100. Responses contain `count`, `next`,
`previous` and `results`.

## Create an order

Use existing flight IDs and available seats:

```http
POST /api/airport/orders/
Content-Type: application/json
```

```json
{
  "tickets": [
    {
      "flight": 1,
      "row": 3,
      "seat": 2
    },
    {
      "flight": 1,
      "row": 3,
      "seat": 3
    }
  ]
}
```

The user, order and ticket prices are assigned automatically.

Rows and seats start at 1.

Cancel your order:

```http
DELETE /api/airport/orders/1/
```

A successful cancellation returns `204 No Content`.

## Common errors

- `400`: invalid data, unavailable seats or invalid booking.
- `401`: missing or invalid authentication.
- `403`: insufficient permissions.
- `404`: missing resource or an order belonging to another user.
- `409`: an airport, airplane type, airplane or route cannot be deleted
  because other records reference it.

## Tests

After changing the code, rebuild the application image:

```powershell
docker compose up --build -d app
docker compose exec app python manage.py test user airport
```

Tests cover users, permissions, flight validation, filters,
pagination and orders.

## Local code checks

Install development dependencies:

```powershell
uv sync --python 3.10
```

Run checks:

```powershell
uv run black --check .
uv run flake8 .
```

## Django and schema checks

```powershell
docker compose exec app python manage.py check
docker compose exec app python manage.py makemigrations --check --dry-run
docker compose exec app python manage.py spectacular --validate --file /tmp/schema.yml
```

## Useful Docker commands

View application logs:

```powershell
docker compose logs --tail=80 app
```

Stop the project:

```powershell
docker compose down
```

The PostgreSQL data volume is preserved.

This Docker configuration runs Django's development server.
