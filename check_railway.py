import os
import tempfile
from datetime import date, timedelta
from fastapi import HTTPException
from pydantic import ValidationError


def run_checks():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["LIBRARY_DATA"] = tmp
        import project_main as pm

        passed = 0
        failed = 0

        def check(name, fn):
            nonlocal passed, failed
            try:
                fn()
                print(f"[PASS] {name}")
                passed += 1
            except Exception as exc:
                print(f"[FAIL] {name}: {exc}")
                failed += 1

        # 1. Register & Login
        def test_auth():
            try:
                pm.UserCreate(name="Bad", email="bad@x.com", password="secret", role="SuperAdmin")
                raise AssertionError("Invalid role should fail validation")
            except ValidationError:
                pass

            reg = pm.register_user(pm.UserCreate(name="Priya", email="priya@example.com", password="password1", role="Passenger"))
            assert reg["user_id"] >= 4
            assert "message" not in pm.users[-1]

            log = pm.login_user("priya@example.com", "password1")
            assert log["email"] == "priya@example.com"

            details = pm.get_user_details(reg["user_id"])
            assert details["name"] == "Priya"

        check("User register, login, and details", test_auth)

        # 2. View, Search, and Train Details
        def test_trains_read():
            all_trains = pm.view_trains()
            assert len(all_trains) >= 3

            t101 = pm.details_of_train(101)
            assert t101["train_id"] == 101 and "available_seats" in t101

            found = pm.search_trains_by_route("Bangalore", "Chennai")
            assert any(t["train_id"] == 101 for t in found)

        check("View, search, and train details", test_trains_read)

        # 3. Admin Add, Update, and Delete Train
        def test_admin_trains():
            future = date.today() + timedelta(days=30)
            added = pm.post_train(
                pm.TrainCreate(train_name="Check Express", train_number="88888", source="CityA", destination="CityB", total_seats=2),
                user_id=2,
            )
            tid = added["train_id"]

            updated = pm.update_train(tid, pm.TrainUpdate(train_name="Check Express II"), user_id=2)
            assert updated["train_name"] == "Check Express II"

            # Book 2 seats, then ensure total_seats cannot be shrunk below 2
            b1 = pm.book_ticket(pm.BookingCreate(user_id=1, train_id=tid, journey_date=future))
            b2 = pm.book_ticket(pm.BookingCreate(user_id=4, train_id=tid, journey_date=future))

            try:
                pm.update_train(tid, pm.TrainUpdate(total_seats=1), user_id=2)
                raise AssertionError("Should not allow shrinking total_seats below confirmed bookings")
            except HTTPException as exc:
                assert exc.status_code == 400

            # Duplicate booking rejected
            try:
                pm.book_ticket(pm.BookingCreate(user_id=1, train_id=tid, journey_date=future))
                raise AssertionError("Duplicate booking should be rejected")
            except HTTPException as exc:
                assert exc.status_code == 409

            # Cancel b1 and rebook -> no seat collision
            pm.cancel_booking(b1["booking_id"], user_id=1)
            b3 = pm.book_ticket(pm.BookingCreate(user_id=2, train_id=tid, journey_date=future))
            s2 = pm.get_ticket_details(b2["ticket_id"])["seat_number"]
            s3 = pm.get_ticket_details(b3["ticket_id"])["seat_number"]
            assert s2 != s3, f"Seat collision detected: {s2} == {s3}"

            # TTE verify ticket
            verified = pm.verify_ticket(b3["ticket_id"], user_id=3)
            assert verified["verified"] is True

            # Check seats and booking status
            seats = pm.seat_available(tid, journey_date=future)
            assert seats[0]["booked_seats"] == 2 and seats[0]["available_seats"] == 0

            st = pm.get_booking_status(b3["booking_id"], user_id=2)
            assert st["status"] == "Confirmed"

            # Cancel remaining bookings, then delete train
            pm.cancel_booking(b2["booking_id"], user_id=4)
            pm.cancel_booking(b3["booking_id"], user_id=2)
            deleted = pm.delete_train(tid, user_id=2)
            assert deleted["train_id"] == tid

        check("Admin fleet, booking, seat assignment, TTE verify, and cancel", test_admin_trains)

        print(f"\nSummary: {passed} passed, {failed} failed")
        if failed:
            raise SystemExit(1)


if __name__ == "__main__":
    run_checks()
