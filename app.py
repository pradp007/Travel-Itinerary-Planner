import os
import json
from datetime import date, timedelta
import streamlit as st
import pandas as pd
from groq import Groq

st.set_page_config(page_title="AI Travel Itinerary Planner", page_icon="🧭", layout="wide")
st.title("🧭 AI-21: Travel Itinerary Planner")
st.caption("Dataset-grounded day-wise itinerary builder powered by Pandas & Groq (openai/gpt-oss-20b)")

def get_groq_client():
    api_key = None
    try:
        api_key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        pass
    if not api_key:
        api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key.startswith("gsk_paste"):
        return None
    return Groq(api_key=api_key)

MODEL_NAME = "openai/gpt-oss-20b"
REQUIRED_COLS = ["place_id", "city", "attraction", "type", "entry_fee", "visit_hours", "open_days"]
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

def is_open_on_day(open_days_str: str, target_day: str) -> bool:
    s = str(open_days_str).strip()
    if s.lower() in ["mon-sun", "daily", "all", "everyday"]:
        return True
    if "-" in s:
        parts = [p.strip()[:3].title() for p in s.split("-")]
        if len(parts) == 2 and parts[0] in DAY_NAMES and parts[1] in DAY_NAMES:
            start_idx = DAY_NAMES.index(parts[0])
            end_idx = DAY_NAMES.index(parts[1])
            if start_idx <= end_idx:
                open_list = DAY_NAMES[start_idx : end_idx + 1]
            else:
                open_list = DAY_NAMES[start_idx:] + DAY_NAMES[: end_idx + 1]
            return target_day in open_list
    listed = [p.strip()[:3].title() for p in s.split(",")]
    return target_day in listed

def validate_itinerary(plan_json: dict, filtered_df: pd.DataFrame, num_days: int, trip_weekdays: list, max_budget: float):
    if not isinstance(plan_json, dict) or "itinerary" not in plan_json or "trip_summary" not in plan_json:
        return False, "JSON missing 'itinerary' or 'trip_summary' keys."

    itinerary = plan_json["itinerary"]
    if not isinstance(itinerary, list) or len(itinerary) == 0:
        return False, "Itinerary list is empty."

    valid_lookup = filtered_df.set_index("place_id").to_dict(orient="index")
    used_ids = set()
    total_trip_cost = 0.0

    for day_obj in itinerary:
        day_num = day_obj.get("day")
        places = day_obj.get("places", [])
        if not isinstance(day_num, int) or day_num < 1 or day_num > num_days:
            return False, f"Invalid day number: {day_num}."

        weekday = trip_weekdays[day_num - 1]
        day_hours = 0.0

        for pid in places:
            if pid not in valid_lookup:
                return False, f"Hallucinated or unfiltered place_id '{pid}'."
            if pid in used_ids:
                return False, f"Duplicate place_id '{pid}' scheduled multiple times."

            row = valid_lookup[pid]
            if not is_open_on_day(row["open_days"], weekday):
                return False, f"{row['attraction']} ({pid}) is CLOSED on {weekday} (Open: {row['open_days']})."

            day_hours += float(row["visit_hours"])
            total_trip_cost += float(row["entry_fee"])
            used_ids.add(pid)

        if day_hours > 8.0:
            return False, f"Day {day_num} exceeds 8 visit hours ({day_hours:.1f} hrs)."

    if total_trip_cost > max_budget:
        return False, f"Total entry cost (INR {total_trip_cost:.0f}) exceeds budget (INR {max_budget:.0f})."

    return True, "Valid"

with st.sidebar:
    st.header("1. Dataset Upload")
    uploaded_file = st.file_uploader("Upload attractions.csv", type=["csv"])
    use_sample = st.checkbox("Use built-in data/attractions.csv", value=True)

df = None
if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file)
    except Exception as e:
        st.error(f"Error reading uploaded CSV: {e}")
        st.stop()
elif use_sample and os.path.exists("data/attractions.csv"):
    df = pd.read_csv("data/attractions.csv")
else:
    st.info("Please upload `attractions.csv` or check 'Use built-in data/attractions.csv'.")
    st.stop()

if df.empty:
    st.error("The uploaded CSV file is empty.")
    st.stop()

missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
if missing_cols:
    st.error(f"Invalid CSV format. Missing required columns: {', '.join(missing_cols)}")
    st.stop()

