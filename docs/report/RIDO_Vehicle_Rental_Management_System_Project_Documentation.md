---
title: "RIDO – Vehicle Rental Management System"
subtitle: "Project Documentation"
students: "[Student Name 1] ([Roll No.]) · [Student Name 2] ([Roll No.]) · [Student Name 3] ([Roll No.])"
department: "Department of [Computer Science and Engineering]"
institution: "[College Name], [University Name]"
guide: "Mr. Karunakar Eede"
year: "Academic Year 2026–2027"
---

# 1. Project Title

Table: Project details

| Item | Details |
|---|---|
| Project name | RIDO – Vehicle Rental Management System |
| Project type | B.Tech project (web application) |
| Students | [Student Name 1] ([Roll No.]), [Student Name 2] ([Roll No.]), [Student Name 3] ([Roll No.]) |
| Department | [Department of Computer Science and Engineering] |
| College / University | [College Name], [University Name] |
| Guide / Mentor | Mr. Karunakar Eede |
| Academic year | 2026–2027 |
| Source code | github.com/Klusaketh/RIDO |

# 2. Abstract

RIDO is a web-based Vehicle Rental Management System for small and medium rental businesses. It gives the rental office one place to manage its vehicles, customers, bookings, returns, payments and vehicle maintenance, and it turns the stored records into a dashboard and reports.

Many rental businesses still depend on paper registers, phone calls and spreadsheets. This works while the fleet is small, but as the number of vehicles and customers grows it leads to familiar problems: the same vehicle is promised to two customers, bills are calculated by hand and sometimes wrongly, servicing dates are forgotten, and the owner has no easy way to see which vehicles actually earn money.

RIDO addresses these problems directly. A booking can only be saved if the vehicle is genuinely free for the chosen dates, and this rule is enforced both by the application and by the database itself. Rental cost and late fees are calculated by the system. Maintenance records are linked to each vehicle, and vehicles that are due for service are highlighted on the dashboard. Payments (Cash, Card or UPI) are recorded against each rental and an invoice can be printed at any time. In this version payments are simulated records; no real money is transferred.

The project follows a three-tier architecture. The presentation tier is a React web application, the business logic tier is a FastAPI backend written in Python, and the data tier is a PostgreSQL database designed for Supabase. The browser never talks to the database directly.

RIDO also includes five AI-assisted features: a conversational Rental Assistant, Smart Search using normal sentences, Vehicle Recommendations with a match score out of 100, Dynamic Pricing suggestions, and an AI Business Insights report. The numbers behind these features (availability, scores, price changes and business figures) are always calculated from real data by clear, rule-based logic. The Google Gemini language model is used only for understanding sentences and writing explanations, and only when an API key is configured. When no key is available, every AI feature still works in a clearly labelled rule-based mode. In the current version the Gemini path is implemented but has not yet been tested with a real API key.

The expected benefits are fewer booking mistakes, accurate billing, better maintenance discipline and quicker, better-informed business decisions.

# 3. Introduction

## 3.1 Background of the Domain

Vehicle rental is part of everyday urban mobility, tourism and business travel. A rental business owns a fleet of cars, bikes or scooters and hires them out for a number of days at a daily rate. Each rental involves a customer, a vehicle, a start date, a return date, a payment and, sooner or later, a service or repair.

For a small business this information is often kept in a register, a few spreadsheets and the owner's memory. As the fleet grows, keeping these records consistent becomes difficult. A rental business needs to know at any moment which vehicles are free, who has which vehicle, how much each customer owes and which vehicles need servicing.

## 3.2 Importance of Digital Rental Management

A digital system keeps all of this information in one place and applies the same rules every time. It can check availability instantly, calculate the bill without arithmetic mistakes, keep a full history of every customer and vehicle, and produce reports that would take hours to prepare by hand. Because the data is stored centrally, any authorised staff member sees the same, up-to-date picture.

## 3.3 Motivation

The motivation for RIDO came from the problems described in our original project proposal: double bookings, billing errors, lost maintenance records and the lack of business insight. We wanted to build a system that solves these problems properly, not only on the screen but also at the database level, and that is simple enough for a rental office to use without training.

We also wanted to explore how AI can make such a system easier to use, while being honest about what the AI does. For this reason we designed the AI features so that the important numbers come from transparent calculations, and the language model only helps with understanding and explaining.

## 3.4 Objectives

The main objectives of the project are:

1. **Vehicle management:** maintain vehicle records, rates, availability and service history.
2. **Customer management:** store customer details securely and keep their rental history.
3. **Rental and return processing:** create bookings, prevent double bookings, process returns and calculate costs and late fees automatically.
4. **Payment and billing:** record payments against rentals and generate invoices.
5. **Maintenance tracking:** record servicing and repairs, track their cost and block bookings during planned maintenance.
6. **Reporting:** show revenue, most-rented vehicles, top customers and maintenance spending.
7. **AI assistance:** help the admin find, recommend and price vehicles and understand business performance.
8. **Sound architecture:** build the system as a genuine three-tier application that is secure and easy to extend.

# 4. Problem Definition

Traditional vehicle rental businesses commonly face the following problems.

- **Manual record management.** Bookings, customer details and payments are written in registers or separate spreadsheets. Records are easily lost, duplicated or left incomplete, and finding a customer's history takes time.
- **Double bookings.** Without a single, real-time view of the calendar, the same vehicle can be promised to two customers for overlapping dates. This is the most damaging problem because it directly disappoints customers.
- **Difficulty tracking availability.** Staff must check several sources to know whether a vehicle is free, rented, reserved or in the workshop.
- **Billing mistakes.** Rental days, late returns and part payments are calculated by hand, which leads to wrong bills and lost revenue.
- **Poor maintenance tracking.** Service dates and repair costs are not recorded consistently, so services are missed and a vehicle may even be booked while it is in the workshop.
- **No view of business performance.** Owners cannot easily see revenue trends, which vehicles are popular, which are rarely used, or how much maintenance is costing them.

**How RIDO addresses these problems.** RIDO stores all records in one database and makes the admin interface the single place where work is done. Availability is calculated from actual bookings and maintenance records, and the database refuses any overlapping booking. Costs and late fees are calculated by the backend. Maintenance records are linked to vehicles and planned maintenance blocks bookings. The dashboard, reports and AI insights turn the stored data into information the owner can act on.

# 5. Scope of the Project

## 5.1 In Scope (implemented in the current version)

