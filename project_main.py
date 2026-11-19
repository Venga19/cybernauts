@ -1,517 +0,0 @@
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
    name: str = Field(..., min_length=1, max_length=100, description="Full name of the user")
    email: str = Field(..., min_length=5, max_length=100, description="User email address")
    password: str = Field(..., min_length=6, max_length=128, description="User password")
    role: str = Field(..., min_length=3, max_length=20, description="Role of the user (Passenger, Admin, or TTE)")

class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100, description="Updated full name of the user")
    email: Optional[str] = Field(default=None, min_length=5, max_length=100, description="Updated email address")

class UserResponse(BaseModel):
    message: str = Field(..., min_length=1, max_length=200, description="Response status message")
    user_id: int = Field(..., ge=1, description="Unique user identifier")
    name: str = Field(..., min_length=1, max_length=100, description="Full name of the user")
    email: str = Field(..., min_length=5, max_length=100, description="User email address")
    role: str = Field(..., min_length=3, max_length=20, description="Role of the user")

class UserDetails(BaseModel):
    user_id: int = Field(..., ge=1, description="Unique user identifier")
    name: str = Field(..., min_length=1, max_length=100, description="Full name of the user")
    email: str = Field(..., min_length=5, max_length=100, description="User email address")
    role: str = Field(..., min_length=3, max_length=20, description="Role of the user")

class TrainCreate(BaseModel):
    train_name: str = Field(..., min_length=1, max_length=100, description="Name of the train")
    train_number: str = Field(..., min_length=1, max_length=20, description="Unique train number")
    source: str = Field(..., min_length=1, max_length=100, description="Source station")
    destination: str = Field(..., min_length=1, max_length=100, description="Destination station")
    total_seats: int = Field(..., ge=1, le=5000, description="Total seat capacity")

class TrainUpdate(BaseModel):
    train_name: Optional[str] = Field(default=None, min_length=1, max_length=100, description="Updated train name")
    source: Optional[str] = Field(default=None, min_length=1, max_length=100, description="Updated source station")
    destination: Optional[str] = Field(default=None, min_length=1, max_length=100, description="Updated destination station")
    total_seats: Optional[int] = Field(default=None, ge=1, le=5000, description="Updated total seat capacity")

class TrainResponse(BaseModel):
    train_id: int = Field(..., ge=1, description="Unique train identifier")
    train_name: str = Field(..., min_length=1, max_length=100, description="Name of the train")
    train_number: str = Field(..., min_length=1, max_length=20, description="Train number")
    source: str = Field(..., min_length=1, max_length=100, description="Source station")
    destination: str = Field(..., min_length=1, max_length=100, description="Destination station")
    total_seats: int = Field(..., ge=1, le=5000, description="Total seat capacity")
    available_seats: int = Field(..., ge=0, le=5000, description="Available seats count")

class BookingCreate(BaseModel):
    user_id: int = Field(..., ge=1, description="User ID booking the ticket")
    train_id: int = Field(..., ge=1, description="Train ID to book")
    journey_date: date = Field(..., description="Date of journey (YYYY-MM-DD)")

class BookingResponse(BaseModel):
    message: str = Field(..., min_length=1, max_length=200, description="Response status message")
    booking_id: int = Field(..., ge=1, description="Unique booking identifier")
    user_id: int = Field(..., ge=1, description="User ID")
    train_id: int = Field(..., ge=1, description="Train ID")
    journey_date: date = Field(..., description="Date of journey (YYYY-MM-DD)")
    booking_status: str = Field(..., min_length=1, max_length=50, description="Status of the booking")

class TicketCreate(BaseModel):
    booking_id: int = Field(..., ge=1, description="Associated booking ID")
    passenger_name: str = Field(..., min_length=1, max_length=100, description="Passenger full name")

class TicketResponse(BaseModel):
    ticket_id: int = Field(..., ge=1, description="Unique ticket identifier")
    booking_id: int = Field(..., ge=1, description="Associated booking ID")
    seat_number: str = Field(..., min_length=1, max_length=20, description="Assigned seat number")
    passenger_name: str = Field(..., min_length=1, max_length=100, description="Passenger full name")
    ticket_status: str = Field(..., min_length=1, max_length=50, description="Ticket confirmation status")

#SECTION-4: HELPER FUNCTIONS

def check_role(user_id: int, required_role: str):
    user = next((u for u in users if u["user_id"] == user_id), None)
    if not user or user["role"] != required_role:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
def find_user(user_id: int):
    for u in users:
        if u["user_id"] == user_id:
            return u
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

def find_train(train_id: int):
    for t in trains:
        if t["train_id"] == train_id:
            return t
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train not found")

def find_booking(booking_id: int):
    for b in bookings:
        if b["booking_id"] == booking_id:
            return b
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

def find_ticket(ticket_id: int):
    for t in tickets:
        if t["ticket_id"] == ticket_id:
            return t
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

def get_next_id(data_list, id_field):
    return max([item[id_field] for item in data_list],default=0) + 1


def check_seat_availability(train_id: int, journey_date: date):
    train = find_train(train_id)
    
    booked_seats = sum(1 for b in bookings if b["train_id"] == train_id and b["journey_date"] == str(journey_date) and b["booking_status"] == "Confirmed")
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
    if booking["user_id"] != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this booking")
    
