"""Builds the simple RIDO project document in the same format as the original
'15.Vehicle_Rental_System.docx' (same styles, fonts, list bullets, page size),
replacing only the content with RIDO's details.

Usage: python3 make_simple_doc.py <reference.docx> <figures_dir> <out.docx>
"""
import os
import re
import shutil
import struct
import sys
import tempfile
import zipfile
from xml.sax.saxutils import escape

REF, FIGS, OUT = sys.argv[1:4]

# ----------------------------------------------------------------- content
B = []  # blocks
def title(t): B.append(("title", t))
def h1(t): B.append(("h1", t))
def big(t): B.append(("big", t))
def h2(t): B.append(("h2", t))
def h3(t): B.append(("h3", t))
def h4(t): B.append(("h4", t))
def p(t): B.append(("p", t))
def ol(*items): B.append(("ol", items))
def ul(*items): B.append(("ul", items))
def hr(): B.append(("hr",))
def blank(): B.append(("blank",))
def img(name, width_pct=100): B.append(("img", name, width_pct))

title("Project Documentation")
blank()
h1("1.Project Title:")
big("RIDO – Vehicle Rental Management System")
h1("Guide / Mentor Name:")
big("Mr.Karunakar Eede")
for _ in range(10):
    blank()

h1("2.Abstract")
p("RIDO is a web-based Vehicle Rental Management System developed to solve the everyday problems faced by rental service providers in managing vehicles, customers, bookings, payments and maintenance. Many rental businesses still depend on registers, phone calls and spreadsheets, which leads to double bookings, billing mistakes, missed servicing and very little understanding of how the business is performing.")
p("RIDO brings all of this into one web application used by the admin. It manages vehicles, customers, rentals, returns, payments and maintenance, and it shows a live dashboard and reports. A vehicle can only be booked if it is really free for the chosen dates, and this rule is checked by the application and by the database itself. Rental cost and late fees are calculated automatically, and invoices can be printed at any time.")
p("The system follows a three-tier architecture: a React web frontend, a FastAPI (Python) backend and a Supabase PostgreSQL database. It also includes five AI-assisted features: a Rental Assistant, Smart Search, Vehicle Recommendations, Dynamic Pricing and AI Business Insights. These help the admin find, choose and price vehicles faster and understand business performance using the project's own data.")
hr()

h2("3. Introduction")
h3("Background of the Domain")
p("Vehicle rental services have become an important part of urban travel, tourism and business trips. Traditionally, rental businesses kept their records in registers, took bookings over the phone and used basic spreadsheets. This works for a very small fleet, but as the number of vehicles, customers and rentals grows, manual methods lead to double bookings, lost records, wrong bills and forgotten service dates. A centralised digital system has become necessary for rental businesses to stay efficient and customer-friendly.")
hr()
h3("Motivation for the Project")
p("The motivation behind RIDO is to give rental businesses one simple system that keeps accurate records, checks vehicle availability in real time, calculates bills correctly and keeps track of maintenance. We also wanted to use AI in a practical way, to help the admin search, recommend and price vehicles quickly, while keeping the important calculations clear and reliable.")
hr()
h3("Key Objectives")
p("The main objectives of RIDO are:")
ol("**Efficient Vehicle Management** – Maintain vehicle records, rental rates, availability and service history.",
   "**Customer Information Management** – Store customer details securely and keep their rental history.",
   "**Rental and Return Tracking** – Create bookings, prevent double bookings and process returns with automatic late fees.",
   "**Payment and Billing** – Record payments, show balances and generate invoices.",
   "**Maintenance Tracking** – Record servicing and repairs and block bookings during maintenance.",
   "**Reporting and AI Insights** – Show revenue, popular vehicles and business insights to support decisions.")
blank()