- **Admin login and authentication** with a hashed password and a login token.
- **Vehicle management:** add, edit and delete vehicles, change rental rates, see current status and service dates.
- **Customer management:** register, edit and delete customers, view each customer's rental history.
- **Rental and return management:** create bookings, cancel bookings, process returns, calculate rental cost and late fees, record damage on return.
- **Payment recording and invoices:** record Cash, Card or UPI payments (simulated), prevent overpayment, view and print invoices.
- **Maintenance management:** record services and repairs with dates and costs, mark work as completed, see service alerts.
- **Reports and analytics:** dashboard figures, revenue and booking trends, most-rented vehicles, top customers, maintenance costs and CSV export.
- **AI-powered assistance:** five AI features (Rental Assistant, Smart Search, Recommendations, Dynamic Pricing, Business Insights) with a rule-based fallback.
- **Command-line client:** a small CLI that uses the same API, kept from the original proposal.

## 5.2 Out of Scope / Future Enhancements

The following are **not** part of the current version. They are listed only as possible future work.

- Separate customer login and registration.
- A customer self-service booking portal.
- Real payment gateway integration (card, UPI or wallet).
- GPS and live vehicle tracking.
- Multi-branch rental management.
- A mobile application.

The current version has **one login role: Admin**. Customers are records maintained by the admin; they do not sign in to RIDO.

# 6. System Requirements

## 6.1 Functional Requirements

All functions below are used by the Admin.

### 6.1.1 Login

- The admin signs in with an email address and password.
- The password is checked against a securely hashed copy stored in the database.
- After a successful sign-in the system issues a login token that is valid for eight hours.
- Every page and every data request requires this token; without it the admin is sent back to the sign-in page.
- Repeated sign-in attempts are rate-limited.

### 6.1.2 Dashboard

- Shows total vehicles, vehicles available now, active rentals, total customers, total revenue collected and the amount still outstanding.
- Shows a revenue trend chart for the last 12 months and a chart of rentals by vehicle type.
- Lists the most recent bookings.
- Shows maintenance alerts for vehicles whose service is overdue or due within 14 days.
- Contains a "Generate AI Business Report" button that produces a short AI summary.

### 6.1.3 Vehicles

- Add, update and delete vehicles (registration number, brand, model, type, daily rate, transmission, seats, fuel, service dates).
- Update rental prices, either by editing the vehicle or by accepting a Dynamic Pricing suggestion.
- Search by brand, model or registration number and filter by type and status.
- See each vehicle's current status (Available, Rented or Under Maintenance), its maintenance history and its recent rentals.
- Availability for specific dates is checked automatically while booking. A vehicle that has rental history cannot be deleted, so that past records are never lost.

### 6.1.4 Customers

- Register customers with name, email, phone, driver's licence number and address.
- Edit and delete customer records (customers with rental history cannot be deleted).
- Search customers by name, email or phone.
- View a customer's complete rental history with amounts billed and paid.
- Email address and driver's licence number must be unique.

### 6.1.5 Rentals

- **Create bookings:** choose a customer and the rental and return dates. The system then lists only vehicles that are free for the whole period, shows the cost calculated by the server, and saves the booking.
- **Vehicle handover:** there is no separate handover button. A booking is saved as *reserved* if it starts in the future and becomes *ongoing* automatically when its start date arrives (or immediately if it starts today). The vehicle then shows as Rented.
- **Vehicle return:** the admin enters the actual return date. The rental is marked *completed* and the vehicle becomes available again.
- **Late fee calculation:** if the vehicle comes back after the agreed return date, a late fee of one day's rate for each extra day is added automatically.
- **Damage on return:** the admin can tick "Report damage" and add notes. The rental is marked as damaged and a maintenance record is created for the vehicle. **A separate damage charge is not calculated automatically in this version**; the repair cost is entered on the maintenance record.
- **Booking cancellation:** a reserved or ongoing rental can be cancelled, which frees the vehicle's dates.
- **Cost rule:** number of days = return date minus rental date (minimum one day); total = daily rate × days.

### 6.1.6 Payments

- Record payments against a rental using Cash, Card or UPI.
- Partial payments are allowed; the system shows the remaining balance.
- A payment larger than the outstanding balance, or a payment on a cancelled rental, is rejected.
- View payment history with filtering by method.
- Open the invoice for any rental from the Rentals page or Payments page, and print it or save it as PDF from the browser.
- **Payment recording is simulated.** No real card, UPI or bank transaction takes place. Each payment receives a reference that starts with "SIM-" to make this clear.

### 6.1.7 Maintenance

- Record servicing, repairs and damage work with date, description, cost, type and status (scheduled, in progress, completed).
- Mark scheduled or in-progress work as completed.
- Completed services and repairs update the vehicle's last service date, and the next service is set 90 days later.
- Track maintenance expenses month by month (shown in Reports).
- **Block bookings during maintenance:** a vehicle cannot be booked for dates that include scheduled or in-progress maintenance, and a vehicle whose repair is currently in progress cannot be booked for a period starting today.
- See a list of vehicles that require service.

### 6.1.8 Reports

- Revenue and bookings for the last 12 months.
- Most-rented vehicles with their revenue.
- Top customers by amount billed.
- Monthly maintenance costs.
- Export of all rentals as a CSV file.

### 6.1.9 Settings

- Shows the signed-in admin account and a sign-out button.
- Light and dark appearance.
- System information: whether the backend and database are reachable, whether an AI provider key is configured, and the API address being used.

## 6.2 Non-Functional Requirements

- **Security.** Passwords are stored as bcrypt hashes. All data requests need a valid login token. Every input is validated on the server. Only approved website addresses may call the API (CORS). Database credentials and AI keys exist only on the server. In production the backend refuses to start with a weak secret key or the demo password.
- **Reliability.** Each request runs inside a database transaction, so a failed operation leaves no half-saved data. If the AI provider is unavailable, the AI features fall back to rule-based mode instead of failing. A problem on one page shows an error message without stopping the rest of the application.
- **Usability.** The interface uses a clean sidebar layout, clear forms with error messages, loading indicators, empty-state messages and confirmations before deleting. It works on desktop and mobile screens.
- **Performance.** Database indexes support the common searches. Lists and reports are produced by single SQL queries. During local testing the AI features responded in under a second in rule-based mode.
- **Maintainability.** The backend is divided into routes, validators, services, AI services and repositories, each with one responsibility. The code is typed and covered by automated tests.
- **Scalability.** Because the three tiers are separate, the frontend, backend and database can each be hosted and scaled independently. New clients (for example a mobile app) can use the same API.
- **Data consistency.** Primary keys, foreign keys, unique fields and check rules protect the data. An exclusion constraint in PostgreSQL makes overlapping bookings of the same vehicle impossible, even if two requests arrive at the same moment.

