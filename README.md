# Railway Reservation System API

A lightweight, robust RESTful API for managing railway operations, passenger registration, role-based authentication, train inquiries, seat availability, ticket bookings, automated waiting lists, and ticket verification built with **FastAPI** and **Pydantic**.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Data Storage & Persistence](#data-storage--persistence)
- [Configuration & Policy Settings](#configuration--policy-settings)
- [Data Models & Validation Rules (Pydantic Schemas)](#data-models--validation-rules-pydantic-schemas)
  - [Field Constraints & Input Validation](#field-constraints--input-validation)
  - [Model Specifications](#model-specifications)
- [API Endpoints](#api-endpoints)
  - [User Authentication & Management](#user-authentication--management)
  - [Train Management & Inquiry](#train-management--inquiry)
  - [Booking & Waitlist Management](#booking--waitlist-management)
  - [Ticketing & Ticket Verification](#ticketing--ticket-verification)
  - [Interactive API Documentation](#interactive-api-documentation)
- [Frontend Web Interface](#frontend-web-interface)
- [Core Business Logic & Helper Functions](#core-business-logic--helper-functions)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Environment Setup & Installation](#environment-setup--installation)
  - [Running the Application (Uvicorn)](#running-the-application-uvicorn)
  - [Using the Frontend Application](#using-the-frontend-application)
- [Project Structure](#project-structure)

---

## Overview

The **Railway Reservation System** provides backend services designed to automate railway ticketing and reservation workflows. It enforces strict Role-Based Access Control (supporting Passenger, Admin, and TTE personas), validates seat capacities, prevents invalid/past-date bookings, manages a FIFO waiting list with automatic seat reallocation upon cancellations, and provides ticket verification for onboard examiners.

---

## Key Features

- **User Authentication & Role-Based Access Control (RBAC):**
  - Registration with duplicate email prevention.
  - Secure credential-based login verification.
  - Distinct system roles: `Passenger`, `Admin`, and `TTE` (Traveling Ticket Examiner).
  - Admin-protected endpoints (e.g., train removal).
- **Train Management & Route Search:**
  - Route configurations (source station, destination station, train number, and total capacity).
  - Seat availability checking by train and journey date.
  - Station-to-station train search filters.
- **Booking & Dynamic Seat Engine:**
  - Real-time seat availability calculation subtracting confirmed bookings from total coach capacity.
  - Strict past-date prevention preventing booking departures earlier than the current date.
  - Booking ownership verification ensuring users can only view or modify their own bookings.
- **Automated Waiting List & Cancellation Handling:**
  - When train capacity is exhausted, booking requests are automatically enqueued to a waiting list.
  - Upon booking cancellation, the newly freed seat is automatically reallocated to the next queued waiting-list passenger.
- **Ticketing & Fare Calculation:**
  - Dynamic ticket status verification (`Confirmed` vs `Waiting`).
  - Distance and base-fare computation logic for fare estimates.
- **Strict Pydantic Input Validation:**
  - All input payloads and responses are enforced with Pydantic `Field()` constraints (boundary limits, length limits, and positive integer validation).
- **Zero-Dependency JSON Persistence:**
  - Stores all records in modular JSON files (`users.json`, `trains.json`, `bookings.json`, `tickets.json`, `waiting_list.json`).
  - Auto-initializes starter data on initial launch if files do not exist.

---

## System Architecture

```mermaid
flowchart TD
    Client[Client / Frontend / API Tester]
    API[FastAPI Application: project_main.py]

    subgraph Core Modules
        Auth[User Auth & RBAC Engine]
        TrainMgmt[Train Lookup & Seat Engine]
        BookingEng[Booking & Waitlist Engine]
        TicketVerif[Ticket Verification & Fare Engine]
    end

    subgraph Storage [JSON Persistence Layer]
        UsersFile[(users.json)]
        TrainsFile[(trains.json)]
        BookingsFile[(bookings.json)]
        TicketsFile[(tickets.json)]
        WaitlistFile[(waiting_list.json)]
    end

    Client <-->|HTTP Requests / Responses| API
    API --> Auth
    API --> TrainMgmt
    API --> BookingEng
    API --> TicketVerif

    Auth <--> UsersFile
    TrainMgmt <--> TrainsFile
    BookingEng <--> BookingsFile
    BookingEng <--> WaitlistFile
    TicketVerif <--> TicketsFile
```

---

## Data Storage & Persistence

The application employs a lightweight, file-based JSON persistence layer requiring no external database servers:

- **Storage Location:** Configurable via the `LIBRARY_DATA` environment variable; defaults to the application directory.
- **Files Managed:**
  - `users.json`: Registered user accounts, passwords, and assigned roles.
  - `trains.json`: Train catalog, numbers, routes, and total seat capacities.
  - `bookings.json`: Active confirmed journey reservations.
  - `tickets.json`: Issued ticket records, seat numbers, and passenger names.
  - `waiting_list.json`: Queue of waitlisted booking requests pending seat availability.

> **Auto-Seeding:** If storage files are absent, the application automatically initializes them with sample starter records for users (Passenger, Admin, TTE), trains, confirmed bookings, and waitlist entries.

---

## Configuration & Policy Settings

System policies are controlled via configuration toggles defined in `project_main.py`:

| Setting Variable | Default | Purpose |
| :--- | :---: | :--- |
| `UNIQUE_TRAIN_NUMBER` | `True` | Enforces uniqueness across train identification numbers |
| `PREVENT_PAST_BOOKINGS` | `True` | Disallows ticket reservations for dates earlier than today |
| `CHECK_BOOKING_OWNERSHIP` | `True` | Restricts booking cancellation and queries to the booking owner |
| `VERIFY_CONFIRMED_TICKETS_ONLY` | `True` | Restricts valid ticket verification exclusively to confirmed statuses |

---

## Data Models & Validation Rules (Pydantic Schemas)

All request payloads and response contracts are built using Pydantic `BaseModel` classes with explicit `Field()` constraint limits to guarantee schema compliance, data sanitization, and automatic generation of OpenAPI documentation.

### Field Constraints & Input Validation

The system enforces input boundaries using `Field()`:
- **Required Fields (`...`):** Ensures mandatory values cannot be omitted from request bodies.
- **String Length Limits (`min_length`, `max_length`):** Prevents empty strings and buffer-overflow/DoS payload sizes.
- **Numeric Limits (`ge`, `le`):** Enforces positive IDs (`ge=1`), valid seat counts (`ge=1, le=5000`), and non-negative available seat counts (`ge=0`).

### Model Specifications

| Model Class | Field Name | Data Type | Validation Rules / Limits | Description |
| :--- | :--- | :--- | :--- | :--- |
| **`UserCreate`** | `name`<br>`email`<br>`password`<br>`role` | `str`<br>`str`<br>`str`<br>`str` | `min_length=1, max_length=100`<br>`min_length=5, max_length=100`<br>`min_length=6, max_length=128`<br>`min_length=3, max_length=20` | Full name<br>Email address<br>Password (min 6 chars)<br>Role (`Passenger`, `Admin`, `TTE`) |
| **`UserUpdate`** | `name`<br>`email` | `Optional[str]`<br>`Optional[str]` | `default=None, min_length=1, max_length=100`<br>`default=None, min_length=5, max_length=100` | Optional update fields |
| **`UserResponse`** | `message`<br>`user_id`<br>`name`<br>`email`<br>`role` | `str`<br>`int`<br>`str`<br>`str`<br>`str` | `min_length=1, max_length=200`<br>`ge=1`<br>`min_length=1, max_length=100`<br>`min_length=5, max_length=100`<br>`min_length=3, max_length=20` | Response status message<br>User ID ($\ge 1$)<br>User name<br>Email<br>Role |
| **`UserDetails`** | `user_id`<br>`name`<br>`email`<br>`role` | `int`<br>`str`<br>`str`<br>`str` | `ge=1`<br>`min_length=1, max_length=100`<br>`min_length=5, max_length=100`<br>`min_length=3, max_length=20` | User profile representation |
| **`TrainCreate`** | `train_name`<br>`train_number`<br>`source`<br>`destination`<br>`total_seats` | `str`<br>`str`<br>`str`<br>`str`<br>`int` | `min_length=1, max_length=100`<br>`min_length=1, max_length=20`<br>`min_length=1, max_length=100`<br>`min_length=1, max_length=100`<br>`ge=1, le=5000` | Train title<br>Train number<br>Origin station<br>Terminus station<br>Capacity ($1 \le \text{seats} \le 5000$) |
| **`TrainUpdate`** | `train_name`<br>`source`<br>`destination`<br>`total_seats` | `Optional[str]`<br>`Optional[str]`<br>`Optional[str]`<br>`Optional[int]` | `default=None, min_length=1, max_length=100`<br>`default=None, min_length=1, max_length=100`<br>`default=None, min_length=1, max_length=100`<br>`default=None, ge=1, le=5000` | Optional train modifications |
| **`TrainResponse`** | `train_id`<br>`train_name`<br>`train_number`<br>`source`<br>`destination`<br>`total_seats`<br>`available_seats` | `int`<br>`str`<br>`str`<br>`str`<br>`str`<br>`int`<br>`int` | `ge=1`<br>`min_length=1, max_length=100`<br>`min_length=1, max_length=20`<br>`min_length=1, max_length=100`<br>`min_length=1, max_length=100`<br>`ge=1, le=5000`<br>`ge=0, le=5000` | Train ID ($\ge 1$)<br>Train name<br>Train number<br>Source<br>Destination<br>Capacity<br>Available seats ($\ge 0$) |
| **`BookingCreate`** | `user_id`<br>`train_id`<br>`journey_date` | `int`<br>`int`<br>`date` | `ge=1`<br>`ge=1`<br>ISO Date format (`YYYY-MM-DD`) | Passenger ID<br>Train ID<br>Date of journey |
| **`BookingResponse`** | `message`<br>`booking_id`<br>`ticket_id`<br>`user_id`<br>`train_id`<br>`journey_date`<br>`booking_status` | `str`<br>`int`<br>`int` (optional)<br>`int`<br>`int`<br>`date`<br>`str` | `min_length=1, max_length=200`<br>`ge=1`<br>`ge=1` when present<br>`ge=1`<br>`ge=1`<br>ISO Date format (`YYYY-MM-DD`)<br>`min_length=1, max_length=50` | Operation feedback<br>Booking ID ($\ge 1$)<br>Issued ticket ID when confirmed<br>User ID<br>Train ID<br>Journey date<br>Status (`Confirmed`, `Cancelled`, `Waiting`) |
| **`TicketCreate`** | `booking_id`<br>`passenger_name` | `int`<br>`str` | `ge=1`<br>`min_length=1, max_length=100` | Associated booking ID<br>Passenger legal name |
| **`TicketResponse`** | `ticket_id`<br>`booking_id`<br>`seat_number`<br>`passenger_name`<br>`ticket_status` | `int`<br>`int`<br>`str`<br>`str`<br>`str` | `ge=1`<br>`ge=1`<br>`min_length=1, max_length=20`<br>`min_length=1, max_length=100`<br>`min_length=1, max_length=50` | Ticket ID ($\ge 1$)<br>Booking ID<br>Allocated seat (e.g. `A1-25`)<br>Passenger name<br>Status (`Confirmed`) |

---

## API Endpoints

### User Authentication & Management

| Method | Endpoint | Description | Parameters / Payload |
| :--- | :--- | :--- | :--- |
| `POST` | `/users/register` | Register a new user | Body: `UserCreate` |
| `POST` | `/users/login` | Authenticate an existing user | Query: `email`, `password` |
| `GET` | `/users/{user_id}` | Retrieve profile details | Path: `user_id` |

#### Sample: Register User (`POST /users/register`)
**Request Body:**
```json
{
  "name": "Jane Doe",
  "email": "jane@example.com",
  "password": "securepassword",
  "role": "Passenger"
}
```
**Response (`200 OK`):**
```json
{
  "message": "User registered successfully",
  "user_id": 4,
  "name": "Jane Doe",
  "email": "jane@example.com",
  "role": "Passenger"
}
```

---

### Train Management & Inquiry

| Method | Endpoint | Description | Parameters / Payload | Access |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/trains/search` | Search trains by source, destination, and optional date | Query: `source`, `destination`, `journey_date` (Optional) | Public |
| `GET` | `/trains/{train_id}/seats` | Check total, booked, and available seats | Path: `train_id`, Query: `journey_date` (Optional) | Public |
| `PUT` | `/trains/{train_id}` | Update train attributes (name, route, seats) | Path: `train_id`, Query: `user_id`, Body: `TrainUpdate` | **Admin Only** |
| `DELETE` | `/trains/{train_id}` | Remove a train from service | Path: `train_id`, Query: `user_id` | **Admin Only** |

#### Sample: Check Seat Availability (`GET /trains/101/seats?journey_date=2026-12-15`)
**Response (`200 OK`):**
```json
[
  {
    "train_id": 101,
    "journey_date": "2026-12-15",
    "total_seats": 100,
    "booked_seats": 1,
    "available_seats": 99
  }
]
```

---

### Booking & Waitlist Management

| Method | Endpoint | Description | Parameters / Payload |
| :--- | :--- | :--- | :--- |
| `GET` | `/users/{user_id}/bookings` | View all bookings and waiting list entries for a user | Path: `user_id` |
| `POST` | `/bookings` | Reserve a seat on a train (queues to waitlist if fully booked) | Body: `BookingCreate` |
| `DELETE` | `/bookings/{booking_id}` | Cancel reservation & reallocate seat to waitlist passenger | Path: `booking_id`, Query: `user_id` |
| `GET` | `/booking_status` | Query booking status by date and train | Query: `user_id`, `train_id`, `journey_date` |
| `GET` | `/bookings/{booking_id}/status` | Check if booking is Confirmed, Waiting, or Cancelled (Owner or Admin) | Path: `booking_id`, Query: `user_id` |

#### Sample: Book Ticket (`POST /bookings`)
**Request Body:**
```json
{
  "user_id": 1,
  "train_id": 101,
  "journey_date": "2026-12-15"
}
```
**Response (`200 OK`):**
```json
{
  "message": "Booking successful",
  "booking_id": 1002,
  "ticket_id": 5002,
  "user_id": 1,
  "train_id": 101,
  "journey_date": "2026-12-15",
  "booking_status": "Confirmed"
}
```
Each confirmed booking also creates a matching record in `tickets.json`. The returned ticket ID is shown in the booking confirmation and in the passenger's Trips list. Bookings that were already confirmed before ticket issuance was added are backfilled with tickets when the API starts.

---

### Ticketing & Ticket Verification

| Method | Endpoint | Description | Parameters / Payload | Access |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/tickets/{ticket_id}` | View full passenger ticket details | Path: `ticket_id` | Public |
| `POST` | `/tickets/{ticket_id}/verify` | Validate ticket status during boarding | Path: `ticket_id`, Query: `user_id` | **TTE Only** |

#### Sample: View Ticket Details (`GET /tickets/5001`)
**Response (`200 OK`):**
```json
{
  "ticket_id": 5001,
  "booking_id": 1001,
  "seat_number": "A1-25",
  "passenger_name": "Rahul Sharma",
  "ticket_status": "Confirmed"
}
```

#### Sample: Verify Ticket (`POST /tickets/5001/verify?user_id=3`)
**Response (`200 OK`):**
```json
{
  "message": "Ticket verified successfully",
  "ticket_id": 5001,
  "booking_id": 1001,
  "passenger_name": "Rahul Sharma",
  "seat_number": "A1-25",
  "ticket_status": "Confirmed",
  "verified": true
}
```

---

### Interactive API Documentation

FastAPI automatically serves interactive, live documentation directly from the application schema:
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc UI:** `http://127.0.0.1:8000/redoc`

---

## Frontend Web Interface

The project includes an interactive, zero-dependency **Single Page Application (SPA)** served directly by FastAPI at the root URL (`http://127.0.0.1:8000/`).

### Key UI Features

1. **Role & Persona Switcher (Top Header):**
   - Instantly switch between test personas with one click:
     - **Passenger:** Rahul Sharma (`user_id: 1`)
     - **Admin:** Admin User (`user_id: 2`)
     - **TTE:** Amit Verma (`user_id: 3`)
   - Shows active user ID and color-coded role badge; automatically updates user ID inputs across all forms.
2. **Trains & Seat Availability Tab:**
   - Search trains by source station, destination station, and optional journey date (`GET /trains/search`).
   - Visual catalog of starter train routes (ID, Name, Number, Route, Total Capacity) synced with admin updates/deletions.
   - Real-time seat availability inquiry by train and journey date (`GET /trains/{id}/seats`).
   - "Book" shortcuts that automatically pre-fill the reservation form (including journey date when searched).
3. **Book Ticket Tab:**
   - Reserve seats on any train (`POST /bookings`).
   - Displays real-time confirmation status or notifies the passenger if train is full and they have been added to the waiting list.
4. **Check Status & Cancel Tab:**
   - Check booking status by booking ID or waiting ID (`GET /bookings/{id}/status`, accessible to owner or Admin).
   - View all bookings and waiting list entries for a user (`GET /users/{id}/bookings`) with quick Status/Cancel actions.
   - Query booking status by user ID, train ID, and journey date (`GET /booking_status`).
   - Cancel bookings (`DELETE /bookings/{id}`) with automated seat promotion for queued passengers.
5. **TTE Ticket Verification Tab:**
   - Inspect full passenger ticket details (`GET /tickets/{id}`).
   - Verify ticket for boarding (`POST /tickets/{id}/verify`) with role-based restriction (TTE only).
6. **Admin Portal Tab:**
   - Edit train route, name, and seat capacity (`PUT /trains/{id}`).
   - Remove decommissioned trains (`DELETE /trains/{id}`).
7. **User Accounts Tab:**
   - Register new accounts (`POST /users/register`) and authenticate (`POST /users/login`).
8. **Real-Time FastAPI Activity Console:**
   - Displays real-time HTTP requests, response status codes (`200 OK`, `400 Bad Request`, `403 Forbidden`, `422 Unprocessable Entity`), and JSON payloads at the bottom of the screen.

---

## Core Business Logic & Helper Functions

The application centralizes core business rules inside modular helper functions in `project_main.py`:

- **`check_role(user_id, required_role)`:** Enforces RBAC permissions. Verifies the requesting user holds the required role (e.g. `Admin` for train deletion); returns `403 Forbidden` if unauthorized.
- **`check_seat_availability(train_id, journey_date)`:** Queries the persistence layer to count confirmed bookings for a specific train and date, returning whether available capacity remains.
- **`add_to_waiting_list(booking)`:** Automatically enqueues booking requests to `waiting_list.json` when train capacity is reached.
- **`check_departure_date(journey_date)`:** Blocks past-dated bookings by comparing against `date.today()`, raising `400 Bad Request`.
- **`check_booking_ownership(user_id, booking_id)`:** Enforces data isolation ensuring passengers can only cancel or view their own reservations.
- **`validate_ticket(ticket_id)`:** Verifies ticket validity and checks that status is `Confirmed` (for TTE inspection).
- **`calculate_fare(train_id, journey_date)`:** Multiplies base fare by distance factors to return ticket pricing.
- **`search_trains(source, destination, journey_date)`:** Case-insensitively matches train routes and filters by seat availability.

---

## Getting Started

### Prerequisites

- **Python 3.9+**
- **pip** package manager

### Environment Setup & Installation

1. **Navigate to the project root directory:**
   ```bash
   cd cybernauts
   ```

2. **Create and activate a virtual environment:**
   ```bash
   # On macOS/Linux:
   python3 -m venv .venv
   source .venv/bin/activate

   # On Windows:
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. **Install required dependencies:**
   ```bash
   pip install fastapi uvicorn pydantic
   ```

### Running the Application (Uvicorn)

Start the unified backend and frontend server using Uvicorn:

```bash
uvicorn project_main:app --reload
```

The server will initialize at `http://127.0.0.1:8000`.

### Using the Frontend Application

1. Open your web browser and navigate to:
   ```text
   http://127.0.0.1:8000/
   ```
2. **Test Passenger Flow:**
   - Select **Rahul Sharma (Passenger)** from the top-right switcher.
   - Go to **Trains & Availability**, pick train `101`, and click **Query Seat Availability**.
   - Go to **Book Ticket** and submit a reservation for date `2026-12-15`.
   - Inspect the **Live API Response Log** at the bottom to see the `POST /bookings` JSON response.
3. **Test TTE Flow:**
   - Switch active user to **Amit Verma (TTE)**.
   - Go to **TTE Ticket Verification**, enter Ticket ID `5001`, and click **Verify Ticket**.
   - Try verifying with user ID `1` (Passenger) to see FastAPI reject with `403 Forbidden` (`Access denied`).
4. **Test Admin Flow:**
   - Switch active user to **Admin User**.
   - Go to **Admin Portal**, enter Train ID `101`, and update the train name or seat capacity.
5. **View Interactive API Documentation:**
   - Swagger UI: `http://127.0.0.1:8000/docs`
   - ReDoc UI: `http://127.0.0.1:8000/redoc`

---

## Project Structure

```text
cybernauts/
├── project_main.py     # Main application file (FastAPI routes, Pydantic models, domain logic)
├── static/
│   └── index.html      # Interactive Single-Page Application (Frontend Web UI)
├── README.md           # Project documentation and API specification
├── users.json          # (Persistence store) User accounts & credentials
├── trains.json         # (Persistence store) Train schedules and seat capacities
├── bookings.json       # (Persistence store) Confirmed bookings
├── tickets.json        # (Persistence store) Passenger ticket records
└── waiting_list.json   # (Persistence store) Automated passenger waitlist queue
```