h3("4.Problem Definition")
p("Currently, most small and mid-sized vehicle rental businesses rely on **manual record-keeping, spreadsheets, or separate tools** to manage their work. This leads to several problems:")
ul("**Double Bookings and Availability Confusion** – Without real-time tracking, the same vehicle can be booked by two customers for the same dates.",
   "**Inaccurate Billing and Payments** – Rental days, late fees and part payments are calculated by hand, which causes mistakes.",
   "**Poor Maintenance Tracking** – Service records are missed or lost, and vehicles may be booked while they are in the workshop.",
   "**Data Management Challenges** – Customer details, rental history and payments are not stored in one place.",
   "**Lack of Insights** – Owners cannot easily see revenue trends, popular vehicles or unused vehicles.")
p("RIDO solves these problems by providing a **centralised web application** that automates booking, billing and maintenance tracking, and gives **reports and AI-based insights** for better decisions.")
hr()

h2("5.Scope of the Project")
p("RIDO is designed to make the daily work of a vehicle rental business simple and accurate. The system is used by one role, the **Admin**. Customers are records managed by the admin; they do not log in.")
h3("In-Scope (What the system does):")
ol(("**Admin Login**", ["Secure sign-in with email and password.", "Only the signed-in admin can access the system."]),
   ("**Vehicle Management**", ["Add, update and delete vehicles with type, rate, seats, transmission and fuel.", "Show vehicle status: Available, Rented or Under Maintenance."]),
   ("**Customer Management**", ["Store customer name, email, phone, driving licence and address.", "View the rental history of each customer."]),
   ("**Rental and Return Processing**", ["Create bookings and prevent double bookings.", "Process returns with automatic late fees.", "Cancel bookings and update rental status (reserved, ongoing, completed, cancelled)."]),
   ("**Payment and Billing**", ["Record payments by Cash, Card or UPI (simulated, no real money is transferred).", "Show the balance and generate invoices."]),
   ("**Maintenance Tracking**", ["Record servicing, repairs and costs.", "Show service alerts and block bookings during maintenance."]),
   ("**Reports and AI Features**", ["Dashboard, revenue reports, most-rented vehicles, top customers and CSV export.", "Five AI features: Rental Assistant, Smart Search, Recommendations, Dynamic Pricing and Business Insights."]))
h3("Out-of-Scope (What the system will not do initially):")
ul("Separate customer login and self-service booking portal.",
   "Real online payment gateway (card/UPI transactions).",
   "GPS or live vehicle tracking.",
   "Multi-branch management.",
   "Mobile application.")
hr()

h2("6.System Requirements")
h3("1. Functional Requirements (Features)")
p("The system provides the following features to the admin:")
h4("Admin Login")
ul("Sign in with email and password; the password is stored in hashed form.",
   "All pages and data are protected and need a valid login.")
h4("Dashboard")
ul("Shows total vehicles, available vehicles, active rentals, customers, revenue and outstanding amount.",
   "Shows revenue charts, recent bookings and vehicles due for service.")
h4("Vehicle Management")
ul("Add, update and delete vehicle records (type, model, rental rate, seats, transmission, fuel).",
   "Search and filter vehicles by type and status.",
   "View each vehicle's maintenance history and recent rentals.")
h4("Customer Management")
ul("Add, update and delete customer details (name, email, phone, driving licence, address).",
   "View the full rental history of each customer.")
h4("Rental and Return Processing")
ul("Create a booking by selecting a customer, dates and an available vehicle (customer → vehicle → dates).",
   "Calculate rental days and total cost automatically (daily rate × days).",
   "Prevent double bookings; only free vehicles are shown.",
   "Record returns, add a late fee for each extra day and make the vehicle available again.",
   "Record damage at return, which creates a maintenance record.",
   "Cancel bookings and free the dates.")
h4("Payment and Billing")
ul("Record payments linked to rentals using Cash, Card or UPI.",
   "Allow part payments and show the remaining balance.",
   "Generate invoices that can be printed or saved as PDF.",
   "Payments are simulated records for this project; no real transaction is made.")
