"""Turns the CSV into web/listings.json, the only data the page loads.

Run:  python export_data.py     again after any change to the CSV

Host names and host ids belong to real people, so they are never read from the CSV.
"""

import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
CSV = HERE / "airbnb_final_analysis.csv"
FILE = HERE / "web" / "listings.json"

COLUMNS = ["name", "neighbourhood", "room_type", "price", "minimum_nights",
           "number_of_reviews", "last_review", "availability_365"]

# In number order, because sorting the names would put Eighth before Fifth
WARDS = ["First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth",
         "Ninth", "Tenth", "Eleventh", "Twelfth", "Thirteenth", "Fourteenth", "Fifteenth"]
ROOMS = ["Entire home/apt", "Private room"]


def load():
    """The CSV without host details, and with stray line breaks removed from the titles."""
    listings = pd.read_csv(CSV, usecols=COLUMNS)
    listings["name"] = listings["name"].str.split().str.join(" ")
    return listings


def filled_price(prices):
    """The price that repeats most, if it is also the median: probably used to fill gaps."""
    common = prices.mode()[0]
    return int(common) if common == prices.median() else None


def export():
    listings = load()
    wards = [f"{ward} Ward" for ward in WARDS]
    rows = [
        [
            row.name,
            wards.index(row.neighbourhood.title()),  # a place in the list, to keep the file small
            ROOMS.index(row.room_type),
            int(row.price),
            row.minimum_nights,
            row.number_of_reviews,
            None if row.last_review == "No reviews" else row.last_review,
            365 - row.availability_365,
        ]
        for row in listings.itertuples(index=False)
    ]
    return {
        "wards": wards,
        "rooms": ["Entire home", "Private room"],
        "filledPrice": filled_price(listings["price"]),
        "columns": ["title", "ward", "room", "price", "minNights", "reviews", "lastReview", "daysOff"],
        "rows": rows,
    }


if __name__ == "__main__":
    text = json.dumps(export(), separators=(",", ":"), ensure_ascii=False)
    FILE.write_text(text, encoding="utf-8")
    print(f"Saved {FILE.name}, {FILE.stat().st_size / 1000:.0f} KB")
