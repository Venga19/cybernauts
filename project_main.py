"""
RAILWAY RESERVATION SYSTEM

This project is a Railway Reservation System developed using Python and FastAPI.
It allows users to register and log in, search for trains, book tickets, view
booking details and cancel reservations.

The system consists of three roles:
1. Admin : Manages train details and schedules.
2. Passenger : Searches trains, books tickets and cancels bookings.
3. TTE : Verifies tickets and passenger details.

The project uses five main models: User, Train, Booking, Ticket and Waiting list.
It implements rules such as unique train numbers, seat availability,
valid journey dates, booking ownership and ticket verification.

Data is stored persistently in JSON files using load_data() and save_data()
helper functions. Exception handling is implemented to handle missing
or corrupted JSON files.

The API provides endpoints for user management, train management,
train searches, reservations, cancellations, ticket verification
and railway statistics.

TEAM RESPONSIBILITIES (ENDPOINT ALLOCATION):

1. Laksh Goel : Endpoints 1, 2, 3, 10, 11.
2. Milin Patel: Endpoints 4, 5, 6.
3. Shaurya Rathore: Endpoints 7, 14, 15.
4. Ram Gupta: Endpoints 8, 16, 17.
5. Naunihal Singh: Endpoints 9, 12, 13.
6. Abhijeet Singh: Endpoints 18, 19 and 20.

"""

import json
import os

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from datetime import datetime, date

# Create the FastAPI application and configure the title, documentation, and version.
app = FastAPI(
    title="Railway Reservation System",
    description="An API for managing railway reservations, including train management, passenger registration, ticket booking, cancellations and ticket verification.",
    version="1.0.0"
)

# SECTION 1: SETTINGS
# These switches control business rules used by the helper functions and endpoints.

UNIQUE_TRAIN_NUMBER = True
PREVENT_PAST_BOOKINGS = True
CHECK_BOOKING_OWNERSHIP = True
VERIFY_CONFIRMED_TICKETS_ONLY = True

# SECTION 2: STORAGE
# Define the JSON files used for persistent storage and the initial sample records.

DATA_FOLDER = os.environ.get("LIBRARY_DATA", os.path.dirname(os.path.abspath(__file__)))
USERS_FILE = os.path.join(DATA_FOLDER, "users.json")
TRAINS_FILE = os.path.join(DATA_FOLDER, "trains.json")
BOOKINGS_FILE = os.path.join(DATA_FOLDER, "bookings.json")
TICKETS_FILE = os.path.join(DATA_FOLDER, "tickets.json")
WAITING_LIST_FILE = os.path.join(DATA_FOLDER, "waiting_list.json")

STARTER_USERS = [
    {"user_id": 1, "name": "Rahul Sharma", "email": "rahul@example.com", "password": "hashed_password_1", "role": "Passenger"},
    {"user_id": 2, "name": "Admin User", "email": "admin@example.com", "password": "hashed_password_2", "role": "Admin"},
    {"user_id": 3, "name": "Amit Verma", "email": "amit@example.com", "password": "hashed_password_3", "role": "TTE"}
]

STARTER_TRAINS = [
    {"train_id": 101, "train_name": "Shatabdi Express", "train_number": "12001", "source": "Bangalore", "destination": "Chennai", "total_seats": 100},
    {"train_id": 102, "train_name": "Rajdhani Express", "train_number": "12002", "source": "Delhi", "destination": "Mumbai", "total_seats": 150},
    {"train_id": 103, "train_name": "Duronto Express", "train_number": "12213", "source": "Bangalore", "destination": "Hyderabad", "total_seats": 120}
]

STARTER_BOOKINGS = [
    {"booking_id": 1001, "user_id": 1, "train_id": 101, "journey_date": "2026-12-15", "booking_status": "Confirmed"}
]

STARTER_TICKETS = [
    {"ticket_id": 5001, "booking_id": 1001, "seat_number": "A1-25", "passenger_name": "Rahul Sharma", "ticket_status": "Confirmed"}
]

STARTER_WAITING_LIST = [
    {"waiting_id": 2001, "user_id": 1, "train_id": 101, "journey_date": "2026-12-15", "waiting_status": "Waiting"}
]

