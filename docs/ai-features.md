# AI Features: How Each One Works

**Principle:** deterministic code does the calculations and touches the data. The LLM (Google Gemini) only does language work: understanding a request, explaining results, writing narrative. Every LLM output is validated with a Pydantic schema before it's used. When the key is missing or the provider fails, each feature falls back to a rule-based path and returns `"mode": "rule_based"`, so the UI never breaks. **None of these features is a trained machine-learning model**, and we say so.

| # | Endpoint | Deterministic part | LLM part | Fallback |
|---|---|---|---|---|
| 1 | `POST /api/ai/chat` | 4 whitelisted tools (`search_vehicles`, `check_availability`, `estimate_cost`, `create_booking_draft`); each one is a service call with Pydantic-validated arguments | Gemini **function calling**: understands the request, picks tools, writes the reply | Regex parser + recommendation scorer + templated reply |
| 2 | `POST /api/ai/recommendations` | Score out of 100: budget 30, seats 20, type 20, transmission 10, customer history 10, value for money 10. Only vehicles free for the dates and with enough seats are considered | Writes a 1–2 sentence explanation per vehicle from the computed facts | Templated explanation from the score breakdown |
| 3 | `POST /api/ai/search` | Validated `SearchFilters` → the normal repository availability query. Relative dates ("tomorrow", "next weekend") are resolved on the **server** | Converts the sentence into JSON matching the `SearchFilters` schema (`response_json_schema`) | Regex parser (prices, types, seats, transmission, fuel, brand, dates, duration) |
| 4 | `POST /api/ai/pricing` | Adjustments from 30/90-day utilisation, category average utilisation, category demand trend, price vs category median, forward bookings. Capped at **±20%**. Confidence comes from the booking count | Plain-English reasoning per vehicle | Joined factor reasons |
| 5 | `GET /api/ai/business-insights` | SQL aggregates: revenue trend, quarter-on-quarter change, utilisation, under-used vehicles, top customers, maintenance %, outstanding dues, cancellation rate | Structured report `{summary, insights[], recommendations[]}` validated by Pydantic | Threshold rules over the same metrics |

## Safety and guardrails
- **No SQL from the LLM.** Tools are Python functions with fixed, parameterised queries. The model can only choose among 4 tools.
- **No writes from the LLM.** `create_booking_draft` writes nothing. A human presses *Confirm booking*, which calls the normal `POST /api/rentals`. That call goes through the same lock, overlap check and exclusion constraint as any booking.
- **No automatic price changes.** Applying a suggestion needs `POST /api/vehicles/{id}/rate` with `confirm: true`.
- **API key is backend-only.** It's read from an environment variable inside `llm_client.py`. The browser never sees it.
- **Minimal data to the LLM.** Insights send aggregates only. Customer names appear only for the top 5 by spend, with no licence, phone or email.
- **Rate limited**: 30 requests per minute per IP on `/api/ai/*`, plus a 12-second timeout on every LLM call. One quick retry is made for temporary errors. After an outage or a used-up quota the app uses the rules at once for 30 seconds instead of making people wait.
- **The LLM doesn't do date arithmetic.** For "3 days from tomorrow" it passes `days: 3`, and the server calculates the return date and the price.

## Honest limitations
- Pricing and insights are rule-based analytics plus LLM narrative. They are not predictive ML models.
- With little history, pricing confidence is "low", and the UI shows that.
- The LLM's wording varies between runs. The numbers don't, because the LLM never computes them.