# 7. System Analysis

## 7.1 Existing System

In a typical small rental business, bookings are taken over the phone or at the counter and written in a register. Customer details may be stored in a separate file or a spreadsheet. Payments are noted in a cash book, and servicing is remembered informally or written on a card kept with the vehicle. Some businesses use general spreadsheet tools, but these are not connected to each other and have no rules to prevent mistakes.

## 7.2 Limitations of the Existing System

- There is no reliable real-time view of which vehicles are free, so double bookings happen.
- Rental days, late fees and balances are calculated by hand, so billing errors are common.
- Records are scattered across registers and files, so information is hard to find and easy to lose.
- Maintenance is not tracked against each vehicle, so services are missed.
- Reports such as revenue per month or the most popular vehicles must be prepared manually, if at all.
- There is no access control; anyone with the register can read or change it.

## 7.3 Proposed System

RIDO replaces these scattered records with one centralised web application. The admin works through a single interface for vehicles, customers, rentals, payments and maintenance. All data is stored in a PostgreSQL database and every operation passes through a backend that applies the business rules consistently. The dashboard and reports are produced directly from the stored data, and AI features help the admin search, choose, price and analyse more quickly.

## 7.4 Advantages of the Proposed System

- **No double bookings:** the system only offers free vehicles and the database rejects any overlap.
- **Accurate billing:** rental cost, late fees and balances are calculated automatically.
- **Single source of truth:** all records are in one database with full history.
- **Better maintenance discipline:** service alerts and booking blocks during maintenance.
- **Faster work:** a booking takes a few clicks, and natural-language search saves time.
- **Instant insight:** dashboard, reports, CSV export and an AI business summary.
- **Secure access:** only the signed-in admin can view or change data.
- **Easy to extend:** new features or new clients can use the same API.

# 8. System Design

This chapter describes the design using standard diagrams. All diagrams were drawn from the actual source code and database schema.

## 8.1 Use Case Diagram

The system has a single actor, the **Admin**. Figure 1 shows the main activities the admin can perform. The five AI tools are included in the "Use AI tools" activity. Google Gemini appears as an optional external service because the AI tools may call it for language tasks when a key is configured.

![Use case diagram of RIDO](figures/fig-usecase.png){width=100%}

## 8.2 Entity Relationship (ER) Diagram

Figure 2 shows the database entities and their relationships. A customer can make many rentals, a vehicle can appear in many rentals, a rental can have many payments, and a vehicle can have many maintenance records. The ADMINS table stores the administrator's login and is not linked to the business tables.

![Entity relationship diagram](figures/fig-er.png){width=80%}

## 8.3 Data Flow Diagram (DFD)

**Level 0 (context diagram).** At the highest level, the admin sends data and requests into RIDO and receives screens, invoices, reports and AI results. When a Gemini key is configured, RIDO may send a sentence or summary figures to Google Gemini and receive structured text back.

![DFD Level 0 (context diagram)](figures/fig-dfd0.png){width=100%}

**Level 1.** Figure 4 breaks the system into seven processes. Each process reads from and writes to the data stores (D1 to D6), which correspond to the database tables. Reports and AI services only read data, through the repository layer.

![DFD Level 1](figures/fig-dfd1.png){width=100%}

## 8.4 Sequence Diagram

Figure 5 shows the most important workflow: creating a rental booking. First the frontend asks the backend for a quote (days, rate, total and availability). When the admin confirms, the backend checks the login token and the input, starts a transaction, locks the vehicle row, checks again for overlapping rentals and maintenance, and only then inserts the rental. If the dates overlap, the admin receives the message "Vehicle already booked".

![Sequence diagram: creating a rental booking](figures/fig-sequence.png){width=100%}

## 8.5 Backend Module (Layer) Diagram

The RIDO backend is written in Python as **modules of functions**, not as a set of business classes, so a traditional class diagram would not represent the implementation accurately. Figure 6 shows the actual module structure instead. Each request passes from a route, through validation and a service, to a repository that runs the SQL.

![Backend module and layer structure](figures/fig-layers.png){width=95%}

# 9. Database Design

RIDO is designed for **Supabase PostgreSQL**. The schema is in `database/schema.sql`. It uses only standard PostgreSQL features plus the `btree_gist` extension, so the same schema was run on a local PostgreSQL 16 server during development and testing. Running it on a Supabase project has not yet been done (see Chapter 13).

The database has six tables: five business tables (customers, vehicles, rentals, payments, maintenance) and one table for the administrator login (admins). Every table has an automatically generated integer primary key.

Table: Customers table

| Field | Type | Key / rule | Purpose |
|---|---|---|---|
| customer_id | integer | Primary key | Unique customer number |
| name | text | required | Full name |
| email | text | unique | Contact email |
| phone | text | required | Contact number |
| driver_license | text | unique | Driving licence number |
| address | text | required | Residential address |
| created_at | timestamp | default now | Registration time |

Table: Vehicles table

| Field | Type | Key / rule | Purpose |
|---|---|---|---|
| vehicle_id | integer | Primary key | Unique vehicle number |
| plate_number | text | unique | Registration number |
| brand, model | text | required | Manufacturer and model |
| type | text | Hatchback, Sedan, SUV, MUV, Bike, Scooter or Luxury | Vehicle category |
| rental_rate | numeric | greater than 0 | Price per day in rupees |
| transmission | text | Manual or Automatic | Gearbox type |
| seating_capacity | integer | greater than 0 | Number of seats |
| fuel_type | text | default Petrol | Fuel used |
| availability_status | text | Available, Rented or Under Maintenance | Status kept in step with bookings and maintenance |
| last_service_date | date | optional | Most recent completed service |
| next_service_due | date | optional | When the next service is due |
| created_at | timestamp | default now | Record creation time |

Table: Rentals table

| Field | Type | Key / rule | Purpose |
|---|---|---|---|
| rental_id | integer | Primary key | Unique rental number |
| customer_id | integer | Foreign key → customers | Who rents the vehicle |
| vehicle_id | integer | Foreign key → vehicles | Which vehicle is rented |
| rental_date | date | required | Start date |
| return_date | date | on or after rental_date | Agreed return date |
| actual_return_date | date | optional | Date the vehicle actually came back |
| total_amount | numeric | 0 or more | Rental cost (rate × days) |
| late_fee | numeric | default 0 | Fee for late return |
| status | text | reserved, ongoing, completed or cancelled | Rental stage |
| damage_reported | boolean | default false | Damage found at return |
| damage_notes | text | optional | Description of the damage |
| created_at | timestamp | default now | Booking time |

