# Railway Reservation System API

A simple railway ticket booking backend built with Python and FastAPI.
It uses JSON files to store users, trains, bookings, tickets, and waiting list data instead of a database.

## Features

- Register and login users with roles (`Passenger`, `Admin`, `TTE`)
- View, search, add, update, and remove trains
- Book tickets and check available seats by date
- Automatic waiting list when a train is full, and auto-promotion when someone cancels
- Ticket lookup and verification by TTE

## How to Run

1. Install the required packages:
   pip install -r requirements.txt

2. Start the server:
   uvicorn project_main:app --reload

3. Open the API docs in your browser:
   http://127.0.0.1:8000/docs

## Files

- `project_main.py` - main FastAPI app with all models, helpers, and endpoints
- `requirements.txt` - Python dependencies
- `check_railway.py` - test script to check the API functions
- `users.json`, `trains.json`, `bookings.json`, `tickets.json`, `waiting_list.json` - created automatically on first run

## Main Endpoints

Users:
- POST `/users/register` - register a new user
- POST `/users/login` - login user
- GET `/users/{user_id}` - get user details

Trains:
- GET `/trains` - list all trains
- GET `/trains/search` - search trains by source and destination
- GET `/trains/{train_id}` - get train details
- GET `/trains/{train_id}/seats` - check available seats
- POST `/trains` - add a train (Admin)
- PUT `/trains/{train_id}` - update a train (Admin)
- DELETE `/trains/{train_id}` - delete a train (Admin)

Bookings & Tickets:
- POST `/bookings` - book a ticket
- GET `/bookings/{booking_id}/status` - check booking or waitlist status
- GET `/booking_status` - check booking status by user, train, and date
- GET `/users/{user_id}/bookings` - view all bookings of a user
- DELETE `/bookings/{booking_id}` - cancel a booking
- GET `/tickets/{ticket_id}` - view ticket details
- POST `/tickets/{ticket_id}/verify` - verify a ticket (TTE)