# Write the supplied Python data (usually a list of dictionaries) to a JSON file.
def save_data(filename, data):
    with open(filename, "w") as f:
        json.dump(data, f, indent=4)

# Load existing JSON data; create a missing file using its starter data.
# If the file contains invalid JSON, return the starter data as a fallback.
def load_data(filename, starter):
    try:
        with open(filename, "r") as f:
            return json.load(f)

    except FileNotFoundError:
        save_data(filename, starter)
        return starter

    except json.JSONDecodeError:
        return starter
    
# Load all stored collections once when the application starts.
users = load_data(USERS_FILE, STARTER_USERS)
trains = load_data(TRAINS_FILE, STARTER_TRAINS)
bookings = load_data(BOOKINGS_FILE, STARTER_BOOKINGS)
tickets = load_data(TICKETS_FILE, STARTER_TICKETS)
waiting_list = load_data(WAITING_LIST_FILE, STARTER_WAITING_LIST)

# SECTION 3: PYDANTIC MODELS
# Request models validate incoming data; response/detail models shape returned data.

# Data required when a new user registers.
class UserCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Full name of the user")
    email: str = Field(..., min_length=5, max_length=100, description="User email address")
    password: str = Field(..., min_length=6, max_length=128, description="User password")
    role: str = Field(..., description="Role of the user (Passenger, Admin, or TTE)")

# Optional fields allow a user to update only the details they provide.
class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100, description="Updated full name of the user")
    email: str | None = Field(default=None, min_length=5, max_length=100, description="Updated email address")

# Public registration/login response; deliberately excludes the password.
class UserResponse(BaseModel):
    message: str = Field(..., min_length=1, max_length=200, description="Response status message")
    user_id: int = Field(..., ge=1, description="Unique user identifier")
    name: str = Field(..., min_length=1, max_length=100, description="Full name of the user")
    email: str = Field(..., min_length=5, max_length=100, description="User email address")
    role: str = Field(..., min_length=3, max_length=20, description="Role of the user")

# Safe user information returned when fetching a user's profile.
class UserDetails(BaseModel):
    user_id: int = Field(..., ge=1, description="Unique user identifier")
    name: str = Field(..., min_length=1, max_length=100, description="Full name of the user")
    email: str = Field(..., min_length=5, max_length=100, description="User email address")
    role: str = Field(..., min_length=3, max_length=20, description="Role of the user")

# Required information for adding a train to the system.
class TrainCreate(BaseModel):
    train_name: str = Field(..., min_length=1, max_length=100, description="Name of the train")
    train_number: str = Field(..., min_length=1, max_length=20, description="Unique train number")
    source: str = Field(..., min_length=1, max_length=100, description="Source station")
    destination: str = Field(..., min_length=1, max_length=100, description="Destination station")
    total_seats: int = Field(..., ge=1, le=5000, description="Total seat capacity")

# Optional train fields that an admin may change.
class TrainUpdate(BaseModel):
    train_name: str | None = Field(default=None, min_length=1, max_length=100, description="Updated train name")
    source: str | None = Field(default=None, min_length=1, max_length=100, description="Updated source station")
    destination: str | None = Field(default=None, min_length=1, max_length=100, description="Updated destination station")
    total_seats: int | None = Field(default=None, ge=1, le=5000, description="Updated total seat capacity")

# Train information returned to clients, including calculated seat availability.
class TrainResponse(BaseModel):
    train_id: int = Field(..., ge=1, description="Unique train identifier")
    train_name: str = Field(..., min_length=1, max_length=100, description="Name of the train")
    train_number: str = Field(..., min_length=1, max_length=20, description="Train number")
    source: str = Field(..., min_length=1, max_length=100, description="Source station")
    destination: str = Field(..., min_length=1, max_length=100, description="Destination station")
    total_seats: int = Field(..., ge=1, le=5000, description="Total seat capacity")
    available_seats: int = Field(..., ge=0, le=5000, description="Available seats count")

# Information a passenger must provide to request a booking.
class BookingCreate(BaseModel):
    user_id: int = Field(..., ge=1, description="User ID booking the ticket")
    train_id: int = Field(..., ge=1, description="Train ID to book")
    journey_date: date = Field(..., description="Date of journey (YYYY-MM-DD)")

