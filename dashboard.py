import streamlit as st
import pandas as pd
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    layout="wide"
)

# Project directory
base = Path(__file__).resolve().parent

# Dashboard title
st.title("Zippto Night Owl Analytics")

st.subheader("Business Performance Dashboard")

st.write("Analysis Period: 28 September - 22 November 2026")

# Load cleaned data
@st.cache_data
def load_data():
    return pd.read_csv(base / "clean_orders.csv")

orders = load_data()

st.success("Cleaned dataset loaded successfully!")

# Dataset summary
st.subheader("Dataset Overview")

col1, col2 = st.columns(2)

with col1:
    st.metric("Total Cleaned Orders", f"{len(orders):,}")

with col2:
    st.metric("Total Columns", len(orders.columns))

# Preview data
st.subheader("Cleaned Orders Preview")

st.dataframe(orders.head(10), use_container_width=True)

# Show column names

st.subheader("Available Dataset Columns")

st.write(orders.columns.tolist())