Table: Payments table

| Field | Type | Key / rule | Purpose |
|---|---|---|---|
| payment_id | integer | Primary key | Unique payment number |
| rental_id | integer | Foreign key → rentals | Rental being paid for |
| amount | numeric | greater than 0 | Amount paid |
| payment_date | date | default today | Date of payment |
| payment_method | text | Cash, Card or UPI | How it was paid |
| payment_status | text | paid, pending or refunded | Payment state |
| transaction_ref | text | optional | Simulated reference (SIM-…) |

Table: Maintenance table

| Field | Type | Key / rule | Purpose |
|---|---|---|---|
| maintenance_id | integer | Primary key | Unique record number |
| vehicle_id | integer | Foreign key → vehicles | Vehicle serviced |
| service_date | date | required | Date of the work |
| description | text | required | What was done |
| cost | numeric | 0 or more | Cost of the work |
| status | text | scheduled, in_progress or completed | Work stage |
| issue_type | text | service, repair or damage | Kind of work |
| created_at | timestamp | default now | Record creation time |

Table: Admins table

| Field | Type | Key / rule | Purpose |
|---|---|---|---|
| admin_id | integer | Primary key | Unique admin number |
| email | text | unique | Login email |
| password_hash | text | required | bcrypt hash of the password (the password itself is never stored) |
| created_at | timestamp | default now | Account creation time |

## 9.1 Relationships

- **Customers → Rentals (one to many).** One customer can have many rentals; each rental belongs to one customer.
- **Vehicles → Rentals (one to many).** One vehicle can be rented many times; each rental is for one vehicle.
- **Rentals → Payments (one to many).** A rental can be paid in several parts; each payment belongs to one rental.
- **Vehicles → Maintenance (one to many).** A vehicle has a full maintenance history.

Rentals cannot be deleted through their customer or vehicle (the foreign keys use RESTRICT), so a customer or vehicle with rental history cannot be removed and history is never lost. Payments and maintenance records are removed together with their rental or vehicle if those are deleted.

## 9.2 Data Consistency Rules

- **No overlapping bookings.** An exclusion constraint on the rentals table stops two reserved or ongoing rentals of the same vehicle from having overlapping date ranges. The date range includes the return day, so the next booking can start the day after the return date.
- **Check rules** keep values valid: rates and amounts must be positive, the return date cannot be before the rental date, and status fields only accept the listed values.
- **Indexes** on foreign keys, rental status, rental date and vehicle type keep searches and reports fast.
- **Row Level Security** is switched on for every table with no access policies. Supabase normally exposes tables through its own web API; this setting closes that route, so data can only be reached through the RIDO backend.

## 9.3 Demo Data

A seed script (`database/seed.py`) fills the database with realistic demonstration data: 31 vehicles of different types, 120 customers, and about 880 rentals, 960 payments and 135 maintenance records spread over the last 12 months. The data includes busy seasons, late returns, unpaid balances, damage reports and cancellations so that every screen and report has meaningful content. All names, phone numbers and emails are made up.

# 10. System Architecture

RIDO follows a **three-tier architecture**. Each tier is a separate part of the system with its own job, and each tier only talks to the tier next to it.

![Three-tier architecture of RIDO](figures/fig-architecture.png){width=100%}

## 10.1 Presentation Tier

The presentation tier is the web application the admin uses. It is built with React and Vite and written in TypeScript.

- It provides the admin interface: sign-in page, sidebar navigation, dashboard, vehicle and customer lists, rental and payment forms, maintenance records, reports, the AI Intelligence page and Settings.
- It displays forms, tables, status labels and charts, and handles user actions such as clicking, searching and filtering.
- It sends every request to the backend API with the login token, and displays what the backend returns.
- It holds no business rules and no secrets. For example, the price shown while booking is calculated by the backend, not by the browser.

A small command-line client (CLI) is also included. It uses the same API, which shows that the business logic does not depend on any particular user interface.

## 10.2 Business Logic Tier

The business logic tier is a REST API built with **FastAPI** (Python). It contains:

- **API routes** that receive requests for vehicles, customers, rentals, payments, maintenance, reports and AI.
- **Authentication:** checking the login token on every protected request.
- **Validation:** every request body is checked with Pydantic models (for example, a payment method must be Cash, Card or UPI).
- **Services** with the business rules: rental cost and late fee calculation, availability checks, booking, return and cancellation processing, payment rules and report preparation.
- **AI services** for the five AI features.
- **Repositories:** the only part of the code that runs SQL against the database.

## 10.3 Data Tier

The data tier is a **PostgreSQL** database intended to be hosted on **Supabase**.

- It stores the six tables described in Chapter 9.
- It keeps data consistent through keys, check rules and the exclusion constraint.
- It supports fast retrieval through indexes.

## 10.4 How the Tiers Communicate

1. The admin works in the browser (Tier 1).
2. The browser sends an HTTPS request with JSON data and the login token to the backend API (Tier 2).
3. The backend checks the token and the input, applies the business rules, and asks the repositories for data.
4. The repositories run SQL queries on PostgreSQL (Tier 3) over an encrypted connection.
5. The results travel back the same way and the browser displays them.

**The frontend never connects to PostgreSQL directly.** It does not contain any database client, connection string or key; it only knows the address of the backend API. The Gemini API key, if used, is also stored only on the backend.

# 11. AI Features

RIDO has five AI-assisted features, all found on the **AI Intelligence** page. They share one design rule:

- **Rule-based logic** calculates everything that must be correct: which vehicles are free, scores, prices, totals and business figures. This logic always works and its results can be explained.
- **The Google Gemini language model** is used only for language tasks: understanding a sentence or writing a readable explanation. Gemini never reads the database directly, never runs SQL and never saves anything.
- Everything Gemini returns is checked against a fixed format. If Gemini is not configured, fails, or returns something invalid, the feature uses its rule-based version.
- Every response is labelled with its mode, **"Gemini + backend data"** or **"Rule-based mode"**, so the admin always knows which one produced it.

![How every AI feature combines rule-based logic with the optional language model](figures/fig-ai-flow.png){width=72%}

