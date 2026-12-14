import csv
import os
from datetime import date, datetime

import streamlit as st

import tool

st.set_page_config(page_title="Where is my order?", layout="wide")


@st.cache_resource
def get_con():
    if not os.path.exists(tool.DB_PATH):
        tool.build_db()
    return tool.connect()


def log_sent(ticket_id, reply):
    new_file = not os.path.exists("sent_replies.csv")
    with open("sent_replies.csv", "a", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        if new_file:
            writer.writerow(["sent_at", "ticket_id", "reply"])
        writer.writerow([datetime.now().isoformat(timespec="seconds"), ticket_id, reply])


con = get_con()
today = st.sidebar.date_input(
    "Today (reference date)", value=date(2026, 11, 28),
    help="The sample data is from Nov 2026, so delays are measured from this date.")
st.title("Where is my order?")
search_tab, tickets_tab, flags_tab = st.tabs(["Search", "Open tickets", "Flags"])

with search_tab:
    query = st.text_input("Phone number, order ID or AWB", placeholder="9876500011, DB10231 or DL883201")
    if query:
        orders = tool.search(con, query)
        if not orders:
            st.warning("No orders found.")
        else:
            st.subheader(f"{orders[0]['customer_name']} · {orders[0]['customer_phone']} · {len(orders)} orders, newest first")
            st.dataframe([{**order, "flag": "⚠️ delayed" if tool.is_delayed(order, today) else ""}
                          for order in orders], hide_index=True)

with tickets_tab:
    repeat = {row["customer_phone"]: row["open_tickets"] for row in tool.repeat_ticket_customers(con)}
    tickets = tool.open_tickets(con, today)
    only_flagged = st.checkbox("Only flagged tickets (delayed order or repeat customer)")
    st.caption(f"{len(tickets)} open tickets, oldest first")
    for ticket in tickets:
        order = ticket["latest_order"]
        flags = []
        if ticket["customer_phone"] in repeat:
            flags.append(f"🔁 {repeat[ticket['customer_phone']]} open tickets")
        if order and tool.is_delayed(order, today):
            flags.append("⚠️ delayed")
        if only_flagged and not flags:
            continue
        sent_at = ticket["created_at"][:16].replace("T", " ")
        label = f"{ticket['ticket_id']} · {ticket['channel']} · {sent_at} · \"{ticket['message']}\" {' '.join(flags)}"
        with st.expander(label):
            if order:
                st.write(f"Latest order **{order['order_id']}** ({order['created_at'][:10]}): "
                         f"{order['items']} · **{order['status']}** · {order['courier'] or 'no courier yet'} "
                         f"{order['awb'] or ''}")
            else:
                st.write("No orders found for this number.")
            reply = st.text_area("Suggested reply (edit before sending)", value=ticket["reply"],
                                 key=f"reply_{ticket['ticket_id']}", height=110)
            if st.button("Mark as sent", key=f"send_{ticket['ticket_id']}"):
                log_sent(ticket["ticket_id"], reply)
                st.success("Logged to sent_replies.csv")

with flags_tab:
    delayed = tool.delayed_orders(con, today)
    st.subheader(f"Shipped more than {tool.DELAY_DAYS} days ago and not delivered ({len(delayed)})")
    st.dataframe([{"order_id": o["order_id"], "customer": o["customer_name"], "phone": o["customer_phone"],
                   "courier": o["courier"], "awb": o["awb"], "created_at": o["created_at"],
                   "days_since_order": (today - date.fromisoformat(o["created_at"][:10])).days}
                  for o in delayed], hide_index=True)
    repeat_rows = tool.repeat_ticket_customers(con)
    st.subheader(f"Customers with more than 1 open ticket ({len(repeat_rows)})")
    st.dataframe(repeat_rows, hide_index=True)