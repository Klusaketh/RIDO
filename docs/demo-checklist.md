# Live Demo Checklist

## 15 minutes before
- [ ] Open `https://<render-service>.onrender.com/api/health` to wake the free-tier API (it takes 30–60 s the first time). Expect `"database":"up"` and `"ai":{"mode":"ai"}`.
- [ ] Open the Vercel URL and log in once, so the session is ready.
- [ ] Have a second tab ready on the **AI Intelligence** page.
- [ ] Fallback: the backend and frontend run locally too (`docs/deployment.md` §5).
- [ ] Note one free vehicle and its dates for the double-booking demo (for example, Tata Punch tomorrow for 2 days).
- [ ] Zoom the browser to about 125% so the projector is readable.

## Demo order (about 3 minutes)
1. **Login**: point out the JWT; the browser never holds DB keys.
2. **Dashboard**: real totals, revenue chart, recent bookings, service-due alerts.
3. **Vehicles → Add vehicle**: add a car, which appears as Available.
4. **Customers → Register**: add a customer and open their rental history.
5. **Rentals → New booking**: pick the customer, dates and vehicle. Point out the live cost preview "₹1,900 × 3 days = ₹5,700". Confirm.
6. **Double booking**: book the same vehicle for overlapping dates and show the **409 "Vehicle already booked for these dates"** with the conflicting booking. *(Key moment: explain the row lock and the exclusion constraint.)*
7. **Payments**: record a UPI payment (labelled SIMULATED), then open the **invoice** and print preview.
8. **Return**: return the vehicle. The status flips back to Available, and a late fee is applied if late.
9. **Maintenance**: schedule a service. A booking in that window is now refused.
10. **AI Smart Search**: "Show available automatic cars under ₹3,000 for 5 people tomorrow". Show the parsed filters.
11. **AI Assistant**: "I need an SUV for five people for three days under ₹3,500". It recommends and explains. Then type "book the first one": it prepares a draft; press *Confirm booking*.
12. **AI Recommendations**: show the score bars (budget/seats/type…).
13. **AI Pricing**: show the suggested vs current price, %, confidence and reasoning; press *Apply* to show that a manager approves it.
14. **Generate AI Business Report**: read out one insight and one recommendation.
15. **Customer portal** (second browser or a private window): create an account → only free vehicles are listed → *Book* → it shows as *Reserved*. Switch to the admin window → Rentals → *Start* to hand over the keys → refresh the customer's *My bookings*, which now says *Ongoing*.
16. **Persistence**: refresh the page. Everything is still there because it's stored in Supabase.

## If something fails on stage
- AI shows "rule_based": say "the provider is unreachable, so it's using the deterministic fallback; it never breaks". Then carry on.
- API is slow: it's the Render cold start. Talk through the architecture slide for 30 s.
- Show the CLI as a backup: `python cli/rental_cli.py ai search "SUV for 5 people tomorrow"`.