> **Current status of the Gemini integration.** The Gemini code path is implemented using Google's official `google-genai` library. It has **not yet been tested with a real API key**. During testing a request with an invalid key reached Google's service and was rejected as expected, and RIDO switched to rule-based mode in under a second. All examples and screenshots in this report were therefore produced in **rule-based mode**.

Table: Implementation status of the AI features

| Feature | Rule-based part | Gemini part | Status |
|---|---|---|---|
| AI Rental Assistant | Request parsing, ranking, cost estimate and booking draft | Understanding the conversation and choosing which backend tools to call | Rule-based: implemented and tested. Gemini: implemented, not verified with a real key |
| Smart Search | Sentence parser, filter validation, database search | Turning the sentence into filters | Rule-based: implemented and tested. Gemini: implemented, not verified |
| Vehicle Recommendations | 100-point score, availability check, cost estimate, explanation template | Writing the one-sentence explanation | Rule-based: implemented and tested. Gemini: implemented, not verified |
| Dynamic Pricing | Utilisation, demand trend and price comparison; ±20% limit; confidence level | Rewording the reasoning | Rule-based: implemented and tested. Gemini: implemented, not verified |
| AI Business Insights | Figures from SQL, rule-based findings, maintenance risk indicator, simple outlook | Writing the narrative report | Rule-based: implemented and tested. Gemini: implemented, not verified |

## 11.1 AI Rental Assistant

**What it does.** A chat window where the admin types a request in plain English, such as "I need an SUV for five people for three days under ₹3,000 per day." The assistant finds suitable available vehicles, recommends the best options and prepares a booking draft.

**Why it is useful.** The admin does not have to fill in several filters or check availability by hand while a customer is waiting.

**How the admin uses it.** The admin types or picks an example request. The assistant replies with up to three vehicles, their daily rate, estimated total and match score, and shows a booking draft. Pressing **Book this vehicle** opens the normal booking form already filled with the vehicle and dates; the admin chooses the customer and confirms. The assistant **never** saves a booking by itself.

**Example output (rule-based mode, demo data).**

> Here are the best matches for 3 day(s) starting 2026-12-03 (I assumed tomorrow since no date was given):
> 1. Tata Harrier (SUV, 5 seats, Automatic): ₹3,500/day, about ₹10,500 total. Match 75/100.
> 2. Mahindra XUV700 (SUV, 7 seats, Automatic): ₹3,800/day, about ₹11,400 total. Match 69/100.
> No SUV within ₹3,000/day is available for these dates; showing the closest options above your budget.
> My top pick is the Tata Harrier. Press Book to continue.

**How it uses project data.** In Gemini mode the model may only call four backend functions: search vehicles, check availability, estimate cost and create a booking draft. These read the real database through the repositories. In rule-based mode, the conversation is parsed by RIDO's own rules and the Recommendation engine ranks the available vehicles.

## 11.2 Smart Search

**What it does.** Lets the admin search the fleet with a normal sentence instead of selecting every filter. Examples: "Show available automatic cars under ₹2,000", "Find SUVs for tomorrow", "Show vehicles suitable for five passengers", "Show cars available for the next weekend".

**Why it is useful.** It is faster and more natural, especially for dates such as "tomorrow" or "next weekend".

**How the admin uses it.** The admin types a sentence or clicks an example. RIDO shows the filters it understood (for example *Class: car, From: 2026-12-05, To: 2026-12-06*), the dates it checked, and the matching vehicles with a **Book** button.

**Example output.** For "Show cars available for the next weekend" on 2 December 2026, RIDO understood the filters *vehicle class = car, from 5 Dec to 6 Dec* and found 11 cars free for that weekend. If nothing matches, it says so and suggests relaxing the budget or dates.

**How it uses project data.** The sentence becomes a structured filter object. The backend validates it (allowed vehicle types, positive prices, sensible dates, no dates in the past) and then runs a normal database search that includes the availability check. The language model, when used, only produces the filters; it never sees or returns vehicle records.

## 11.3 Vehicle Recommendations

**What it does.** Recommends the most suitable available vehicles for a customer's needs and gives each a **match score out of 100** with an explanation.

**Why it is useful.** The ranking is transparent: the admin can see exactly why a vehicle was recommended and explain it to the customer.

**How the admin uses it.** The admin enters the budget per day, number of passengers, number of days, start date and, optionally, vehicle type, transmission and customer. RIDO shows ranked cards with the score, a breakdown bar for each criterion, the estimated cost and a **Book this vehicle** button.

Table: Recommendation score criteria

| Criterion | Maximum points | How it is scored |
|---|---|---|
| Budget fit | 30 | Full points within budget; reduced if over budget |
| Seating | 20 | Full points for an exact fit or one spare seat; fewer if much larger |
| Vehicle type | 20 | Full points if it matches the requested type |
| Transmission | 10 | Full points if it matches the requested transmission |
| Customer history | 10 | Full points if the customer has rented this type before |
| Value for money | 10 | More points the further below budget the price is |

Vehicles with too few seats are never recommended. When a budget or vehicle type is given, it is treated as a requirement and is only relaxed if nothing fits, in which case RIDO clearly says so.

**Example output (rule-based mode).** For a budget of ₹2,500 per day, 5 passengers and 3 days, the top result was the Renault Kwid with a score of 76/100: "seats 5 for 5 passengers; ₹1,000/day is within your ₹2,500 budget. Estimated ₹3,000 for 3 day(s)."

**How it uses project data.** Only vehicles that are free for the whole period (checked against rentals and maintenance in the database) are scored. The customer's past rentals are read from the rentals table. This scoring is rule-based; it is not machine learning.

## 11.4 Dynamic Pricing Intelligence

**What it does.** Suggests a daily rate for each vehicle based on how busy the vehicle and its category have been, and explains why.

**Why it is useful.** It helps the owner notice vehicles that are underpriced (always booked) or overpriced (rarely booked).

**How the admin uses it.** The admin opens the Dynamic Pricing tab and sees, for each vehicle, the current price, suggested price, percentage change, a confidence level (low, medium or high) and the reasoning. Clicking **Apply** shows a confirmation; only after the admin confirms is the new rate saved. **Prices never change automatically.**

**How the suggestion is calculated.**

- Utilisation of the vehicle in the last 30 days compared with the average of its category.
- Demand trend of the category (bookings in the last 30 days compared with the 30 days before).
- The vehicle's rate compared with the median rate of its category.
- The change is limited to ±20%, rounded to the nearest ₹10, and changes below 2% are shown as "hold".
- Confidence depends on the number of bookings in the last 90 days and the length of the rental history.

