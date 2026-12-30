# app.py
import streamlit as st
import pandas as pd
from pipeline import run_full_pipeline

st.set_page_config(
    page_title="TN HRI Health Sentinel",
    page_icon="🌡️",
    layout="wide"
)

st.title("🌡️ Tamil Nadu Heat-Related Illness (HRI) Sentinel AI")
st.caption("Adapted from NCDC Health Sentinel & TN SAPCCHH (2022–27) | Bilingual Media Surveillance (Tamil + English)")

# Sidebar Configuration
with st.sidebar:
    st.header("⚙️ Pipeline Settings")
    provider = st.selectbox("LLM Provider", ["OpenAI (GPT-4o-mini)", "Groq (Llama-3.1-8B / Gemma2)"])
    api_key = st.text_input("API Key", type="password", help="Enter OpenAI or Groq API key")
    
    if provider.startswith("Groq"):
        base_url = "https://groq.com"
        model_name = "llama-3.1-8b-instant"
    else:
        base_url = None
        model_name = "gpt-4o-mini"

    st.divider()
    st.markdown("**TN SAPCCHH Thresholds (Ch. 7):**")
    st.markdown("- **Plains:** ≥ 40°C\n- **Coastal:** ≥ 37°C\n- **Hilly:** ≥ 30°C")

tab1, tab2 = st.tabs(["📡 Live TN Media Scanner", "🧪 Test Custom Tamil/English Headline"])

with tab1:
    st.subheader("Automated Tamil & English News Surveillance")
    if st.button("🚀 Scan Live Tamil Nadu News", type="primary", disabled=not api_key):
        with st.spinner("Ingesting Tamil & English feeds -> Translating -> Extracting HRI Events -> Mapping TN DDHS..."):
            results = run_full_pipeline(api_key=api_key, base_url=base_url, model=model_name)
            st.session_state["hri_events"] = results

    events = st.session_state.get("hri_events", [])
    if events:
        df = pd.DataFrame(events)
        
        # KPI Metrics Row
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Unique Event Clusters", df["Cluster_ID"].nunique())
        col2.metric("Suspected HRI Cases", int(df[df["Incident"] == "case"]["Count"].sum()))
        col3.metric("Suspected Heat Deaths", int(df[df["Incident"] == "death"]["Count"].sum()))
        col4.metric("Priority Districts Hit", df[df["Priority_District"]]["District"].nunique())

        st.subheader("🩺 Human-in-the-Loop Verification Queue")
        display_cols = [
            "Cluster_ID", "District", "HUD", "DDHS_Nodal_Officer",
            "Condition", "Incident", "Count", "Vulnerable_Group",
            "Reported_Temp_C", "IMD_Threshold_C", "Language", "Source", "URL"
        ]
        edited_df = st.data_editor(
            df[display_cols],
            use_container_width=True,
            column_config={"URL": st.column_config.LinkColumn("Source Article")},
            num_rows="dynamic"
        )

        csv = edited_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 Export Verified HRI Alert Report (CSV for IDSP / SNO-CC)",
            data=csv,
            file_name="tn_hri_sentinel_alerts.csv",
            mime="text/csv"
        )
    else:
        st.info("Enter your API key in the sidebar and click **Scan Live Tamil Nadu News** to fetch and extract active HRI reports.")

with tab2:
    st.subheader("Test Bilingual Extraction & TN District Mapper")
    sample_ta = "வேலூர்: வெயில் தாக்கம் காரணமாக 42 டிகிரி செல்சியஸ் வெப்பத்தில் வேலை செய்த கட்டடத் தொழிலாளி மயங்கி விழுந்து உயிரிழப்பு."
    sample_lang = st.radio("Article Language", ["ta", "en"], format_func=lambda x: "Tamil (தமிழ்)" if x == "ta" else "English")
    user_text = st.text_area("Paste News Headline & Summary", value=sample_ta if sample_lang == "ta" else "")

    if st.button("Extract & Map Event", disabled=not api_key):
        custom_input = [{
            "lang": sample_lang,
            "published": "Manual Test",
            "source": "Manual Input",
            "url": "https://example.com",
            "original_text": user_text
        }]
        with st.spinner("Processing..."):
            test_res = run_full_pipeline(api_key=api_key, base_url=base_url, model=model_name, custom_articles=custom_input)
        if test_res:
            st.success("Actionable TN Heat-Related Illness Event Detected:")
            st.json(test_res[0])
        else:
            st.warning("No actionable Tamil Nadu HRI event detected (filtered out as general info or non-TN location).")
