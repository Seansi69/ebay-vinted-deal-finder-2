import streamlit as st
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from src.config import CATEGORIES, DEFAULTS
from src.ebay_api import EbayClient
from src.db import init_db, upsert_listings, load_listings, record_scan
from src.profit import enrich_listing
from src.vinted_prices import load_price_estimates
from src.scanner import scan_all

load_dotenv()
st.set_page_config(page_title="eBay → Vinted Deal Finder", page_icon="🧥", layout="wide")
init_db()
st.title("🧥 eBay → Vinted Reselling Deal Finder")
st.caption("eBay Browse API scanner · UK marketplace · Human-reviewed opportunities")

with st.sidebar:
    st.header("Scan settings")
    selected = st.multiselect("Products", list(CATEGORIES), default=list(CATEGORIES))
    max_results = st.slider("Results per search", 10, 200, 50, 10)
    uk_only = st.checkbox("Prefer UK sellers", True)
    buy_now = st.checkbox("Buy It Now only", True)
    if st.button("🔎 Scan eBay now", type="primary", use_container_width=True):
        try:
            client = EbayClient.from_env()
            with st.spinner("Searching eBay UK…"):
                found = scan_all(client, selected, max_results=max_results, uk_only=uk_only, buy_now=buy_now)
                upsert_listings(found)
                record_scan(len(found))
            st.success(f"Scan complete: {len(found)} listings retrieved.")
            st.rerun()
        except Exception as e:
            st.error(f"Scan failed: {e}")

st.subheader("Market assumptions")
st.info("Vinted completed-sale data is not accessed automatically. Add researched comparable prices in the Vinted price guide; estimates are explicitly labelled and should be verified before buying.")
price_df = load_price_estimates()
with st.expander("Edit Vinted resale estimates and costs", expanded=False):
    st.write("These are starting assumptions from your brief, not verified live market prices.")
    editable = pd.DataFrame([
        {"category": k, "resale_low": v["resale_low"], "resale_high": v["resale_high"],
         "max_buy": v["max_buy"], "evidence_type": "user_target_assumption"}
        for k, v in CATEGORIES.items()
    ])
    edited = st.data_editor(editable, use_container_width=True, hide_index=True,
                            column_config={"resale_low": st.column_config.NumberColumn(format="£%.2f"),
                                           "resale_high": st.column_config.NumberColumn(format="£%.2f"),
                                           "max_buy": st.column_config.NumberColumn(format="£%.2f")})
    if st.button("Save estimates"):
        from src.vinted_prices import save_price_estimates
        save_price_estimates(edited)
        st.success("Saved.")

listings = load_listings()
if listings.empty:
    st.warning("No listings stored yet. Add eBay API credentials to `.env`, then run a scan.")
    st.code("EBAY_CLIENT_ID=your_app_id\\nEBAY_CLIENT_SECRET=your_cert_id\\nEBAY_ENV=production", language="text")
    st.stop()

estimates = load_price_estimates()
rows = []
for _, item in listings.iterrows():
    category = item.get("matched_category", "")
    estimate = estimates.get(category, {})
    rows.append(enrich_listing(item.to_dict(), estimate))
df = pd.DataFrame(rows)
if df.empty:
    st.info("No listings available.")
    st.stop()

with st.sidebar:
    st.divider()
    st.header("Deal filters")
    min_profit = st.number_input("Minimum estimated profit (£)", min_value=-100.0, value=10.0, step=1.0)
    min_roi = st.number_input("Minimum ROI (%)", min_value=-100.0, value=30.0, step=5.0)
    max_cost = st.number_input("Maximum total cost (£)", min_value=0.0, value=150.0, step=5.0)
    brand_filter = st.multiselect("Brand/category", sorted(df["matched_category"].dropna().unique().tolist()))

filtered = df[(df["estimated_profit"] >= min_profit) & (df["roi_pct"] >= min_roi) & (df["total_acquisition_cost"] <= max_cost)]
if brand_filter:
    filtered = filtered[filtered["matched_category"].isin(brand_filter)]
filtered = filtered.sort_values(["deal_score", "estimated_profit"], ascending=False)

c1,c2,c3,c4 = st.columns(4)
c1.metric("Listings stored", f"{len(df):,}")
c2.metric("Potential deals", f"{int((df['estimated_profit'] > 0).sum()):,}")
c3.metric("Average estimated profit", f"£{df['estimated_profit'].mean():.2f}")
best = df.sort_values("estimated_profit", ascending=False).iloc[0]
c4.metric("Best estimated profit", f"£{best['estimated_profit']:.2f}")

st.subheader("Ranked opportunities")
st.caption("Profit uses the conservative resale estimate (low end) and currently assumes zero Vinted seller fee; enter any applicable costs below.")
extra1, extra2 = st.columns(2)
with extra1:
    cleaning = st.number_input("Typical cleaning / repair cost (£)", 0.0, 100.0, 0.0, 0.5)
with extra2:
    other = st.number_input("Other costs per item (£)", 0.0, 100.0, 0.0, 0.5)
df["estimated_profit"] = df["resale_estimate"] - df["ebay_price"] - df["postage"] - cleaning - other
df["total_acquisition_cost"] = df["ebay_price"] + df["postage"] + cleaning + other
df["roi_pct"] = df.apply(lambda r: (r["estimated_profit"] / r["total_acquisition_cost"] * 100) if r["total_acquisition_cost"] else 0, axis=1)
filtered = df[(df["estimated_profit"] >= min_profit) & (df["roi_pct"] >= min_roi) & (df["total_acquisition_cost"] <= max_cost)]
if brand_filter:
    filtered = filtered[filtered["matched_category"].isin(brand_filter)]

display_cols = ["matched_category","title","ebay_price","postage","total_acquisition_cost","resale_estimate","estimate_label","estimated_profit","roi_pct","deal_score","condition","seller"]
st.dataframe(filtered[display_cols], use_container_width=True, hide_index=True,
             column_config={"ebay_price": st.column_config.NumberColumn("eBay price", format="£%.2f"),
                            "postage": st.column_config.NumberColumn("Postage", format="£%.2f"),
                            "total_acquisition_cost": st.column_config.NumberColumn("Total cost", format="£%.2f"),
                            "resale_estimate": st.column_config.NumberColumn("Resale estimate", format="£%.2f"),
                            "estimated_profit": st.column_config.NumberColumn("Est. profit", format="£%.2f"),
                            "roi_pct": st.column_config.NumberColumn("ROI", format="%.1f%%"),
                            "deal_score": st.column_config.ProgressColumn("Deal score", min_value=0, max_value=100)})
for _, r in filtered.head(20).iterrows():
    with st.container(border=True):
        a,b = st.columns([1,5])
        with a:
            if r.get("image_url"): st.image(r["image_url"], use_container_width=True)
        with b:
            st.markdown(f"**[{r['title']}]({r['item_url']})**")
            st.write(f"{r['matched_category']} · {r['condition']} · Seller: {r['seller']}")
            st.write(f"Buy £{r['ebay_price']:.2f} + postage £{r['postage']:.2f} → estimated resale £{r['resale_estimate']:.2f} ({r['estimate_label']})")
            st.write(f"Estimated profit **£{r['estimated_profit']:.2f}** · ROI {r['roi_pct']:.1f}% · Score {r['deal_score']}/100")
            if r.get("authenticity_flag"): st.warning("Manual authenticity check recommended.")
st.caption("No automatic purchasing or Vinted listing. Verify condition, authenticity, shipping, current sold comparables and all costs yourself.")
