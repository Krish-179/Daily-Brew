"""Run: python test_tool.py   (needs orders.csv and tickets.csv from make_data.py)"""
import os
from datetime import date

import tool

today = date(2026, 11, 28)
tool.build_db("test.db")
con = tool.connect("test.db")

# search by phone (with +91 and spaces), order ID (any case) and AWB: same customer, newest first
for query in ("9876500011", "+91 98765 00011", "db10231", "DL883201"):
    found = tool.search(con, query)
    assert [o["order_id"] for o in found] == ["DB10233", "DB10231"], query
assert tool.search(con, "0000000000") == []
assert tool.search(con, "NOPE123") == []

# delay flag: DB10231 shipped on 20 Nov is 8 days old on 28 Nov; DB10233 is packed
delayed = tool.delayed_orders(con, today)
assert "DB10231" in [o["order_id"] for o in delayed]
assert all(o["status"] == "shipped" for o in delayed)
assert all(tool.is_delayed(o, today) for o in delayed)
assert not tool.is_delayed(tool.latest_order(con, "9876500011"), today)

# suggested replies follow the status of the latest order
tickets = {t["ticket_id"]: t for t in tool.open_tickets(con, today)}
assert tickets["T501"]["latest_order"]["order_id"] == "DB10233" and "packed" in tickets["T501"]["reply"]
assert "returned" in tickets["T502"]["reply"]
assert "couldn't find an order" in tool.suggest_reply(None, today)

# repeat-ticket flag
repeat = tool.repeat_ticket_customers(con)
assert repeat and all(r["open_tickets"] > 1 for r in repeat)

con.close()
os.remove("test.db")
print("all tests passed")