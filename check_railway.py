import sys
import requests

BASE = "http://127.0.0.1:8000"
passed = 0
failed = 0


def check(name, response, expected_status, test=None):
    """PASS if the status code is the expected one and, when a test is given,
    the test says True for the reply body (the reply, turned into Python data)."""
    global passed, failed
    ok = response.status_code == expected_status
    if ok and test is not None:
        try:
            ok = test(response.json())
        except Exception:
            ok = False
    if ok:
        passed = passed + 1
        print("PASS  " + name)
    else:
        failed = failed + 1
        print("FAIL  " + name + "  (got " + str(response.status_code) +
              ", expected " + str(expected_status) + ")  " + response.text[:100])


NEW_PASSENGER = {"name": "Priya Nair", "email": "priya@example.com", "password": "password123", "role": "Passenger"}
WAITLIST_PASSENGER = {"name": "Rohan Das", "email": "rohan@example.com", "password": "password123", "role": "Passenger"}
NEW_TRAIN = {"train_name": "Vande Bharat", "train_number": "20601", "source": "Chennai", "destination": "Mysuru", "total_seats": 2}

# 1. Users: register, login, details
check("register user with invalid role",
      requests.post(BASE + "/users/register", json={"name": "Bad", "email": "bad@example.com", "password": "password123", "role": "Boss"}),
      400)
check("register user with short password",
      requests.post(BASE + "/users/register", json={"name": "Bad", "email": "bad@example.com", "password": "123", "role": "Passenger"}),
      422)
check("register new passenger: user_id is 4",
      requests.post(BASE + "/users/register", json=NEW_PASSENGER),
      200,
      lambda d: d["user_id"] == 4 and d["name"] == "Priya Nair" and d["role"] == "Passenger")
check("register second passenger for waitlist: user_id is 5",
      requests.post(BASE + "/users/register", json=WAITLIST_PASSENGER),
      200,
      lambda d: d["user_id"] == 5 and d["name"] == "Rohan Das")
check("register duplicate email",
      requests.post(BASE + "/users/register", json=NEW_PASSENGER),
      400)

check("login with wrong password",
      requests.post(BASE + "/users/login", params={"email": "priya@example.com", "password": "wrong"}),
      401)
check("login as new passenger",
      requests.post(BASE + "/users/login", params={"email": "priya@example.com", "password": "password123"}),
      200,
      lambda d: d["user_id"] == 4 and d["message"] == "Login successful")

check("get user details for user 4",
      requests.get(BASE + "/users/4"),
      200,
      lambda d: d["user_id"] == 4 and d["email"] == "priya@example.com")
check("get user that does not exist",
      requests.get(BASE + "/users/999"),
      404)

# 2. Trains: list, details, search, add, update
check("list trains: 3 starter trains",
      requests.get(BASE + "/trains"),
      200,
      lambda d: len(d) == 3 and d[0]["train_id"] == 101)
check("get train 101 details",
      requests.get(BASE + "/trains/101"),
      200,
      lambda d: d["train_id"] == 101 and d["train_name"] == "Shatabdi Express" and d["available_seats"] == 100)
check("get train 101 availability on 2026-12-15 (1 starter booking)",
      requests.get(BASE + "/trains/101", params={"journey_date": "2026-12-15"}),
      200,
      lambda d: d["available_seats"] == 99)
check("get train that does not exist",
      requests.get(BASE + "/trains/999"),
      404)

check("add train as passenger (wrong role)",
      requests.post(BASE + "/trains", params={"user_id": 1}, json=NEW_TRAIN),
      403)
check("add train with 0 seats (bad input)",
      requests.post(BASE + "/trains", params={"user_id": 2}, json={"train_name": "Bad", "train_number": "99999", "source": "A", "destination": "B", "total_seats": 0}),
      422)
