# FastTrack — Vehicle Rental Management System

A full-stack web application built with **Python (Flask)**, **MySQL**, and **HTML/CSS/JavaScript** for managing vehicle rentals, customer bookings, fleet maintenance, support tickets, and business analytics.

---

## Features

* **Authentication & Role-Based Access:** User registration and login with password hashing (`werkzeug.security`) and protected admin routes.
* **Customer Portal:**
  * Browse real-time available vehicles.
  * Book vehicles with automatic multi-day cost calculation (`DATEDIFF`) and KYC capture.
  * View active bookings, return vehicles, submit ratings, and raise 24/7 support tickets.
* **Admin Command Center:**
  * Add and edit fleet vehicles, monitor live bookings, and cancel reservations.
  * Manage vehicle maintenance cycles and log service notes/costs.
  * Review and resolve customer support tickets.
  * View business intelligence metrics (completed revenue, active trips, customer count, and fleet utilization).

---

## Tech Stack

* **Backend:** Python, Flask, `mysql-connector-python`, `python-dotenv`, Werkzeug
* **Database:** MySQL (`vehicle_rental_db`)
* **Frontend:** HTML, CSS, JavaScript (Jinja2 templates)

---

## Project Structure

```text
vehicle_rental_backend/
├── templates/
│   ├── index.html          # Customer booking & dashboard interface
│   ├── login.html          # Authentication page
│   └── admin.html          # Admin command center & analytics
├── app.py                  # Flask server & REST API routes
├── database.py             # MySQL connection handler
├── requirements.txt        # Python dependencies
├── run_fasttrack.bat       # Windows startup script
└── .gitignore
```

---

## Local Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/shashankgbhandari/fasttrack-vehicle-rental.git](https://github.com/shashankgbhandari/fasttrack-vehicle-rental.git)
   cd fasttrack-vehicle-rental
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Create a `.env` file in the root directory with your MySQL credentials:
   ```env
   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=your_mysql_password
   DB_NAME=vehicle_rental_db
   ```

5. **Run the application:**
   ```bash
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.