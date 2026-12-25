"""Airbnb prices by neighbourhood, Albany, New York.

Reads airbnb_final_analysis.csv, applies the filters, then draws the page.
Run with: streamlit run app.py
"""
import html
import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA_FILE = Path(__file__).parent / "airbnb_final_analysis.csv"

TEXT, MUTED, LINE = "#E6EAF2", "#B3BDCF", "#3B475F"
BLUE, CORAL = "#8DB1F2", "#EBA37A"
ROOM_COLOURS = {"Entire home": BLUE, "Private room": CORAL}

# Medians from only a few listings jump around, so the summary skips them.
MIN_LISTINGS = 10


@st.cache_data
def load_listings():
    """Read the CSV and tidy it for display. Host names are never loaded."""
    raw = pd.read_csv(DATA_FILE)
    return pd.DataFrame({
        "listing": raw["name"].str.split().str.join(" "),  # drops stray line breaks
        "neighbourhood": raw["neighbourhood"].str.title(),
        "room_type": raw["room_type"].replace("Entire home/apt", "Entire home"),
        "price": raw["price"],
        "minimum_nights": raw["minimum_nights"],
        # Same sum the CSV's "occupancy_rate" column used, under an honest name.
        "days_unavailable": (365 - raw["availability_365"]) / 365 * 100,
        "reviews": raw["number_of_reviews"],
        "last_review": pd.to_datetime(raw["last_review"], errors="coerce"),
    })


def filter_listings(data, neighbourhoods, room_type, price_range):
    """An empty neighbourhood list, or room type "All", means no limit."""
    keep = data["price"].between(*price_range)
    if neighbourhoods:
        keep &= data["neighbourhood"].isin(neighbourhoods)
    if room_type != "All":
        keep &= data["room_type"] == room_type
    return data[keep]


def summary(shown):
    """One or two sentences worked out from the listings on screen."""
    sentences = []
    wards = shown.groupby("neighbourhood")["price"].agg(["median", "count"])
    wards = wards[wards["count"] >= MIN_LISTINGS].sort_values("median")
    if len(wards) >= 2 and wards["median"].iloc[0] < wards["median"].iloc[-1]:
        low, high = wards.iloc[0], wards.iloc[-1]
        sentences.append(
            f"Among neighbourhoods with at least {MIN_LISTINGS} matching listings, "
            f"{high.name} has the highest typical price (${high['median']:,.0f}) "
            f"and {low.name} the lowest (${low['median']:,.0f})."
        )
    rooms = shown.groupby("room_type")["price"].agg(["median", "count"])
    if len(rooms) == 2 and rooms["count"].min() >= MIN_LISTINGS:
        sentences.append(
            f"A typical entire home costs ${rooms.loc['Entire home', 'median']:,.0f} a night, "
            f"against ${rooms.loc['Private room', 'median']:,.0f} for a private room."
        )
    # Two dollar signs in one text would otherwise be read as a maths formula.
    return " ".join(sentences).replace("$", r"\$")


def style(fig, height, **layout):
    """Shared look for every chart."""
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=16, t=8, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Schibsted Grotesk, sans-serif", color=MUTED, size=13),
        hoverlabel=dict(bgcolor="#2A354A", bordercolor=LINE, font_color=TEXT),
        **layout,
    )
    fig.update_xaxes(gridcolor=LINE, gridwidth=0.5, zeroline=False,
                     automargin=True, fixedrange=True)
    fig.update_yaxes(gridcolor=LINE, gridwidth=0.5, zeroline=False,
                     automargin=True, fixedrange=True)
    return fig


def neighbourhood_chart(shown):
    wards = shown.groupby("neighbourhood")["price"].agg(["median", "count"])
    wards = wards.sort_values("median")
    names = [f"{ward} ({count})" for ward, count in wards["count"].items()]
    fig = go.Figure(go.Bar(
        x=wards["median"], y=names, orientation="h", marker_color=BLUE,
        text=[f"${price:,.0f}" for price in wards["median"]],
        textposition="outside", textfont_color=TEXT, cliponaxis=False,
        customdata=wards["count"],
        hovertemplate="%{y}<br>Typical price $%{x:,.0f}"
                      "<br>Listings: %{customdata}<extra></extra>",
    ))
    fig.update_xaxes(visible=False, range=[0, wards["median"].max() * 1.12])
    style(fig, height=70 + 30 * len(wards), bargap=0.35)
    fig.update_yaxes(tickfont_color=TEXT, showgrid=False, ticksuffix="  ")
    return fig


def room_type_chart(shown):
    fig = go.Figure()
    for room, colour in reversed(ROOM_COLOURS.items()):
        prices = shown.loc[shown["room_type"] == room, "price"]
        if prices.empty:
            continue
        fig.add_box(
            x=prices, name=f"{room}<br>({len(prices)})", orientation="h",
            marker=dict(color=colour, size=5, opacity=0.45),
            line=dict(color=colour, width=2), fillcolor="rgba(0,0,0,0)",
            boxpoints="all", jitter=0.5, pointpos=-1.5, width=0.35,
            hovertemplate="$%{x:,.0f} a night<extra></extra>", hoveron="points",
        )
    fig.update_xaxes(title=dict(text="Price per night", font_size=13, standoff=12), tickprefix="$")
    style(fig, height=340, showlegend=False)
    fig.update_yaxes(tickfont_color=TEXT, showgrid=False, ticksuffix="  ")
    return fig


