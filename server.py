import http.server
import socketserver
import json
import sqlite3
import os
import urllib.parse
from http.cookies import SimpleCookie

PORT = 8000
DB_FILE = "database.sqlite"

# Initialize Database
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            customer_name TEXT,
            customer_phone TEXT,
            items_json TEXT,
            status TEXT,
            total TEXT,
            timestamp TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT,
            quantity REAL,
            unit TEXT,
            threshold REAL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            phone TEXT UNIQUE,
            password TEXT
        )
    ''')
    # Seed inventory if empty
    c.execute("SELECT count(*) FROM inventory")
    if c.fetchone()[0] == 0:
        inventory_items = [
            ("Paneer", 10.0, "kg", 2.0),
            ("Naan Dough", 50.0, "pcs", 10.0),
            ("Mint", 2.0, "kg", 0.5),
            ("Soya Chaap", 15.0, "kg", 3.0),
            ("Chaas", 20.0, "L", 5.0)
        ]
        c.executemany("INSERT INTO inventory (item_name, quantity, unit, threshold) VALUES (?, ?, ?, ?)", inventory_items)
    conn.commit()
    conn.close()

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    
    def check_auth(self):
        if "Cookie" in self.headers:
            cookie = SimpleCookie(self.headers["Cookie"])
            if "admin_session" in cookie and cookie["admin_session"].value == "authenticated":
                return True
        return False

    def get_customer_user(self):
        if "Cookie" in self.headers:
            cookie = SimpleCookie(self.headers["Cookie"])
            if "customer_session" in cookie:
                return urllib.parse.unquote(cookie["customer_session"].value)
        return None

    def send_json_response(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path

        # Protect Admin Pages
        if path == '/admin.html' or path == '/analytics.html' or path == '/inventory.html':
            if not self.check_auth():
                self.send_response(302)
                self.send_header('Location', '/login.html')
                self.end_headers()
                return
                
        # API Routes
        if path == '/api/orders':
            if not self.check_auth():
                return self.send_json_response({"error": "Unauthorized"}, 401)
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT * FROM orders ORDER BY timestamp DESC")
            rows = c.fetchall()
            orders = []
            for r in rows:
                orders.append({
                    "id": r[0],
                    "customer": {"name": r[1], "phone": r[2]},
                    "details": json.loads(r[3]),
                    "status": r[4],
                    "total": r[5],
                    "timestamp": r[6]
                })
            conn.close()
            return self.send_json_response(orders)

        elif path == '/api/my_orders':
            phone = self.get_customer_user()
            if not phone:
                return self.send_json_response({"error": "Unauthorized"}, 401)
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT * FROM orders WHERE customer_phone = ? ORDER BY timestamp DESC", (phone,))
            rows = c.fetchall()
            orders = []
            for r in rows:
                orders.append({
                    "id": r[0],
                    "customer": {"name": r[1], "phone": r[2]},
                    "details": json.loads(r[3]),
                    "status": r[4],
                    "total": r[5],
                    "timestamp": r[6]
                })
            conn.close()
            return self.send_json_response(orders)

        elif path.startswith('/api/orders/'):
            order_id = path.split('/')[-1]
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
            r = c.fetchone()
            conn.close()
            if r:
                return self.send_json_response({
                    "id": r[0],
                    "customer": {"name": r[1], "phone": r[2]},
                    "details": json.loads(r[3]),
                    "status": r[4],
                    "total": r[5],
                    "timestamp": r[6]
                })
            else:
                return self.send_json_response({"error": "Not found"}, 404)

        elif path == '/api/inventory':
            if not self.check_auth():
                return self.send_json_response({"error": "Unauthorized"}, 401)
            conn = sqlite3.connect(DB_FILE)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute("SELECT * FROM inventory")
            rows = c.fetchall()
            inv = [dict(ix) for ix in rows]
            conn.close()
            return self.send_json_response(inv)

        elif path == '/api/analytics':
            if not self.check_auth():
                return self.send_json_response({"error": "Unauthorized"}, 401)
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT count(*) FROM orders")
            total_orders = c.fetchone()[0]
            
            c.execute("SELECT total FROM orders")
            revenue = sum(int(r[0].replace('₹', '')) for r in c.fetchall() if r[0])
            conn.close()
            
            return self.send_json_response({
                "totalOrders": total_orders,
                "revenue": revenue
            })

        # Default static file serving
        return super().do_GET()

    def do_POST(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path

        if path == '/login':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            # Simple hardcoded password for demo purposes
            if data.get('password') == 'owner123':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Set-Cookie', 'admin_session=authenticated; Path=/')
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode('utf-8'))
            else:
                self.send_json_response({"success": False, "error": "Invalid password"}, 401)
            return

        if path == '/api/signup':
            content_length = int(self.headers['Content-Length'])
            data = json.loads(self.rfile.read(content_length).decode('utf-8'))
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            try:
                c.execute("INSERT INTO customers (name, phone, password) VALUES (?, ?, ?)", (data['name'], data['phone'], data['password']))
                conn.commit()
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                cookie_val = urllib.parse.quote(data["phone"])
                self.send_header('Set-Cookie', f'customer_session={cookie_val}; Path=/')
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode('utf-8'))
            except sqlite3.IntegrityError:
                self.send_json_response({"success": False, "error": "Phone number already registered"}, 400)
            conn.close()
            return

        elif path == '/api/customer_login':
            content_length = int(self.headers['Content-Length'])
            data = json.loads(self.rfile.read(content_length).decode('utf-8'))
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT name FROM customers WHERE phone = ? AND password = ?", (data['phone'], data['password']))
            user = c.fetchone()
            conn.close()
            
            if user:
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                cookie_val = urllib.parse.quote(data["phone"])
                self.send_header('Set-Cookie', f'customer_session={cookie_val}; Path=/')
                self.end_headers()
                self.wfile.write(json.dumps({"success": True, "name": user[0]}).encode('utf-8'))
            else:
                self.send_json_response({"success": False, "error": "Invalid phone number or password"}, 401)
            return
            
        elif path == '/api/logout':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Set-Cookie', 'customer_session=; Path=/; Max-Age=0')
            self.end_headers()
            self.wfile.write(json.dumps({"success": True}).encode('utf-8'))
            return

        if path == '/api/orders':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute('''
                INSERT INTO orders (id, customer_name, customer_phone, items_json, status, total, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                data['id'],
                data['customer']['name'],
                data['customer']['phone'],
                json.dumps(data['details']),
                data['status'],
                data['total'],
                data['timestamp']
            ))
            conn.commit()
            conn.close()
            return self.send_json_response({"success": True})

        return self.send_json_response({"error": "Not found"}, 404)

    def do_PUT(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path

        if path.startswith('/api/orders/'):
            if not self.check_auth():
                return self.send_json_response({"error": "Unauthorized"}, 401)
                
            order_id = path.split('/')[-1]
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("UPDATE orders SET status = ? WHERE id = ?", (data['status'], order_id))
            conn.commit()
            conn.close()
            return self.send_json_response({"success": True})
            
        elif path.startswith('/api/inventory/'):
            if not self.check_auth():
                return self.send_json_response({"error": "Unauthorized"}, 401)
                
            item_id = path.split('/')[-1]
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("UPDATE inventory SET quantity = ? WHERE id = ?", (data['quantity'], item_id))
            conn.commit()
            conn.close()
            return self.send_json_response({"success": True})

        return self.send_json_response({"error": "Not found"}, 404)

init_db()
print(f"Starting server on port {PORT}...")
socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("", PORT), CustomHandler) as httpd:
    httpd.serve_forever()
