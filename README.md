# Is my price fair? Airbnb prices in Albany, New York

A website that compares a nightly price with 441 real Airbnb listings across the 15 wards of Albany.

![The opening screen: a price of $100 is higher than 64% of 84 similar listings](docs/screenshot.webp)

- **Is my price fair?** Pick a ward, a room type and a price, and see where it falls among similar listings. If fewer than 10 match in the ward, it uses the same room type in all wards and says so.
- **Wards compared:** the median price and number of listings in each ward. Choosing one filters the rest of the page.
- **Price by room type:** every listing as a dot, with the middle half of prices shaded.
- **Find a listing:** search, filter, sort and download the result as a CSV file.
- **What this data can't tell you:** the limits below, on the page itself.

## What the data shows

- A typical entire home costs $93 a night, against $59 for a private room (medians).
- Among wards with at least 10 listings, the Fifteenth Ward has the highest median ($137.50) and the Fifth Ward the lowest ($46).

## Run it

You need Python 3, with nothing to install:

    python demo.py

Then open http://127.0.0.1:8000. The `web/` folder also works by itself on any host for plain files.

After changing the CSV, rebuild the page's data and check it:

    pip install -r requirements.txt
    python export_data.py
    python -m pytest

## How it works

| File | What it does |
|---|---|
| `airbnb_final_analysis.csv` | The cleaned listings |
| `export_data.py` | Turns the CSV into `web/listings.json`, without host names or host ids |
| `web/prices.js` | The sums: medians, similar listings and the sentence |
| `web/strip.js` | Draws listings as dots on a price scale |
| `web/app.js` | Connects the controls, the sums and the drawings |
| `demo.py` | Opens the page with nothing to install |
| `tests/` | Works out the main figures again with pandas and compares them with `web/listings.json` |

"Higher than 64%" means that 64% of the similar listings cost less than your price. Listings at exactly your price are not counted as cheaper.

## Limits

- **Similar only means the same ward and room type.** The file has no bedroom count, size or quality.
- **Days not available is not occupancy.** The calendar does not separate days booked by guests from days blocked by hosts. The CSV calls this column `occupancy_rate`, but the page does not.
- **Some wards have few listings.** The Twelfth Ward has 6, the First Ward 8 and the Eighth Ward 9, so their medians are rough.
- **Some prices look filled in.** 46 listings cost exactly $91, which is the median of the whole file. The next most common price appears 12 times. Some of the 46 are probably missing prices replaced with the median. A tick box on the page leaves them out everywhere.
- **It is one snapshot.** The newest review is from 5 September 2025. The page does not fetch new data.
- **The cleaning step is not in this repository.** The highest price in the file is $219, so more expensive listings may have been removed earlier.
- **There is no map.** The file has no coordinates.
- An earlier version called this New York City data. The ward names and 131 listing titles that mention Albany show that it is Albany.

The font is Familjen Grotesk, free under the licence in `web/fonts/LICENSE.txt`.
