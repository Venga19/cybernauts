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

MAX_BOOKINGS_PER_TRAIN = 100
UNIQUE_TRAIN_NUMBER = True
CHECK_SEAT_AVAILABILITY = True
PREVENT_PAST_BOOKINGS = True
CHECK_BOOKING_OWNERSHIP = True
VERIFY_CONFIRMED_TICKETS_ONLY = True

#SECTION-2: STORAGE

DATA_FOLDER = os.environ.get("LIBRARY_DATA", os.path.dirname(os.path.abspath(__file__)))
USERS_FILE = os.path.join(DATA_FOLDER, "users.json")
TRAINS_FILE = os.path.join(DATA_FOLDER, "trains.json")
BOOKINGS_FILE = os.path.join(DATA_FOLDER, "bookings.json")
TICKETS_FILE = os.path.join(DATA_FOLDER, "tickets.json")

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
waiting_list = load_data(STARTER_WAITING_LIST, STARTER_WAITING_LIST)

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

    