h4("Maintenance Tracking")
ul("Record maintenance work (date, description, cost, type, status).",
   "Show alerts for vehicles that are overdue or due for service.",
   "Block bookings on dates when maintenance is scheduled or in progress.")
h4("Reporting and Insights")
ul("Show revenue and booking trends, most-rented vehicles, top customers and maintenance costs.",
   "Export rental data as a CSV file.")
h4("AI Features")
ul("Rental Assistant, Smart Search, Vehicle Recommendations, Dynamic Pricing and AI Business Insights (explained in Section 11).")
blank()
h3("2. Non-Functional Requirements")
h4("Security")
ul("Passwords are stored as secure hashes and every request needs a valid login token.",
   "Database passwords and AI keys are kept only on the server, never in the browser.")
h4("Scalability")
ul("Frontend, backend and database are separate, so each can grow independently.",
   "New clients such as a mobile app can use the same backend API.")
h4("Usability")
ul("Simple sidebar navigation, clear forms and helpful error messages.",
   "Works on both desktop and mobile screens, with light and dark themes.")
h4("Reliability & Availability")
ul("Every operation runs in a database transaction, so no half-saved data is left behind.",
   "If the AI service is not available, the AI features still work in rule-based mode.")
h4("Maintainability")
ul("Modular design (routes, services, AI services and repositories) for easy changes.",
   "Automated tests for the main features.")
hr()

h2("7. System Analysis")
h3("Existing System")
p("Currently, many small rental businesses use **manual registers**, **Excel spreadsheets** or separate tools. Bookings are written on paper or taken over the phone, customer details are kept in different files, and maintenance is remembered informally. This works for a very small business but becomes **error-prone** as the business grows. Some key issues are:")
ul("High risk of **double bookings** because availability is not tracked in real time.",
   "Difficulty in keeping **accurate bills and payment records**.",
   "Poor tracking of **vehicle servicing and maintenance**.",
   "No central data for **reports and insights**.")
h3("Proposed System")
p("The proposed system, **RIDO**, is a **centralised web application** built with a **three-tier architecture** (React frontend, FastAPI backend and Supabase PostgreSQL database). It automates booking, returns, billing, payments and maintenance tracking, and gives reports and AI-based help to the admin.")
p("Key features of the proposed system:")
ul("Database with proper relationships between customers, vehicles, rentals, payments and maintenance.",
   "Backend services that handle all rules, such as availability checks, cost calculation and late fees.",
   "A modern web interface with a dashboard, forms, tables and charts.",
   "Five AI features that work with the project's own data.")
h3("Advantages of the Proposed System")
p("RIDO offers several benefits over manual and spreadsheet-based methods:")
ol("**Reduces Human Error** – Automatic calculations and checks avoid billing and booking mistakes.",
   "**Prevents Double Bookings** – Only free vehicles are shown and the database rejects overlapping bookings.",
   "**Saves Time** – Quick bookings, instant availability and natural-language search.",
   "**Ensures Accuracy** – All records are kept in one place with full history.",
   "**Provides Insights** – Dashboard, reports and AI business insights.",
   "**Scalable** – The three-tier design can be extended to mobile apps or online booking.")
hr()

h2("8.System Design")
h2("8.1  UseCase Diagram")
img("fig-usecase.png", 92)
h2("8.2  ER Diagram")
img("fig-er.png", 70)
h2("8.3  Data Flow Diagram")
img("fig-dfd1.png", 100)
h2("8.4  Sequence  Diagram")
img("fig-sequence.png", 88)
hr()

