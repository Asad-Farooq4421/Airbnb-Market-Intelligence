# app.py - Place this in your main project folder
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# Page configuration
st.set_page_config(
    page_title="Airbnb Analytics Dashboard",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Title and description
st.title("🏠 NYC Airbnb Market Intelligence Dashboard")
st.markdown("""
**Data-Driven Insights for Airbnb Hosts & Investors**  
Analyzing 441 listings across New York City to optimize pricing and occupancy strategies.
""")

# Load data
@st.cache_data
def load_data():
    try:
        # Try to load the final analysis CSV first
        return pd.read_csv('airbnb_final_analysis.csv')
    except:
        # Fallback to original data
        return pd.read_csv('data/listings.csv')

df = load_data()

# Sidebar - Filters
st.sidebar.header("🔍 Filter Data")
st.sidebar.markdown("Customize the analysis based on your criteria:")

# Neighborhood filter
neighborhoods = sorted(df['neighbourhood'].unique())
selected_neighborhoods = st.sidebar.multiselect(
    "Neighborhoods",
    options=neighborhoods,
    default=neighborhoods[:3]  # First 3 by default
)

# Room type filter
room_types = st.sidebar.multiselect(
    "Room Types",
    options=df['room_type'].unique(),
    default=df['room_type'].unique()
)

# Price range slider
price_min, price_max = int(df['price'].min()), int(df['price'].max())
price_range = st.sidebar.slider(
    "Price Range ($)",
    price_min, price_max, (price_min, price_max)
)

# Occupancy filter
occupancy_range = st.sidebar.slider(
    "Occupancy Rate (%)",
    0, 100, (0, 100)
)

# Apply filters
filtered_df = df[
    (df['neighbourhood'].isin(selected_neighborhoods)) &
    (df['room_type'].isin(room_types)) &
    (df['price'].between(price_range[0], price_range[1]))
]

if 'occupancy_rate' in df.columns:
    filtered_df = filtered_df[filtered_df['occupancy_rate'].between(occupancy_range[0], occupancy_range[1])]

# Main content - Key Metrics
st.header("📊 Key Performance Indicators")

col1, col2, col3, col4 = st.columns(4)

with col1:
    avg_price = filtered_df['price'].mean()
    st.metric("Average Price", f"${avg_price:.2f}")

with col2:
    if 'occupancy_rate' in filtered_df.columns:
        avg_occupancy = filtered_df['occupancy_rate'].mean()
        st.metric("Average Occupancy", f"{avg_occupancy:.1f}%")
    else:
        st.metric("Total Listings", len(filtered_df))

with col3:
    if 'total_reviews' in filtered_df.columns:
        total_reviews = filtered_df['total_reviews'].sum()
        st.metric("Total Reviews", f"{total_reviews:,}")
    else:
        st.metric("Unique Hosts", filtered_df['host_id'].nunique())

with col4:
    st.metric("Filtered Listings", len(filtered_df))

# Charts Section
st.header("📈 Market Analysis")

# Create two columns for charts
col1, col2 = st.columns(2)

with col1:
    st.subheader("Price Distribution by Room Type")
    if not filtered_df.empty:
        fig, ax = plt.subplots(figsize=(10, 6))
        sns.boxplot(data=filtered_df, x='room_type', y='price', ax=ax)
        ax.set_ylabel("Price ($)")
        ax.set_xlabel("Room Type")
        plt.xticks(rotation=45)
        st.pyplot(fig)
    else:
        st.warning("No data available for selected filters")

with col2:
    st.subheader("Neighborhood Price Comparison")
    if not filtered_df.empty and len(selected_neighborhoods) > 0:
        neighborhood_prices = filtered_df.groupby('neighbourhood')['price'].mean().sort_values(ascending=False)
        fig, ax = plt.subplots(figsize=(10, 6))
        neighborhood_prices.plot(kind='barh', ax=ax)
        ax.set_xlabel("Average Price ($)")
        ax.set_ylabel("Neighborhood")
        st.pyplot(fig)
    else:
        st.info("Select neighborhoods to see price comparison")

# Second row of charts
col3, col4 = st.columns(2)

with col3:
    st.subheader("Price vs Performance")
    if not filtered_df.empty and 'occupancy_rate' in filtered_df.columns:
        fig, ax = plt.subplots(figsize=(10, 6))
        scatter = sns.scatterplot(data=filtered_df, x='price', y='occupancy_rate', 
                                hue='room_type', size='total_reviews', alpha=0.7, ax=ax)
        ax.set_xlabel("Price ($)")
        ax.set_ylabel("Occupancy Rate (%)")
        st.pyplot(fig)

with col4:
    st.subheader("Top Performing Neighborhoods")
    if not filtered_df.empty:
        if 'occupancy_rate' in filtered_df.columns and 'total_reviews' in filtered_df.columns:
            performance = filtered_df.groupby('neighbourhood').agg({
                'price': 'mean',
                'occupancy_rate': 'mean',
                'total_reviews': 'sum'
            }).round(2)
            st.dataframe(performance.sort_values('occupancy_rate', ascending=False).head(10))

# Data Table
st.header("📋 Listing Details")
st.dataframe(
    filtered_df[[col for col in ['name', 'neighbourhood', 'room_type', 'price', 'occupancy_rate', 'total_reviews'] 
                if col in filtered_df.columns]].head(50),
    use_container_width=True
)

# Footer
st.markdown("---")
st.markdown("""
**💡 Business Insights:**
- Use filters to analyze specific market segments
- Compare pricing strategies across neighborhoods  
- Identify high-occupancy, well-reviewed listings as benchmarks
- Adjust your own pricing based on market data
""")