# Standard booking result returned by booking-related operations.
class BookingResponse(BaseModel):
    message: str = Field(..., min_length=1, max_length=200, description="Response status message")
    booking_id: int = Field(..., ge=1, description="Unique booking identifier")
    ticket_id: int | None = Field(default=None, ge=1, description="Issued ticket identifier")
    user_id: int = Field(..., ge=1, description="User ID")
    train_id: int = Field(..., ge=1, description="Train ID")
    journey_date: date = Field(..., description="Date of journey (YYYY-MM-DD)")
    booking_status: str = Field(..., min_length=1, max_length=50, description="Status of the booking")

# Input fields used when creating ticket details.
class TicketCreate(BaseModel):
    booking_id: int = Field(..., ge=1, description="Associated booking ID")
    passenger_name: str = Field(..., min_length=1, max_length=100, description="Passenger full name")

# Ticket information returned to the client.
class TicketResponse(BaseModel):
    ticket_id: int = Field(..., ge=1, description="Unique ticket identifier")
    booking_id: int = Field(..., ge=1, description="Associated booking ID")
    seat_number: str = Field(..., min_length=1, max_length=20, description="Assigned seat number")
    passenger_name: str = Field(..., min_length=1, max_length=100, description="Passenger full name")
    ticket_status: str = Field(..., min_length=1, max_length=50, description="Ticket confirmation status")

# Details for an individual passenger attached to a booking.
class PassengerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Passenger full name")
    age: int = Field(..., ge=1, le=120, description="Passenger age")
    gender: str = Field(..., min_length=1, max_length=20, description="Passenger gender")

# Request body for changing an account password.
class PasswordChange(BaseModel):
    old_password: str = Field(..., min_length=6, max_length=128, description="Current password")
    new_password: str = Field(..., min_length=6, max_length=128, description="New password")

# SECTION 4: HELPER FUNCTIONS
# Reusable lookup, validation, ID-generation, seat, ticket, and waiting-list logic.

# Ensure the supplied user exists and has the role required for an operation.
def check_role(user_id: int, required_role: str):
    user = None
    for u in users:
        if u["user_id"] == user_id:
            user = u
            break
    if not user or user["role"] != required_role:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
# Find a user by ID or raise HTTP 404 when no matching user exists.
def find_user(user_id: int):
    for u in users:
        if u["user_id"] == user_id:
            return u
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

# Find a train by ID or raise HTTP 404.
def find_train(train_id: int):
    for t in trains:
        if t["train_id"] == train_id:
            return t
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train not found")

# Find a booking by ID or raise HTTP 404.
def find_booking(booking_id: int):
    for b in bookings:
        if b["booking_id"] == booking_id:
            return b
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

# Find a ticket by ID or raise HTTP 404.
def find_ticket(ticket_id: int):
    for t in tickets:
        if t["ticket_id"] == ticket_id:
            return t
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

# Generate the next integer ID based on the largest existing ID.
def get_next_id(data_list, id_field):
    return max([item[id_field] for item in data_list],default=0) + 1


# Count confirmed reservations for one train on one journey date.
def count_confirmed_bookings(train_id: int, journey_date: date | str):
    target_date = str(journey_date)
    return len(
       [b for b in bookings
        if b["train_id"] == train_id
        and b["journey_date"] == target_date
        and b["booking_status"] == "Confirmed"]
    )

# Reuse/update an existing ticket or assign a seat and create a new ticket.
def issue_ticket_for_booking(booking):
    existing_ticket = None
    for ticket in tickets:
        if ticket["booking_id"] == booking["booking_id"]:
            existing_ticket = ticket
            break
    if existing_ticket:
        changed = existing_ticket["ticket_status"] != booking["booking_status"]
        existing_ticket["ticket_status"] = booking["booking_status"]
        return existing_ticket, changed

    passenger = find_user(booking["user_id"])
    confirmed_booking_ids = {
        b["booking_id"]
        for b in bookings
        if b["train_id"] == booking["train_id"]
        and b["journey_date"] == booking["journey_date"]
        and b["booking_status"] == "Confirmed"
    }
    used_seats = {
        ticket["seat_number"]
        for ticket in tickets
        if ticket["booking_id"] in confirmed_booking_ids
        and ticket["ticket_status"] == "Confirmed"
    }
    seat_num = 1
    while f"A1-{seat_num}" in used_seats:
        seat_num += 1

    new_ticket = {
        "ticket_id": get_next_id(tickets, "ticket_id"),
        "booking_id": booking["booking_id"],
        "seat_number": f"A1-{seat_num}",
        "passenger_name": passenger["name"],
        "ticket_status": booking["booking_status"]
    }
    tickets.append(new_ticket)
    return new_ticket, True


