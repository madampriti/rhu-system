import sqlite3
import hashlib
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
import os

DATABASE = 'rhu_system.db'

def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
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
    
    admin_pass = hashlib.sha256('admin123'.encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO users (username, password, full_name, role) VALUES (?, ?, ?, ?)",
              ('admin', admin_pass, 'Administrator', 'admin'))
    
    conn.commit()
    conn.close()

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
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: Arial, sans-serif; background: #f0f4f8; }}
        .header {{ background: #2c5f2d; color: white; padding: 15px 20px; overflow: auto; }}
        .header h2 {{ float: left; }}
        .nav {{ float: left; margin-left: 50px; margin-top: 5px; }}
        .nav a {{ color: white; text-decoration: none; margin: 0 10px; padding: 5px 10px; }}
        .user-info {{ float: right; margin-top: 5px; }}
        .container {{ max-width: 1200px; margin: 20px auto; padding: 20px; background: white; border-radius: 10px; }}
        .btn {{ background: #2c5f2d; color: white; padding: 8px 15px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 5px; }}
        .btn-danger {{ background: #c0392b; }}
        .btn-warning {{ background: #f39c12; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
        th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
        th {{ background: #2c5f2d; color: white; }}
        input, select {{ width: 100%; padding: 8px; margin: 5px 0 15px 0; border: 1px solid #ddd; border-radius: 5px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px; }}
        .stat-card {{ background: #2c5f2d; color: white; padding: 20px; border-radius: 10px; text-align: center; }}
        .stat-number {{ font-size: 32px; font-weight: bold; }}
        h2 {{ margin-bottom: 20px; }}
    </style>
</head>
<body>
    <div class="header">
        <h2>🏥 RHU System</h2>
        <div class="nav">
            <a href="/">Dashboard</a>
            <a href="/patients">Patients</a>
            <a href="/logout">Logout</a>
        </div>
        <div class="user-info">
            Welcome, {self.get_user_name()}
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
            conn = sqlite3.connect(DATABASE)
            c = conn.cursor()
            c.execute("SELECT id FROM users WHERE id=?", (session_id,))
            user = c.fetchone()
            conn.close()
            return user is not None
        return False
    
    def get_user_name(self):
        session_id = self.get_session()
        if session_id:
            conn = sqlite3.connect(DATABASE)
            c = conn.cursor()
            c.execute("SELECT full_name FROM users WHERE id=?", (session_id,))
            user = c.fetchone()
            conn.close()
            return user[0] if user else 'User'
        return 'User'
    
    def do_GET(self):
        path = self.path.split('?')[0]
        
        if not self.is_logged_in() and path not in ['/login']:
            self.redirect('/login')
            return
        
        if path == '/login':
            content = '''
            <h2>Login</h2>
            <form method="POST" action="/login">
                <div class="form-group"><label>Username:</label><input type="text" name="username" required></div>
                <div class="form-group"><label>Password:</label><input type="password" name="password" required></div>
                <button type="submit" class="btn">Login</button>
            </form>
            <p>Demo: admin / admin123</p>
            '''
            self.send_html(content)
            return
        
        if path == '/' or path == '/dashboard':
            conn = sqlite3.connect(DATABASE)
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM patients")
            total_patients = c.fetchone()[0]
            conn.close()
            
            content = f'''
            <h2>Dashboard</h2>
            <div class="stats">
                <div class="stat-card"><div class="stat-number">{total_patients}</div>Total Patients</div>
            </div>
            <div>
                <a href="/patients/add" class="btn">Register Patient</a>
                <a href="/patients" class="btn">View Patients</a>
            </div>
            '''
            self.send_html(content)
            return
        
        if path == '/patients':
            conn = sqlite3.connect(DATABASE)
            c = conn.cursor()
            c.execute("SELECT * FROM patients ORDER BY id DESC")
            patients = c.fetchall()
            conn.close()
            
            rows = ""
            for p in patients:
                rows += f'<tr><td>{p[0]}</td><td>{p[1]} {p[2]}</td><td>{p[4]}</td><td>{p[5] or ""}</td><td>{p[6] or ""}</td><td><a href="/patients/delete/{p[0]}" class="btn btn-danger" onclick="return confirm(\'Delete?\')">Delete</a></td></tr>'
            
            if not rows:
                rows = '<tr><td colspan="6">No patients found</td></tr>'
            
            content = f'''
            <h2>Patient Records</h2>
            <a href="/patients/add" class="btn">Add Patient</a>
            <a href="/" class="btn">Back</a>
            <table>
                <thead><tr><th>ID</th><th>Name</th><th>Gender</th><th>Barangay</th><th>Contact</th><th>Action</th></tr></thead>
                <tbody>{rows}</tbody>
            </table>
            '''
            self.send_html(content)
            return
        
        if path == '/patients/add':
            content = '''
            <h2>Add Patient</h2>
            <form method="POST" action="/patients/add">
                <div class="form-group"><label>First Name:</label><input type="text" name="first_name" required></div>
                <div class="form-group"><label>Last Name:</label><input type="text" name="last_name" required></div>
                <div class="form-group"><label>Birth Date:</label><input type="date" name="birth_date" required></div>
                <div class="form-group"><label>Gender:</label><select name="gender"><option>Male</option><option>Female</option></select></div>
                <div class="form-group"><label>Barangay:</label><input type="text" name="barangay"></div>
                <div class="form-group"><label>Contact:</label><input type="text" name="contact"></div>
                <button type="submit" class="btn">Save</button>
                <a href="/patients" class="btn">Cancel</a>
            </form>
            '''
            self.send_html(content)
            return
        
        if path.startswith('/patients/delete/'):
            pid = path.split('/')[-1]
            conn = sqlite3.connect(DATABASE)
            c = conn.cursor()
            c.execute("DELETE FROM patients WHERE id=?", (pid,))
            conn.commit()
            conn.close()
            self.redirect('/patients')
            return
        
        if path == '/logout':
            self.clear_session()
            return
        
        self.redirect('/dashboard')
    
    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        data = self.rfile.read(length).decode()
        params = dict(urllib.parse.parse_qsl(data))
        
        if self.path == '/login':
            conn = sqlite3.connect(DATABASE)
            c = conn.cursor()
            pwd_hash = hashlib.sha256(params['password'].encode()).hexdigest()
            c.execute("SELECT id FROM users WHERE username=? AND password=?", (params['username'], pwd_hash))
            user = c.fetchone()
            conn.close()
            
            if user:
                self.set_session(str(user[0]))
            else:
                content = '<div class="alert">Invalid login</div><a href="/login">Try again</a>'
                self.send_html(content)
            return
        
        if self.path == '/patients/add':
            conn = sqlite3.connect(DATABASE)
            c = conn.cursor()
            c.execute("INSERT INTO patients (first_name, last_name, birth_date, gender, barangay, contact) VALUES (?,?,?,?,?,?)",
                      (params['first_name'], params['last_name'], params['birth_date'], params['gender'], 
                       params.get('barangay', ''), params.get('contact', '')))
            conn.commit()
            conn.close()
            self.redirect('/patients')
            return

def run_server():
    port = int(os.environ.get("PORT", 8000))
    server = HTTPServer(('0.0.0.0', port), RHUHandler)
    print("=" * 50)
    print("✅ RHU SYSTEM IS RUNNING!")
    print("=" * 50)
    print(f"🌐 Open: http://localhost:{port}")
    print("🔐 Login: admin / admin123")
    print("=" * 50)
    server.serve_forever()

if __name__ == '__main__':
    run_server()
