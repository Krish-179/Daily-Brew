from pathlib import Path

# First 5 are copied from the assignment. The rest are invented: edit freely.
ENTRIES = [
    ("storage", "Keep Daily Brew cold brew refrigerated at 2–6°C. Once opened, finish within 7 days. Store coffee beans in an airtight container away from sunlight; use within 4 weeks of opening."),
    ("brewing", "For cold brew at home, mix 1 part coarse-ground coffee with 8 parts cold water, steep in the fridge for 12–16 hours, then strain."),
    ("health-safety", "Daily Brew products are food, not medicine. For pregnancy, heart conditions, or medication questions, advise the customer to consult their doctor. Never give medical advice."),
    ("orders", "Orders ship in 1–2 business days. Delivery takes 3–7 business days depending on pin code. For order status, ask for the order number and hand over to the support team."),
    ("caffeine", "One 200 ml bottle of Daily Brew cold brew has about 150 mg caffeine. One cup of our instant coffee has about 60 mg."),
    ("brewing", "For French press, use 1 part coarse-ground coffee to 15 parts hot water (about 93°C), steep for 4 minutes, then press."),
    ("brewing", "For instant coffee, add 1 teaspoon (about 2 g) to 150 ml of hot water or milk and stir."),
    ("brewing", "Daily Brew bottled cold brew is ready to drink and needs no dilution. Shake, then serve chilled or over ice. Milk is optional."),
    ("storage", "Unopened cold brew lasts 90 days from manufacture if refrigerated. Check the best-before date on the bottle. Do not freeze."),
    ("products", "Classic Cold Brew, 6 x 200 ml, costs ₹540 (MRP ₹600). Hazelnut Cold Brew, 6 x 200 ml, costs ₹594 (MRP ₹660)."),
    ("products", "Daily Brew coffee beans are medium-roast Arabica at ₹399 per 250 g. Instant coffee costs ₹249 per pack."),
    ("products", "Classic Cold Brew contains only water and Arabica coffee, with no added sugar. Hazelnut Cold Brew also contains natural hazelnut flavouring."),
    ("offers", "Use code BREW15 for 15% off, valid until 31 December 2026. It cannot be combined with other offers."),
    ("offers", "Shipping is free on orders of ₹499 or more. Smaller orders pay a ₹49 shipping fee."),
    ("orders", "Orders can be cancelled only before they ship. To cancel, share the order number with the support team."),
    ("orders", "Report damaged or wrong items within 48 hours of delivery with the order number and a photo. Support will verify and arrange a replacement or refund."),
    ("orders", "Approved refunds reach the original payment method in 5–7 business days."),
]

kb = Path("kb")
kb.mkdir(exist_ok=True)
for number, (topic, text) in enumerate(ENTRIES, start=1):
    entry_id = f"kb-{number:03}"
    (kb / f"{entry_id}.txt").write_text(
        f"id: {entry_id}\ntopic: {topic}\ntext: {text}\n", encoding="utf-8"
    )
print(f"wrote {len(ENTRIES)} entries to {kb}/")