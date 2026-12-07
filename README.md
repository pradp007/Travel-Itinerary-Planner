# Travel Itinerary Planner (Generative AI Mini-Project 21)

## 1. Problem & Dataset Source
Travellers often struggle to build realistic day-wise schedules that respect attraction opening days, visit durations, and entry budgets. This app uses a synthetic 84-row dataset (`data/attractions.csv`) covering 6 Indian cities (Chennai, Bengaluru, Mumbai, Jaipur, Delhi, Kochi) with columns: `place_id`, `city`, `attraction`, `type`, `entry_fee`, `visit_hours`, and `open_days`.

## 2. AI Workflow & Prompts
1. **CSV Upload & Validation:** Streamlit validates all 7 required columns via Pandas.
2. **Deterministic Pandas Filtering:** Filters attractions by city, interests, budget, and open weekdays *before* calling the LLM.
3. **Groq JSON Generation:** Sends only filtered rows to Groq to generate a structured day-wise itinerary (`day`, `places`, `notes`) and trip summary.
4. **Python Rule Verification:** Validates that all IDs exist in the dataset, no place is scheduled on a closed day, and **no day exceeds 8.0 visit hours** (auto-regenerates if violated).
- Full prompt text is stored in `prompts/prompts.md`.

## 3. Model Used
- **Model:** `openai/gpt-oss-20b` via **Groq API**

## 4. Test Results Summary
- Executed 10 test cases covering normal multi-day trips, 1-day high-interest caps, zero-budget trips, closed-day exclusions, and invalid/empty CSV uploads. All 10 tests passed (documented in `test-log.md`).

## 5. Prompt Improvement & Re-test
- **What Changed:** Added explicit day-of-week mapping (`Day 1 is Mon...`) and a strict `open_days` exclusion rule in the prompt.
- **Outcome:** Eliminated Monday-closure validation retries on Delhi and Mumbai test cases.

## 6. Responsible AI Checks
- **No Hallucinations:** Python rejects any `place_id` not present in the filtered Pandas DataFrame.
- **Exact Math:** All daily hours and entry cost totals are calculated in Python/Pandas, never by the LLM.
- **Travel Disclaimer & Privacy:** Displays a warning that timings/fees must be verified before travel and collects zero personal user data.

## 7. Live App Link
## 7. Live App Link
- **Streamlit Cloud URL:** [Live Travel Itinerary Planner App]([https://streamlit.app](https://travel-itinerary-planner-8lvrngz2qg5ndftrpkfyyr.streamlit.app/))