**Example output (rule-based mode).** "Toyota Innova Crysta: ₹3,500 → ₹3,820 (+9.1%), high confidence (9 bookings in the last 90 days). 30-day utilisation is 63% (above the 41% average for similar vehicles) and category demand is rising." In the same run, 9 of the 31 vehicles were marked "hold".

**How it uses project data.** All figures come from the rentals and vehicles tables. Gemini, if configured, only rewrites the reasoning sentence.

## 11.5 AI Business Insights

**What it does.** Produces a short business report from the database when the admin clicks **Generate AI Business Report**.

**Why it is useful.** The owner gets a quick, readable overview of the business without preparing reports by hand.

**How the admin uses it.** The button is available on the dashboard and on the Business Insights tab. The report shows a summary, several insight cards, recommendations, utilisation by category, a simple outlook and a list of maintenance risk indicators.

**What it covers.** Revenue trend, most popular vehicles, underutilised vehicles, demand by category, maintenance spending, outstanding payments, customer activity, late returns and damage reports, maintenance risk and an outlook for next month.

**Example output (rule-based mode, demo data).**

> - Revenue trend: Collected revenue in Nov 26 was ₹537,320, down 3.7% versus Oct 26 (₹557,810).
> - Most popular vehicle: Hyundai Creta leads with 39 rentals and ₹470,400 billed.
> - Underutilised vehicles: 2 vehicle(s) were rented under 20% of the last 90 days, e.g. Mercedes-Benz C-Class, BMW 3 Series.
> - Recommendation: Review the AI Dynamic Pricing suggestions and consider promotions for the underutilised vehicles.

**Honest labels.** The *maintenance risk indicator* is based only on service dates, rentals since the last service and recent damage reports. RIDO has no mileage, sensor or inspection data, so this is a scheduling aid, **not a prediction of mechanical failure**. The *outlook* is simply the average of the last three completed months; it is a statistical estimate, not a trained forecasting model, and no accuracy is claimed. If fewer than four completed months of data exist, no outlook is shown.

**How it uses project data.** The figures are calculated by SQL queries in the repository layer. In Gemini mode these figures are sent to the model, which writes the narrative; its output must match a fixed format or the rule-based report is used.

# 12. Implementation

## 12.1 Technologies Used

Only technologies actually present in the project are listed.

Table: Technologies used in RIDO

| Tier / purpose | Technology |
|---|---|
| Frontend language and build | TypeScript, React 19, Vite |
| Styling and interface | Tailwind CSS, Lucide icons, custom reusable components (buttons, cards, dialogs, tables, tabs) |
| Frontend data and forms | React Router, TanStack Query, Axios, React Hook Form, Zod |
| Charts and notifications | Recharts, Sonner |
| Backend | Python, FastAPI, Uvicorn |
| Validation and settings | Pydantic, pydantic-settings, email-validator |
| Database access | SQLAlchemy (Core with SQL queries), psycopg 3 |
| Security | bcrypt (password hashing), PyJWT (login tokens), SlowAPI (rate limiting) |
| AI | google-genai (Gemini client), rule-based Python modules |
| Database | PostgreSQL 16 (local, used for testing); Supabase PostgreSQL (target) |
| Command-line client | Typer, Requests |
| Testing | pytest with FastAPI's test client; Playwright for browser tests |
| Deployment configuration | render.yaml (backend), vercel.json (frontend) |

## 12.2 Frontend Implementation

The frontend is a single-page React application. Each section of the sidebar is a page (`frontend/src/pages`). Shared pieces such as the booking form, payment dialog, confirmation dialog and AI tabs are components (`frontend/src/components`). TanStack Query fetches data from the API and refreshes lists after changes. Forms use React Hook Form with Zod for instant feedback on missing or invalid fields, while the backend repeats all checks. The interface supports light and dark themes and adapts to phone screens with a collapsible menu. If one page fails, an error boundary shows a "Try again" message instead of a blank screen.

## 12.3 Backend Implementation

The backend (`backend/app`) is organised in layers:

- `api/routes` receives requests and checks the login token.
- `schemas` contains Pydantic models that validate every request.
- `services` contains the business rules (availability, rentals, billing, reports).
- `ai` contains the five AI features and the Gemini client.
- `repositories` contains all SQL queries.
- `core` contains configuration, the database connection, password hashing, tokens and error handling.

Errors are returned as simple JSON messages such as "Vehicle already booked from 2026-12-20 to 2026-12-22", never as raw technical traces.

Table: Main API endpoints

| Method and path | Purpose |
|---|---|
| POST /api/auth/login | Sign in and receive a login token |
| GET /api/health | Check backend, database and AI status |
| GET, POST /api/vehicles | List / add vehicles |
| GET, PUT, DELETE /api/vehicles/{id} | View, update or delete a vehicle |
| POST /api/vehicles/{id}/rate | Apply a new daily rate |
| GET, POST /api/customers | List / register customers |
| GET /api/customers/{id}/rentals | Customer rental history |
| GET /api/rentals/quote | Price and availability preview |
| POST /api/rentals | Create a booking |
| POST /api/rentals/{id}/return | Return a vehicle |
| POST /api/rentals/{id}/cancel | Cancel a booking |
| GET /api/rentals/{id}/invoice | Invoice details |
| GET, POST /api/payments | List / record payments |
| GET, POST, PUT, DELETE /api/maintenance | Maintenance records |
| GET /api/reports/… | Dashboard, summary, trends, top lists, CSV export |
| POST /api/ai/chat, /search, /recommendations, /pricing | AI features |
| GET /api/ai/business-insights | AI business report |

The backend also provides interactive API documentation at `/docs`.

## 12.4 Database Connectivity

The backend connects to PostgreSQL through SQLAlchemy and psycopg 3 using a connection pool. The connection address comes from the `DATABASE_URL` environment variable and is never stored in the code. Each API request runs in one database transaction that is committed if the request succeeds and rolled back if anything fails. The connection settings are prepared for Supabase's connection pooler, and database errors are logged without the values of the fields, so personal data does not appear in log files.

## 12.5 Admin Authentication

The admin account is created by the seed script using the email and password from environment variables. The password is stored only as a bcrypt hash. On sign-in the backend compares the password with the hash and returns a signed token (JWT) valid for eight hours. The frontend sends this token with every request; if it is missing or expired the backend returns "Authentication required" and the frontend returns to the sign-in page. The sign-in endpoint is limited to 20 attempts per minute.

## 12.6 Vehicle and Customer Management