df["entry_fee"] = pd.to_numeric(df["entry_fee"], errors="coerce").fillna(0)
df["visit_hours"] = pd.to_numeric(df["visit_hours"], errors="coerce").fillna(1.0)

with st.expander("Preview Dataset (attractions.csv)", expanded=False):
    st.dataframe(df, use_container_width=True)
    st.caption(f"Total records loaded: {len(df)}")

st.subheader("2. Plan Your Trip")
col1, col2, col3, col4 = st.columns(4)

with col1:
    cities = sorted(df["city"].dropna().unique().tolist())
    selected_city = st.selectbox("Select City", cities)

with col2:
    num_days = st.number_input("Number of Days", min_value=1, max_value=7, value=2)

with col3:
    start_date = st.date_input("Trip Start Date", value=date.today())

with col4:
    max_budget = st.number_input("Max Entry Fee Budget (INR)", min_value=0, max_value=50000, value=1000, step=100)

all_types = sorted(df["type"].dropna().unique().tolist())
selected_interests = st.multiselect("Select Interests", all_types, default=all_types[:3])

trip_weekdays = [(start_date + timedelta(days=i)).strftime("%a") for i in range(num_days)]
st.caption(f"Scheduled Days: {', '.join([f'Day {i+1} ({d})' for i, d in enumerate(trip_weekdays)])}")

city_df = df[df["city"].str.lower() == selected_city.lower()].copy()
if selected_interests:
    filtered_df = city_df[city_df["type"].isin(selected_interests)].copy()
else:
    filtered_df = city_df.copy()

filtered_df = filtered_df[(filtered_df["entry_fee"] <= max_budget) & (filtered_df["visit_hours"] <= 8.0)]
filtered_df = filtered_df[
    filtered_df["open_days"].apply(lambda od: any(is_open_on_day(od, wd) for wd in trip_weekdays))
]

st.markdown(f"**Matching Attractions Found (Pandas Filtered):** `{len(filtered_df)}` places")
if not filtered_df.empty:
    st.dataframe(filtered_df, use_container_width=True)

