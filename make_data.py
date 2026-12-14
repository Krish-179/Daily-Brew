"""Grows orders.csv to 1,000 rows and tickets.csv to 80 rows. Seeded: reruns give the same files.
The 4 sample orders and 2 sample tickets from the assignment are kept as the first rows."""
import csv
import random
from datetime import datetime, timedelta

random.seed(7)
TODAY = datetime(2026, 11, 28)  # demo "now"; same default as the app's reference date
N_ORDERS, N_TICKETS, N_CUSTOMERS = 1000, 80, 340

ORDER_COLS = ["order_id", "customer_phone", "customer_name", "created_at", "status",
              "courier", "awb", "pincode", "items", "total"]
TICKET_COLS = ["ticket_id", "customer_phone", "created_at", "channel", "message", "status"]

SAMPLE_ORDERS = [
    ["DB10231", "9876500011", "Asha R", "2026-11-20T10:12:00", "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", 540],
    ["DB10232", "9876500022", "Rohit K", "2026-11-21T14:40:00", "delivered", "BlueDart", "BD772110", "400050", "Beans 250g x2", 798],
    ["DB10233", "9876500011", "Asha R", "2026-11-25T09:05:00", "packed", "", "", "560034", "Instant Coffee x3", 747],
    ["DB10234", "9876500033", "Meera S", "2026-11-18T18:22:00", "returned", "Delhivery", "DL883355", "110017", "Cold Brew 6-pack x1", 540],
]
SAMPLE_TICKETS = [
    ["T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order??", "open"],
    ["T502", "9876500033", "2026-11-26T12:30:00", "email", "I never got my coffee, refund please", "open"],
]

PRODUCTS = [("Cold Brew 6-pack", 540, 5), ("Hazelnut Cold Brew 6-pack", 594, 2),
            ("Beans 250g", 399, 3), ("Instant Coffee", 249, 3)]
FIRST = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Kabir", "Rohan", "Arjun", "Sai", "Neha", "Priya",
         "Ananya", "Diya", "Isha", "Kavya", "Meghna", "Pooja", "Riya", "Sneha", "Tanvi", "Zoya",
         "Farhan", "Imran", "Harpreet", "Lakshmi", "Divya", "Karthik", "Suresh", "Anjali", "Nikhil"]
LAST = ["Sharma", "Patel", "Iyer", "Reddy", "Singh", "Khan", "Gupta", "Mehta", "Nair", "Das",
        "Joshi", "Shah", "Verma", "Kulkarni", "Bose"]
PINCODES = ["560034", "400050", "110017", "380015", "600042", "411045", "700091", "500081",
            "302017", "395007", "226010", "380009", "400001", "122002", "641004"]
COURIERS = {"Delhivery": "DL", "BlueDart": "BD", "DTDC": "DT", "Ecom Express": "EE"}
MESSAGES = {
    "shipped": ["where is my order??", "tracking not updating since many days",
                "order shows shipped but not delivered yet", "mera order kahan hai?"],
    "packed": ["when will my order ship?", "where is my order", "order packed but no tracking link"],
    "delivered": ["it says delivered but I didn't get it", "I never got my coffee, refund please",
                  "one bottle was leaking in the box"],
    "returned": ["why was my order returned?", "refund please, my order came back"],
}

used_phones = {row[1] for row in SAMPLE_ORDERS}
used_awbs = {row[6] for row in SAMPLE_ORDERS if row[6]}


def new_phone():
    while True:
        phone = random.choice("6789") + "".join(random.choices("0123456789", k=9))
        if phone not in used_phones:
            used_phones.add(phone)
            return phone


def new_awb(prefix):
    while True:
        awb = prefix + "".join(random.choices("0123456789", k=6))
        if awb not in used_awbs:
            used_awbs.add(awb)
            return awb


def pick_status(age_days):
    r = random.random()
    if age_days < 2:
        return "packed" if r < 0.7 else "shipped"
    if age_days < 8:
        return "shipped" if r < 0.55 else "delivered"
    # a few old orders are still "shipped": these are the stuck ones the tool must flag
    return "delivered" if r < 0.90 else "returned" if r < 0.96 else "shipped"


def pick_items():
    lines, total = [], 0
    for name, price, _ in random.choices(PRODUCTS, [p[2] for p in PRODUCTS], k=random.choice([1, 1, 1, 2])):
        qty = random.choices([1, 2, 3], [70, 22, 8])[0]
        lines.append(f"{name} x{qty}")
        total += price * qty
    return ", ".join(lines), total


customers = [{"phone": new_phone(), "name": f"{random.choice(FIRST)} {random.choice(LAST)[0]}",
              "pincode": random.choice(PINCODES), "weight": random.random() ** 3 + 0.05}
             for _ in range(N_CUSTOMERS)]
weights = [c["weight"] for c in customers]

# ---- orders ----
generated = []
latest = {}  # phone -> (created_at, status) of that customer's newest order
dates = sorted(TODAY - timedelta(days=random.uniform(1, 58)) for _ in range(N_ORDERS - len(SAMPLE_ORDERS)))
for n, created in enumerate(dates):
    customer = random.choices(customers, weights)[0]
    status = pick_status((TODAY - created).days)
    courier = random.choice(list(COURIERS)) if status != "packed" else ""
    items, total = pick_items()
    generated.append([f"DB{10235 + n}", customer["phone"], customer["name"],
                      created.replace(microsecond=0).isoformat(), status, courier,
                      new_awb(COURIERS[courier]) if courier else "", customer["pincode"], items, total])
    latest[customer["phone"]] = (created, status)

with open("orders.csv", "w", encoding="utf-8", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(ORDER_COLS)
    writer.writerows(SAMPLE_ORDERS + generated)

# ---- tickets: customers with a shipped or packed order complain more ----
active = [c for c in customers if c["phone"] in latest]


def ticket_weight(customer):
    created, status = latest[customer["phone"]]
    stuck = status == "shipped" and (TODAY - created).days > 7
    return 1 + (6 if stuck else 0) + (3 if status in ("shipped", "packed") else 0)


ticket_weights = [ticket_weight(c) for c in active]
tickets = []
for n in range(N_TICKETS - len(SAMPLE_TICKETS)):
    if n < 3:  # a few numbers with no orders at all
        phone, status, created = new_phone(), "unknown", TODAY - timedelta(days=random.uniform(1, 8))
        message = "where is my order??"
    else:
        customer = random.choices(active, ticket_weights)[0]
        last_created, status = latest[customer["phone"]]
        gap = (TODAY - last_created).total_seconds()
        created = last_created + timedelta(seconds=random.uniform(min(3600, gap / 2), gap))
        phone, message = customer["phone"], random.choice(MESSAGES[status])
    tickets.append([phone, created.replace(microsecond=0).isoformat(),
                    random.choices(["whatsapp", "email", "instagram", "phone"], [55, 25, 10, 10])[0],
                    message, "open" if random.random() < 0.65 else "closed"])

tickets.sort(key=lambda row: row[1])
with open("tickets.csv", "w", encoding="utf-8", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(TICKET_COLS)
    writer.writerows(SAMPLE_TICKETS)
    writer.writerows([f"T{503 + n}", *row] for n, row in enumerate(tickets))

print(f"orders.csv: {len(SAMPLE_ORDERS) + len(generated)} rows | tickets.csv: {len(SAMPLE_TICKETS) + len(tickets)} rows")