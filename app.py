import sqlite3
import hashlib
import os
import psycopg2
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse

# Get database URL from Railway (PostgreSQL) or fallback to SQLite for local development
DATABASE_URL = os.environ.get('DATABASE_URL')

def get_db_connection():
    """Get database connection - works with both PostgreSQL (Railway) and SQLite (local)"""
    if DATABASE_URL:
        return psycopg2.connect(DATABASE_URL)
    else:
        return sqlite3.connect('rhu_system.db')

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    if DATABASE_URL:
        # PostgreSQL syntax
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT DEFAULT 'user'
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS patients (
            id SERIAL PRIMARY KEY,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            birth_date TEXT,
            gender TEXT,
            barangay TEXT,
            contact TEXT,
            philhealth TEXT
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS inventory (
            id SERIAL PRIMARY KEY,
            item_name TEXT NOT NULL,
            category TEXT,
            quantity INTEGER DEFAULT 0,
            unit TEXT,
            expiry_date TEXT,
            reorder_level INTEGER DEFAULT 10
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS consultations (
            id SERIAL PRIMARY KEY,
            patient_id INTEGER,
            patient_name TEXT,
            date TEXT,
            diagnosis TEXT,
            prescription TEXT,
            blood_pressure TEXT,
            temperature TEXT,
            weight TEXT,
            doctor TEXT
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS vaccinations (
            id SERIAL PRIMARY KEY,
            patient_id INTEGER,
            patient_name TEXT,
            vaccine_name TEXT,
            dose_number INTEGER,
            date_given TEXT,
            next_dose TEXT,
            administered_by TEXT
        )''')
        
        # Create admin user for PostgreSQL
        c.execute("SELECT id FROM users WHERE username = 'admin'")
        admin_exists = c.fetchone()
        if not admin_exists:
            admin_pass = hashlib.sha256('admin123'.encode()).hexdigest()
            c.execute("INSERT INTO users (username, password, full_name, role) VALUES (%s, %s, %s, %s)",
                      ('admin', admin_pass, 'Administrator', 'admin'))
    else:
        # SQLite syntax
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            full_name TEXT,
            role TEXT
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT,
            last_name TEXT,
            birth_date TEXT,
            gender TEXT,
            barangay TEXT,
            contact TEXT,
            philhealth TEXT
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT,
            category TEXT,
            quantity INTEGER,
            unit TEXT,
            expiry_date TEXT,
            reorder_level INTEGER
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS consultations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            patient_name TEXT,
            date TEXT,
            diagnosis TEXT,
            prescription TEXT,
            blood_pressure TEXT,
            temperature TEXT,
            weight TEXT,
            doctor TEXT
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS vaccinations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            patient_name TEXT,
            vaccine_name TEXT,
            dose_number INTEGER,
            date_given TEXT,
            next_dose TEXT,
            administered_by TEXT
        )''')
        
        # Create admin user for SQLite
        admin_pass = hashlib.sha256('admin123'.encode()).hexdigest()
        c.execute("INSERT OR IGNORE INTO users (username, password, full_name, role) VALUES (?, ?, ?, ?)",
                  ('admin', admin_pass, 'Administrator', 'admin'))
    
    conn.commit()
    conn.close()

def execute_query(query, params=None, fetch_one=False, fetch_all=False):
    conn = get_db_connection()
    c = conn.cursor()
    
    # Convert ? placeholders to %s for PostgreSQL
    if DATABASE_URL:
        query = query.replace('?', '%s')
    
    try:
        if params:
            c.execute(query, params)
        else:
            c.execute(query)
        
        result = None
        if fetch_one:
            result = c.fetchone()
        elif fetch_all:
            result = c.fetchall()
        
        conn.commit()
        return result
    finally:
        conn.close()

# Initialize database
init_db()

class RHUHandler(BaseHTTPRequestHandler):
    
    def log_message(self, format, *args):
        pass
    
    def send_html(self, content):
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        
        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>RHU System</title>
    <meta charset="UTF-8">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: Arial, sans-serif; background: #f0f4f8; }}
        .header {{ background: #2c5f2d; color: white; padding: 15px 20px; overflow: auto; }}
        .header h2 {{ float: left; }}
        .nav {{ float: left; margin-left: 50px; margin-top: 5px; }}
        .nav a {{ color: white; text-decoration: none; margin: 0 10px; padding: 5px 10px; }}
        .nav a:hover {{ background: #1a3a1a; border-radius: 3px; }}
        .user-info {{ float: right; margin-top: 5px; }}
        .user-info a {{ color: white; }}
        .container {{ max-width: 1200px; margin: 20px auto; padding: 20px; background: white; border-radius: 10px; min-height: 500px; }}
        .btn {{ background: #2c5f2d; color: white; padding: 8px 15px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 5px; border: none; cursor: pointer; }}
        .btn-danger {{ background: #c0392b; }}
        .btn-warning {{ background: #f39c12; }}
        .btn-info {{ background: #3498db; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
        th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
        th {{ background: #2c5f2d; color: white; }}
        input, select, textarea {{ width: 100%; padding: 8px; margin: 5px 0 15px 0; border: 1px solid #ddd; border-radius: 5px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px; }}
        .stat-card {{ background: #2c5f2d; color: white; padding: 20px; border-radius: 10px; text-align: center; }}
        .stat-number {{ font-size: 32px; font-weight: bold; }}
        .search-box {{ margin-bottom: 20px; padding: 15px; background: #f8f9fa; border-radius: 5px; }}
        h2 {{ margin-bottom: 20px; }}
        .low-stock {{ background: #fff3cd; }}
        .form-group {{ margin-bottom: 15px; }}
        label {{ font-weight: bold; display: block; margin-bottom: 5px; }}
        .alert {{ padding: 10px; background: #d4edda; border-radius: 5px; margin-bottom: 15px; }}
    </style>
</head>
<body>
    <div class="header">
        <h2>🏥 RHU System</h2>
        <div class="nav">
            <a href="/">Dashboard</a>
            <a href="/patients">Patients</a>
            <a href="/inventory">Inventory</a>
            <a href="/consultations">Consultations</a>
            <a href="/vaccinations">Vaccinations</a>
            <a href="/users">Users</a>
            <a href="/reports">Reports</a>
        </div>
        <div class="user-info">
            Welcome, {self.get_user_name()} | <a href="/logout">Logout</a>
        </div>
    </div>
    <div class="container">
        {content}
    </div>
</body>
</html>"""
        self.wfile.write(html.encode())
    
    def redirect(self, location):
        self.send_response(302)
        self.send_header('Location', location)
        self.end_headers()
    
    def get_session(self):
        cookie = self.headers.get('Cookie', '')
        if 'session=' in cookie:
            return cookie.split('session=')[1].split(';')[0]
        return None
    
    def set_session(self, user_id):
        self.send_response(302)
        self.send_header('Set-Cookie', f'session={user_id}; Path=/')
        self.send_header('Location', '/')
        self.end_headers()
    
    def clear_session(self):
        self.send_response(302)
        self.send_header('Set-Cookie', 'session=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT')
        self.send_header('Location', '/login')
        self.end_headers()
    
    def is_logged_in(self):
        session_id = self.get_session()
        if session_id:
            result = execute_query("SELECT id FROM users WHERE id=?", (session_id,), fetch_one=True)
            return result is not None
        return False
    
    def get_user_name(self):
        session_id = self.get_session()
        if session_id:
            result = execute_query("SELECT full_name FROM users WHERE id=?", (session_id,), fetch_one=True)
            return result[0] if result else 'User'
        return 'User'
    
    def get_user_role(self):
        session_id = self.get_session()
        if session_id:
            result = execute_query("SELECT role FROM users WHERE id=?", (session_id,), fetch_one=True)
            return result[0] if result else 'user'
        return 'user'
    
    def calculate_age(self, birth_date):
        if not birth_date:
            return 0
        try:
            today = datetime.now().date()
            birth = datetime.strptime(birth_date, '%Y-%m-%d').date()
            return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
        except:
            return 0
    
    def do_GET(self):
        path = self.path.split('?')[0]
        query_params = {}
        if '?' in self.path:
            params = self.path.split('?')[1].split('&')
            for p in params:
                if '=' in p:
                    k, v = p.split('=', 1)
                    query_params[k] = v
        
        if not self.is_logged_in() and path not in ['/login']:
            self.redirect('/login')
            return
        
        # LOGIN PAGE
        if path == '/login':
            content = '''
            <h2>Login to RHU System</h2>
            <form method="POST" action="/login" style="max-width: 400px;">
                <div class="form-group">
                    <label>Username:</label>
                    <input type="text" name="username" required>
                </div>
                <div class="form-group">
                    <label>Password:</label>
                    <input type="password" name="password" required>
                </div>
                <button type="submit" class="btn">Login</button>
            </form>
            <p style="margin-top: 20px;"><strong>Demo:</strong> admin / admin123</p>
            '''
            self.send_html(content)
            return
        
        # DASHBOARD
        if path == '/' or path == '/dashboard':
            total_patients = execute_query("SELECT COUNT(*) FROM patients", fetch_one=True)[0]
            total_items = execute_query("SELECT COUNT(*) FROM inventory", fetch_one=True)[0]
            total_consults = execute_query("SELECT COUNT(*) FROM consultations", fetch_one=True)[0]
            low_stock = execute_query("SELECT COUNT(*) FROM inventory WHERE quantity <= reorder_level", fetch_one=True)[0]
            
            content = f'''
            <h2>Dashboard</h2>
            <div class="stats">
                <div class="stat-card"><div class="stat-number">{total_patients}</div><div>Total Patients</div></div>
                <div class="stat-card"><div class="stat-number">{total_consults}</div><div>Consultations</div></div>
                <div class="stat-card"><div class="stat-number">{total_items}</div><div>Inventory Items</div></div>
                <div class="stat-card"><div class="stat-number">{low_stock}</div><div>Low Stock Alerts</div></div>
            </div>
            <div>
                <a href="/patients/add" class="btn">➕ Register Patient</a>
                <a href="/consultations/add" class="btn">🩺 Add Consultation</a>
                <a href="/vaccinations/add" class="btn">💉 Record Vaccination</a>
                <a href="/inventory/add" class="btn">📦 Add Inventory</a>
                <a href="/users/add" class="btn">👤 Add User</a>
                <a href="/reports/print" class="btn btn-info" onclick="window.print();return false;">🖨️ Print Report</a>
            </div>
            '''
            self.send_html(content)
            return
        
        # PATIENTS LIST with SEARCH
        if path == '/patients':
            search = query_params.get('search', '')
            if search:
                patients = execute_query("SELECT * FROM patients WHERE first_name LIKE ? OR last_name LIKE ? OR barangay LIKE ?", 
                          (f'%{search}%', f'%{search}%', f'%{search}%'), fetch_all=True)
            else:
                patients = execute_query("SELECT * FROM patients ORDER BY id DESC", fetch_all=True)
            
            rows = ""
            if patients:
                for p in patients:
                    age = self.calculate_age(p[3])
                    rows += f'<tr><td>{p[0]}</td><td>{p[1]} {p[2]}</td><td>{age}</td><td>{p[4]}</td><td>{p[5] or ""}</td><td>{p[6] or ""}</td><td><a href="/patients/edit/{p[0]}" class="btn btn-warning">Edit</a> <a href="/patients/delete/{p[0]}" class="btn btn-danger" onclick="return confirm(\'Delete?\')">Delete</a> <a href="/consultations/add?patient_id={p[0]}" class="btn btn-info">Consult</a></td></tr>'
            else:
                rows = '<tr><td colspan="7" style="text-align:center;">No patients found. Click "Add Patient" to register.</td></tr>'
            
            content = f'''
            <h2>Patient Records</h2>
            <div class="search-box">
                <form method="GET" action="/patients">
                    <input type="text" name="search" placeholder="Search by name or barangay..." value="{search}" style="width: 60%;">
                    <button type="submit" class="btn">Search</button>
                    <a href="/patients" class="btn">Clear</a>
                </form>
            </div>
            <a href="/patients/add" class="btn">➕ Add New Patient</a>
            <a href="/" class="btn">Back to Dashboard</a>
            <table>
                <tr><th>ID</th><th>Name</th><th>Age</th><th>Gender</th><th>Barangay</th><th>Contact</th><th>Actions</th></tr>
                {rows}
            </table>
            '''
            self.send_html(content)
            return
        
        # ADD PATIENT FORM
        if path == '/patients/add':
            content = '''
            <h2>Register New Patient</h2>
            <form method="POST" action="/patients/add" style="max-width: 500px;">
                <div class="form-group"><label>First Name:</label><input type="text" name="first_name" required></div>
                <div class="form-group"><label>Last Name:</label><input type="text" name="last_name" required></div>
                <div class="form-group"><label>Birth Date:</label><input type="date" name="birth_date" required></div>
                <div class="form-group"><label>Gender:</label><select name="gender"><option>Male</option><option>Female</option></select></div>
                <div class="form-group"><label>Barangay:</label><input type="text" name="barangay"></div>
                <div class="form-group"><label>Contact Number:</label><input type="text" name="contact"></div>
                <div class="form-group"><label>PhilHealth ID:</label><input type="text" name="philhealth"></div>
                <button type="submit" class="btn">Save Patient</button>
                <a href="/patients" class="btn">Cancel</a>
            </form>
            '''
            self.send_html(content)
            return
        
        # EDIT PATIENT
        if path.startswith('/patients/edit/'):
            pid = path.split('/')[-1]
            p = execute_query("SELECT * FROM patients WHERE id=?", (pid,), fetch_one=True)
            
            if p:
                content = f'''
                <h2>Edit Patient</h2>
                <form method="POST" action="/patients/edit/{pid}" style="max-width: 500px;">
                    <div class="form-group"><label>First Name:</label><input type="text" name="first_name" value="{p[1]}" required></div>
                    <div class="form-group"><label>Last Name:</label><input type="text" name="last_name" value="{p[2]}" required></div>
                    <div class="form-group"><label>Birth Date:</label><input type="date" name="birth_date" value="{p[3]}" required></div>
                    <div class="form-group"><label>Gender:</label><select name="gender"><option {"selected" if p[4]=="Male" else ""}>Male</option><option {"selected" if p[4]=="Female" else ""}>Female</option></select></div>
                    <div class="form-group"><label>Barangay:</label><input type="text" name="barangay" value="{p[5] or ''}"></div>
                    <div class="form-group"><label>Contact:</label><input type="text" name="contact" value="{p[6] or ''}"></div>
                    <div class="form-group"><label>PhilHealth:</label><input type="text" name="philhealth" value="{p[7] or ''}"></div>
                    <button type="submit" class="btn">Update Patient</button>
                    <a href="/patients" class="btn">Cancel</a>
                </form>
                '''
                self.send_html(content)
            else:
                self.redirect('/patients')
            return
        
        # DELETE PATIENT
        if path.startswith('/patients/delete/'):
            pid = path.split('/')[-1]
            execute_query("DELETE FROM patients WHERE id=?", (pid,))
            self.redirect('/patients')
            return
        
        # INVENTORY LIST
        if path == '/inventory':
            items = execute_query("SELECT * FROM inventory ORDER BY id DESC", fetch_all=True)
            
            rows = ""
            if items:
                for i in items:
                    reorder = i[6] if i[6] is not None else 10
                    if i[3] <= reorder:
                        row_class = 'class="low-stock"'
                        status = '⚠️ Low Stock'
                    else:
                        row_class = ''
                        status = '✓ OK'
                    rows += f'<tr {row_class}><td>{i[1]}</td><td>{i[2]}</td><td>{i[3]}</td><td>{i[4]}</td><td>{i[5] or "N/A"}</td><td>{status}</td><td><a href="/inventory/edit/{i[0]}" class="btn btn-warning">Edit</a> <a href="/inventory/delete/{i[0]}" class="btn btn-danger" onclick="return confirm(\'Delete?\')">Delete</a></td></tr>'
            else:
                rows = '<tr><td colspan="7" style="text-align:center;">No inventory items found.</td></tr>'
            
            content = f'''
            <h2>Inventory Management</h2>
            <a href="/inventory/add" class="btn">➕ Add New Item</a>
            <a href="/" class="btn">Back to Dashboard</a>
            <table>
                <tr><th>Item Name</th><th>Category</th><th>Quantity</th><th>Unit</th><th>Expiry Date</th><th>Status</th><th>Actions</th></tr>
                {rows}
            </table>
            '''
            self.send_html(content)
            return
        
        # ADD INVENTORY FORM
        if path == '/inventory/add':
            content = '''
            <h2>Add Inventory Item</h2>
            <form method="POST" action="/inventory/add" style="max-width: 500px;">
                <div class="form-group"><label>Item Name:</label><input type="text" name="item_name" required></div>
                <div class="form-group"><label>Category:</label><select name="category"><option>Medicine</option><option>Vaccine</option><option>Equipment</option><option>Supply</option></select></div>
                <div class="form-group"><label>Quantity:</label><input type="number" name="quantity" required></div>
                <div class="form-group"><label>Unit:</label><input type="text" name="unit" value="pcs"></div>
                <div class="form-group"><label>Expiry Date:</label><input type="date" name="expiry_date"></div>
                <div class="form-group"><label>Reorder Level:</label><input type="number" name="reorder_level" value="10"></div>
                <button type="submit" class="btn">Add to Inventory</button>
                <a href="/inventory" class="btn">Cancel</a>
            </form>
            '''
            self.send_html(content)
            return
        
        # EDIT INVENTORY
        if path.startswith('/inventory/edit/'):
            iid = path.split('/')[-1]
            i = execute_query("SELECT * FROM inventory WHERE id=?", (iid,), fetch_one=True)
            
            if i:
                content = f'''
                <h2>Edit Inventory Item</h2>
                <form method="POST" action="/inventory/edit/{iid}" style="max-width: 500px;">
                    <div class="form-group"><label>Item Name:</label><input type="text" name="item_name" value="{i[1]}" required></div>
                    <div class="form-group"><label>Category:</label><select name="category"><option {"selected" if i[2]=="Medicine" else ""}>Medicine</option><option {"selected" if i[2]=="Vaccine" else ""}>Vaccine</option><option {"selected" if i[2]=="Equipment" else ""}>Equipment</option><option {"selected" if i[2]=="Supply" else ""}>Supply</option></select></div>
                    <div class="form-group"><label>Quantity:</label><input type="number" name="quantity" value="{i[3]}" required></div>
                    <div class="form-group"><label>Unit:</label><input type="text" name="unit" value="{i[4]}"></div>
                    <div class="form-group"><label>Expiry Date:</label><input type="date" name="expiry_date" value="{i[5] or ''}"></div>
                    <div class="form-group"><label>Reorder Level:</label><input type="number" name="reorder_level" value="{i[6] if i[6] else 10}"></div>
                    <button type="submit" class="btn">Update Item</button>
                    <a href="/inventory" class="btn">Cancel</a>
                </form>
                '''
                self.send_html(content)
            else:
                self.redirect('/inventory')
            return
        
        # DELETE INVENTORY
        if path.startswith('/inventory/delete/'):
            iid = path.split('/')[-1]
            execute_query("DELETE FROM inventory WHERE id=?", (iid,))
            self.redirect('/inventory')
            return
        
        # CONSULTATIONS LIST
        if path == '/consultations':
            consults = execute_query("SELECT * FROM consultations ORDER BY id DESC", fetch_all=True)
            
            rows = ""
            if consults:
                for con in consults:
                    rows += f'<tr><td>{con[0]}</td><td>{con[2]}</td><td>{con[3]}</td><td>{con[4]}</td><td>{con[5]}</td><td>{con[9] or ""}</td></tr>'
            else:
                rows = '<tr><td colspan="6" style="text-align:center;">No consultations found.</td></tr>'
            
            content = f'''
            <h2>Consultation Records</h2>
            <a href="/consultations/add" class="btn">➕ Add Consultation</a>
            <a href="/" class="btn">Back to Dashboard</a>
            <table>
                <tr><th>ID</th><th>Patient</th><th>Date</th><th>Diagnosis</th><th>Prescription</th><th>Doctor</th></tr>
                {rows}
            </table>
            '''
            self.send_html(content)
            return
        
        # ADD CONSULTATION FORM
        if path == '/consultations/add':
            patients = execute_query("SELECT id, first_name, last_name FROM patients ORDER BY last_name", fetch_all=True)
            patient_options = '<option value="">Select Patient</option>'
            for p in patients:
                selected = 'selected' if query_params.get('patient_id') == str(p[0]) else ''
                patient_options += f'<option value="{p[0]}" {selected}>{p[1]} {p[2]}</option>'
            
            content = f'''
            <h2>Add Consultation</h2>
            <form method="POST" action="/consultations/add" style="max-width: 500px;">
                <div class="form-group"><label>Patient:</label><select name="patient_id" required>{patient_options}</select></div>
                <div class="form-group"><label>Date:</label><input type="date" name="date" value="{datetime.now().strftime('%Y-%m-%d')}" required></div>
                <div class="form-group"><label>Diagnosis:</label><input type="text" name="diagnosis" required></div>
                <div class="form-group"><label>Prescription:</label><textarea name="prescription" rows="3"></textarea></div>
                <div class="form-group"><label>Blood Pressure:</label><input type="text" name="blood_pressure" placeholder="120/80"></div>
                <div class="form-group"><label>Temperature:</label><input type="text" name="temperature" placeholder="36.5"></div>
                <div class="form-group"><label>Weight (kg):</label><input type="text" name="weight"></div>
                <div class="form-group"><label>Doctor:</label><input type="text" name="doctor" value="Dr. Santos"></div>
                <button type="submit" class="btn">Save Consultation</button>
                <a href="/consultations" class="btn">Cancel</a>
            </form>
            '''
            self.send_html(content)
            return
        
        # VACCINATIONS LIST
        if path == '/vaccinations':
            vax = execute_query("SELECT * FROM vaccinations ORDER BY id DESC", fetch_all=True)
            
            rows = ""
            if vax:
                for v in vax:
                    rows += f'<tr><td>{v[0]}</td><td>{v[2]}</td><td>{v[3]}</td><td>Dose {v[4]}</td><td>{v[5]}</td><td>{v[6] or "Complete"}</td><td>{v[7]}</td></tr>'
            else:
                rows = '<tr><td colspan="7" style="text-align:center;">No vaccination records found.</td></tr>'
            
            content = f'''
            <h2>Vaccination Records</h2>
            <a href="/vaccinations/add" class="btn">➕ Record Vaccination</a>
            <a href="/" class="btn">Back to Dashboard</a>
            <table>
                <tr><th>ID</th><th>Patient</th><th>Vaccine</th><th>Dose</th><th>Date Given</th><th>Next Dose</th><th>Administered By</th></tr>
                {rows}
            </table>
            '''
            self.send_html(content)
            return
        
        # ADD VACCINATION FORM
        if path == '/vaccinations/add':
            patients = execute_query("SELECT id, first_name, last_name FROM patients ORDER BY last_name", fetch_all=True)
            patient_options = '<option value="">Select Patient</option>'
            for p in patients:
                patient_options += f'<option value="{p[0]}">{p[1]} {p[2]}</option>'
            
            content = f'''
            <h2>Record Vaccination</h2>
            <form method="POST" action="/vaccinations/add" style="max-width: 500px;">
                <div class="form-group"><label>Patient:</label><select name="patient_id" required>{patient_options}</select></div>
                <div class="form-group"><label>Vaccine Name:</label><select name="vaccine_name"><option>BCG</option><option>HepB</option><option>DPT</option><option>Polio</option><option>Measles</option><option>COVID-19</option><option>Flu</option></select></div>
                <div class="form-group"><label>Dose Number:</label><input type="number" name="dose_number" value="1" required></div>
                <div class="form-group"><label>Date Given:</label><input type="date" name="date_given" value="{datetime.now().strftime('%Y-%m-%d')}" required></div>
                <div class="form-group"><label>Next Dose Date:</label><input type="date" name="next_dose"></div>
                <div class="form-group"><label>Administered By:</label><input type="text" name="administered_by" value="Nurse"></div>
                <button type="submit" class="btn">Save Vaccination</button>
                <a href="/vaccinations" class="btn">Cancel</a>
            </form>
            '''
            self.send_html(content)
            return
        
        # USERS LIST (Admin only)
        if path == '/users':
            if self.get_user_role() != 'admin':
                content = '<div class="alert">⚠️ Admin access only</div><a href="/" class="btn">Back</a>'
                self.send_html(content)
                return
            
            users = execute_query("SELECT id, username, full_name, role FROM users", fetch_all=True)
            rows = ""
            for u in users:
                if str(u[0]) != self.get_session():
                    rows += f'<tr><td>{u[0]}</td><td>{u[1]}</td><td>{u[2]}</td><td>{u[3]}</td><td><a href="/users/delete/{u[0]}" class="btn btn-danger" onclick="return confirm(\'Delete user?\')">Delete</a></td></tr>'
                else:
                    rows += f'<tr><td>{u[0]}</td><td>{u[1]}</td><td>{u[2]}</td><td>{u[3]}</td><td>Current User</td></tr>'
            
            content = f'''
            <h2>User Management</h2>
            <a href="/users/add" class="btn">➕ Add New User</a>
            <a href="/" class="btn">Back to Dashboard</a>
            <table>
                <tr><th>ID</th><th>Username</th><th>Full Name</th><th>Role</th><th>Action</th></tr>
                {rows}
            </table>
            '''
            self.send_html(content)
            return
        
        # ADD USER FORM
        if path == '/users/add':
            if self.get_user_role() != 'admin':
                self.redirect('/')
                return
            
            content = '''
            <h2>Add New Staff User</h2>
            <form method="POST" action="/users/add" style="max-width: 500px;">
                <div class="form-group"><label>Username:</label><input type="text" name="username" required></div>
                <div class="form-group"><label>Password:</label><input type="password" name="password" required></div>
                <div class="form-group"><label>Full Name:</label><input type="text" name="full_name" required></div>
                <div class="form-group"><label>Role:</label><select name="role"><option>admin</option><option>midwife</option><option>nurse</option><option>doctor</option></select></div>
                <button type="submit" class="btn">Create User</button>
                <a href="/users" class="btn">Cancel</a>
            </form>
            '''
            self.send_html(content)
            return
        
        # DELETE USER
        if path.startswith('/users/delete/'):
            uid = path.split('/')[-1]
            if uid != self.get_session():
                execute_query("DELETE FROM users WHERE id=?", (uid,))
            self.redirect('/users')
            return
        
        # REPORTS
        if path == '/reports':
            total = execute_query("SELECT COUNT(*) FROM patients", fetch_one=True)[0]
            barangay_data = execute_query("SELECT barangay, COUNT(*) FROM patients WHERE barangay IS NOT NULL AND barangay != '' GROUP BY barangay", fetch_all=True)
            monthly = execute_query("SELECT COUNT(*) FROM consultations WHERE date LIKE ?", (f'{datetime.now().strftime("%Y-%m")}%',), fetch_one=True)[0]
            
            barangay_rows = ""
            for b in barangay_data:
                barangay_rows += f'<tr><td>{b[0]}</td><td>{b[1]}</td></tr>'
            
            if not barangay_rows:
                barangay_rows = '<tr><td colspan="2" style="text-align:center;">No data available</td></tr>'
            
            content = f'''
            <h2>Health Reports</h2>
            <div class="stats">
                <div class="stat-card"><div class="stat-number">{total}</div><div>Total Patients</div></div>
                <div class="stat-card"><div class="stat-number">{monthly}</div><div>Consultations This Month</div></div>
            </div>
            <h3>Population by Barangay</h3>
            <td>
                <tr><th>Barangay</th><th>Number of Patients</th></tr>
                {barangay_rows}
            </table>
            <div style="margin-top: 20px;">
                <a href="/reports/print" class="btn btn-info" onclick="window.print();return false;">🖨️ Print Report</a>
                <a href="/" class="btn">Back to Dashboard</a>
            </div>
            '''
            self.send_html(content)
            return
        
        # PRINT REPORT
        if path == '/reports/print':
            patients = execute_query("SELECT first_name, last_name, birth_date, gender, barangay, contact FROM patients", fetch_all=True)
            
            rows = ""
            for p in patients:
                rows += f'53c78eea5e864d53bd5a4dfc0d5b0f23<td colspan="5" style="text-align:center;">No patient data available  </p>
                <button onclick="window.print()" class="btn">🖨️ Print</button>
                <a href="/reports" class="btn">Back</a>
            </div>
            '''
            self.send_html(content)
            return
        
        # LOGOUT
        if path == '/logout':
            self.clear_session()
            return
        
        self.redirect('/dashboard')
    
    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        data = self.rfile.read(length).decode()
        params = dict(urllib.parse.parse_qsl(data))
        
        # LOGIN POST
        if self.path == '/login':
            pwd_hash = hashlib.sha256(params['password'].encode()).hexdigest()
            user = execute_query("SELECT id FROM users WHERE username=? AND password=?", (params['username'], pwd_hash), fetch_one=True)
            
            if user:
                self.set_session(str(user[0]))
            else:
                content = '<div class="alert">Invalid username or password</div><a href="/login" class="btn">Try again</a>'
                self.send_html(content)
            return
        
        # ADD PATIENT POST
        if self.path == '/patients/add':
            execute_query("INSERT INTO patients (first_name, last_name, birth_date, gender, barangay, contact, philhealth) VALUES (?,?,?,?,?,?,?)",
                      (params['first_name'], params['last_name'], params['birth_date'], params['gender'], 
                       params.get('barangay', ''), params.get('contact', ''), params.get('philhealth', '')))
            self.redirect('/patients')
            return
        
        # EDIT PATIENT POST
        if self.path.startswith('/patients/edit/'):
            pid = self.path.split('/')[-1]
            execute_query("UPDATE patients SET first_name=?, last_name=?, birth_date=?, gender=?, barangay=?, contact=?, philhealth=? WHERE id=?",
                      (params['first_name'], params['last_name'], params['birth_date'], params['gender'],
                       params.get('barangay', ''), params.get('contact', ''), params.get('philhealth', ''), pid))
            self.redirect('/patients')
            return
        
        # ADD INVENTORY POST
        if self.path == '/inventory/add':
            execute_query("INSERT INTO inventory (item_name, category, quantity, unit, expiry_date, reorder_level) VALUES (?,?,?,?,?,?)",
                      (params['item_name'], params['category'], int(params['quantity']), params['unit'], 
                       params.get('expiry_date', ''), int(params.get('reorder_level', 10))))
            self.redirect('/inventory')
            return
        
        # EDIT INVENTORY POST
        if self.path.startswith('/inventory/edit/'):
            iid = self.path.split('/')[-1]
            execute_query("UPDATE inventory SET item_name=?, category=?, quantity=?, unit=?, expiry_date=?, reorder_level=? WHERE id=?",
                      (params['item_name'], params['category'], int(params['quantity']), params['unit'],
                       params.get('expiry_date', ''), int(params.get('reorder_level', 10)), iid))
            self.redirect('/inventory')
            return
        
        # ADD CONSULTATION POST
        if self.path == '/consultations/add':
            patient = execute_query("SELECT first_name, last_name FROM patients WHERE id=?", (params['patient_id'],), fetch_one=True)
            patient_name = f"{patient[0]} {patient[1]}" if patient else ''
            
            execute_query("""INSERT INTO consultations 
                        (patient_id, patient_name, date, diagnosis, prescription, blood_pressure, temperature, weight, doctor) 
                        VALUES (?,?,?,?,?,?,?,?,?)""",
                      (params['patient_id'], patient_name, params['date'], params['diagnosis'], 
                       params.get('prescription', ''), params.get('blood_pressure', ''), 
                       params.get('temperature', ''), params.get('weight', ''), params.get('doctor', '')))
            self.redirect('/consultations')
            return
        
        # ADD VACCINATION POST
        if self.path == '/vaccinations/add':
            patient = execute_query("SELECT first_name, last_name FROM patients WHERE id=?", (params['patient_id'],), fetch_one=True)
            patient_name = f"{patient[0]} {patient[1]}" if patient else ''
            
            execute_query("""INSERT INTO vaccinations 
                        (patient_id, patient_name, vaccine_name, dose_number, date_given, next_dose, administered_by) 
                        VALUES (?,?,?,?,?,?,?)""",
                      (params['patient_id'], patient_name, params['vaccine_name'], int(params['dose_number']), 
                       params['date_given'], params.get('next_dose', ''), params.get('administered_by', '')))
            self.redirect('/vaccinations')
            return
        
        # ADD USER POST
        if self.path == '/users/add':
            password_hash = hashlib.sha256(params['password'].encode()).hexdigest()
            try:
                execute_query("INSERT INTO users (username, password, full_name, role) VALUES (?,?,?,?)",
                          (params['username'], password_hash, params['full_name'], params['role']))
            except:
                pass
            self.redirect('/users')
            return

def run_server():
    port = int(os.environ.get("PORT", 8000))
    try:
        server = HTTPServer(('0.0.0.0', port), RHUHandler)
        print("=" * 60)
        print("✅ ENHANCED RHU SYSTEM IS RUNNING!")
        print("=" * 60)
        print(f"🌐 Open browser: http://localhost:{port}")
        print()
        print("🔐 LOGIN CREDENTIALS:")
        print("   Username: admin")
        print("   Password: admin123")
        print()
        if DATABASE_URL:
            print("📦 Connected to PostgreSQL Database (Railway)")
        else:
            print("📦 Connected to SQLite Database (Local)")
        print("=" * 60)
        print("Press Ctrl+C to stop the server")
        print("=" * 60)
        server.serve_forever()
    except OSError as e:
        if "Address already in use" in str(e):
            print(f"\n❌ Port {port} is already in use!")
        else:
            print(f"\n❌ Error: {e}")

if __name__ == '__main__':
    run_server()