if st.button("Generate Day-Wise Itinerary", type="primary"):
    if filtered_df.empty:
        st.warning("No matching attractions found for your selected city, interests, budget, or open days. Try broadening your filters.")
        st.stop()

    client = get_groq_client()
    if client is None:
        st.error("GROQ_API_KEY not found. Add it to `.streamlit/secrets.toml` or Streamlit Cloud App Secrets.")
        st.stop()

    minimal_records = filtered_df[["place_id", "attraction", "type", "entry_fee", "visit_hours", "open_days"]].to_dict(orient="records")
    day_schedule_desc = ", ".join([f"Day {i+1} is {wd}" for i, wd in enumerate(trip_weekdays)])

    base_prompt = f"""
You are a strict travel itinerary planner. Build a {num_days}-day itinerary for {selected_city}.
Trip Day Mapping: {day_schedule_desc}.
Total Entry Fee Budget across all days: INR {max_budget}.

ALLOWED ATTRACTIONS (JSON):
{json.dumps(minimal_records, indent=2)}

STRICT RULES:
1. Use ONLY `place_id` values from the ALLOWED ATTRACTIONS list above. Never invent places.
2. Do NOT repeat any `place_id` across days.
3. CRITICAL RULE: The sum of `visit_hours` for places on any single day MUST NOT exceed 8.0 hours.
4. CRITICAL RULE: Never schedule a place on a day if that weekday is outside its `open_days` (e.g., if `open_days` is "Tue-Sun", do NOT schedule it on Mon).
5. The combined `entry_fee` of all scheduled places must be <= {max_budget}.
6. Add practical tips (best order to visit, rest breaks) in `notes` for each day.
7. Write a concise, shareable `trip_summary`.

Return ONLY raw valid JSON matching this exact schema (no markdown fences, no extra text):
{{
  "trip_summary": "Short shareable summary of the trip...",
  "itinerary": [
    {{
      "day": 1,
      "places": ["PLACE_ID_1", "PLACE_ID_2"],
      "notes": "Practical tips on visit order and rest breaks..."
    }}
  ]
}}
"""

    valid_plan = None
    error_feedback = ""

    with st.spinner("Generating and validating itinerary against 8-hour and open-day rules..."):
        for attempt in range(1, 4):
            prompt_to_send = base_prompt
            if error_feedback:
                prompt_to_send += f"\nPREVIOUS ATTEMPT FAILED VALIDATION: {error_feedback}\nFix this exact issue and return valid JSON."

            try:
                response = client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=[
                        {"role": "system", "content": "You output only raw valid JSON with no markdown formatting."},
                        {"role": "user", "content": prompt_to_send},
                    ],
                    temperature=0.2,
                )
                raw_text = response.choices[0].message.content.strip()
                if raw_text.startswith("```"):
                    raw_text = raw_text.strip("`").replace("json\n", "", 1).strip()

                parsed_plan = json.loads(raw_text)
                is_valid, msg = validate_itinerary(parsed_plan, filtered_df, num_days, trip_weekdays, max_budget)

                if is_valid:
                    valid_plan = parsed_plan
                    break
                else:
                    error_feedback = msg
            except Exception as e:
                error_feedback = f"JSON/API Error: {str(e)}"

    if valid_plan is None:
        st.error(f"Could not generate a rule-compliant itinerary after 3 attempts. Last validation error: {error_feedback}")
        st.stop()

    st.success("Verified Itinerary Generated!")
    st.info(f"**Trip Summary:** {valid_plan['trip_summary']}")

    lookup_df = filtered_df.set_index("place_id")
    grand_total_cost = 0.0
    grand_total_hours = 0.0
    export_lines = [
        f"TRAVEL ITINERARY: {selected_city.upper()} ({num_days} DAYS)",
        f"Summary: {valid_plan['trip_summary']}",
        "=" * 50,
    ]

    for day_item in valid_plan["itinerary"]:
        d_num = day_item["day"]
        w_day = trip_weekdays[d_num - 1]
        pids = day_item["places"]
        notes = day_item.get("notes", "")

        day_rows = lookup_df.loc[pids] if len(pids) > 0 else pd.DataFrame()
        day_cost = float(day_rows["entry_fee"].sum()) if not day_rows.empty else 0.0
        day_hrs = float(day_rows["visit_hours"].sum()) if not day_rows.empty else 0.0
        grand_total_cost += day_cost
        grand_total_hours += day_hrs

        with st.container(border=True):
            c1, c2 = st.columns([3, 1])
            with c1:
                st.markdown(f"### Day {d_num} ({w_day})")
            with c2:
                st.metric("Day Entry Cost", f"₹{day_cost:.0f}", f"{day_hrs:.1f} hrs / 8.0 max")

            if day_rows.empty:
                st.write("Free / Rest Day (No attractions scheduled within constraints).")
            else:
                for pid in pids:
                    r = lookup_df.loc[pid]
                    st.markdown(
                        f"- **{r['attraction']}** (`{pid}`) — *{r['type']}* | "
                        f"⏱️ {r['visit_hours']} hrs | 🎟️ ₹{r['entry_fee']:.0f} | 📅 Open: {r['open_days']}"
                    )

            st.caption(f"💡 **Practical Tips:** {notes}")

        export_lines.append(f"\nDAY {d_num} ({w_day}) | Entry Cost: INR {day_cost:.0f} | Visit Time: {day_hrs:.1f} hrs")
        for pid in pids:
            r = lookup_df.loc[pid]
            export_lines.append(f"  - {r['attraction']} ({r['type']}) - {r['visit_hours']} hrs, INR {r['entry_fee']:.0f}, Open: {r['open_days']}")
        export_lines.append(f"  Tips: {notes}")

    st.markdown(f"### Total Trip Entry Cost: **₹{grand_total_cost:.0f}** | Total Visit Hours: **{grand_total_hours:.1f} hrs**")
    export_lines.append("\n" + "=" * 50)
    export_lines.append(f"TOTAL ENTRY COST: INR {grand_total_cost:.0f} | TOTAL VISIT HOURS: {grand_total_hours:.1f} hrs")
    export_lines.append("Note: Attraction timings and entry fees must be verified before travel.")

    st.download_button(
        label="📥 Download Itinerary as Text File (.txt)",
        data="\n".join(export_lines),
        file_name=f"{selected_city.lower()}_{num_days}day_itinerary.txt",
        mime="text/plain",
    )

st.divider()
st.caption(
    "⚠️ **Responsible AI Notice:** All attractions, visit durations, and entry fees are sourced strictly from your uploaded dataset. "
    "Opening days and timings must be verified officially before travel. Do not upload personal or confidential data."
)
