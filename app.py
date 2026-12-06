from flask import Flask, jsonify, render_template, request
from database import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)

# ==========================================
#      THE BACKEND BOUNCER (SECURITY)
# ==========================================
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 1. Check if the browser sent an ID badge
        user_id = request.headers.get('X-User-Id')
        if not user_id:
            return jsonify({"error": "Unauthorized. Who are you?"}), 401
        
        # 2. Verify with the database that this user is ACTUALLY an Admin
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT role FROM Users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        cursor.close()
        connection.close()

        if not user or user['role'] != 'Admin':
            return jsonify({"error": "🚨 SECURE AREA: Admin clearance required!"}), 403
            
        return f(*args, **kwargs)
    return decorated_function

# ==========================================
#         FRONTEND PAGE ROUTES
# ==========================================
@app.route('/')
def home(): return render_template('index.html')

@app.route('/login')
def login_page(): return render_template('login.html')

@app.route('/admin')
def admin_page(): return render_template('admin.html')

# ==========================================
#         AUTHENTICATION ROUTES
# ==========================================
@app.route('/api/signup', methods=['POST'])
def api_signup():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM Users WHERE email = %s", (data['email'],))
        if cursor.fetchone():
            return jsonify({"error": "Email already exists!"}), 400
        
        # 🔒 CRYPTOGRAPHIC HASHING: Scramble the password before saving!
        hashed_pw = generate_password_hash(data['password'])
        
        # If the email is admin@test.com, make them an Admin! Otherwise, Customer.
        role = 'Admin' if data['email'] == 'admin@test.com' else 'Customer'
        
        cursor.execute("INSERT INTO Users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)", 
                       (data['name'], data['email'], hashed_pw, role))
        connection.commit()
        
        cursor.execute("SELECT * FROM Users WHERE email = %s", (data['email'],))
        new_user = cursor.fetchone()
        
        return jsonify({"message": "Account created!", "user_id": new_user['user_id'], "name": new_user['name'], "role": new_user['role']}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        connection.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM Users WHERE email = %s", (data['email'],))
        user = cursor.fetchone()
        
        # 🔒 Check if the typed password matches the scrambled hash in the database
        if user and check_password_hash(user['password_hash'], data['password']):
            return jsonify({"message": "Login successful!", "user_id": user['user_id'], "name": user['name'], "role": user['role']}), 200
        else:
            return jsonify({"error": "Invalid email or password."}), 401
    finally:
        cursor.close()
        connection.close()

# ==========================================
#         CUSTOMER BOOKING ROUTES
# ==========================================
@app.route('/api/vehicles', methods=['GET'])
def get_vehicles():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Vehicles WHERE status = 'Available'")
    v = cursor.fetchall()
    cursor.close()
    connection.close()
    return jsonify(v), 200

@app.route('/api/my-bookings', methods=['GET'])
def my_bookings():
    customer_id = request.args.get('user_id')
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    query = """
        SELECT b.booking_id, v.vehicle_id, v.make, v.model 
        FROM Bookings b
        JOIN Vehicles v ON b.vehicle_id = v.vehicle_id
        WHERE b.user_id = %s AND b.booking_status = 'Active'
    """
    cursor.execute(query, (customer_id,))
    b = cursor.fetchall()
    cursor.close()
    connection.close()
    return jsonify(b), 200

@app.route('/api/return', methods=['POST'])
def return_vehicle():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("UPDATE Vehicles SET status = 'Available' WHERE vehicle_id = %s", (data['vehicle_id'],))
    cursor.execute("UPDATE Bookings SET booking_status = 'Completed' WHERE vehicle_id = %s AND booking_status = 'Active'", (data['vehicle_id'],))
    connection.commit()
    cursor.close()
    connection.close()
    return jsonify({"message": "Returned successfully!"}), 200

@app.route('/api/book', methods=['POST'])
def book_vehicle():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT daily_rate FROM Vehicles WHERE vehicle_id = %s", (data['vehicle_id'],))
        vehicle = cursor.fetchone()
        cursor.execute("SELECT DATEDIFF(%s, %s) as days", (data['end_date'], data['start_date']))
        days = cursor.fetchone()['days']
        
        if days <= 0: return jsonify({"error": "Invalid dates!"}), 400
            
        cost = days * vehicle['daily_rate']
        cursor.execute("UPDATE Vehicles SET status = 'Booked' WHERE vehicle_id = %s", (data['vehicle_id'],))
        
        query = "INSERT INTO Bookings (user_id, vehicle_id, start_date, end_date, total_cost, customer_age, driving_license, aadhar_number) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
        cursor.execute(query, (data['user_id'], data['vehicle_id'], data['start_date'], data['end_date'], cost, data.get('age'), data.get('dl'), data.get('aadhar')))
        connection.commit()
        return jsonify({"message": f"Booked! Total: ₹{cost}"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        connection.close()

# ==========================================
#         ADMIN COMMAND CENTER ROUTES
# ==========================================
# Notice the @admin_required tag on every route below!

@app.route('/api/admin/add-vehicle', methods=['POST'])
@admin_required
def add_vehicle():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("INSERT INTO Vehicles (make, model, type, registration_number, model_year, daily_rate) VALUES (%s, %s, %s, %s, %s, %s)", 
                   (data.get('make'), data.get('model'), data.get('type'), data.get('registration_number'), data.get('model_year'), data.get('daily_rate')))
    connection.commit()
    cursor.close()
    connection.close()
    return jsonify({"message": "Vehicle added!"}), 201

@app.route('/api/admin/edit-vehicle', methods=['POST'])
@admin_required
def edit_vehicle():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        query = """
            UPDATE Vehicles 
            SET make=%s, model=%s, type=%s, registration_number=%s, model_year=%s, daily_rate=%s, image_url=%s 
            WHERE vehicle_id=%s
        """
        cursor.execute(query, (
            data.get('make'), data.get('model'), data.get('type'), 
            data.get('registration_number'), data.get('model_year'), 
            data.get('daily_rate'), data.get('image_url'), data.get('vehicle_id')
        ))
        connection.commit()
        return jsonify({"message": "Vehicle updated successfully!"}), 200
    except Exception as e:
        connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        connection.close()

@app.route('/api/admin/users', methods=['GET'])
@admin_required
def get_all_users():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT user_id, name, email, role FROM Users ORDER BY user_id DESC")
    u = cursor.fetchall()
    cursor.close()
    connection.close()
    return jsonify(u), 200

@app.route('/api/admin/vehicles', methods=['GET'])
@admin_required
def get_all_vehicles():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Vehicles ORDER BY vehicle_id DESC")
    v = cursor.fetchall()
    cursor.close()
    connection.close()
    return jsonify(v), 200

@app.route('/api/admin/live-bookings', methods=['GET'])
@admin_required
def get_live_bookings():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    query = """
        SELECT b.booking_id, b.start_date, b.end_date, b.total_cost, b.customer_age, b.driving_license, b.aadhar_number,
               u.name as customer_name, u.email as customer_email,
               v.vehicle_id, v.make, v.model, v.registration_number
        FROM Bookings b JOIN Users u ON b.user_id = u.user_id JOIN Vehicles v ON b.vehicle_id = v.vehicle_id
        WHERE b.booking_status = 'Active' ORDER BY b.booking_id DESC
    """
    cursor.execute(query)
    b = cursor.fetchall()
    cursor.close()
    connection.close()
    return jsonify(b), 200

@app.route('/api/admin/cancel-booking', methods=['POST'])
@admin_required
def admin_cancel_booking():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("UPDATE Bookings SET booking_status = 'Cancelled' WHERE booking_id = %s", (data['booking_id'],))
    cursor.execute("UPDATE Vehicles SET status = 'Available' WHERE vehicle_id = %s", (data['vehicle_id'],))
    connection.commit()
    cursor.close()
    connection.close()
    return jsonify({"message": "Booking cancelled."}), 200
# ==========================================
#         BUSINESS INTELLIGENCE & ANALYTICS
# ==========================================
@app.route('/api/admin/analytics', methods=['GET'])
@admin_required
def admin_analytics():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        # 1. Calculate Total Revenue (Only from Completed trips)
        cursor.execute("SELECT SUM(total_cost) as total_revenue FROM Bookings WHERE booking_status = 'Completed'")
        rev_result = cursor.fetchone()
        revenue = rev_result['total_revenue'] if rev_result['total_revenue'] else 0

        # 2. Count Active Trips
        cursor.execute("SELECT COUNT(*) as active_trips FROM Bookings WHERE booking_status = 'Active'")
        active_trips = cursor.fetchone()['active_trips']

        # 3. Count Total Customers
        cursor.execute("SELECT COUNT(*) as total_customers FROM Users WHERE role = 'Customer'")
        customers = cursor.fetchone()['total_customers']

        # 4. Fleet Utilization (Grouped for the Pie Chart)
        cursor.execute("SELECT status, COUNT(*) as count FROM Vehicles GROUP BY status")
        fleet = cursor.fetchall()
        
        return jsonify({
            "revenue": revenue,
            "active_trips": active_trips,
            "customers": customers,
            "fleet": fleet
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        connection.close()
@app.route('/api/admin/maintenance', methods=['POST'])
@admin_required
def set_maintenance():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        # Move vehicle to Maintenance mode
        cursor.execute("UPDATE Vehicles SET status = 'Maintenance' WHERE vehicle_id = %s", (data['vehicle_id'],))
        # Log the maintenance event
        cursor.execute("INSERT INTO Maintenance_Log (vehicle_id, service_notes, cost) VALUES (%s, %s, %s)", 
                       (data['vehicle_id'], data['notes'], data['cost']))
        connection.commit()
        return jsonify({"message": "Vehicle moved to maintenance."}), 200
    finally:
        cursor.close()
        connection.close()
@app.route('/api/admin/finish-maintenance', methods=['POST'])
@admin_required
def finish_maintenance():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        # Move vehicle back to Available
        cursor.execute("UPDATE Vehicles SET status = 'Available' WHERE vehicle_id = %s", (data['vehicle_id'],))
        connection.commit()
        return jsonify({"message": "Vehicle is washed, repaired, and back in service!"}), 200
    except Exception as e:
        connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        connection.close()
# --- NEW RULE: Handle Customer Support Queries ---
@app.route('/api/support', methods=['POST'])
def submit_support():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        query = "INSERT INTO Support_Tickets (name, email, issue_type, message) VALUES (%s, %s, %s, %s)"
        cursor.execute(query, (data['name'], data['email'], data['issue_type'], data['message']))
        connection.commit()
        return jsonify({"message": "Ticket submitted! Our 24/7 team will email you shortly."}), 200
    except Exception as e:
        connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        connection.close()
@app.route('/api/admin/support-tickets', methods=['GET'])
@admin_required
def get_support_tickets():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        # Fetch tickets, showing the newest ones first
        cursor.execute("SELECT * FROM Support_Tickets ORDER BY ticket_id DESC")
        return jsonify(cursor.fetchall()), 200
    finally:
        cursor.close()
        connection.close()

@app.route('/api/admin/resolve-ticket', methods=['POST'])
@admin_required
def resolve_ticket():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        # Mark the ticket as Resolved
        cursor.execute("UPDATE Support_Tickets SET status = 'Resolved' WHERE ticket_id = %s", (data['ticket_id'],))
        connection.commit()
        return jsonify({"message": "Ticket marked as resolved."}), 200
    except Exception as e:
        connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        connection.close()
@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    data = request.json
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("INSERT INTO Feedback (booking_id, rating) VALUES (%s, %s)", (data['booking_id'], data['rating']))
    connection.commit()
    cursor.close()
    connection.close()
    return jsonify({"message": "Thank you for your feedback!"}), 200
if __name__ == '__main__':
    app.run(debug=True)