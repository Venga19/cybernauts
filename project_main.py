import json
import os

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, date

app = FastAPI(
    title="Railway Reservation System",
    description="An API for managing railway reservations, including train management, passenger registration, ticket booking, cancellations and ticket verification.",
    version="1.0.0"
)

#SECTION-1: SETTINGS

UNIQUE_TRAIN_NUMBER = True
PREVENT_PAST_BOOKINGS = True
CHECK_BOOKING_OWNERSHIP = True
VERIFY_CONFIRMED_TICKETS_ONLY = True

#SECTION-2: STORAGE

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

def save_data(filename, data):
    with open(filename, "w") as f:
        json.dump(data, f, indent=4)

def load_data(filename, starter):
    try:
        with open(filename, "r") as f:
            return json.load(f)

    except FileNotFoundError:
        save_data(filename, starter)
        return starter

    except json.JSONDecodeError:
        return starter
    
users = load_data(USERS_FILE, STARTER_USERS)
trains = load_data(TRAINS_FILE, STARTER_TRAINS)
bookings = load_data(BOOKINGS_FILE, STARTER_BOOKINGS)
tickets = load_data(TICKETS_FILE, STARTER_TICKETS)
waiting_list = load_data(WAITING_LIST_FILE, STARTER_WAITING_LIST)

#SECTION-3: MODELS

class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    role: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None

class UserResponse(BaseModel):
    message: str 
    user_id: int
    name: str
    email: str
    role: str

class UserDetails(BaseModel):
    user_id: int
    name: str
    email: str
    role: str

class TrainCreate(BaseModel):
    train_name: str
    train_number: str
    source: str
    destination: str
    total_seats: int

class TrainUpdate(BaseModel):
    train_name: Optional[str] = None
    source: Optional[str] = None
    destination: Optional[str] = None
    total_seats: Optional[int] = None

class TrainResponse(BaseModel):
    train_id: int
    train_name: str
    train_number: str
    source: str
    destination: str
    total_seats: int
    available_seats: int

class BookingCreate(BaseModel):
    user_id: int
    train_id: int
    journey_date: date

class BookingResponse(BaseModel):
    message: str
    booking_id: int
    user_id: int
    train_id: int
    journey_date: date
    booking_status: str

class TicketCreate(BaseModel):
    booking_id: int
    passenger_name: str

class TicketResponse(BaseModel):
    ticket_id: int
    booking_id: int
    seat_number: str
    passenger_name: str
    ticket_status: str

#SECTION-4: HELPER FUNCTIONS

def check_role(user_id: int, required_role: str):
    user = next((u for u in users if u["user_id"] == user_id), None)
    if not user or user["role"] != required_role:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
def find_user(user_id: int):
    for u in users:
        if u["user_id"] == user_id:
            return u

    return None

def find_train(train_id: int):
    for t in trains:
        if t["train_id"] == train_id:
            return t
    return None

def find_booking(booking_id: int):
    for b in bookings:
        if b["booking_id"] == booking_id:
            return b
    return None

def find_ticket(ticket_id: int):
    for t in tickets:
        if t["ticket_id"] == ticket_id:
            return t
    return None

def get_next_id(data_list, id_field):
    if not data_list:
        return 1
    return max(item[id_field] for item in data_list) + 1


def check_seat_availability(train_id: int, journey_date: date):
    train = find_train(train_id)
    if not train:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train not found")
    
    booked_seats = sum(1 for b in bookings if b["train_id"] == train_id and b["journey_date"] == journey_date and b["booking_status"] == "Confirmed")
    available_seats = train["total_seats"] - booked_seats
    
    return available_seats > 0

def add_to_waiting_list(booking: BookingCreate):
    new_waiting_id = get_next_id(waiting_list, "waiting_id")
    new_waiting_entry = {
        "waiting_id": new_waiting_id,
        "user_id": booking.user_id,
        "train_id": booking.train_id,
        "journey_date": str(booking.journey_date),
        "waiting_status": "Waiting"
    }
    waiting_list.append(new_waiting_entry)
    save_data(BOOKINGS_FILE, bookings)

def check_departure_date(journey_date: date):
    if journey_date < date.today():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot book tickets for past dates")
    
def check_booking_ownership(user_id: int, booking_id: int):
    booking = find_booking(booking_id)
    if not booking or booking["user_id"] != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this booking")
    
def validate_ticket(ticket_id: int):
    ticket = find_ticket(ticket_id)
    if not ticket or ticket["ticket_status"] != "Confirmed":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found or not confirmed")
    
def calculate_fare(train_id: int, journey_date: date):
    
    train = find_train(train_id)
    if not train:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train not found")
    
    base_fare = 500  
    distance_factor = 1.5  
    fare = base_fare * distance_factor
    return fare

def search_trains(source: str, destination: str, journey_date: date):
    available_trains = []
    for train in trains:
        if train["source"].lower() == source.lower() and train["destination"].lower() == destination.lower():
            if check_seat_availability(train["train_id"], journey_date):
                available_trains.append(train)
    return available_trains

#SECTION-5: ENDPOINTS

@app.post("/users/register", response_model=UserResponse, summary="Register a new user")
def register_user(user: UserCreate):
    for u in users:
        if u["email"] == user.email:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    
    new_user_id = get_next_id(users, "user_id")
    new_user = {
        "message": "User registered successfully",
        "user_id": new_user_id,
        "name": user.name,
        "email": user.email,
        "password": user.password,  
        "role": user.role
    }
    users.append(new_user)
    save_data(USERS_FILE, users)
    return new_user

