# pipeline.py
import json
import re
import urllib.parse
import feedparser
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from openai import OpenAI
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from tn_sapcchh_data import map_tn_location

# Bilingual Tamil & English HRI search queries (Section 3.1 Keyword Expansion)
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
- "Heat Stroke": High body temp >=39C, unconsciousness, fainting in sun, sunstroke, suspected heat death.
- "Heat Exhaustion": Heavy sweating, dizziness, weakness, nausea, vomiting from heat.
- "Heat Cramps": Painful muscle spasms in legs/abdomen after exertion in heat.
- "Dehydration": Severe fluid/electrolyte loss requiring ORS or IV fluids.
- "Heat Rash": Skin blisters/prickly heat clusters.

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
    if not raw_html:
        return ""
    return BeautifulSoup(raw_html, "html.parser").get_text(" ", strip=True)

def ingest_tn_hri_news(max_per_query: int = 8) -> list[dict]:
    """Stage 1: Ingests Tamil & English news title + description tags via Google News RSS."""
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

            title = clean_html(entry.get("title", ""))
            desc = clean_html(entry.get("summary", ""))
            raw_text = f"{title}. {desc}".strip()

            articles.append({
                "lang": lang,
                "published": entry.get("published", ""),
                "source": entry.get("source", {}).get("title", "News Portal"),
                "url": entry.link,
                "original_text": raw_text,
            })
    return articles

def translate_to_english(text: str, lang: str) -> str:
    """Stage 2: Translates Tamil text to English prior to LLM extraction."""
    if lang == "en":
        return text
    try:
        return GoogleTranslator(source="ta", target="en").translate(text[:4500])
    except Exception:
        return text

def extract_hri_events(english_text: str, client: OpenAI, model: str = "gpt-4o-mini") -> list[dict]:
    """Stage 3: Few-shot LLM structured HRI event extraction."""
    try:
        response = client.chat.completions.create(
            model=model,
            temperature=0.0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": "Example 1: Vellore: 62-year-old daily wage worker collapses and dies of suspected sunstroke as mercury hits 42C.\nOutput: "
                    + json.dumps({
                        "events": [{
                            "Condition": "Heat Stroke",
                            "Location": "Vellore",
                            "Incident": "death",
                            "Incident_Type": "new",
                            "Count": 1,
                            "Vulnerable_Group": "Outdoor Worker",
                            "Reported_Temp_C": 42.0
                        }]
                    })
                },
                {
                    "role": "user",
                    "content": "Example 2: IMD forecasts heatwave in Tamil Nadu for next 3 days; health dept advises drinking ORS.\nOutput: "
                    + json.dumps({"events": []})
                },
                {"role": "user", "content": f"Extract HRI events from this article:\n{english_text}"},
            ],
        )
        parsed = json.loads(response.choices[0].message.content)
        return parsed.get("events", [])
    except Exception as e:
        return []

def cluster_events_dfs(events: list[dict], sim_threshold: float = 0.45) -> list[dict]:
    """Stage 4: Cosine similarity + DFS graph clustering to deduplicate multi-outlet reports."""
    n = len(events)
    if n == 0:
        return []
    if n == 1:
        events[0]["Cluster_ID"] = 1
        return events

    corpus = [f"{e['Condition']} {e['District']} {e['Incident']} {e['English_Text']}" for e in events]
    tfidf = TfidfVectorizer(stop_words="english").fit_transform(corpus)
    sim_matrix = cosine_similarity(tfidf)

    # Build adjacency matrix enforcing same District, Condition, and Incident type
    adj = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            same_district = events[i]["District"] == events[j]["District"]
            same_condition = events[i]["Condition"] == events[j]["Condition"]
            same_incident = events[i]["Incident"] == events[j]["Incident"]
            if same_district and same_condition and same_incident and sim_matrix[i][j] >= sim_threshold:
                adj[i][j] = adj[j][i] = 1

    visited = [False] * n
    cluster_id = 0

    def dfs(node: int, cid: int):
        visited[node] = True
        events[node]["Cluster_ID"] = cid
        for neighbor in range(n):
            if adj[node][neighbor] == 1 and not visited[neighbor]:
                dfs(neighbor, cid)

    for i in range(n):
        if not visited[i]:
            cluster_id += 1
            dfs(i, cluster_id)

    return events

def run_full_pipeline(api_key: str, base_url: str = None, model: str = "gpt-4o-mini", custom_articles: list[dict] = None) -> list[dict]:
    """Runs End-to-End Ingestion -> Translation -> Extraction -> TN Mapping -> DFS Clustering."""
    client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)
    articles = custom_articles if custom_articles is not None else ingest_tn_hri_news()

    extracted_records = []
    for art in articles:
        eng_text = translate_to_english(art["original_text"], art["lang"])
        events = extract_hri_events(eng_text, client=client, model=model)

        for ev in events:
            tn_geo = map_tn_location(ev.get("Location", ""))
            if not tn_geo.get("matched"):
                continue  # Discard non-Tamil Nadu events (Section 3.4)

            extracted_records.append({
                "District": tn_geo["district"],
                "HUD": tn_geo["hud"],
                "DDHS_Nodal_Officer": tn_geo["ddhs_officer"],
                "Priority_District": tn_geo["is_priority_district"],
                "Geo_Zone": tn_geo["geo_zone"],
                "IMD_Threshold_C": tn_geo["imd_heatwave_threshold_c"],
                "Condition": ev.get("Condition", "Heat Stroke"),
                "Incident": ev.get("Incident", "case"),
                "Incident_Type": ev.get("Incident_Type", "new"),
                "Count": ev.get("Count") or 1,
                "Vulnerable_Group": ev.get("Vulnerable_Group", "General"),
                "Reported_Temp_C": ev.get("Reported_Temp_C"),
                "Language": "Tamil" if art["lang"] == "ta" else "English",
                "Source": art["source"],
                "URL": art["url"],
                "English_Text": eng_text,
                "Original_Text": art["original_text"],
            })

    return cluster_events_dfs(extracted_records)
