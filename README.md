# Airbnb prices by neighbourhood, Albany NY

A one-page Streamlit app that compares the nightly price of 441 Airbnb listings across the 15 wards of Albany, New York.

You can filter by neighbourhood, room type and price. The page then shows the typical (median) price in each ward, the price spread by room type, price against days not available, and a table of the matching listings.

## Run it

```
pip install -r requirements.txt
streamlit run app.py
```

## How it works

- `airbnb_final_analysis.csv` holds the cleaned listings.
- `app.py` reads that file with pandas, applies the filters and draws the charts with Plotly. Every figure and sentence of results on the page is worked out from the listings currently shown.
- `.streamlit/config.toml` sets the colours and font.
- `requirements.txt` lists the three packages needed.

## Limits

- **Days not available is not occupancy.** The file's `occupancy_rate` column is `(365 - availability_365) / 365`. The calendar does not separate days booked by guests from days blocked by hosts, so the app calls it "Days not available" and treats it only as a rough estimate of bookings.
- **Some wards have few listings.** The Twelfth Ward has 6 and the First Ward has 8, so their medians are rough. Counts are shown beside each ward.
- **Some prices look filled in.** 46 listings cost exactly $91, which is the median of the whole file. The next most common price appears 12 times. Some of the 46 are probably missing prices replaced with the median. The app keeps them and says so on the page.
- **It is one snapshot.** The newest review is from 5 September 2025. The app does not fetch new data.
- **The cleaning step is not in this repository.** The highest price in the file is $219, so more expensive listings may have been removed earlier.
- An earlier version called this New York City data. The ward names and 131 listing titles that mention Albany show that it is Albany.
