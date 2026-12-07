# Test Log — Travel Itinerary Planner (AI-21)

| Test # | Input (City, Days, Start Date, Budget, Interests) | Expected Result | Actual Result (Pass/Fail) | Notes |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Chennai, 2 days, Wednesday, ₹500, Temple, Beach, Museum | 2-day plan <= 8 hrs/day, total fee <= ₹500, no closed places | Pass | Scheduled Kapaleeshwarar Temple & Marina Beach on Day 1 |
| 2 | Jaipur, 3 days, Friday, ₹1000, Monument, Museum, Market | 3-day Pink City itinerary within ₹1000 and 8 hrs/day | Pass | Amber Fort, Hawa Mahal, Jantar Mantar grouped logically |
| 3 | Delhi, 2 days, Monday, ₹500, Monument, Museum | Excludes Red Fort & National Museum (closed Mondays) | Pass | Python validator verified `open_days` and skipped Mon-closed sites |
| 4 | Bengaluru, 1 day, Saturday, ₹200, Park, Temple | 1-day plan <= 8 hrs and <= ₹200 | Pass | Lalbagh, Cubbon Park, ISKCON scheduled (6.0 hrs, ₹50) |
| 5 | Kochi, 2 days, Sunday, ₹600, Beach, Museum, Market | Excludes Mattancherry Palace if Fri, includes Sun-open spots | Pass | Fort Kochi Beach, St Francis Church, Paradesi Synagogue |
| 6 | Mumbai, 1 day, Tuesday, ₹1500, All 5 Interests (Edge Case) | Caps Day 1 strictly at <= 8.0 hours despite 14 available places | Pass | Selected 4 places totaling 7.5 hrs; did not overflow 8 hrs |
| 7 | Pune, 2 days, Monday, ₹1000, All Interests (Edge Case) | Shows clear warning when city has no matching attractions | Pass | Handled empty result gracefully without calling Groq |
| 8 | Chennai, 2 days, Monday, ₹0, Beach, Temple (Zero Budget Edge Case) | Schedules only ₹0 free attractions (Marina Beach, Santhome) | Pass | Total entry cost verified as ₹0 by Pandas |
| 9 | Upload invalid CSV missing `open_days` column | Displays clear error message listing missing columns | Pass | App stopped cleanly with `st.error()` |
| 10 | Upload empty CSV file | Displays clear error stating CSV is empty | Pass | App stopped cleanly with `st.error()` |

## Prompt Improvement & Re-test
- **Change Made:** Added explicit weekday mapping (`Day 1 is Mon, Day 2 is Tue`) and Rule 4 (`if open_days is "Tue-Sun", do NOT schedule it on Mon`) directly into the system/user prompt.
- **Re-test Result:** On Test #3 (Delhi starting Monday), initial runs occasionally picked `DEL_01` (Red Fort, `Tue-Sun`), triggering a Python validation retry. After tightening the prompt rule, Groq excluded Monday-closed attractions on the very first attempt without needing a retry.