check("add train as admin: train_id is 104",
      requests.post(BASE + "/trains", params={"user_id": 2}, json=NEW_TRAIN),
      200,
      lambda d: d["train_id"] == 104 and d["train_number"] == "20601" and d["total_seats"] == 2)
check("add duplicate train number",
      requests.post(BASE + "/trains", params={"user_id": 2}, json=NEW_TRAIN),
      409)
check("list trains after adding: 4 trains",
      requests.get(BASE + "/trains"),
      200,
      lambda d: len(d) == 4)

check("update train 104 as passenger (wrong role)",
      requests.put(BASE + "/trains/104", params={"user_id": 1}, json={"train_name": "Hacked"}),
      403)
check("update train 104 name as admin",
      requests.put(BASE + "/trains/104", params={"user_id": 2}, json={"train_name": "Vande Bharat Express"}),
      200,
      lambda d: d["train_name"] == "Vande Bharat Express")
check("get train 104 after update",
      requests.get(BASE + "/trains/104"),
      200,
      lambda d: d["train_name"] == "Vande Bharat Express")

check("search trains Bangalore to Chennai",
      requests.get(BASE + "/trains_search", params={"source": "Bangalore", "destination": "Chennai"}),
      200,
      lambda d: len(d) == 1 and d[0]["train_id"] == 101)
check("search trains on route with no trains",
      requests.get(BASE + "/trains_search", params={"source": "Nowhere", "destination": "Mars"}),
      404)

# 3. Bookings, seats, and waiting list
check("book ticket for past date",
      requests.post(BASE + "/bookings", json={"user_id": 1, "train_id": 104, "journey_date": "2020-01-01"}),
      400)
check("book seat 1 on train 104 for user 1",
      requests.post(BASE + "/bookings", json={"user_id": 1, "train_id": 104, "journey_date": "2026-12-20"}),
      200,
      lambda d: d["booking_id"] == 1002 and d["ticket_id"] == 5002 and d["booking_status"] == "Confirmed")
check("duplicate booking for user 1 on same train and date",
      requests.post(BASE + "/bookings", json={"user_id": 1, "train_id": 104, "journey_date": "2026-12-20"}),
      409)
check("book seat 2 on train 104 for user 4",
      requests.post(BASE + "/bookings", json={"user_id": 4, "train_id": 104, "journey_date": "2026-12-20"}),
      200,
      lambda d: d["booking_id"] == 1003 and d["ticket_id"] == 5003)
check("book full train 104 for user 5 (added to waiting list)",
      requests.post(BASE + "/bookings", json={"user_id": 5, "train_id": 104, "journey_date": "2026-12-20"}),
      400)
check("duplicate waiting list entry for user 5",
      requests.post(BASE + "/bookings", json={"user_id": 5, "train_id": 104, "journey_date": "2026-12-20"}),
      409)
check("reduce total_seats below confirmed bookings",
      requests.put(BASE + "/trains/104", params={"user_id": 2}, json={"total_seats": 1}),
      409)

check("check train 104 seats on 2026-12-20: 0 available",
      requests.get(BASE + "/trains/104/seats", params={"journey_date": "2026-12-20"}),
      200,
      lambda d: d[0]["booked_seats"] == 2 and d[0]["available_seats"] == 0)

check("view booking_details for user 1 on train 104",
      requests.get(BASE + "/booking_details", params={"user_id": 1, "train_id": 104, "journey_date": "2026-12-20"}),
      200,
      lambda d: d["booking_id"] == 1002 and d["ticket_id"] == 5002)
check("view booking_details that does not exist",
      requests.get(BASE + "/booking_details", params={"user_id": 1, "train_id": 104, "journey_date": "2026-12-25"}),
      404)
check("view all bookings of user 1",
      requests.get(BASE + "/users/1/bookings"),
      200,
      lambda d: d["total_bookings"] == 2 and len(d["waiting_list"]) == 1)