h2("9. Database Design")
h3("Tables and Attributes")
ol(("**Customers**", ["`customer_id` (Primary Key)", "`name` – Full name of the customer", "`email` – Customer email address (unique)", "`phone` – Contact number", "`driver_license` – Driving licence number (unique)", "`address` – Residential address"]),
   ("**Vehicles**", ["`vehicle_id` (Primary Key)", "`plate_number` – Vehicle registration number (unique)", "`brand` and `model` – Manufacturer and model name", "`type` – Hatchback, Sedan, SUV, MUV, Bike, Scooter or Luxury", "`rental_rate` – Price per day", "`transmission`, `seating_capacity`, `fuel_type` – Vehicle details", "`availability_status` – Available, Rented, Under Maintenance", "`last_service_date` and `next_service_due` – Service dates"]),
   ("**Rentals**", ["`rental_id` (Primary Key)", "`customer_id` (Foreign Key → Customers)", "`vehicle_id` (Foreign Key → Vehicles)", "`rental_date` and `return_date` – Start and agreed return date", "`actual_return_date` – Date the vehicle came back", "`total_amount` and `late_fee` – Rental cost and late fee", "`status` – Reserved, Ongoing, Completed, Cancelled", "`damage_reported` and `damage_notes` – Damage found at return"]),
   ("**Payments**", ["`payment_id` (Primary Key)", "`rental_id` (Foreign Key → Rentals)", "`amount` – Payment amount", "`payment_date` – Date of payment", "`payment_method` – Cash, Card or UPI", "`payment_status` and `transaction_ref` – Status and simulated reference"]),
   ("**Maintenance**", ["`maintenance_id` (Primary Key)", "`vehicle_id` (Foreign Key → Vehicles)", "`service_date` – Date of service or repair", "`description` – Details of the work", "`cost` – Maintenance cost", "`status` and `issue_type` – Scheduled/in progress/completed and service/repair/damage"]),
   ("**Admins**", ["`admin_id` (Primary Key)", "`email` – Admin login email", "`password_hash` – Hashed password (the real password is never stored)"]))
hr()
ul("All **primary keys (PK)** are unique identifiers for each table.",
   ("**Foreign keys (FK)** establish relationships:", ["`Rentals.customer_id → Customers.customer_id`", "`Rentals.vehicle_id → Vehicles.vehicle_id`", "`Payments.rental_id → Rentals.rental_id`", "`Maintenance.vehicle_id → Vehicles.vehicle_id`"]),
   "A special **database rule (exclusion constraint)** makes it impossible to save two active bookings of the same vehicle for overlapping dates.",
   "This design ensures **data integrity**, supports **reporting**, and matches the ER diagram.")
blank()

h2("10. System Architecture")
h3("High-Level Architecture Diagram")
img("fig-architecture.png", 100)
h3("Layer-wise Explanation")
ol(("**Presentation Tier (React Web Application)**", ["The **front-end layer** used by the admin.", "Shows the dashboard, forms, tables, charts and AI pages.", "Sends every request to the backend API; it never connects to the database directly."]),
   ("**Business Logic Tier (FastAPI Backend)**", ["The **business logic layer**.", "Checks the login, validates inputs, calculates rental cost and late fees, and checks availability.", "Runs the five AI features and returns the results to the frontend."]),
   ("**Data Access Layer (Repositories)**", ["Part of the backend that handles all **database operations** (insert, update, read, delete).", "Keeps database code separate from business logic."]),
   ("**Data Tier (Supabase / PostgreSQL)**", ["The **persistence layer**.", "Stores data in tables: Customers, Vehicles, Rentals, Payments, Maintenance and Admins.", "Ensures **data integrity, consistency and security** using keys and rules."]))
hr()
h3("Technologies Used")
ul("**Frontend:** React, Vite, TypeScript, Tailwind CSS, Recharts.",
   "**Backend:** Python, FastAPI, Pydantic, SQLAlchemy.",
   "**Database:** Supabase PostgreSQL (tested on a local PostgreSQL server).",
   "**AI:** Google Gemini API (optional) with rule-based logic.",
   "**Security:** bcrypt password hashing and JWT login tokens.")