# On startup, ensure every confirmed booking has a corresponding ticket.
def backfill_confirmed_booking_tickets():
    changed = False
    for booking in bookings:
        if booking["booking_status"] == "Confirmed":
            _, ticket_changed = issue_ticket_for_booking(booking)
            changed = changed or ticket_changed
    if changed:
        save_data(TICKETS_FILE, tickets)


# Return whether at least one seat remains for the requested train and date.
def check_seat_availability(train_id: int, journey_date: date):
    train = find_train(train_id)
    booked_seats = count_confirmed_bookings(train_id, journey_date)
    available_seats = train["total_seats"] - booked_seats
    return available_seats > 0

# Add a passenger to the waiting list, avoiding duplicate active entries.
def add_to_waiting_list(booking: BookingCreate):
    already_waiting = any(
        w["user_id"] == booking.user_id
        and w["train_id"] == booking.train_id
        and w["journey_date"] == str(booking.journey_date)
        and w["waiting_status"] == "Waiting"
        for w in waiting_list
    )
    if already_waiting:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already on the waiting list for this train and date")

    new_waiting_id = get_next_id(waiting_list, "waiting_id")
    new_waiting_entry = {
        "waiting_id": new_waiting_id,
        "user_id": booking.user_id,
        "train_id": booking.train_id,
        "journey_date": str(booking.journey_date),
        "waiting_status": "Waiting"
    }
    waiting_list.append(new_waiting_entry)
    save_data(WAITING_LIST_FILE, waiting_list)

# Reject journey dates earlier than today.
def check_departure_date(journey_date: date):
    if journey_date < date.today():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot book tickets for past dates")
    
# Enforce that a passenger can access or cancel only their own booking.
def check_booking_ownership(user_id: int, booking_id: int):
    booking = find_booking(booking_id)
    if booking["user_id"] != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this booking")
    
# Reject cancelled tickets; optionally require confirmation for verification.
def validate_ticket(ticket_id: int, confirmed_only: bool = True):
    ticket = find_ticket(ticket_id)
    if ticket["ticket_status"] == "Cancelled":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cancelled tickets cannot be verified")
    if confirmed_only and ticket["ticket_status"] != "Confirmed":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket is not confirmed")
    return ticket
    
# Calculate the fare for a train journey (currently uses a fixed base calculation).
def calculate_fare(train_id: int, journey_date: date):
    
    train = find_train(train_id)
    base_fare = 500  
    distance_factor = 1.5  
    fare = base_fare * distance_factor
    return fare

# Find trains matching the route that have seats available on the given date.
def search_trains(source: str, destination: str, journey_date: date):
    available_trains = []
    for train in trains:
        if train["source"].lower() == source.lower() and train["destination"].lower() == destination.lower():
            if check_seat_availability(train["train_id"], journey_date):
                available_trains.append(train)
    return available_trains


backfill_confirmed_booking_tickets()

# SECTION 5: API ENDPOINTS
# Each endpoint exposes one operation through an HTTP method and URL path.

# Endpoint 1: Register a user after validating the requested role and unique email.
@app.post("/users/register", response_model=UserResponse, summary="Register a new user")
def register_user(user: UserCreate):
    if user.role not in ("Passenger", "Admin", "TTE"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role. Must be Passenger, Admin, or TTE"
        )
    for u in users:
        if u["email"] == user.email:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    
    new_user_id = get_next_id(users, "user_id")
    new_user = {
        "user_id": new_user_id,
        "name": user.name,
        "email": user.email,
        "password": user.password,
        "role": user.role
    }
    users.append(new_user)
    save_data(USERS_FILE, users)
    return {
        "message": "User registered successfully",
        "user_id": new_user["user_id"],
        "name": new_user["name"],
        "email": new_user["email"],
        "role": new_user["role"]
    }

