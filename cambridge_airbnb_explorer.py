"""Cambridge Airbnb Market Explorer — CS230, Section 4.
Group: Vanesa, James, Isaac, Andy, Samir.
Dataset: airbnb_camb_listings.csv (September 2026 course dataset).
Source: Inside Airbnb, Get the Data (CC BY 4.0).
https://insideairbnb.com/get-the-data/
Purpose: Help prospective hosts compare asking prices, nearby competition
and neighborhood review activity in Cambridge.
AI coding partner: ChatGPT. App URL: https://cambridge-airbnb-market-explorer.streamlit.app
#[DEPLOY] IDENTIFY & EXPLAIN
# Hosting platform: Streamlit Community Cloud
# GitHub repository: pattersonetan-stack/cambridge-airbnb-market-explorer
# Application URL: https://cambridge-airbnb-market-explorer.streamlit.app
# Dependencies and configuration: streamlit, pandas, matplotlib, pydeck
# Deployment issue encountered: A spelling error in requirements.txt
# How the issue was resolved: Corrected matplotlip to matplotlib
# How I verified successful deployment: Opened the URL in a private window ensuring app deployment and usage"""

from pathlib import Path

from matplotlib.figure import Figure
import pandas as pd
import pydeck as pdk
import streamlit as st

DATA_FILE = Path(__file__).parent / "airbnb_camb_listings.csv"

