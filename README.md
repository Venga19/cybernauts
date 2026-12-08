# Railway Reservation System API

A railway reservation backend built with Python and FastAPI. It supports user and train management, bookings, ticket issuance, seat availability, waiting-list promotion, and ticket verification. Application data is stored in JSON files rather than a database.

## Features

- Passenger, Admin, and TTE roles
- Train search and date-specific seat availability
- Booking confirmation with ticket ID and seat assignment
- Waiting-list entries when a train is full; promotion when a confirmed booking is cancelled
- Ticket lookup and TTE verification
- Pydantic request validation and FastAPI-generated API documentation

## Run the application

```bash
python -m pip install -r requirements.txt
uvicorn project_main:app --reload
```

The API is available at `http://127.0.0.1:8000`. Open `/docs` for the interactive Swagger UI.

To run the integration checks, start the API and run:

```bash
python check_railway.py
```

The test script sends requests to `http://127.0.0.1:8000` and modifies application data. Make sure to delete previous .json files for all tests to work properly.

## Data storage

The application stores these JSON files alongside `project_main.py` by default:

| File | Contents |
| --- | --- |
| `users.json` | User profiles and passwords |
| `trains.json` | Train names, numbers, routes, and seat capacities |
| `bookings.json` | Booking records and attached passenger details |
| `tickets.json` | Issued ticket IDs, seat numbers, and ticket status |
| `waiting_list.json` | Waiting-list records |

On startup, missing files are created with starter records. Confirmed bookings without a ticket are issued one at startup and saved to `tickets.json`.

## Pydantic models

| Model | Purpose |
| --- | --- |
| `UserCreate` | Registration input: name, email, password, and role |
| `UserUpdate` | Optional name and email updates |
| `UserResponse` | Registration/login result; excludes the password |
| `UserDetails` | Public user profile fields |
| `TrainCreate` | New train details, including route and seat capacity |
| `TrainUpdate` | Optional train name, route, and capacity updates |
| `TrainResponse` | Train details with calculated available seats |
| `BookingCreate` | User, train, and journey date for a booking request |
| `BookingResponse` | Booking result, including an optional `ticket_id` |
| `TicketCreate` | Booking ID and passenger name for ticket input |
| `TicketResponse` | Ticket ID, booking ID, seat, passenger name, and status |
| `PassengerCreate` | Name, age, and gender for a passenger added to a booking |
| `PasswordChange` | Current and new password for changing an account password |

## Helper functions

Shared logic in `project_main.py` keeps endpoint handlers consistent:

- **Persistence:** `load_data()` reads a JSON file and initializes missing files from starter data; `save_data()` writes updated records.
- **Lookups and IDs:** `find_user()`, `find_train()`, `find_booking()`, and `find_ticket()` retrieve records or return a `404` error. `get_next_id()` generates the next numeric ID, and `get_ticket_id_for_booking()` finds the ticket associated with a booking.
- **Authorization and validation:** `check_role()` verifies a user's role; `check_booking_ownership()` enforces booking ownership; `check_departure_date()` rejects past journey dates; `validate_ticket()` always rejects cancelled tickets and can optionally require confirmed status.
- **Availability and waiting list:** `count_confirmed_bookings()` and `check_seat_availability()` calculate capacity for a train and date. `add_to_waiting_list()` prevents duplicate active entries and persists new ones.
- **Ticket issuance:** `issue_ticket_for_booking()` reuses an existing ticket or assigns a free seat and creates one. `backfill_confirmed_booking_tickets()` runs at startup to issue tickets for older confirmed bookings.
- **Search and fare:** `search_trains()` filters trains by route and availability. `calculate_fare()` currently returns a fixed base fare calculation.

## Rules

The following rules govern booking, train, passenger, and ticket operations. The four settings below are defined near the top of `project_main.py`.

| Setting | Default | Behavior |
| --- | --- | --- |
| `UNIQUE_TRAIN_NUMBER` | `True` | When enabled, a train number must be unique when an Admin adds a train. |
| `PREVENT_PAST_BOOKINGS` | `True` | When enabled, booking and date-specific train searches reject journey dates earlier than today. |
| `CHECK_BOOKING_OWNERSHIP` | `True` | When enabled, passengers can cancel a booking or add passengers only to their own booking. |
| `VERIFY_CONFIRMED_TICKETS_ONLY` | `True` | When enabled, ticket verification requires `Confirmed` status. Cancelled tickets are always rejected, regardless of this setting. |

## API endpoints

### Users

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/users/register` | Register a user |
| `POST` | `/users/login` | Log in |
| `GET` | `/users/{user_id}` | Get public user details |
| `PUT` | `/users/{user_id}/password` | Change password |

### Trains

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/trains` | List trains |
| `GET` | `/trains/{train_id}` | Get train details and availability |
| `GET` | `/trains_search` | Search by route and optional journey date |
| `GET` | `/trains/{train_id}/seats` | Check seat availability |
| `GET` | `/trains/{train_id}/schedule` | Get a train's schedule |
| `POST` | `/trains` | Add a train (Admin) |
| `PUT` | `/trains/{train_id}` | Update a train (Admin) |
| `DELETE` | `/trains/{train_id}` | Delete a train (Admin) |

### Bookings and tickets

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/bookings` | Create a booking or add the request to the waitlist |
| `GET` | `/booking_details` | Find a booking by user, train, and journey date |
| `GET` | `/users/{user_id}/bookings` | List a user's bookings and waitlist entries |
| `GET` | `/bookings/{booking_id}/status` | Check booking or waitlist status |
| `DELETE` | `/bookings/{booking_id}` | Cancel a booking and promote a waiting passenger |
| `POST` | `/bookings/{booking_id}/passengers` | Add passenger details to a confirmed booking |
| `GET` | `/tickets/{ticket_id}` | View ticket details |
| `POST` | `/tickets/{ticket_id}/verify` | Verify a ticket (TTE) |