Vehicle and customer screens provide search, filters, add and edit forms, delete confirmations and detail views. Duplicate registration numbers, emails or licence numbers are rejected with a clear message. Vehicle status is not simply typed in by the admin: it is calculated from the current bookings and maintenance records and stored back in the vehicle record for display.

## 12.7 Rental and Payment Processing

When a booking is confirmed, the backend:

1. checks that the dates are valid and not in the past,
2. locks the vehicle's row so that two bookings cannot be processed at the same time,
3. checks again for overlapping rentals and maintenance,
4. calculates the total (rate × days),
5. saves the rental as *reserved* or *ongoing*.

If two requests for the same vehicle arrive together, the lock makes one wait; it then finds the conflict and receives a "Vehicle already booked" message. The database's exclusion constraint is a final safety net. On return, the backend calculates the late fee, marks the rental completed, records any damage as a maintenance job and updates the vehicle's status. Payments are checked against the outstanding balance and saved with a simulated reference.

## 12.8 Maintenance Management

Maintenance records can be created, edited, completed and deleted. Whenever a record changes, the vehicle's last service date, next service due date and status are recalculated. Scheduled and in-progress work blocks bookings for those dates.

## 12.9 Reports

Report figures are calculated with SQL queries in the report repository and displayed with Recharts. The CSV export produces a downloadable file of all rentals with customer, vehicle, dates, status, amounts and payments.

## 12.10 AI Modules

The AI code lives in `backend/app/ai`:

- `llm_client.py` is the only file that talks to Gemini. It applies a timeout, checks the format of every reply and reports "unavailable" so the caller can fall back.
- `nlp_rules.py` is RIDO's own sentence parser (prices, seats, vehicle types, transmission, fuel, durations and dates such as "tomorrow" or "next weekend").
- `smart_search.py`, `recommendation.py`, `pricing.py`, `business_insights.py` and `rental_assistant.py` implement the five features as described in Chapter 11.

# 13. Testing

## 13.1 Testing Approach

RIDO was tested at three levels:

1. **Automated backend tests (pytest).** 40 tests run against a separate test database and check the business rules directly through the API.
2. **Automated browser tests (Playwright).** A script drives the real application in a browser through 28 steps, from sign-in to sign-out, just as an admin would.
3. **Manual checks** of production settings, security behaviour and persistence after a restart.

## 13.2 Test Environment

Table: What has and has not been tested

| Area | Environment used | Status |
|---|---|---|
| Backend and frontend | Local machine: Python 3.13, Node.js 22, Chromium browser | Tested |
| Database | Local PostgreSQL 16 using the same schema as Supabase | Tested |
| Production-style setup | Built frontend and backend on different addresses, production mode, restricted CORS | Tested locally |
| Supabase PostgreSQL integration | Real Supabase project | **Not yet tested** |
| Gemini API | Real API key | **Not yet tested** (invalid-key and no-key fallback tested) |
| Live deployment (Vercel / Render) | Internet hosting | **Not yet done** |

## 13.3 Test Cases and Results

Table: Test cases and results

| No. | Test case | Expected result | Actual result | Status |
|---|---|---|---|---|
| 1 | Admin login with wrong password | Login refused | "Invalid email or password" shown | Pass |
| 2 | Admin login with correct password | Dashboard opens | Dashboard opened with live figures | Pass |
| 3 | Open data pages without a token | Access refused (401) | All protected endpoints returned 401 | Pass |
| 4 | Add a vehicle | Vehicle saved and listed | Saved and found by search | Pass |
| 5 | Add vehicle with missing or invalid fields | Validation errors | "Required" messages; negative rate rejected | Pass |
| 6 | Duplicate registration number | Rejected | Conflict message returned | Pass |
| 7 | Delete a vehicle with rental history | Deletion refused | Refused with explanation | Pass |
| 8 | Register a customer | Customer saved | Saved and found by search | Pass |
| 9 | Duplicate licence number | Rejected | Conflict message returned | Pass |
| 10 | Create a 3-day rental at ₹2,100/day | Total ₹6,300 | ₹6,300 shown and stored | Pass |
| 11 | Same-day rental | Billed as one day | One day billed | Pass |
| 12 | Book overlapping dates for the same vehicle | Rejected | Vehicle not offered in the form; API returned "already booked" | Pass |
| 13 | Two booking requests at the same moment | Exactly one succeeds | One saved, one rejected | Pass |
| 14 | Overlapping row inserted directly into the database | Database rejects it | Rejected by the exclusion constraint | Pass |
| 15 | Cancel a booking | Dates become free | Same dates could be booked again | Pass |
| 16 | Start a rental today | Vehicle shows as Rented | Status changed to Rented | Pass |
| 17 | Return a vehicle 2 days late (₹2,100/day) | Late fee ₹4,200, vehicle available | ₹4,200 added; vehicle Available | Pass |
| 18 | Return with damage reported | Maintenance record created | Damage maintenance record created | Pass |
| 19 | Partial payment of ₹2,000 on ₹6,300 | Balance ₹4,300 | Balance ₹4,300 shown | Pass |
| 20 | Payment above the balance | Rejected | "Amount exceeds outstanding balance" | Pass |
| 21 | Invoice | Totals, payments and simulated note shown | Shown correctly | Pass |
| 22 | Book dates that include scheduled maintenance | Rejected | Rejected with a maintenance message | Pass |
| 23 | Create a maintenance record | Saved and listed | Saved and listed | Pass |
| 24 | Reports and CSV export | Figures and CSV file | 12-month trend shown; CSV downloaded | Pass |
| 25 | AI Smart Search, 4 example sentences | Correct filters, real results | Filters and dates correct; results from the database (rule-based mode) | Pass |
| 26 | AI Recommendations | Scores, breakdown, estimate, explanation | Shown; budget and type respected (rule-based mode) | Pass |
| 27 | AI Dynamic Pricing | Suggestions within ±20%, no automatic change | Rates unchanged until Apply confirmed (rule-based mode) | Pass |
| 28 | AI Business Insights | Report from database figures | Report generated (rule-based mode) | Pass |
| 29 | AI Rental Assistant | Vehicles and a draft, no booking saved | Draft shown, no rental created (rule-based mode) | Pass |
| 30 | AI with invalid or missing Gemini key | Falls back to rule-based mode | Fell back in under 1 second | Pass |
| 31 | AI with a real Gemini key | Gemini mode results | Not tested (no key available) | Not tested |
| 32 | Database connectivity (local PostgreSQL) | Health check shows database online | Online | Pass |
| 33 | Database connectivity (Supabase) | Health check shows database online | Not tested | Not tested |
| 34 | Data after page reload and backend restart | Records still present | Records still present | Pass |
| 35 | Live deployed application | Reachable online | Not deployed yet | Not tested |