# 4. Tickets, passengers, schedule, password change
check("view ticket 5002 details",
      requests.get(BASE + "/tickets/5002"),
      200,
      lambda d: d["ticket_id"] == 5002 and d["seat_number"] == "A1-1" and d["ticket_status"] == "Confirmed")
check("view ticket that does not exist",
      requests.get(BASE + "/tickets/9999"),
      404)
check("verify ticket as passenger (wrong role)",
      requests.post(BASE + "/tickets/5002/verify", params={"user_id": 1}),
      403)
check("verify ticket 5002 as TTE",
      requests.post(BASE + "/tickets/5002/verify", params={"user_id": 3}),
      200,
      lambda d: d["verified"] == True and d["status"] == "Verified")

check("add passenger to another user's booking",
      requests.post(BASE + "/bookings/1002/passengers", params={"user_id": 4}, json={"name": "Asha", "age": 28, "gender": "Female"}),
      403)
check("add passenger to booking 1002",
      requests.post(BASE + "/bookings/1002/passengers", params={"user_id": 1}, json={"name": "Asha", "age": 28, "gender": "Female"}),
      200,
      lambda d: d["total_passengers"] == 1 and d["passenger"]["name"] == "Asha")

check("get schedule for train 101",
      requests.get(BASE + "/trains/101/schedule"),
      200,
      lambda d: d["departure_time"] == "06:00" and d["arrival_time"] == "11:00")
check("get schedule for train 104 (not in schedule table)",
      requests.get(BASE + "/trains/104/schedule"),
      200,
      lambda d: d["departure_time"] == "Not available")

check("change password with wrong old password",
      requests.put(BASE + "/users/4/password", json={"old_password": "wrongpassword", "new_password": "newpassword123"}),
      401)
check("change password for user 4",
      requests.put(BASE + "/users/4/password", json={"old_password": "password123", "new_password": "newpassword123"}),
      200,
      lambda d: d["message"] == "Password changed successfully")
check("login user 4 with new password",
      requests.post(BASE + "/users/login", params={"email": "priya@example.com", "password": "newpassword123"}),
      200,
      lambda d: d["user_id"] == 4)

# 5. Status, cancellations, waitlist promotion, and delete train
check("check waiting list status for 2002 as user 5",
      requests.get(BASE + "/bookings/2002/status", params={"user_id": 5}),
      200,
      lambda d: d["status"] == "Waiting")
check("check booking 1002 status as wrong user",
      requests.get(BASE + "/bookings/1002/status", params={"user_id": 4}),
      403)

check("cancel booking 1002 as wrong user",
      requests.delete(BASE + "/bookings/1002", params={"user_id": 4}),
      403)
check("cancel booking 1002 as user 1",
      requests.delete(BASE + "/bookings/1002", params={"user_id": 1}),
      200,
      lambda d: d["booking_status"] == "Cancelled")
check("user 5 promoted from waiting list to confirmed booking",
      requests.get(BASE + "/users/5/bookings"),
      200,
      lambda d: d["total_bookings"] == 1 and d["waiting_list"] == [])
check("cancel already-cancelled booking 1002",
      requests.delete(BASE + "/bookings/1002", params={"user_id": 1}),
      400)

check("delete train 104 while confirmed bookings exist",
      requests.delete(BASE + "/trains/104", params={"user_id": 2}),
      400)
check("cancel booking 1003 as user 4",
      requests.delete(BASE + "/bookings/1003", params={"user_id": 4}),
      200)
check("cancel promoted booking 1004 as user 5",
      requests.delete(BASE + "/bookings/1004", params={"user_id": 5}),
      200)
check("delete train 104 as admin after all bookings cancelled",
      requests.delete(BASE + "/trains/104", params={"user_id": 2}),
      200,
      lambda d: d["train_id"] == 104)
check("get deleted train 104",
      requests.get(BASE + "/trains/104"),
      404)

print("\nPassed: " + str(passed) + "   Failed: " + str(failed))
sys.exit(1 if failed > 0 else 0)