h3("Key Points")
ul(("Follows a **three-tier architecture**:", ["Presentation (React web app)", "Business Logic (FastAPI backend)", "Data (Supabase PostgreSQL)"]),
   "Benefits: **modularity, security, scalability, maintainability** and **ease of future enhancements**.",
   "The same backend can be used by a mobile app or customer portal in the future.")
hr()

h2("11. AI Features")
p("RIDO includes five AI-assisted features on the **AI Intelligence** page:")
ol(("**AI Rental Assistant**", ["The admin types a request like \"I need an SUV for five people for three days under ₹3,000 per day\".", "The assistant suggests suitable available vehicles and prepares a booking draft; the admin confirms the booking."]),
   ("**Smart Search**", ["Search vehicles using normal sentences such as \"Show cars available for the next weekend\".", "The system understands the filters and dates and shows matching available vehicles."]),
   ("**Vehicle Recommendations**", ["Recommends vehicles based on budget, passengers, days, type and transmission.", "Shows a match score out of 100 with a simple explanation."]),
   ("**Dynamic Pricing**", ["Suggests a better daily price for each vehicle based on how often it is booked.", "The price changes only when the admin approves it."]),
   ("**AI Business Insights**", ["Generates a short report on revenue, popular and unused vehicles, customers and maintenance costs.", "Gives simple recommendations for the business."]))
p("**Note:** The important calculations in these features (availability, scores, prices and figures) are done by clear rule-based logic using real data. The Google Gemini API is used only to understand sentences and write explanations when an API key is added. In the current version the features have been tested in rule-based mode; the Gemini connection is implemented but not yet tested with a real API key.")
blank()

h2("12. Expected Outcomes")
p("Upon successful completion, RIDO provides the following results:")
ol(("**Accurate Vehicle Management**", ["Real-time vehicle availability and status.", "Updated records of rates and maintenance history."]),
   ("**Efficient Customer Management**", ["Secure storage of customer details.", "Easy access to rental history."]),
   ("**Smooth Rental Process**", ["Quick bookings with no double bookings.", "Automatic status updates and late fees."]),
   ("**Reliable Payment and Billing**", ["Correct rental cost and balance calculation.", "Payments linked to rentals and printable invoices."]),
   ("**Maintenance Tracking**", ["Service history and costs for each vehicle.", "Alerts for upcoming and overdue services."]),
   ("**Reports and AI Insights**", ["Dashboard and reports on revenue, vehicles and customers.", "AI suggestions for search, pricing and business decisions."]),
   ("**User-Friendly Web Interface**", ["Simple screens for daily work.", "Very little training needed."]))
blank()

h2("13. Future Enhancements")
ol(("**Customer Login and Self-Booking**", ["Allow customers to register, log in and book vehicles online."]),
   ("**Online Payment Gateway**", ["Accept real card, UPI and wallet payments."]),
   ("**Mobile App**", ["Let staff and customers use RIDO from a mobile application."]),
   ("**GPS Tracking**", ["Track rented vehicles live on a map."]),
   ("**Multi-Branch Support**", ["Manage several rental branches from one system."]),
   ("**Advanced Demand Forecasting**", ["Use more data to predict busy periods more accurately."]))
h2("14. Conclusion")
p("RIDO automates and simplifies the complete rental process, from vehicle booking to payment, return and maintenance. By keeping customer, vehicle, rental, payment and maintenance data in one place, the system reduces manual errors, prevents double bookings and makes sure vehicles are serviced on time.")
p("With its three-tier architecture, simple web interface, useful reports and AI-assisted features, RIDO helps rental businesses work more efficiently and make better decisions. Future enhancements such as customer login, online payments and a mobile app can make it an even more complete solution for modern vehicle rental businesses.")

