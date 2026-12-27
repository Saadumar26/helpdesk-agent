import os
from datetime import date, timedelta

import leave_db

leave_db.DB = "test_leave.db"
if os.path.exists(leave_db.DB):
    os.remove(leave_db.DB)
leave_db.init_db()

start = date.today() + timedelta(30)
start += timedelta((7 - start.weekday()) % 7)  # next Monday
end = start + timedelta(2)
soon = date.today() + timedelta(2)

tests = [
    ("valid request", leave_db.create_request(1, start, end, "Family"), True),
    ("overlap", leave_db.create_request(1, start, end, "Again"), False),
    ("probation", leave_db.create_request(2, start, end, "Trip"), False),
    ("short notice", leave_db.create_request(1, soon, soon, "Urgent"), False),
    ("self approval", leave_db.decide(1, 1, True), False),
    ("not the manager", leave_db.decide(1, 2, True), False),
    ("manager approves", leave_db.decide(1, 3, True), True),
    ("decide twice", leave_db.decide(1, 3, False), False),
]

for name, (ok, msg), expected in tests:
    print("PASS" if ok == expected else "FAIL", "|", name, "|", msg)