# Endpoint 2: Check login credentials and return the user's non-sensitive profile.
@app.post("/users/login", response_model=UserResponse, summary="Login a user")
def login_user(email: str, password: str):
    user = next((u for u in users if u["email"] == email and u["password"] == password), None)
    
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    return {
        "message": "Login successful",
        "user_id": user["user_id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"]
    }
    
# Endpoint 3: Retrieve the public profile details for a specific user ID.
@app.get("/users/{user_id}", response_model=UserDetails, summary="Get user details")
def get_user_details(user_id: int):
    user = find_user(user_id)
    return {
        "user_id": user["user_id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"]
    }

# Endpoint 4: Return the complete list of trains.
@app.get("/trains",summary = "View All available trains")
def view_trains():
    return trains

# Endpoint 5: Retrieve one train and calculate available seats for an optional journey date.
@app.get("/trains/{train_id}", response_model=TrainResponse, summary="Search a Specific Train by Train ID")
def details_of_train(train_id: int, journey_date: date | None = None):
    train = find_train(train_id)
    if journey_date is not None:
        booked_seats = count_confirmed_bookings(train["train_id"], journey_date)
        available_seats = max(0, train["total_seats"] - booked_seats)
    else:
        available_seats = train["total_seats"]
    return {**train, "available_seats": available_seats}

# Endpoint 6: Allow an admin to add a train after checking for duplicate train numbers.
@app.post("/trains", summary="Add a new train (Admin)")
def post_train(body: TrainCreate, user_id: int):
    check_role(user_id, "Admin")
    for train in trains:
        if UNIQUE_TRAIN_NUMBER:
            if train["train_number"] == body.train_number:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Train Already Exists")
        elif train["train_name"] == body.train_name and train["train_number"] == body.train_number:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Train Already Exists")
    new_train_id = get_next_id(trains, "train_id")
    new_train = {
        "train_id": new_train_id,
        "train_name": body.train_name,
        "train_number": body.train_number,
        "source": body.source,
        "destination": body.destination,
        "total_seats": body.total_seats
    }
    trains.append(new_train)
    save_data(TRAINS_FILE, trains)
    return new_train

# Endpoint 7: Allow an admin to update only the train fields supplied in the request.
@app.put("/trains/{train_id}", summary="Update train details (Admin Only)")
def update_train(train_id: int, train_update: TrainUpdate, user_id: int):
    check_role(user_id, "Admin")
    train = find_train(train_id)
    
    if train_update.train_name is not None:
        train["train_name"] = train_update.train_name
    if train_update.source is not None:
        train["source"] = train_update.source
    if train_update.destination is not None:
        train["destination"] = train_update.destination
    if train_update.total_seats is not None:
        booked_dates = {b["journey_date"] for b in bookings if b["train_id"] == train_id and b["booking_status"] == "Confirmed"}
        max_booked = max((count_confirmed_bookings(train_id, d) for d in booked_dates), default=0)
        if train_update.total_seats < max_booked:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot reduce total_seats below {max_booked} confirmed bookings"
            )
        train["total_seats"] = train_update.total_seats
        
    save_data(TRAINS_FILE, trains)
    return {
        "message": "Train updated successfully",
        "train_id": train["train_id"],
        "train_name": train["train_name"],
        "train_number": train["train_number"],
        "source": train["source"],
        "destination": train["destination"],
        "total_seats": train["total_seats"],
        "train": train
    }

# Endpoint 8: Allow an admin to remove a train when it has no active confirmed bookings.
@app.delete("/trains/{train_id}", summary="Remove a Train (Admin Only)")
def delete_train(train_id: int, user_id: int):
    check_role(user_id, "Admin")
    train = find_train(train_id)

    # Prevent deleting a train that still has active confirmed bookings
    active_bookings = [
        b for b in bookings
        if b["train_id"] == train_id and b["booking_status"] == "Confirmed"
    ]
    if active_bookings:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete train with active confirmed bookings"
        )

    trains.remove(train)
    save_data(TRAINS_FILE, trains)

    remaining_waiting = [w for w in waiting_list if w["train_id"] != train_id]
    if len(remaining_waiting) != len(waiting_list):
        waiting_list[:] = remaining_waiting
        save_data(WAITING_LIST_FILE, waiting_list)

    return {
        "message": "Train removed successfully",
        "train_id": train["train_id"],
        "train_name": train["train_name"],
        "train_number": train["train_number"]
    }

