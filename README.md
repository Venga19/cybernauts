# Railway Reservation System API

A lightweight, robust RESTful API for managing railway operations, passenger registration, authentication, train inquiries, ticket bookings, and ticket verification built with **FastAPI** and **Pydantic**.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Project Architecture](#project-architecture)
- [Data Storage & Persistence](#data-storage--persistence)
- [Configuration & Settings](#configuration--settings)
- [API Endpoints](#api-endpoints)
  - [User Management](#user-management)
  - [Interactive Documentation](#interactive-documentation)
- [Data Models (Schemas)](#data-models-schemas)
- [Core Business Logic & Helper Functions](#core-business-logic--helper-functions)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Running the Server](#running-the-server)
- [Project Structure](#project-structure)

---

## Overview

The **Railway Reservation System** provides backend services to manage railway reservation workflows. It supports multiple user personas (Passenger, Admin, and TTE), manages train schedules, ensures seat availability before booking, prevents invalid/past-date bookings, and provides ticket validation.

---

## Key Features

- **User Authentication & Role-Based Access Control (RBAC):**
  - Registration with duplicate email prevention.
  - Secure login endpoint verifying user credentials.
  - Distinct roles: `Passenger`, `Admin`, and `TTE` (Traveling Ticket Examiner).
- **Train Management & Search:**
  - Route planning (source to destination) with train numbers and total seat capacities.
  - Search trains by source, destination, and journey date.
- **Booking & Seat Availability:**
  - Seat availability checking based on confirmed bookings per train and journey date.
  - Past-date booking prevention to enforce schedule validity.
  - Ownership validation ensuring users can only modify their own bookings.
- **Ticketing & Verification:**
  - Confirmation status tracking.
  - Ticket validation for TTE inspection (only confirmed tickets are valid).
  - Dynamic fare calculation based on base rates and distance factors.
- **Auto-Initializing JSON Persistence:**
  - Stores data in flat JSON files (`users.json`, `trains.json`, `bookings.json`, `tickets.json`).
  - Automatically seeds starter data on initial launch if files do not exist.
- **Interactive Documentation:**
  - Auto-generated Swagger UI and ReDoc interfaces via FastAPI.

---

## Project Architecture

```mermaid
flowchart TD
    Client[Client / Frontend / Postman]
    API[FastAPI Application: project_main.py]

    subgraph Core Modules
        Auth[User Auth & RBAC]
        TrainMgmt[Train Lookup & Search]
        BookingEng[Booking & Seat Engine]
        TicketVerif[Ticket Validation & Fare Engine]
    end

    subgraph Storage [JSON Persistence Layer]
        UsersFile[(users.json)]
        TrainsFile[(trains.json)]
        BookingsFile[(bookings.json)]
        TicketsFile[(tickets.json)]
    end

    Client <-->|HTTP Requests| API
    API --> Auth
    API --> TrainMgmt
    API --> BookingEng
    API --> TicketVerif

    Auth <--> UsersFile
    TrainMgmt <--> TrainsFile
    BookingEng <--> BookingsFile
    TicketVerif <--> TicketsFile
```

---

## Data Storage & Persistence

The application uses JSON files for persistence, making it lightweight and zero-dependency for databases.

- **Data Directory:** Configurable via the `LIBRARY_DATA` environment variable. Defaults to the directory containing `project_main.py`.
- **Files Managed:**
  - `users.json`: Stores registered user profiles and roles.
  - `trains.json`: Stores train details, routes, and capacities.
  - `bookings.json`: Stores journey reservations and booking statuses.
  - `tickets.json`: Stores passenger seat allocations and ticket confirmation statuses.

> **Note:** If data files do not exist or are empty, the application auto-initializes them with predefined starter datasets (sample users including Admin, TTE, and Passenger, sample train routes, and sample confirmed bookings).

---

## Configuration & Settings

Configurable policy toggles defined in [project_main.py](file:///home/shauryarathore/Documents/GitHub/cybernauts/project_main.py):

| Setting Variable | Default | Description |
| :--- | :---: | :--- |
| `UNIQUE_TRAIN_NUMBER` | `True` | Enforces unique train numbers across the system |
| `CHECK_SEAT_AVAILABILITY` | `True` | Ensures seat availability before booking |
| `PREVENT_PAST_BOOKINGS` | `True` | Disallows bookings on dates prior to today |
| `CHECK_BOOKING_OWNERSHIP` | `True` | Verifies the user owns the booking being queried/modified |
| `VERIFY_CONFIRMED_TICKETS_ONLY` | `True` | Ensures only tickets marked `Confirmed` are validated |

---

## API Endpoints

### User Management

| Method | Endpoint | Description | Request Body / Params |
| :--- | :--- | :--- | :--- |
| `POST` | `/users/register` | Register a new user | `UserCreate` (JSON) |
| `POST` | `/users/login` | Authenticate an existing user | Query params: `email`, `password` |
| `GET` | `/users/{user_id}` | Fetch user profile details | Path param: `user_id` |

#### 1. Register User (`POST /users/register`)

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

#### 2. User Login (`POST /users/login`)

**Request:**
`POST /users/login?email=jane@example.com&password=securepassword`

**Response (`200 OK`):**
```json
{
  "message": "Login successful",
  "user_id": 4,
  "name": "Jane Doe",
  "email": "jane@example.com",
  "role": "Passenger"
}
```

#### 3. Get User Details (`GET /users/{user_id}`)

**Request:**
`GET /users/4`

**Response (`200 OK`):**
```json
{
  "user_id": 4,
  "name": "Jane Doe",
  "email": "jane@example.com",
  "role": "Passenger"
}
```

### Interactive Documentation

FastAPI provides built-in interactive documentation once the application is running:
- **Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## Data Models (Schemas)

Built using Pydantic for validation and serialization:

- **User Schemas:**
  - `UserCreate`: `name`, `email`, `password`, `role`
  - `UserUpdate`: `name` (optional), `email` (optional)
  - `UserResponse`: `message`, `user_id`, `name`, `email`, `role`
  - `UserDetails`: `user_id`, `name`, `email`, `role`
- **Train Schemas:**
  - `TrainCreate`: `train_name`, `train_number`, `source`, `destination`, `total_seats`
  - `TrainUpdate`: `train_name` (optional), `source` (optional), `destination` (optional), `total_seats` (optional)
  - `TrainResponse`: `train_id`, `train_name`, `train_number`, `source`, `destination`, `total_seats`, `available_seats`
- **Booking Schemas:**
  - `BookingCreate`: `user_id`, `train_id`, `journey_date`
  - `BookingResponse`: `booking_id`, `user_id`, `train_id`, `journey_date`, `booking_status`
- **Ticket Schemas:**
  - `TicketCreate`: `booking_id`, `passenger_name`
  - `TicketResponse`: `ticket_id`, `booking_id`, `seat_number`, `passenger_name`, `ticket_status`

---

## Core Business Logic & Helper Functions

The application includes helper functions encapsulating domain logic in [project_main.py](file:///home/shauryarathore/Documents/GitHub/cybernauts/project_main.py):

- `check_role(user_id, required_role)`: Validates user permissions against required role (`Passenger`, `Admin`, `TTE`).
- `check_seat_availability(train_id, journey_date)`: Computes available seats by subtracting confirmed bookings from the train's total seat capacity.
- `check_departure_date(journey_date)`: Blocks booking requests for past dates.
- `check_booking_ownership(user_id, booking_id)`: Enforces data isolation between users.
- `validate_ticket(ticket_id)`: Checks ticket existence and verifies confirmed status.
- `calculate_fare(train_id, journey_date)`: Calculates fare using base fare and distance multipliers.
- `search_trains(source, destination, journey_date)`: Filters trains by route and seat availability.

---

## Getting Started

### Prerequisites

- Python 3.9+
- Pip package manager

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/lakshgoel2007-coder/cybernauts.git
   cd cybernauts
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install fastapi uvicorn pydantic
   ```

### Running the Server

Start the API server with Uvicorn:

```bash
uvicorn project_main:app --reload
```

The server will start at `http://127.0.0.1:8000`.

---

## Project Structure

```text
cybernauts/
├── project_main.py     # Main application file (FastAPI routes, models, business logic)
├── README.md           # Project documentation
├── testfile.py         # Test script for repo verification
├── users.json          # (Generated on run) User persistence data
├── trains.json         # (Generated on run) Train persistence data
├── bookings.json       # (Generated on run) Booking persistence data
└── tickets.json        # (Generated on run) Ticket persistence data
```
