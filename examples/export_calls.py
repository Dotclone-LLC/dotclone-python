"""Save last week's completed calls to calls.csv (no credit used)."""
import csv

from dotclone import Dotclone

client = Dotclone()
with open("calls.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "to_number", "status", "duration", "created_at"])
    for call in client.calls.list_all(status="completed", date_range="last_7_days"):
        w.writerow([call.get("id"), call.get("to_number"), call.get("status"), call.get("duration"), call.get("created_at")])
print("saved calls.csv")