def validate_ticket(ticket_id: int):
    ticket = find_ticket(ticket_id)
    if ticket["ticket_status"] != "Confirmed":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found or not confirmed")
    
def calculate_fare(train_id: int, journey_date: date):
    
    train = find_train(train_id)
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

#Endpoint 4
@app.get("/trains", response_model=List[TrainResponse], summary="View all trains")
def view_trains(journey_date: date | None = None):
    if journey_date is None:
        journey_date = date.today()

    result = []
    for train in trains:
        seats = seat_available(train["train_id"], journey_date)
        train_data = {
            "train_id": train["train_id"],
            "train_name": train["train_name"],
            "train_number": train["train_number"],
            "source": train["source"],
            "destination": train["destination"],
            "total_seats": train["total_seats"],
            "available_seats": seats[0]["available seats"]
        }
        result.append(train_data)
    return result

#Endpoint 5
@app.get("/trains/{train_id}", response_model=TrainResponse, summary="Search a specific train by train ID")
def details_of_train(train_id: int, journey_date: date | None = None):
    if journey_date is None:
        journey_date = date.today()

    req_train = find_train(train_id)
    seats = seat_available(train_id, journey_date)

    return {
        "train_id": req_train["train_id"],
        "train_name": req_train["train_name"],
        "train_number": req_train["train_number"],
        "source": req_train["source"],
        "destination": req_train["destination"],
        "total_seats": req_train["total_seats"],
        "available_seats": seats[0]["available seats"]
    }

#Endpoint 6
@app.post("/trains",response_model = TrainResponse,summary = "Add a new train (Admin)")
def post_train(body:TrainCreate,user_id:int):
    check_role(user_id,"Admin")
    if UNIQUE_TRAIN_NUMBER:
        for train in trains:
            if train["train_number"] == body.train_number:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Train number already exists")
    new_train = {
        "train_id": get_next_id(trains, "train_id"),
        "train_name": body.train_name,
        "train_number": body.train_number,
        "source": body.source,
        "destination": body.destination,
        "total_seats": body.total_seats
    }

    trains.append(new_train)
    save_data(TRAINS_FILE, trains)
    new_train["available_seats"] = new_train["total_seats"]
    return new_train
    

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

@app.get("/booking_status", response_model=BookingResponse, summary="Check booking status")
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

#Endpoint 7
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

#Endpoint 8
@app.delete("/trains/{train_id}",summary="Remove a Train (Admin Only)")
def delete_train(train_id: int, user_id: int):
    check_role(user_id,"Admin")
    train= find_train(train_id)
    trains.remove(train)
    save_data(TRAINS_FILE,trains)
    return{"message": "Train removed","train_id":train["train_id"]}

#Endpoint 14
@app.get("/tickets/{ticket_id}", response_model=TicketResponse, summary="View ticket details")
def get_ticket_details(ticket_id: int):
    ticket = find_ticket(ticket_id)
    return ticket

#Endpoint 15
@app.post("/tickets/{ticket_id}/verify", summary="Verify ticket (TTE Only)")
def verify_ticket(ticket_id: int, user_id: int):
    check_role(user_id, "TTE")
    ticket = find_ticket(ticket_id)
    if VERIFY_CONFIRMED_TICKETS_ONLY:
        validate_ticket(ticket_id)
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

#Endpoint 17
@app.get("/bookings/{booking_id}/status",summary="Check booking status(Confirmed/Waiting/Cancelled)", response_model=dict[str,str])
def get_booking_status(booking_id: int, user_id: int):
    user=find_user(user_id)
    booking=next((u for u in bookings if u["booking_id"] == booking_id), None) #Cancelled booking are not stored anywhere, cant display them
    waiting=next((u for u in waiting_list if u["waiting_id"] == booking_id), None) 
    if booking is None:
        if waiting is None  or waiting["user_id"]!=user["user_id"]:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
        else:
             return {"status":waiting["waiting_status"]}

#Endpoint 16
@app.get("/trains/{train_id}/seats",summary="Check available seats on a train")
def seat_available(train_id: int,journey_date: Optional[date]=None):
    train= find_train(train_id)
    dates = {b["journey_date"] for b in bookings if b["train_id"] == train_id} if journey_date is None else {str(journey_date)}
    seat_details = [
    {
        "journey date": Date,
        "total seats": train["total_seats"],
        "available seats": train["total_seats"]
                           - sum(1 for b in bookings
                                 if b["train_id"] == train["train_id"]
                                 and b["journey_date"] == Date
                                 and b["booking_status"] == "Confirmed"),
    }
    for Date in sorted(dates)
]
    return seat_details


#---------------- MY PART: Endpoints 18, 19 and Password Change ----------------

MAX_PASSENGERS_PER_BOOKING = 6

TRAIN_SCHEDULES = {
    101: {"departure_time": "06:00", "arrival_time": "11:00"},
    102: {"departure_time": "16:30", "arrival_time": "08:30"},
    103: {"departure_time": "21:00", "arrival_time": "06:00"}
}

class PassengerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Passenger full name")
    age: int = Field(..., ge=1, le=120, description="Passenger age")
    gender: str = Field(..., min_length=1, max_length=20, description="Passenger gender")

class PasswordChange(BaseModel):
    old_password: str = Field(..., min_length=6, max_length=128, description="Current password")
    new_password: str = Field(..., min_length=6, max_length=128, description="New password")

#Endpoint 18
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

#Endpoint 19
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

#Password change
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
    

    
