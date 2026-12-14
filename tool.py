"""Order lookup logic for the support team: SQLite database, search, suggested replies, flags."""
import csv
import os
import re
import sqlite3
from datetime import date, timedelta

DB_PATH = "orders.db"
DELAY_DAYS = 7
ORDER_COLS = ["order_id", "customer_phone", "customer_name", "created_at", "status",
              "courier", "awb", "pincode", "items", "total"]
TICKET_COLS = ["ticket_id", "customer_phone", "created_at", "channel", "message", "status"]

SCHEMA = """
CREATE TABLE orders (
    order_id TEXT PRIMARY KEY, customer_phone TEXT, customer_name TEXT, created_at TEXT,
    status TEXT, courier TEXT, awb TEXT, pincode TEXT, items TEXT, total INTEGER);
CREATE INDEX idx_orders_phone ON orders (customer_phone, created_at DESC);
CREATE INDEX idx_orders_awb ON orders (awb);
CREATE INDEX idx_orders_status_created ON orders (status, created_at);
CREATE TABLE tickets (
    ticket_id TEXT PRIMARY KEY, customer_phone TEXT, created_at TEXT,
    channel TEXT, message TEXT, status TEXT);
CREATE INDEX idx_tickets_status_phone ON tickets (status, customer_phone);
"""


def connect(db_path=DB_PATH):
    con = sqlite3.connect(db_path, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def build_db(db_path=DB_PATH, orders_csv="orders.csv", tickets_csv="tickets.csv"):
    if os.path.exists(db_path):
        os.remove(db_path)
    con = connect(db_path)
    con.executescript(SCHEMA)
    for table, path, cols in (("orders", orders_csv, ORDER_COLS), ("tickets", tickets_csv, TICKET_COLS)):
        with open(path, encoding="utf-8", newline="") as file:
            rows = [[(row[col].strip() or None) for col in cols] for row in csv.DictReader(file)]
        con.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(cols))})", rows)
    con.commit()
    return con


def normalize(query):
    """Phone numbers lose +91, spaces and dashes. Anything else is an order ID or AWB."""
    query = query.strip()
    digits = re.sub(r"\D", "", query)
    if re.fullmatch(r"[+\d\s-]+", query) and len(digits) >= 10:
        return digits[-10:]
    return query.upper()


def search(con, query):
    """All orders of the customer that the phone, order ID or AWB belongs to, newest first."""
    key = normalize(query)
    if key.isdigit():
        phone = key
    else:
        row = con.execute("SELECT customer_phone FROM orders WHERE order_id = ? OR awb = ?",
                          (key, key)).fetchone()
        if row is None:
            return []
        phone = row["customer_phone"]
    return [dict(row) for row in con.execute(
        "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC", (phone,))]


def latest_order(con, phone):
    row = con.execute("SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC LIMIT 1",
                      (phone,)).fetchone()
    return dict(row) if row else None


def is_delayed(order, today):
    """Shipped, not delivered, and older than DELAY_DAYS. created_at is the proxy for the
    ship date because the data has no shipped_at column."""
    created = date.fromisoformat(order["created_at"][:10])
    return order["status"] == "shipped" and created < today - timedelta(days=DELAY_DAYS)


def delayed_orders(con, today):
    cutoff = (today - timedelta(days=DELAY_DAYS)).isoformat()
    return [dict(row) for row in con.execute(
        "SELECT * FROM orders WHERE status = 'shipped' AND created_at < ? ORDER BY created_at", (cutoff,))]


def repeat_ticket_customers(con):
    return [dict(row) for row in con.execute("""
        SELECT t.customer_phone, COUNT(*) AS open_tickets,
               (SELECT customer_name FROM orders o WHERE o.customer_phone = t.customer_phone
                ORDER BY created_at DESC LIMIT 1) AS customer_name
        FROM tickets t WHERE t.status = 'open'
        GROUP BY t.customer_phone HAVING COUNT(*) > 1 ORDER BY open_tickets DESC""")]


def suggest_reply(order, today):
    if order is None:
        return ("Hi, we couldn't find an order for this number. Could you share your order "
                "number so we can check it for you?")
    first, number, courier, awb = order["customer_name"].split()[0], order["order_id"], order["courier"], order["awb"]
    if order["status"] == "packed":
        return (f"Hi {first}, your order {number} ({order['items']}) is packed and will ship within "
                f"1-2 business days. We'll share tracking details as soon as it ships.")
    if order["status"] == "shipped" and is_delayed(order, today):
        return (f"Hi {first}, sorry for the delay with order {number}. It shipped with {courier} "
                f"(AWB {awb}) but hasn't been delivered yet. We're checking with {courier} and will "
                f"update you soon.")
    if order["status"] == "shipped":
        return (f"Hi {first}, your order {number} has shipped with {courier} (AWB {awb}). Delivery "
                f"usually takes 3-7 business days depending on your pin code.")
    if order["status"] == "delivered":
        return (f"Hi {first}, {courier} shows order {number} (AWB {awb}) as delivered. If you haven't "
                f"received it, please reply with your delivery address and we'll check with the courier.")
    if order["status"] == "returned":
        return (f"Hi {first}, {courier} returned order {number} (AWB {awb}) to us. Please reply and tell "
                f"us whether you'd like a refund or a re-shipment, and we'll take it from there.")
    return f"Hi {first}, we're checking on order {number} and will update you shortly."


def open_tickets(con, today):
    """Open tickets, oldest first, each with the customer's latest order and a suggested reply."""
    tickets = []
    for row in con.execute("SELECT * FROM tickets WHERE status = 'open' ORDER BY created_at"):
        ticket = dict(row)
        ticket["latest_order"] = latest_order(con, ticket["customer_phone"])
        ticket["reply"] = suggest_reply(ticket["latest_order"], today)
        tickets.append(ticket)
    return tickets