# ----------------------------------------------------------------- XML helpers
TNR = '<w:rFonts w:ascii="Times New Roman" w:eastAsia="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
CN = '<w:rFonts w:ascii="Courier New" w:eastAsia="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>'
SZ = lambda s: f'<w:sz w:val="{s}"/><w:szCs w:val="{s}"/>'
NOBDR = '<w:pBdr><w:top w:val="nil"/><w:left w:val="nil"/><w:bottom w:val="nil"/><w:right w:val="nil"/><w:between w:val="nil"/></w:pBdr><w:spacing w:line="240" w:lineRule="auto"/>'


def runs(text, size=36, font=TNR, color=True):
    out = []
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        bold = part.startswith("**")
        code = part.startswith("`")
        t = part[2:-2] if bold else part[1:-1] if code else part
        rpr = (CN if code else font) + ("<w:b/>" if bold else "") + ('<w:color w:val="000000"/>' if color else "") + SZ(size)
        out.append(f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{escape(t)}</w:t></w:r>')
    return "".join(out)


def para(ppr, body):
    return f"<w:p><w:pPr>{ppr}</w:pPr>{body}</w:p>"


def styled(style, text, size, jc=True):
    j = '<w:jc w:val="both"/>' if jc else ""
    return para(f'<w:pStyle w:val="{style}"/>{j}<w:rPr>{SZ(size)}</w:rPr>', f'<w:r><w:rPr>{SZ(size)}</w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>')


def body_p(text):
    return para(f'{NOBDR}<w:jc w:val="both"/><w:rPr>{TNR}<w:color w:val="000000"/>{SZ(36)}</w:rPr>', runs(text))


def list_p(text, num_id, lvl):
    return para(f'<w:numPr><w:ilvl w:val="{lvl}"/><w:numId w:val="{num_id}"/></w:numPr>{NOBDR}<w:jc w:val="both"/><w:rPr>{TNR}<w:color w:val="000000"/>{SZ(36)}</w:rPr>', runs(text))


HR = '<w:p><w:pPr><w:jc w:val="both"/></w:pPr><w:r><w:pict><v:rect id="_x0000_i{n}" style="width:0;height:1.5pt" o:hralign="center" o:hrstd="t" o:hr="t" fillcolor="#a0a0a0" stroked="f"/></w:pict></w:r></w:p>'
TEXT_W_EMU = int((12240 - 1440) / 1440 * 914400)  # page width minus 0.5" margins
MAX_H_EMU = int(8.6 * 914400)

# ----------------------------------------------------------------- build
work = tempfile.mkdtemp(prefix="rido-simple-")
try:
    with zipfile.ZipFile(REF) as z:
        z.extractall(work)
    doc_path = os.path.join(work, "word", "document.xml")
    doc = open(doc_path, encoding="utf-8").read()
    head = doc[: doc.index("<w:body>") + len("<w:body>")]
    sect = re.search(r"<w:sectPr\b.*?</w:sectPr>", doc, re.S).group(0)

    numbering_path = os.path.join(work, "word", "numbering.xml")
    numbering = open(numbering_path, encoding="utf-8").read()
    rels_path = os.path.join(work, "word", "_rels", "document.xml.rels")
    rels = open(rels_path, encoding="utf-8").read()
    # drop the original images and their relationships
    for m in re.findall(r'<Relationship Id="(rId\d+)" Type="[^"]*/image" Target="(media/[^"]+)"/>', rels):
        rels = rels.replace(re.search(rf'<Relationship Id="{m[0]}"[^>]*/>', rels).group(0), "")
        os.remove(os.path.join(work, "word", m[1]))

    new_nums, next_num, next_rid, img_id, hr_n = [], 200, 200, 100, 3000
    xml = []
    for b in B:
        kind = b[0]
        if kind == "title":
            xml.append(styled("Title", b[1], 72))
        elif kind == "h1":
            xml.append(styled("Heading1", b[1], 52, jc=False))
        elif kind == "big":
            xml.append(para(f"<w:rPr>{SZ(40)}</w:rPr>", f'<w:r><w:rPr>{SZ(40)}</w:rPr><w:t xml:space="preserve">{escape(b[1])}</w:t></w:r>'))
        elif kind == "h2":
            xml.append(styled("Heading2", b[1], 52))
        elif kind == "h3":
            xml.append(styled("Heading3", b[1], 40))
        elif kind == "h4":
            xml.append(styled("Heading4", b[1], 36, jc=False))
        elif kind == "p":
            xml.append(body_p(b[1]))
        elif kind == "blank":
            xml.append("<w:p/>")
        elif kind == "hr":
            hr_n += 1
            xml.append(HR.format(n=hr_n))
        elif kind in ("ol", "ul"):
            # abstract 19: decimal with circle sub-bullets; abstract 0: filled bullet with circle sub-bullets
            abstract = 19 if kind == "ol" else 0
            num_id = next_num
            next_num += 1
            new_nums.append(f'<w:num w:numId="{num_id}"><w:abstractNumId w:val="{abstract}"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>')
            for item in b[1]:
                if isinstance(item, tuple):
                    xml.append(list_p(item[0], num_id, 0))
                    for sub in item[1]:
                        xml.append(list_p(sub, num_id, 1))
                else:
                    xml.append(list_p(item, num_id, 0))
        elif kind == "img":
            name, pct = b[1], b[2]
            data = open(os.path.join(FIGS, name), "rb").read()
            w_px, h_px = struct.unpack(">II", data[16:24])
            cx = int(TEXT_W_EMU * pct / 100)
            cy = int(cx * h_px / w_px)
            if cy > MAX_H_EMU:
                cy = MAX_H_EMU
                cx = int(cy * w_px / h_px)
            target = f"rido_{name}"
            shutil.copy(os.path.join(FIGS, name), os.path.join(work, "word", "media", target))
            rid = f"rId{next_rid}"
            next_rid += 1
            img_id += 1
            rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{target}"/></Relationships>')
            xml.append(
                f'<w:p><w:pPr><w:jc w:val="center"/><w:rPr>{SZ(36)}</w:rPr></w:pPr><w:r><w:rPr><w:noProof/></w:rPr><w:drawing>'
                f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
                f'<wp:docPr id="{img_id}" name="{escape(name)}" descr="{escape(name.replace("fig-", "").replace(".png", ""))} diagram"/><wp:cNvGraphicFramePr/>'
                f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{img_id}" name="{escape(name)}"/><pic:cNvPicPr/></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')

    open(doc_path, "w", encoding="utf-8").write(head + "".join(xml) + sect + "</w:body></w:document>")
    numbering = numbering.replace("</w:numbering>", "".join(new_nums) + "</w:numbering>")
    open(numbering_path, "w", encoding="utf-8").write(numbering)
    open(rels_path, "w", encoding="utf-8").write(rels)

    # document properties
    core_path = os.path.join(work, "docProps", "core.xml")
    if os.path.exists(core_path):
        core = open(core_path, encoding="utf-8").read()
        core = re.sub(r"<dc:title>.*?</dc:title>", "<dc:title>RIDO – Vehicle Rental Management System</dc:title>", core)
        if "<dc:title>" not in core:
            core = core.replace("</cp:coreProperties>", "<dc:title>RIDO – Vehicle Rental Management System</dc:title></cp:coreProperties>")
        open(core_path, "w", encoding="utf-8").write(core)

    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zout:
        # [Content_Types].xml first, then the rest; files only (no folder entries)
        names = []
        for root, _, files in os.walk(work):
            for f in files:
                names.append(os.path.relpath(os.path.join(root, f), work))
        names.sort(key=lambda n: (n != "[Content_Types].xml", n))
        for n in names:
            zout.write(os.path.join(work, n), n)
    print(f"wrote {OUT}: {len(xml)} paragraphs, {len(new_nums)} lists")
finally:
    shutil.rmtree(work, ignore_errors=True)
