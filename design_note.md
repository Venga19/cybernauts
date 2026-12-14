# Railway Reservation System — Design Note

## Domain

The system manages railway **users**, **trains**, **bookings**, **tickets**, and **waitlist entries**. It is implemented as a FastAPI application; JSON files provide persistent storage.

## Models and relationships

- **User** (`user_id`, name, email, password, role): an account that can book journeys or administer the system. Public user responses omit the password.
- **Train** (`train_id`, name, train number, source, destination, total seats): a route and its seat capacity.
- **Booking** (`booking_id`, `user_id`, `train_id`, journey date, status): connects one user to one train for a particular date. A confirmed booking receives a ticket.
- **Ticket** (`ticket_id`, `booking_id`, seat number, passenger name, status): the travel record associated with a booking. A cancelled booking’s ticket is cancelled too.
- **Waitlist entry** (`waiting_id`, `user_id`, `train_id`, journey date, status): records a request when the selected train has no seats. It is separate from bookings and has no ticket until promoted.
- **Additional passenger** (name, age, gender): passenger details attached to a confirmed booking, subject to a limit.

Pydantic request models validate incoming user, train, booking, ticket, passenger, and password-change data. Response models define the public shapes returned for users, trains, bookings, and tickets.

## Roles

- **Passenger:** books journeys, cancels their own bookings, and adds passenger details to their own confirmed bookings.
- **Admin:** adds, updates, and deletes trains.
- **TTE:** looks up and verifies tickets.

## Business rules

- Train numbers are unique when `UNIQUE_TRAIN_NUMBER` is enabled (default: `True`).
- Past journey dates are rejected when `PREVENT_PAST_BOOKINGS` is enabled (default: `True`).
- A user cannot have duplicate confirmed bookings, or duplicate active waitlist entries, for the same train and date.
- Confirmed bookings consume seats for their train and journey date. If full, a request joins the waitlist rather than receiving a ticket.
- Cancelling a booking cancels its ticket and promotes the first waiting entry for that train and date. Promotion creates a confirmed booking and ticket.
- Train capacity cannot be lowered below the highest confirmed booking count on any journey date; trains with active confirmed bookings cannot be deleted.
- Booking ownership checks are enabled by default. A confirmed booking can have up to six additional passenger records.
- Ticket verification requires a TTE and an existing ticket. Cancelled tickets are always rejected; `VERIFY_CONFIRMED_TICKETS_ONLY` (default: `True`) also requires the ticket status to be `Confirmed`.
- Password changes require the correct current password and a different new password.

## Persistence

Users, trains, bookings, tickets, and waitlist entries are stored in `users.json`, `trains.json`, `bookings.json`, `tickets.json`, and `waiting_list.json`. Missing files are initialized with starter data. At startup, confirmed bookings without matching tickets are issued tickets.