def load_data(filename=DATA_FILE):
    df = pd.read_csv(filename)
    required = [
        "room_type", "neighbourhood", "price", "latitude", "longitude",
        "minimum_nights", "number_of_reviews",
    ]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))

    # Standardize the two text columns used by the filters.
    for column in ["room_type", "neighbourhood"]:
        df[column] = df[column].astype("string").str.strip()
        df[column] = df[column].replace("", pd.NA)

    #[STR_CLEAN] IDENTIFY & EXPLAIN
    # What the code does: Turns the price column into clean numbers. Each value is
    #   converted to text, "$" and "," are removed with a regular expression, spaces
    #   are trimmed, and pd.to_numeric(errors="coerce") converts the result to a
    #   number; anything that can't be read as a number becomes NA. The .where() line
    #   then keeps only prices above 0 and below infinity, so zero, negative and
    #   infinite prices also become NA.
    # Why the code is useful: The chart, the averages and the price slider all need
    #   real numbers. The code works whether prices arrive as numbers (as in our CSV)
    #   or as text like "$1,250.00", and bad values become NA instead of crashing the
    #   app, so later steps can drop them with dropna().
    # Example input and resulting output: In our CSV, 350.0 -> 350.0 and a blank
    #   price -> NA (368 of the 1,462 listings have no price, leaving 1,094 usable).
    #   Text input: "$1,250.00" -> 1250.0, " $200 " -> 200.0, "$0.00" -> NA,
    #   "-$40" -> NA, "free" -> NA.
    df["price"] = pd.to_numeric(
        df["price"].astype("string").str.replace(r"[$,]", "", regex=True).str.strip(),
        errors="coerce"
    )
    df["price"] = df["price"].where(
        (df["price"] > 0) & (df["price"] < float("inf"))
    )

    for column in ["latitude", "longitude", "minimum_nights", "number_of_reviews"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df["latitude"] = df["latitude"].where(df["latitude"].between(-90, 90))
    df["longitude"] = df["longitude"].where(df["longitude"].between(-180, 180))
    for column, minimum in [("minimum_nights", 1), ("number_of_reviews", 0)]:
        values = df[column]
        df[column] = values.where((values >= minimum) & (values % 1 == 0))
    return df


def pricing_data(df):
    return df.dropna(subset=["room_type", "neighbourhood", "price"])

#[AI_REWRITE] REVISE / REWRITE
# What I changed from the original AI code: I split the logic into small, named steps
#   (valid -> room_matches -> neighborhood_matches -> averages -> sorted_averages)
#   instead of one long chained pandas expression.
# Why my version is better: Each step does one job and has a name, so it is easier
#   to read, explain and debug (any step can be printed).
# How I verified the results: I checked averages by hand. For Entire home/apt in
#   Cambridge Highlands there are two priced listings, $344 and $211:
#   (344 + 211) / 2 = $277.50, which matches the chart. Area 2/MIT, the highest bar,
#   averages $650.67 over 15 listings, and the Manual Calculation Verification
#   expander showed the same values ("Manual calculation matches Pandas.").
def average_price(df, room_type, neighborhoods):

    valid = pricing_data(df)

    room_matches = valid[valid["room_type"] == room_type]

    neighborhood_matches = room_matches[
        room_matches["neighbourhood"].isin(neighborhoods)
    ]

    averages = neighborhood_matches.groupby("neighbourhood")["price"].mean()

    sorted_averages = averages.sort_values(ascending=False)

    return sorted_averages


def show_prices(df):
    st.header("Question 1: Average nightly price by neighborhood")

    valid = pricing_data(df)
    st.caption(f"Loaded {len(df):,} rows. "
               f"{len(valid):,} have a usable room type, neighborhood and positive price.")

    if valid.empty:
        st.warning("There are no usable listings for the price comparison.")
        return

    room_types = sorted(valid["room_type"].unique().tolist())
    neighborhoods = sorted(valid["neighbourhood"].unique().tolist())

    room_type = st.sidebar.selectbox("Room type", room_types)
    selected = st.sidebar.multiselect("Neighborhoods", neighborhoods,
                                      default=neighborhoods)

    if not selected:
        st.warning("Please select at least one neighborhood.")
        return

    averages = average_price(df, room_type, selected)
    if averages.empty:
        st.warning("No listings match your selections.")
        return

    unavailable = [name for name in selected if name not in averages.index]
    if unavailable:
        st.caption("No usable prices for: " + ", ".join(unavailable))

    fig = Figure(figsize=(10, 5))
    ax = fig.subplots()
    bars = ax.bar(averages.index, averages.values, color="steelblue")
    ax.set_title(f"Average nightly asking price: {room_type}")
    ax.set_xlabel("Neighborhood")
    ax.set_ylabel("Average nightly price (USD)")
    ax.tick_params(axis="x", labelrotation=45)
    ax.bar_label(bars, fmt="$%.2f", padding=3, fontsize=8)
    ax.margins(y=0.15)
    fig.tight_layout()
    st.pyplot(fig)
    
    st.dataframe(averages.rename("Average nightly price (USD)").round(2)
                 .reset_index(), hide_index=True)
    #[MANUAL_CALC] AUGMENT 
    # What I personally added: The "Manual Calculation Verification" expander and the
    #   manual_average() function. The user picks a neighborhood; the app collects
    #   its prices for the selected room type, adds them up and counts them in a for
    #   loop, divides the total by the count, and shows that result beside pandas'
    #   .mean() and the difference between the two.
    # Why I added it: To prove the averages in the chart and table are correct rather
    #   than just trusting pandas, and to show how an average is worked out step by
    #   step. Anyone using the app can check any neighborhood themselves.
    # How I verified that it works: I tried different room types and neighborhoods.
    #   For Entire home/apt in Cambridge Highlands it shows 2 listings, manual
    #   $277.50, pandas $277.50, difference $0.00, and the green "Manual calculation
    #   matches Pandas." message; Area 2/MIT (15 listings) matched at $650.67. The
    #   check allows a tiny tolerance (0.000001) instead of ==, because adding
    #   decimals in a different order can change the last digits.
    with st.expander("Manual Calculation Verification"):

        check_neighborhood = st.selectbox(
            "Select a neighborhood to verify",
            averages.index.tolist()
        )

        prices = valid.loc[
            (valid["room_type"] == room_type)
            & (valid["neighbourhood"] == check_neighborhood),
            "price"
        ]

        manual_result = manual_average(prices)
        pandas_result = prices.mean()

        difference = abs(manual_result - pandas_result)

        st.write(f"Number of listings: {len(prices)}")
        st.write(f"Manual average: ${manual_result:,.2f}")
        st.write(f"Pandas average: ${pandas_result:,.2f}")
        st.write(f"Difference: ${difference:,.2f}")

        if difference < 0.000001:
            st.success("Manual calculation matches Pandas.")
        else:
            st.error("The calculations do not match.")

    st.caption("Prices are advertised nightly prices, not realized revenue. "
               "Missing or nonpositive prices are excluded; averages may be "
               "affected by unusually expensive listings or small sample sizes.")


def show_competitors(df):
    st.header("Question 2: Where are competing listings?")
    locations = df.dropna(subset=["room_type", "price", "latitude", "longitude"])
    #[INPUT_CHECK] IDENTIFY & EXPLAIN
    # What the code does: The line above keeps only listings with a room type, price,
    #   latitude and longitude. This if statement checks whether any are left. If
    #   none are, it shows "No listings have a room type, positive price and usable
    #   coordinates." and leaves the function with return, so no map is drawn.
    # Why the code is useful: The rest of the function needs at least one listing to
    #   fill the room-type dropdown, find the lowest and highest price for the slider
    #   and center the map. With no rows the lowest price is NA, and float(...)
    #   crashes with "TypeError: float() argument must be a string or a real number,
    #   not 'NAType'". The check replaces that crash with a clear message.
    # Example input and resulting output: Our CSV: 1,094 of 1,462 listings have a
    #   room type, price and coordinates (the other 368 have no price), so the check
    #   passes and the dropdown, slider and map appear. If every listing were missing
    #   its coordinates, locations would be empty and the user would see the info
    #   message instead of an error.
    if locations.empty:
        st.info("No listings have a room type, positive price and usable coordinates.")
        return

    room_type = st.sidebar.selectbox("Room type", sorted(locations["room_type"].unique()),
                                     key="map_room_type")
    competitors = locations.loc[locations["room_type"] == room_type]
    low = float(competitors["price"].min())
    high = float(competitors["price"].max())
    if low < high:
        low, high = st.sidebar.slider("Nightly price range (USD)", low, high,
                                      (low, high), step=0.01, format="$%.2f",
                                      key=f"map_price_{room_type}")
    else:
        st.sidebar.caption(f"All listings of this type cost ${low:,.2f} per night.")

    # Include both slider endpoints so a listing at the exact budget is shown.
    points = competitors.loc[competitors["price"].between(low, high),
                             ["latitude", "longitude", "price", "neighbourhood"]].copy()
    if points.empty:
        st.info("No listings match this price range. Try widening the range.")
        return

    points["nightly_rate"] = points["price"].map("${:,.2f}".format)
    points["area"] = points["neighbourhood"].fillna("Neighborhood unavailable")
    st.write(f"{len(points):,} matching listings · {room_type} · ${low:,.2f}–${high:,.2f}")
    layer = pdk.Layer("ScatterplotLayer", data=points[["latitude", "longitude", "area", "nightly_rate"]],
                      get_position=["longitude", "latitude"], get_radius=35,
                      radius_min_pixels=4, get_fill_color=[29, 103, 148, 185],
                      pickable=True)
    view = pdk.ViewState(latitude=float(points["latitude"].median()),
                         longitude=float(points["longitude"].median()), zoom=12)
    # Pydeck accepts a tooltip template as well as its default boolean switch.
    deck = pdk.Deck(
        layers=[layer], initial_view_state=view, map_style="light",
        tooltip={"text": "{area}\n{nightly_rate} per night"},  # pyright: ignore[reportArgumentType]
    )
    st.pydeck_chart(deck)
    st.caption("Hover over a point for its neighborhood and asking price. "
               "Listings at the same location can overlap.")


def review_rankings(df, max_nights):
    # A three-night limit includes listings requiring one, two or three nights.
    # Zero reviews is a recorded value and contributes to the average.
    eligible = df.loc[df["minimum_nights"].between(1, max_nights)].dropna(
        subset=["neighbourhood", "number_of_reviews"]
    )
    ranking = eligible.groupby("neighbourhood")["number_of_reviews"].agg(
        ["mean", "count"]
    ).rename(columns={"mean": "Average reviews per listing", "count": "Listings"})
    return ranking.sort_values("Average reviews per listing", ascending=False, kind="stable")


def show_reviews(df):
    st.header("Question 3: Which neighborhoods average the most reviews?")
    max_nights = st.sidebar.number_input("Maximum allowed minimum stay (nights)",
                                         min_value=1, value=3, step=1)
    ranking = review_rankings(df, max_nights)
    if ranking.empty:
        st.info("No listings with review data meet this stay limit.")
        return

    st.write(f"{int(ranking['Listings'].sum()):,} listings require {max_nights} "
             "or fewer nights and have a recorded review count and neighborhood.")
    # Rank the underlying averages before rounding for display. Ties share a rank.
    table = ranking.rename_axis("Neighborhood").reset_index()
    averages = table["Average reviews per listing"]
    table.insert(0, "Rank", averages.rank(method="min", ascending=False).astype(int))
    st.dataframe(table.round({"Average reviews per listing": 2}), hide_index=True)

    fig = Figure(figsize=(9, max(3, len(ranking) * 0.38)))
    ax = fig.subplots()
    ax.barh(ranking.index, ranking["Average reviews per listing"], color="#297767")
    ax.invert_yaxis()
    ax.set_title("Review activity by neighborhood")
    ax.set_xlabel("Average reviews per listing")
    ax.set_ylabel("")
    fig.tight_layout()
    st.pyplot(fig)
    st.caption("These are lifetime review counts. Older listings have had more time "
               "to collect reviews. The Listings column shows the sample size for each average.")

def manual_average(prices):
    total = 0
    count = 0

    for price in prices:
        total += price
        count += 1

    if count == 0:
        return None

    return total / count

def main():
    st.set_page_config(page_title="Cambridge Airbnb Market Explorer", layout="wide")
    st.title("Cambridge Airbnb Market Explorer")
    st.write("Compare asking prices, locate competing listings and explore review "
             "activity before listing a property in Cambridge.")
    try:
        df = load_data()
    except FileNotFoundError:
        st.error("Place airbnb_camb_listings.csv in the same folder as cambridge_airbnb_explorer.py.")
        return
    except (ValueError, OSError, pd.errors.ParserError) as error:
        st.error(f"The dataset could not be loaded: {error}")
        return

    #[DICT_DRIVEN] IDENTIFY & EXPLAIN 
    # What the code does: Builds a dictionary that maps each page label to the
    #   function that draws it ("Nightly prices" -> show_prices, "Competitor map" ->
    #   show_competitors, "Review activity" -> show_reviews). The sidebar radio uses
    #   the dictionary's keys as its options, and views[question](df) looks up the
    #   chosen label and calls that function with the data.
    # Why the code is useful: One dictionary lookup replaces an if/elif chain. The
    #   menu labels come straight from the keys, so a label can't be misspelled or
    #   out of sync with its function, and adding a page takes one new entry. Only
    #   the chosen page runs, so only its sidebar controls appear.
    # Example input and resulting output: The user selects "Competitor map" ->
    #   views["Competitor map"] is show_competitors -> show_competitors(df) runs and
    #   the page shows "Question 2: Where are competing listings?". On first load
    #   the radio defaults to the first key, "Nightly prices", so show_prices(df) runs.
    views = {"Nightly prices": show_prices, "Competitor map": show_competitors,
             "Review activity": show_reviews}
    question = st.sidebar.radio("Explore", list(views))
    views[question](df)


if __name__ == "__main__":
    main()
