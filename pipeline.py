# pipeline.py
import os
import json
import urllib.parse
from datetime import datetime, timezone, timedelta
import feedparser
import pandas as pd
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from openai import OpenAI
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from tn_sapcchh_data import map_tn_location
from weather_service import fetch_all_tn_districts_weather, compute_sapcchh_alert_tier

IST = timezone(timedelta(hours=5, minutes=30))

HRI_QUERIES = [
    ("en", '"heat stroke" OR "sunstroke" OR "heatwave" "Tamil Nadu"'),
    ("en", '"heat exhaustion" OR "dehydration" hospital "Tamil Nadu"'),
    ("ta", '"வெப்ப அலை" OR "சூரிய தாக்கம்" தமிழ்நாடு'),
    ("ta", '"வெயில் தாக்கம்" OR "நீர்ச்சத்து குறைபாடு" மருத்துவமனை'),
]

SYSTEM_PROMPT = """You are a public health event extractor for Tamil Nadu's Heat-Related Illness (HRI) surveillance system (NCDC / TN SAPCCHH).
Analyze the English news headline and summary. Extract ONLY actionable human health events caused by extreme heat occurring in Tamil Nadu, India.

STRICT EXCLUSION RULES:
- Ignore general weather forecasts, temperature records without human illness/death, school holiday notices, or general summer health tips.
- Ignore events outside Tamil Nadu.
- If no actionable HRI case or death occurred in Tamil Nadu, return {"events": []}.

CLINICAL CATEGORIES (TN SAPCCHH Annexure 7):
"Heat Stroke", "Heat Exhaustion", "Heat Cramps", "Dehydration", "Heat Rash"

VULNERABLE GROUPS (TN SAPCCHH Chapter 7):
"Outdoor Worker", "Construction/MNREGS", "Elderly", "Child", "Pregnant Woman", "Traffic Police", "General"

Return valid JSON matching this exact schema:
{
  "events": [
    {
      "Condition": "Heat Stroke | Heat Exhaustion | Heat Cramps | Dehydration | Heat Rash",
      "Location": "Most specific TN city, taluk, or district mentioned",
      "Incident": "case | death",
      "Incident_Type": "new | total",
      "Count": 1,
      "Vulnerable_Group": "One of the listed groups",
      "Reported_Temp_C": null
    }
  ]
}
"""

def clean_html(raw_html: str) -> str:
    return BeautifulSoup(raw_html or "", "html.parser").get_text(" ", strip=True)

def ingest_tn_hri_news(max_per_query: int = 8) -> list[dict]:
    seen_urls = set()
    articles = []
    for lang, query in HRI_QUERIES:
        encoded_q = urllib.parse.quote(query)
        hl = "ta-IN" if lang == "ta" else "en-IN"
        rss_url = f"https://google.com{encoded_q}&hl={hl}&gl=IN&ceid=IN:{lang}"
        feed = feedparser.parse(rss_url)

        for entry in feed.entries[:max_per_query]:
            if entry.link in seen_urls:
                continue
            seen_urls.add(entry.link)
            raw_text = f"{clean_html(entry.get('title', ''))}. {clean_html(entry.get('summary', ''))}".strip()
            articles.append({
                "lang": lang,
                "published": entry.get("published", ""),
                "source": entry.get("source", {}).get("title", "News Portal"),
                "url": entry.link,
                "original_text": raw_text,
            })
    return articles

def translate_to_english(text: str, lang: str) -> str:
    if lang == "en":
        return text
    try:
        return GoogleTranslator(source="ta", target="en").translate(text[:4500])
    except Exception:
        return text

def extract_hri_events(english_text: str, client: OpenAI, model: str) -> list[dict]:
    try:
        response = client.chat.completions.create(
            model=model,
            temperature=0.0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Extract HRI events from this article:\n{english_text}"},
            ],
        )
        return json.loads(response.choices[0].message.content).get("events", [])
    except Exception:
        return []

