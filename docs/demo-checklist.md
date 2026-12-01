# Live demo checklist

## 30 minutes before
- [ ] Open `https://<backend>/api/health` until it answers (wakes the free Render service)
- [ ] Sign in once on the deployed frontend; keep that tab open
- [ ] Confirm the top bar shows **API · DB online** (and **AI: LLM online** if a Gemini key is set)
- [ ] Have a backup: `docs/screenshots/` and a local run (`README.md` quick start)
- [ ] Note one vehicle id that is free next week for the booking demo

## Demo order
1. **Sign in** (admin). Mention: JWT, bcrypt.
2. **Dashboard**: KPIs, revenue chart, recent bookings, service alerts. "All figures come from Supabase through the API."
3. **Double-booking guard**: Rentals → New rental → pick dates → choose a vehicle → confirm. Open New rental again with the same dates: the vehicle is no longer offered. Say "and even a direct API call returns 409" (optional: Swagger `/docs`).
4. **AI Rental Assistant**: type *"I need an SUV for five people for three days under ₹3,000 per day."* Show the vehicle cards and the booking draft; press Book, choose a customer, confirm.
5. **Smart Search**: click *"Show cars available for the next weekend"*; point at the parsed filters and dates.
6. **Recommendations**: show the score breakdown bars and the explanation.
7. **Payment and return**: Rentals → Pay (simulated) → Return with a late date → show the late fee → Invoice page.
8. **Dynamic Pricing**: show a suggestion, its reasoning and confidence; click Apply and show the confirmation (nothing changes automatically).
9. **Business Insights**: press *Generate AI Business Report*; scroll to the maintenance-risk indicators and the outlook; mention the honest labels.
10. **Architecture slide** to close.

## If something fails
| Problem | Do this |
|---|---|
| Backend slow on first click | It is waking up; wait 30 s, or switch to the local run |
| AI badge shows rule-based mode | Say so: "the system degrades gracefully when the AI provider is unreachable"; the features still return real results |
| A page shows an error panel | Click *Try again*; the rest of the app keeps working |
| Projector shows layout issues | Browser zoom 90% |

## Questions to be ready for
See `viva.md`.