# Endpoint 9: Search trains by source and destination, optionally checking date-specific availability.
@app.get("/trains_search", response_model=list[TrainResponse], summary="Search trains by source and destination")
def search_trains_by_route(source: str, destination: str, journey_date: date| None = None):
    source = source.strip()
    destination = destination.strip()

    if journey_date is not None and PREVENT_PAST_BOOKINGS:
        check_departure_date(journey_date)

    if journey_date is not None:
        matched_trains = search_trains(source, destination, journey_date)
    else:
        matched_trains = [
            t for t in trains
            if t["source"].lower() == source.lower() and t["destination"].lower() == destination.lower()
        ]

    if not matched_trains:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No available trains found for the given source and destination"
        )

    results = []
    for train in matched_trains:
        if journey_date is not None:
            booked_seats = count_confirmed_bookings(train["train_id"], journey_date)
            available_seats = max(0, train["total_seats"] - booked_seats)
        else:
            available_seats = train["total_seats"]

        results.append({
            "train_id": train["train_id"],
            "train_name": train["train_name"],
            "train_number": train["train_number"],
            "source": train["source"],
            "destination": train["destination"],
            "total_seats": train["total_seats"],
            "available_seats": available_seats
        })

    return results

# Endpoint 10: Create a confirmed booking, issue its ticket, and persist both records.
@app.post("/bookings", response_model=BookingResponse, summary="Book a ticket")
def book_ticket(booking: BookingCreate):
    if PREVENT_PAST_BOOKINGS:
        check_departure_date(booking.journey_date)

    find_user(booking.user_id)
    already_booked = any(
        b["user_id"] == booking.user_id
        and b["train_id"] == booking.train_id
        and b["journey_date"] == str(booking.journey_date)
        and b["booking_status"] == "Confirmed"
        for b in bookings
    )
    if already_booked:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already has a confirmed booking for this train and date")

    if not check_seat_availability(booking.train_id, booking.journey_date):
        add_to_waiting_list(booking)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No seats available currently for the selected train and date, added to waiting list")

    new_booking_id = get_next_id(bookings, "booking_id")
    new_booking = {
        "booking_id": new_booking_id,
        "user_id": booking.user_id,
        "train_id": booking.train_id,
        "journey_date": str(booking.journey_date),
        "booking_status": "Confirmed"
    }
    bookings.append(new_booking)
    new_ticket, _ = issue_ticket_for_booking(new_booking)
    save_data(BOOKINGS_FILE, bookings)
    save_data(TICKETS_FILE, tickets)
    
    return {
        "message": "Booking successful",
        "booking_id": new_booking_id,
        "ticket_id": new_ticket["ticket_id"],
        "user_id": booking.user_id,
        "train_id": booking.train_id,
        "journey_date": str(booking.journey_date),
        "booking_status": "Confirmed"
    }

# Endpoint 11: Find a user's booking for a particular train and journey date.
@app.get("/booking_details", response_model=BookingResponse, summary="View Booking Details")
def check_booking_status(user_id: int , train_id: int, journey_date: date):
    for b in bookings:
        if b["user_id"] == user_id and b["train_id"] == train_id and b["journey_date"] == str(journey_date):
            return {
                "message": "Booking found",
                "booking_id": b["booking_id"],
                "ticket_id": next(
                    (ticket["ticket_id"] for ticket in tickets if ticket["booking_id"] == b["booking_id"]),
                    None
                ),
                "user_id": b["user_id"],
                "train_id": b["train_id"],
                "journey_date": b["journey_date"],
                "booking_status": b["booking_status"]
            }
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