## 13.4 Summary of Automated Results

- **Backend tests:** 40 of 40 passed. They include cost calculation, overlap rules (including the exact boundary of the return day), the simultaneous-booking test, the database constraint test, return and late fee, damage handling, payments and balances, authentication, and all five AI features with and without a working language model (using a simulated provider in tests).
- **Browser tests:** 28 of 28 steps passed, both in development mode and in a production-style setup where the built frontend and the backend ran on different addresses. The steps also confirmed that no JavaScript errors occurred, that dark mode and the mobile layout work, and that signing out blocks access.
- **Security checks:** the built frontend files contain no database address, password or API key; the backend refuses to start in production mode with a weak secret or the demo password; requests from an unapproved website address are blocked; and personal data did not appear in the logs during a database error.

Bugs found during testing were fixed before this report was written. Examples include a booking-form error that stopped the Rentals and AI pages from loading, a layout problem on phone screens, and the Rental Assistant not mentioning when it had to go over the stated budget.

# 14. Results and Screenshots

The following screenshots were taken from the running application using the demo data, in rule-based AI mode.

![Admin sign-in page](figures/scr-01-login.png){width=100%}

![Dashboard with key figures, revenue trend and rentals by vehicle type](figures/scr-02-dashboard.png){width=100%}

![Vehicle management with search, filters and status](figures/scr-03-vehicles.png){width=100%}

![Customer management](figures/scr-04-customers.png){width=100%}

![Rental list with status filters, balances and actions](figures/scr-05-rentals.png){width=100%}

![New rental form showing only available vehicles and the server-calculated total](figures/scr-06-booking.png){width=100%}

![Invoice with payment history and the simulated-payment note](figures/scr-07-invoice.png){width=100%}

![Payment history](figures/scr-08-payments.png){width=100%}

![Maintenance records and vehicles requiring service](figures/scr-09-maintenance.png){width=100%}

![Reports: revenue, maintenance spend, most-rented vehicles and top customers](figures/scr-10-reports.png){width=100%}

![AI Rental Assistant with vehicle suggestions and a booking draft](figures/scr-11-assistant.png){width=100%}

![Smart Search showing the understood filters and results](figures/scr-12-search.png){width=100%}

![Vehicle Recommendations with match score and score breakdown](figures/scr-13-recommend.png){width=100%}

![Dynamic Pricing suggestions with confidence and reasoning](figures/scr-14-pricing.png){width=100%}

![AI Business Insights report](figures/scr-15-insights.png){width=100%}

# 15. Expected Outcomes and Benefits

- **Better rental record management.** All vehicles, customers, rentals, payments and maintenance work are stored in one database with complete history.
- **Reduced booking errors.** Only free vehicles are offered, and the database itself prevents overlapping bookings.
- **Faster rental processing.** A booking takes a few clicks, the price is shown immediately, and natural-language search and the assistant shorten the search for a suitable vehicle.
- **Accurate billing.** Rental cost, late fees and balances are calculated by the system, and invoices are available at any time.
- **Improved maintenance tracking.** Service history, costs, alerts and booking blocks keep vehicles safe and available.
- **Easier business analysis.** The dashboard, reports and CSV export show revenue, popular vehicles, top customers and maintenance spending at a glance.
- **Better decision-making with AI assistance.** Pricing suggestions and the business insights report point the owner to underused vehicles, overdue services and unpaid balances, with clear reasons.

# 16. Future Enhancements

The following improvements are possible in future versions. **None of them is implemented in the current version.**

- **Customer registration and login,** so customers can see their own bookings.
- **Customer self-booking** through an online portal.
- **Online payment gateway** for real card, UPI and wallet payments.
- **Mobile application** for staff and customers using the same API.
- **GPS tracking** of vehicles on rent.
- **Advanced demand forecasting** using trained models once enough history, mileage and usage data are available.
- **Multi-branch support** for businesses with several locations.
- Additional improvements: verifying and enabling the Gemini integration with a real key, deploying to Supabase, Render and Vercel, more admin roles, automatic damage charges and storing the login token in a more secure browser cookie.

# 17. Conclusion

RIDO is a complete vehicle rental management system for small and medium rental businesses. It brings vehicles, customers, rentals, payments, maintenance and reports into one secure web application used by the admin.

The system follows a clear three-tier architecture: a React presentation tier, a FastAPI business logic tier and a PostgreSQL data tier designed for Supabase. The browser never touches the database, and every rule, from cost calculation to double-booking prevention, is applied in the backend and protected by the database.

Five AI-assisted features make the system quicker and more informative. Their calculations are rule-based and explainable, and the Gemini language model is an optional layer for language understanding and explanations. The rule-based versions are fully tested; the Gemini path is implemented and ready to be verified once an API key is available.

Testing showed that the core workflows work correctly, including concurrent booking attempts, late fees, payments and maintenance blocks. The remaining steps are deployment and testing with a real Supabase database and a real Gemini key. With these completed, RIDO can reduce booking mistakes, improve billing accuracy and maintenance discipline, and give rental owners a clearer picture of their business.

# 18. References

1. React documentation. https://react.dev
2. Vite documentation. https://vite.dev
3. TypeScript documentation. https://www.typescriptlang.org/docs/
4. Tailwind CSS documentation. https://tailwindcss.com/docs
5. TanStack Query documentation. https://tanstack.com/query/latest
6. Recharts documentation. https://recharts.org
7. FastAPI documentation. https://fastapi.tiangolo.com
8. Pydantic documentation. https://docs.pydantic.dev
9. SQLAlchemy documentation. https://docs.sqlalchemy.org
10. Psycopg 3 documentation. https://www.psycopg.org/psycopg3/docs/
11. PostgreSQL documentation, "Exclusion Constraints" and "Range Types". https://www.postgresql.org/docs/
12. Supabase documentation (Database and Row Level Security). https://supabase.com/docs
13. Google Gen AI SDK for Python and Gemini API documentation. https://ai.google.dev/gemini-api/docs
14. PyJWT documentation. https://pyjwt.readthedocs.io
15. pytest documentation. https://docs.pytest.org
16. Playwright documentation. https://playwright.dev
17. Original project proposal: "Vehicle Rental Management System" (15.Vehicle_Rental_System.docx), guided by Mr. Karunakar Eede.