def availability_chart(shown):
    fig = go.Figure()
    for room, colour in ROOM_COLOURS.items():
        part = shown[shown["room_type"] == room]
        if part.empty:
            continue
        fig.add_scatter(
            x=part["price"], y=part["days_unavailable"], mode="markers", name=room,
            marker=dict(color=colour, size=8, opacity=0.65,
                        line=dict(color="#171E2C", width=1)),
            customdata=part["neighbourhood"],
            text=part["listing"].map(html.escape),
            hovertemplate="%{text}<br>%{customdata}<br>$%{x:,.0f} a night"
                          "<br>%{y:.0f}% of days not available<extra></extra>",
        )
    fig.update_xaxes(title=dict(text="Price per night", font_size=13, standoff=12), tickprefix="$")
    fig.update_yaxes(title=dict(text="Days not available", font_size=13), ticksuffix="%", range=[-4, 104])
    return style(fig, height=340, showlegend=True,
                 legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0))


def show_chart(fig, key):
    st.plotly_chart(fig, key=key, width="stretch", theme=None,
                    config={"displayModeBar": False})


def clear_filters():
    st.session_state["neighbourhoods"] = []
    st.session_state["room_type"] = "All"
    st.session_state["price_range"] = PRICE_LIMITS


st.set_page_config(page_title="Airbnb prices by neighbourhood, Albany NY", layout="wide")
st.title("Airbnb prices by neighbourhood")

try:
    listings = load_listings()
except FileNotFoundError:
    st.error(f"The listings file is missing. Put {DATA_FILE.name} in the same "
             "folder as app.py, then reload the page.")
    st.stop()

PRICE_LIMITS = (math.floor(listings["price"].min()), math.ceil(listings["price"].max()))

st.write(f"What {len(listings)} Airbnb listings in Albany, New York charge per night, "
         "compared across the city's wards.")

# Filters
ward_filter, room_filter, price_filter = st.columns([2, 1, 2], gap="medium")
# Listed from most to fewest listings
chosen_wards = ward_filter.multiselect(
    "Neighbourhoods", listings["neighbourhood"].value_counts().index,
    placeholder="All neighbourhoods", key="neighbourhoods",
)
chosen_room = room_filter.selectbox("Room type", ["All", *ROOM_COLOURS], key="room_type")
chosen_prices = price_filter.slider(
    "Price per night", *PRICE_LIMITS, value=PRICE_LIMITS, format="$%d", key="price_range",
)

shown = filter_listings(listings, chosen_wards, chosen_room, chosen_prices)

if shown.empty:
    st.info("No listings match these filters. Widen the price range, "
            "or choose more neighbourhoods.")
    st.button("Clear filters", on_click=clear_filters)
    st.stop()

# Headline figures
quarter, median, three_quarters = shown["price"].quantile([0.25, 0.5, 0.75])
figures = st.columns(4)
figures[0].metric("Listings shown", f"{len(shown)}")
figures[1].metric("Typical price", f"${median:,.0f}",
                  help="The median: half of the listings cost less, half cost more.")
figures[2].metric("Middle half of prices", f"${quarter:,.0f} to ${three_quarters:,.0f}",
                  help="A quarter of listings cost less than this range, and a quarter cost more.")
figures[3].metric("Days not available", f"{shown['days_unavailable'].median():.0f}%",
                  help="The median share of the next 365 days that cannot be booked.")

if summary(shown):
    st.write(summary(shown))

# One price repeats far more than any other, and it equals the overall median.
common_price = listings["price"].mode()[0]
if common_price == listings["price"].median():
    repeats = (listings["price"] == common_price).sum()
    st.caption(f"{repeats} of the {len(listings)} listings are priced at exactly "
               f"\\${common_price:,.0f}, the median of the whole file. Some of these are "
               "probably missing prices that were filled in, so treat them with care.")

# Charts
st.subheader("Typical price by neighbourhood")
st.caption("Median price per night. The number of listings is in brackets; "
           "a median from only a few listings is a rough guide.")
show_chart(neighbourhood_chart(shown), "by_neighbourhood")

left, right = st.columns(2, gap="large")
with left:
    st.subheader("Price spread by room type")
    st.caption("Each dot is a listing. The box holds the middle half of prices, "
               "and the line inside it is the median.")
    show_chart(room_type_chart(shown), "by_room_type")
with right:
    st.subheader("Price against days not available")
    st.caption("This is only a rough estimate of bookings, because the calendar does not "
               "say whether a day was booked by a guest or blocked by the host.")
    show_chart(availability_chart(shown), "by_availability")

# Table
st.subheader("Listings")
st.dataframe(
    shown.sort_values("price"),
    hide_index=True,
    width="stretch",
    column_config={
        "listing": st.column_config.TextColumn("Listing", width="large"),
        "neighbourhood": "Neighbourhood",
        "room_type": "Room type",
        "price": st.column_config.NumberColumn("Price per night", format="$%d"),
        "minimum_nights": "Minimum nights",
        "days_unavailable": st.column_config.NumberColumn("Days not available (%)", format="%.0f"),
        "reviews": "Reviews",
        "last_review": st.column_config.DateColumn("Last review", format="D MMM YYYY"),
    },
)
newest = listings["last_review"].max()
st.caption(f"The newest review in this data is from {newest.day} {newest:%B %Y}. "
           "Prices may have changed since.")