@app.post("/users/login", response_model=UserResponse, summary="Login a user")
def login_user(email: str, password: str):
    for u in users:
        if u["email"] == email and u["password"] == password:
            user = u
            break
        else:
            user = None
    
    if user == None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    return {
        "message": "Login successful",
        "user_id": user["user_id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"]
    }
    
@app.get("/users/{user_id}", response_model=UserDetails, summary="Get user details")
def get_user_details(user_id: int):
    user = find_user(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return {
        "user_id": user["user_id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"]
    }

@app.post("/bookings", response_model=BookingResponse, summary="Book a ticket")
def book_ticket(booking: BookingCreate):
    if PREVENT_PAST_BOOKINGS:
        check_departure_date(booking.journey_date)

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
    save_data(BOOKINGS_FILE, bookings)
    
    return {
        "message": "Booking successful",
        "booking_id": new_booking_id,
        "user_id": booking.user_id,
        "train_id": booking.train_id,
        "journey_date": str(booking.journey_date),
        "booking_status": "Confirmed"
    }

@app.delete("/bookings/{booking_id}", response_model=BookingResponse, summary="Cancel a booking")
def cancel_booking(booking_id: int, user_id: int):
    if CHECK_BOOKING_OWNERSHIP:
        check_booking_ownership(user_id, booking_id)

    booking = find_booking(booking_id)
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    
    count = 0
    for w in waiting_list:
        if w["train_id"] == booking["train_id"] and w["journey_date"] == booking["journey_date"]:
            booking["user_id"] = w["user_id"]
            waiting_list.remove(w)
            count = count + 1
            break

    if count == 0:
        bookings.remove(booking)

    save_data(BOOKINGS_FILE, bookings)
    save_data(WAITING_LIST_FILE, waiting_list)
    
    return {
        "message": "Booking cancelled successfully",
        "booking_id": booking_id,
        "user_id": booking["user_id"],
        "train_id": booking["train_id"],
        "journey_date": booking["journey_date"],
        "booking_status": "Cancelled"
    }

@app.get("booking_status", response_model=BookingResponse, summary="Check booking status")
def check_booking_status(user_id: int , train_id: int, journey_date: date):
    for b in bookings:
        if b["user_id"] == user_id and b["train_id"] == train_id and b["journey_date"] == str(journey_date):
            return {
                "message": "Booking found",
                "booking_id": b["booking_id"],
                "user_id": b["user_id"],
                "train_id": b["train_id"],
                "journey_date": b["journey_date"],
                "booking_status": b["booking_status"]
            }
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")


# Endpoint 9: Search trains by source and destination
@app.get("/trains/search", response_model=List[TrainResponse], summary="Search trains by source and destination")
def search_trains_endpoint(source: str, destination: str, journey_date: date):
    if PREVENT_PAST_BOOKINGS:
        check_departure_date(journey_date)

    matching_trains = search_trains(source, destination, journey_date)
    if not matching_trains:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No available trains found for the given route and date"
        )

    results = []
    for train in matching_trains:
        booked_seats = sum(
            1 for b in bookings
            if b["train_id"] == train["train_id"]
            and b["journey_date"] == str(journey_date)
            and b["booking_status"] == "Confirmed"
        )
        results.append({
            "train_id": train["train_id"],
            "train_name": train["train_name"],
            "train_number": train["train_number"],
            "source": train["source"],
            "destination": train["destination"],
            "total_seats": train["total_seats"],
            "available_seats": train["total_seats"] - booked_seats
        })
    return results


# Endpoint 12: View all bookings of a user
@app.get("/users/{user_id}/bookings", response_model=List[BookingResponse], summary="View all bookings of a user")
def get_user_bookings(user_id: int):
    user = find_user(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user_bookings = [
        {
            "message": "Booking retrieved successfully",
            "booking_id": b["booking_id"],
            "user_id": b["user_id"],
            "train_id": b["train_id"],
            "journey_date": b["journey_date"],
            "booking_status": b["booking_status"]
        }
        for b in bookings if b["user_id"] == user_id
    ]
    return user_bookings


# Endpoint 13: Cancel a booking
# (Note: Your team already wrote a version of this, but this fixes waiting-list promotion and ticket status updates)
@app.delete("/bookings/{booking_id}", response_model=BookingResponse, summary="Cancel a booking")
def cancel_booking(booking_id: int, user_id: int):
    booking = find_booking(booking_id)
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

    if CHECK_BOOKING_OWNERSHIP:
        check_booking_ownership(user_id, booking_id)

    if booking["booking_status"] == "Cancelled":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Booking is already cancelled")

    # Mark booking as cancelled and update any associated ticket
    booking["booking_status"] = "Cancelled"
    for t in tickets:
        if t["booking_id"] == booking_id:
            t["ticket_status"] = "Cancelled"

    # Promote the first person on the waiting list for the same train and date
    for w in waiting_list:
        if w["train_id"] == booking["train_id"] and w["journey_date"] == booking["journey_date"] and w["waiting_status"] == "Waiting":
            new_booking_id = get_next_id(bookings, "booking_id")
            bookings.append({
                "booking_id": new_booking_id,
                "user_id": w["user_id"],
                "train_id": w["train_id"],
                "journey_date": w["journey_date"],
                "booking_status": "Confirmed"
            })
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
        "booking_status": "Cancelled"
    }


    