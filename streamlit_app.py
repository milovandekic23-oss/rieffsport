import streamlit as st
import requests
import feedparser
from bs4 import BeautifulSoup
import pandas as pd
from urllib.parse import quote
import re
import time

st.set_page_config(page_title="UK Resale Monitor", layout="wide")

# ----------------------------
# Utilities
# ----------------------------

def clean_price(text):
    match = re.search(r"£\s?([\d,.]+)", text)
    if match:
        return float(match.group(1).replace(",", ""))
    return None


def normalize_item(platform, category, title, price, url, date=None):
    return {
        "Platform": platform,
        "Category": category,
        "Title": title.strip(),
        "Price (£)": price,
        "URL": url,
        "Date": date
    }


# ----------------------------
# eBay RSS Fetch
# ----------------------------

def fetch_ebay_rss(query, category_label):
    encoded_query = quote(query)
    url = f"https://www.ebay.co.uk/sch/i.html?_nkw={encoded_query}&_rss=1"

    feed = feedparser.parse(url)
    items = []

    for entry in feed.entries:
        title = entry.title
        link = entry.link
        published = entry.get("published", "")

        price = clean_price(title)

        items.append(
            normalize_item(
                platform="eBay UK",
                category=category_label,
                title=title,
                price=price,
                url=link,
                date=published
            )
        )

    return items


# ----------------------------
# Vinted Scraper (Lightweight)
# ----------------------------

def fetch_vinted(query, category_label):
    encoded_query = quote(query)
    url = f"https://www.vinted.co.uk/catalog?search_text={encoded_query}"

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept-Language": "en-GB,en;q=0.9",
    }

    response = requests.get(url, headers=headers, timeout=15)
    soup = BeautifulSoup(response.text, "lxml")

    items = []

    # Vinted structure may change — this targets product cards
    for card in soup.select("a[data-testid='item-link']"):
        title = card.get("title", "")
        link = "https://www.vinted.co.uk" + card.get("href", "")
        price_text = card.text

        price = clean_price(price_text)

        if title:
            items.append(
                normalize_item(
                    platform="Vinted UK",
                    category=category_label,
                    title=title,
                    price=price,
                    url=link,
                    date=None
                )
            )

    return items


# ----------------------------
# UI
# ----------------------------

st.title("UK Resale Monitor")
st.markdown("Tracks Polo Sport Fleece & Philip Rieff listings from eBay UK and Vinted UK")

if st.button("Run Scan"):

    with st.spinner("Scanning eBay UK..."):
        polo_ebay = fetch_ebay_rss("Polo Sport Fleece", "Polo Sport Fleece")
        rieff_ebay = fetch_ebay_rss("Philip Rieff", "Philip Rieff")

    time.sleep(1)

    with st.spinner("Scanning Vinted UK..."):
        polo_vinted = fetch_vinted("Polo Sport Fleece", "Polo Sport Fleece")
        rieff_vinted = fetch_vinted("Philip Rieff", "Philip Rieff")

    all_items = polo_ebay + rieff_ebay + polo_vinted + rieff_vinted

    if not all_items:
        st.warning("No results found.")
    else:
        df = pd.DataFrame(all_items)

        tab1, tab2 = st.tabs(["Polo Sport Fleece", "Philip Rieff"])

        with tab1:
            polo_df = df[df["Category"] == "Polo Sport Fleece"]
            st.dataframe(polo_df, use_container_width=True)

        with tab2:
            rieff_df = df[df["Category"] == "Philip Rieff"]
            st.dataframe(rieff_df, use_container_width=True)

        st.success(f"Scan complete. {len(df)} total listings found.")
