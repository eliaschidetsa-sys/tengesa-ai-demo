"""Tengesa AI subscription and free-trial page."""

import streamlit as st

from subscription_ui import render_subscription_page


st.warning(
    "Public demo: use sample information only. All visitors share this demo data. "
    "Subscriptions are simulated and do not charge users."
)
render_subscription_page()
