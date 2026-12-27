import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta

DB = "helpdesk.db"
ANNUAL_LIMIT = 18
NOTICE_DAYS = 14


@contextmanager
def connect():
    con = sqlite3.connect(DB)
    try:
        with con:
            yield con
    finally:
        con.close()


def init_db():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS employees(
            id INTEGER PRIMARY KEY, name TEXT, permanent INTEGER, manager_id INTEGER)""")
        con.execute("""CREATE TABLE IF NOT EXISTS leave_requests(
            id INTEGER PRIMARY KEY, employee_id INTEGER, start TEXT, end TEXT,
            days INTEGER, reason TEXT, status TEXT DEFAULT 'Pending')""")
        con.executemany("INSERT OR IGNORE INTO employees VALUES (?,?,?,?)",
                        [(1, "Ali", 1, 3), (2, "Sara", 0, 3), (3, "Omar", 1, None)])


def working_days(start, end):  # assumption: Saturday and Sunday are off
    total = (end - start).days + 1
    return sum((start + timedelta(i)).weekday() < 5 for i in range(total))


def create_request(employee_id, start, end, reason):
    with connect() as con:
        emp = con.execute("SELECT permanent FROM employees WHERE id=?",
                          (employee_id,)).fetchone()
        if not emp:
            return False, "Unknown employee."
        if not emp[0]:
            return False, "Annual leave is not allowed during probation."
        if end < start or start.year != end.year:
            return False, "Invalid dates (one calendar year per request)."
        if start < date.today() + timedelta(NOTICE_DAYS):
            return False, f"Apply at least {NOTICE_DAYS} days in advance."
        days = working_days(start, end)
        if days == 0:
            return False, "No working days in this range."

        active = "employee_id=? AND status IN ('Pending','Approved')"
        if con.execute(f"SELECT 1 FROM leave_requests WHERE {active} AND start<=? AND end>=?",
                       (employee_id, end.isoformat(), start.isoformat())).fetchone():
            return False, "These dates overlap another request."
        used = con.execute(f"SELECT COALESCE(SUM(days),0) FROM leave_requests "
                           f"WHERE {active} AND substr(start,1,4)=?",
                           (employee_id, str(start.year))).fetchone()[0]
        if used + days > ANNUAL_LIMIT:
            return False, f"Only {ANNUAL_LIMIT - used} days remaining."

        cur = con.execute(
            "INSERT INTO leave_requests(employee_id,start,end,days,reason) VALUES (?,?,?,?,?)",
            (employee_id, start.isoformat(), end.isoformat(), days, reason))
        return True, f"Request #{cur.lastrowid} is pending manager approval."


def decide(request_id, approver_id, approve):
    with connect() as con:
        row = con.execute("""SELECT r.employee_id, e.manager_id FROM leave_requests r
            JOIN employees e ON e.id = r.employee_id WHERE r.id=?""", (request_id,)).fetchone()
        if not row:
            return False, "Request not found."
        if approver_id == row[0] or approver_id != row[1]:
            return False, "Only the employee's manager can decide this request."
        status = "Approved" if approve else "Rejected"
        cur = con.execute("UPDATE leave_requests SET status=? WHERE id=? AND status='Pending'",
                          (status, request_id))
        if cur.rowcount == 0:
            return False, "This request was already decided."
        return True, f"Request #{request_id} {status.lower()}."