# Endpoint 12: Return all bookings and waiting-list entries belonging to one user.
@app.get("/users/{user_id}/bookings", summary="View all bookings of a user")
def get_user_bookings(user_id: int):
    user = find_user(user_id)

    user_bookings = [b for b in bookings if b["user_id"] == user_id]
    user_waiting_list = [w for w in waiting_list if w["user_id"] == user_id]

    return {
        "user_id": user["user_id"],
        "name": user["name"],
        "total_bookings": len(user_bookings),
        "bookings": [
            {
                **booking,
                "ticket_id": next(
                    (ticket["ticket_id"] for ticket in tickets if ticket["booking_id"] == booking["booking_id"]),
                    None
                )
            }
            for booking in user_bookings
        ],
        "waiting_list": user_waiting_list
    }

# Endpoint 13: Cancel a booking, cancel its ticket, and promote the next eligible waiting-list entry.
@app.delete("/bookings/{booking_id}", response_model=BookingResponse, summary="Cancel a booking")
def cancel_booking(booking_id: int, user_id: int):
    check_role(user_id, "Passenger")

    if CHECK_BOOKING_OWNERSHIP:
        check_booking_ownership(user_id, booking_id)

    booking = find_booking(booking_id)

    if booking["booking_status"] == "Cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Booking is already cancelled"
        )

    booking["booking_status"] = "Cancelled"

    # Cancel any tickets associated with this booking
    for ticket in tickets:
        if ticket["booking_id"] == booking_id:
            ticket["ticket_status"] = "Cancelled"

    # Promote the first waiting-list passenger for the same train and date
    for w in waiting_list:
        if (
            w["train_id"] == booking["train_id"]
            and w["journey_date"] == booking["journey_date"]
            and w["waiting_status"] == "Waiting"
        ):
            promoted_booking = {
                "booking_id": get_next_id(bookings, "booking_id"),
                "user_id": w["user_id"],
                "train_id": w["train_id"],
                "journey_date": w["journey_date"],
                "booking_status": "Confirmed"
            }
            bookings.append(promoted_booking)
            issue_ticket_for_booking(promoted_booking)
            waiting_list.remove(w)
            break

    save_data(BOOKINGS_FILE, bookings)
    save_data(TICKETS_FILE, tickets)
    save_data(WAITING_LIST_FILE, waiting_list)

    return {
        "message": "Booking cancelled successfully",
        "booking_id": booking["booking_id"],
        "user_id": booking["user_id"],
        "train_id": booking["train_id"],
        "journey_date": booking["journey_date"],
        "booking_status": booking["booking_status"]
    }

# Endpoint 14: Retrieve the details of a ticket by its ID.
@app.get("/tickets/{ticket_id}", response_model=TicketResponse, summary="View ticket details")
def get_ticket_details(ticket_id: int):
    ticket = find_ticket(ticket_id)
    return ticket

# Endpoint 15: Allow a TTE to verify a confirmed ticket.
@app.post("/tickets/{ticket_id}/verify", summary="Verify ticket (TTE Only)")
def verify_ticket(ticket_id: int, user_id: int):
    check_role(user_id, "TTE")
    ticket = validate_ticket(ticket_id, VERIFY_CONFIRMED_TICKETS_ONLY)
    return {
        "message": "Ticket verified successfully",
        "ticket_id": ticket["ticket_id"],
        "booking_id": ticket["booking_id"],
        "passenger_name": ticket["passenger_name"],
        "seat_number": ticket["seat_number"],
        "ticket_status": ticket["ticket_status"],
        "status": "Verified",
        "verified": True,
        "ticket": ticket
    }

# Endpoint 16: Show booked and available seat counts for one or more journey dates.
@app.get("/trains/{train_id}/seats", summary="Check available seats on a train")
def seat_available(train_id: int, journey_date: date| None = None):
    train = find_train(train_id)

    if journey_date is not None:
        dates = {str(journey_date)}
    else:
        dates = {b["journey_date"] for b in bookings if b["train_id"] == train_id}

    # If no date was specified and no bookings exist yet, return default train capacity
    if not dates:
        return [
            {
                "train_id": train["train_id"],
                "journey_date": None,
                "total_seats": train["total_seats"],
                "booked_seats": 0,
                "available_seats": train["total_seats"]
            }
        ]

    seat_details = []
    for d in sorted(dates):
        booked = count_confirmed_bookings(train["train_id"], d)
        seat_details.append({
            "train_id": train["train_id"],
            "journey_date": d,
            "total_seats": train["total_seats"],
            "booked_seats": booked,
            "available_seats": max(0, train["total_seats"] - booked)
        })

    return seat_details


