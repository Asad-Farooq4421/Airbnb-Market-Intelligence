"""Checks that web/listings.json still agrees with the CSV, worked out separately with pandas."""

import json

import pandas as pd
import pytest

from export_data import CSV, FILE, export

RAW = pd.read_csv(CSV)
DATA = json.loads(FILE.read_text(encoding="utf-8"))


@pytest.fixture
def page():
    """The page's data as a table, with the names put back in place of the numbers."""
    table = pd.DataFrame(DATA["rows"], columns=DATA["columns"])
    table["ward"] = table["ward"].map(lambda i: DATA["wards"][i])
    table["room"] = table["room"].map(lambda i: DATA["rooms"][i])
    return table


def test_file_is_up_to_date():
    assert DATA == export(), "Run python export_data.py again"


def test_every_listing_is_there(page):
    assert len(page) == len(RAW) == 441
    assert (page["price"] == RAW["price"]).all()
    assert page["ward"].nunique() == 15


def test_ward_medians_and_counts_match(page):
    ours = page.groupby("ward")["price"].agg(["median", "count"])
    theirs = RAW.groupby(RAW["neighbourhood"].str.title())["price"].agg(["median", "count"])
    pd.testing.assert_frame_equal(ours, theirs, check_dtype=False, check_names=False)


def test_room_type_quartiles_match(page):
    room = RAW["room_type"].replace("Entire home/apt", "Entire home")
    parts = [0.25, 0.5, 0.75]
    ours = page.groupby("room")["price"].quantile(parts)
    theirs = RAW.groupby(room)["price"].quantile(parts)
    assert ours.tolist() == theirs.tolist()


def test_figures_quoted_in_the_limits(page):
    counts = RAW["price"].value_counts()
    assert DATA["filledPrice"] == counts.index[0] == RAW["price"].median() == 91
    assert counts.iloc[0] == 46 and counts.iloc[1] == 12
    assert page["price"].max() == 219
    assert page["lastReview"].dropna().max() == "2025-09-05"


def test_days_not_available_match_the_old_column(page):
    share = page["daysOff"] / 365 * 100
    assert (share - RAW["occupancy_rate"]).abs().max() < 0.06


def test_no_host_details():
    assert not any("host" in column.lower() for column in DATA["columns"])
    # Titles are skipped: The Argus Hotel is both a title and a host name
    values = {str(value) for row in DATA["rows"] for value in row[1:]}
    assert not values & set(RAW["host_id"].astype(str))
    assert not values & set(RAW["host_name"].astype(str))