def cluster_events_dfs(events: list[dict], sim_threshold: float = 0.45) -> list[dict]:
    n = len(events)
    if n == 0:
        return []
    if n == 1:
        events[0]["Cluster_ID"] = 1
        return events

    corpus = [f"{e['Condition']} {e['District']} {e['Incident']} {e['English_Text']}" for e in events]
    sim_matrix = cosine_similarity(TfidfVectorizer(stop_words="english").fit_transform(corpus))

    adj = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            if (
                events[i]["District"] == events[j]["District"]
                and events[i]["Condition"] == events[j]["Condition"]
                and events[i]["Incident"] == events[j]["Incident"]
                and sim_matrix[i][j] >= sim_threshold
            ):
                adj[i][j] = adj[j][i] = 1

    visited = [False] * n
    cluster_id = 0

    def dfs(node: int, cid: int):
        visited[node] = True
        events[node]["Cluster_ID"] = cid
        for nxt in range(n):
            if adj[node][nxt] == 1 and not visited[nxt]:
                dfs(nxt, cid)

    for i in range(n):
        if not visited[i]:
            cluster_id += 1
            dfs(i, cluster_id)
    return events

def run_full_pipeline(
    api_key: str,
    base_url: str = None,
    model: str = "gpt-4o-mini",
    custom_articles: list[dict] = None,
    weather_map: dict = None
) -> tuple[list[dict], dict]:
    client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)
    weather_data = weather_map if weather_map is not None else fetch_all_tn_districts_weather()
    articles = custom_articles if custom_articles is not None else ingest_tn_hri_news()
    scan_timestamp = datetime.now(IST).strftime("%Y-%m-%d %H:%M IST")

    extracted_records = []
    for art in articles:
        eng_text = translate_to_english(art["original_text"], art["lang"])
        events = extract_hri_events(eng_text, client=client, model=model)

        for ev in events:
            tn_geo = map_tn_location(ev.get("Location", ""))
            if not tn_geo.get("matched"):
                continue

            dist = tn_geo["district"]
            w_info = weather_data.get(dist, {})
            today_temp = w_info.get("today_max_c")
            yest_temp = w_info.get("yesterday_max_c")
            thresh = tn_geo["imd_heatwave_threshold_c"]

            # Escalate alert tier to at least Yellow when an active HRI media event is found
            if today_temp is not None:
                alert_tier, _ = compute_sapcchh_alert_tier(today_temp, yest_temp or today_temp, thresh, has_media_hri=True)
            else:
                alert_tier = "Yellow"

            extracted_records.append({
                "Scan_Timestamp_IST": scan_timestamp,
                "District": dist,
                "HUD": tn_geo["hud"],
                "DDHS_Nodal_Officer": tn_geo["ddhs_officer"],
                "Priority_District": tn_geo["is_priority_district"],
                "Live_Max_Temp_C": today_temp,
                "IMD_Threshold_C": thresh,
                "SAPCCHH_Alert_Tier": alert_tier,
                "Condition": ev.get("Condition", "Heat Stroke"),
                "Incident": ev.get("Incident", "case"),
                "Count": ev.get("Count") or 1,
                "Vulnerable_Group": ev.get("Vulnerable_Group", "General"),
                "Reported_Temp_C": ev.get("Reported_Temp_C"),
                "Language": "Tamil" if art["lang"] == "ta" else "English",
                "Source": art["source"],
                "URL": art["url"],
                "English_Text": eng_text,
            })

    clustered = cluster_events_dfs(extracted_records)
    return clustered, weather_data

# CLI Entrypoint for GitHub Actions Automated Cron Job
if __name__ == "__main__":
    api_key = os.environ.get("LLM_API_KEY", "")
    base_url = os.environ.get("LLM_BASE_URL") or None
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")

    if not api_key:
        raise ValueError("LLM_API_KEY environment variable is required for scheduled runs.")

    alerts, _ = run_full_pipeline(api_key=api_key, base_url=base_url, model=model)
    os.makedirs("data", exist_ok=True)
    log_path = "data/alerts_log.csv"

    if alerts:
        new_df = pd.DataFrame(alerts)
        if os.path.exists(log_path):
            old_df = pd.read_csv(log_path)
            combined = pd.concat([old_df, new_df], ignore_index=True).drop_duplicates(subset=["URL", "District", "Condition"])
        else:
            combined = new_df
        combined.to_csv(log_path, index=False)
        print(f"Logged {len(alerts)} HRI alerts to {log_path}.")
    else:
        print("No new Tamil Nadu HRI alerts detected during scheduled scan.")