# Endpoint 17: Return the status of a booking or waiting-list entry, subject to ownership checks.
@app.get("/bookings/{booking_id}/status", summary="Check booking status (Confirmed/Waiting/Cancelled)")
def get_booking_status(booking_id: int, user_id: int):
    user = find_user(user_id)

    booking = next((b for b in bookings if b["booking_id"] == booking_id), None)
    if booking is not None:
        if booking["user_id"] != user["user_id"] and user["role"] != "Admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You do not own this booking"
            )
        return {
            "booking_id": booking["booking_id"],
            "ticket_id": next(
                (ticket["ticket_id"] for ticket in tickets if ticket["booking_id"] == booking["booking_id"]),
                None
            ),
            "user_id": booking["user_id"],
            "train_id": booking["train_id"],
            "journey_date": booking["journey_date"],
            "status": booking["booking_status"]
        }

    waiting = next((w for w in waiting_list if w["waiting_id"] == booking_id), None)
    if waiting is not None:
        if waiting["user_id"] != user["user_id"] and user["role"] != "Admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You do not own this waiting list entry"
            )
        return {
            "waiting_id": waiting["waiting_id"],
            "user_id": waiting["user_id"],
            "train_id": waiting["train_id"],
            "journey_date": waiting["journey_date"],
            "status": waiting["waiting_status"]
        }

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Booking not found"
    )


# Configuration for passenger limits and the sample train timetable.
MAX_PASSENGERS_PER_BOOKING = 6

TRAIN_SCHEDULES = {
    101: {"departure_time": "06:00", "arrival_time": "11:00"},
    102: {"departure_time": "16:30", "arrival_time": "08:30"},
    103: {"departure_time": "21:00", "arrival_time": "06:00"}
}

# Endpoint 18: Add an individual passenger to an existing confirmed booking.
@app.post("/bookings/{booking_id}/passengers", summary="Add passenger details to an existing booking")
def add_passenger(booking_id: int, passenger: PassengerCreate, user_id: int):
    find_user(user_id)

    if CHECK_BOOKING_OWNERSHIP:
        check_booking_ownership(user_id, booking_id)

    booking = find_booking(booking_id)

    if booking["booking_status"] != "Confirmed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Passengers can only be added to confirmed bookings")

    if "passengers" not in booking:
        booking["passengers"] = []

    if len(booking["passengers"]) >= MAX_PASSENGERS_PER_BOOKING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Maximum passengers limit reached for this booking")

    new_passenger = {
        "passenger_id": len(booking["passengers"]) + 1,
        "name": passenger.name,
        "age": passenger.age,
        "gender": passenger.gender
    }
    booking["passengers"].append(new_passenger)
    save_data(BOOKINGS_FILE, bookings)

    return {
        "message": "Passenger added successfully",
        "booking_id": booking_id,
        "passenger": new_passenger,
        "total_passengers": len(booking["passengers"])
    }

# Endpoint 19: Return the departure and arrival times configured for a train.
@app.get("/trains/{train_id}/schedule", summary="View departure and arrival schedule of a train")
def get_train_schedule(train_id: int):
    train = find_train(train_id)

    if train_id in TRAIN_SCHEDULES:
        departure = TRAIN_SCHEDULES[train_id]["departure_time"]
        arrival = TRAIN_SCHEDULES[train_id]["arrival_time"]
    else:
        departure = "Not available"
        arrival = "Not available"

    return {
        "train_id": train["train_id"],
        "train_name": train["train_name"],
        "train_number": train["train_number"],
        "source": train["source"],
        "destination": train["destination"],
        "departure_time": departure,
        "arrival_time": arrival
    }

# Endpoint 20: Change a user's password after checking the current password.
@app.put("/users/{user_id}/password", summary="Change user password")
def change_password(user_id: int, body: PasswordChange):
    user = find_user(user_id)

    if user["password"] != body.old_password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Old password is incorrect")

    if body.old_password == body.new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must be different from old password")

    user["password"] = body.new_password
    save_data(USERS_FILE, users)

    return {"message": "Password changed successfully", "user_id": user_id}
