from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import sqlite3
import os
from functools import wraps

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed, rely on system env vars

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production-urgently')

# Google Maps API Key
GOOGLE_MAPS_API_KEY = os.environ.get('GOOGLE_MAPS_API_KEY', '')

# Image upload configuration
UPLOAD_FOLDER = os.path.join('static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max

# Delivery fee in INR
DELIVERY_FEE = 49.0

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DATABASE = 'food_ordering.db'

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    # Enable WAL mode for better concurrent performance
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA synchronous=NORMAL')
    conn.execute('PRAGMA cache_size=1000')
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        is_admin INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # Food items table
    c.execute('''CREATE TABLE IF NOT EXISTS food_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        price REAL NOT NULL,
        category TEXT NOT NULL,
        image_url TEXT,
        is_featured INTEGER DEFAULT 0,
        order_count INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # Orders table with delivery_fee column
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        total_amount REAL NOT NULL,
        delivery_fee REAL DEFAULT 49.0,
        status TEXT DEFAULT 'Placed',
        delivery_address TEXT,
        delivery_lat_lng TEXT,
        order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    # Migrate: add delivery_fee column if it doesn't exist
    try:
        c.execute('ALTER TABLE orders ADD COLUMN delivery_fee REAL DEFAULT 49.0')
    except sqlite3.OperationalError:
        pass  # Column already exists

    # Order items table
    c.execute('''CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        food_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id),
        FOREIGN KEY (food_id) REFERENCES food_items(id)
    )''')

    # Create indexes for performance
    c.execute('CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_order_items_food_id ON order_items(food_id)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_food_items_category ON food_items(category)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_food_items_featured ON food_items(is_featured)')

    # Admin user
    c.execute("SELECT * FROM users WHERE username = 'admin'")
    if not c.fetchone():
        admin_password = generate_password_hash('admin123')
        c.execute("INSERT INTO users (username, email, password, is_admin) VALUES (?, ?, ?, ?)",
                  ('admin', 'admin@foodapp.com', admin_password, 1))

    # Demo regular user
    c.execute("SELECT * FROM users WHERE username = 'user1'")
    if not c.fetchone():
        demo_password = generate_password_hash('password123')
        c.execute("INSERT INTO users (username, email, password, is_admin) VALUES (?, ?, ?, ?)",
                  ('user1', 'user1@foodapp.com', demo_password, 0))

    # Sample food items in INR pricing
    c.execute("SELECT COUNT(*) FROM food_items")
    if c.fetchone()[0] == 0:
        sample_foods = [
            ('Margherita Pizza', 'Classic pizza with tomato, mozzarella, and fresh basil', 349, 'Pizza', 'https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=400', 1),
            ('Pepperoni Pizza', 'Loaded with premium pepperoni and extra cheese', 449, 'Pizza', 'https://images.unsplash.com/photo-1628840042765-356cda07504e?w=400', 1),
            ('BBQ Chicken Pizza', 'Smoky BBQ chicken with bell peppers and onions', 499, 'Pizza', 'https://images.unsplash.com/photo-1513104890138-7c749659a591?w=400', 0),
            ('Chicken Burger', 'Grilled chicken with fresh lettuce, tomato and mayo', 249, 'Burger', 'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=400', 1),
            ('Beef Burger', 'Juicy beef patty with special house sauce and cheese', 299, 'Burger', 'https://images.unsplash.com/photo-1550547660-d9450f859349?w=400', 0),
            ('Veggie Burger', 'Crispy veggie patty with fresh garden toppings', 199, 'Burger', 'https://images.unsplash.com/photo-1520072959219-c595dc870360?w=400', 0),
            ('Caesar Salad', 'Fresh romaine lettuce with creamy caesar dressing', 199, 'Salad', 'https://images.unsplash.com/photo-1546793665-c74683f339c1?w=400', 0),
            ('Greek Salad', 'Tomatoes, cucumber, olives, feta cheese and oregano', 229, 'Salad', 'https://images.unsplash.com/photo-1540189549336-e6e99c3679fe?w=400', 0),
            ('Spaghetti Carbonara', 'Creamy pasta with crispy bacon and parmesan cheese', 349, 'Pasta', 'https://images.unsplash.com/photo-1612874742237-6526221588e3?w=400', 1),
            ('Penne Arrabiata', 'Spicy tomato sauce with penne pasta and fresh herbs', 299, 'Pasta', 'https://images.unsplash.com/photo-1621996346565-e3dbc646d9a9?w=400', 0),
            ('Chocolate Cake', 'Rich moist chocolate layer cake with ganache', 179, 'Dessert', 'https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=400', 0),
            ('Tiramisu', 'Classic Italian coffee-flavored dessert with mascarpone', 199, 'Dessert', 'https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?w=400', 1),
            ('Gulab Jamun', 'Soft milk dumplings soaked in rose-flavored sugar syrup', 99, 'Dessert', 'https://images.unsplash.com/photo-1601303516534-bf4c56e217a8?w=400', 0),
            ('Coca Cola', 'Chilled refreshing cola drink 500ml', 79, 'Beverage', 'https://images.unsplash.com/photo-1554866585-cd94860890b7?w=400', 0),
            ('Fresh Orange Juice', 'Cold-pressed fresh orange juice 500ml', 99, 'Beverage', 'https://images.unsplash.com/photo-1600271886742-f049cd451bba?w=400', 0),
            ('Mango Lassi', 'Creamy blended mango yogurt drink 400ml', 129, 'Beverage', 'https://images.unsplash.com/photo-1534353341168-7fb2d76ad1e5?w=400', 1),
            ('Butter Chicken', 'Tender chicken in rich, creamy tomato-butter sauce', 399, 'Indian', 'https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=400', 1),
            ('Paneer Tikka Masala', 'Grilled cottage cheese in spiced masala gravy', 349, 'Indian', 'https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=400', 1),
            ('Dal Makhani', 'Slow-cooked black lentils in butter and cream', 249, 'Indian', 'https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=400', 0),
            ('Veg Fried Rice', 'Wok-tossed rice with fresh vegetables and soy sauce', 199, 'Chinese', 'https://images.unsplash.com/photo-1603133872878-684f208fb84b?w=400', 0),
        ]
        c.executemany("INSERT INTO food_items (name, description, price, category, image_url, is_featured) VALUES (?, ?, ?, ?, ?, ?)", sample_foods)

    conn.commit()
    conn.close()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))

        conn = get_db()
        user = conn.execute('SELECT is_admin FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        conn.close()

        if not user or not user['is_admin']:
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    conn = get_db()
    featured_items = conn.execute('SELECT * FROM food_items WHERE is_featured = 1 ORDER BY order_count DESC LIMIT 6').fetchall()
    popular_items = conn.execute('SELECT * FROM food_items ORDER BY order_count DESC LIMIT 4').fetchall()
    categories = conn.execute('SELECT DISTINCT category FROM food_items ORDER BY category').fetchall()

    recently_ordered = []
    recommended_for_you = []
    if 'user_id' in session and not session.get('is_admin'):
        recently_ordered = conn.execute('''
            SELECT DISTINCT f.*, MAX(o.order_date) as last_ordered
            FROM food_items f
            JOIN order_items oi ON f.id = oi.food_id
            JOIN orders o ON oi.order_id = o.id
            WHERE o.user_id = ?
            GROUP BY f.id
            ORDER BY last_ordered DESC
            LIMIT 4
        ''', (session['user_id'],)).fetchall()

        # Category-based personalized recommendations
        user_categories = conn.execute('''
            SELECT f.category, COUNT(*) as cnt
            FROM order_items oi
            JOIN food_items f ON oi.food_id = f.id
            JOIN orders o ON oi.order_id = o.id
            WHERE o.user_id = ?
            GROUP BY f.category
            ORDER BY cnt DESC
            LIMIT 3
        ''', (session['user_id'],)).fetchall()

        if user_categories:
            cats = [c['category'] for c in user_categories]
            placeholders = ','.join('?' * len(cats))
            recommended_for_you = conn.execute(f'''
                SELECT DISTINCT f.*
                FROM food_items f
                WHERE f.category IN ({placeholders})
                AND f.id NOT IN (
                    SELECT DISTINCT oi.food_id
                    FROM order_items oi
                    JOIN orders o ON oi.order_id = o.id
                    WHERE o.user_id = ?
                )
                ORDER BY f.order_count DESC, f.is_featured DESC
                LIMIT 4
            ''', (*cats, session['user_id'])).fetchall()
        else:
            recommended_for_you = conn.execute('''
                SELECT DISTINCT f.*
                FROM food_items f
                WHERE f.id NOT IN (
                    SELECT DISTINCT oi.food_id
                    FROM order_items oi
                    JOIN orders o ON oi.order_id = o.id
                    WHERE o.user_id = ?
                )
                ORDER BY f.order_count DESC, f.is_featured DESC
                LIMIT 4
            ''', (session['user_id'],)).fetchall()

    conn.close()
    return render_template('index.html',
                         featured_items=featured_items,
                         popular_items=popular_items,
                         categories=categories,
                         recently_ordered=recently_ordered,
                         recommended_for_you=recommended_for_you)

@app.route('/menu')
def menu():
    conn = get_db()
    category = request.args.get('category', '')
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)
    per_page = 12

    query = 'SELECT * FROM food_items WHERE 1=1'
    params = []

    if category:
        query += ' AND category = ?'
        params.append(category)

    if search:
        query += ' AND (name LIKE ? OR description LIKE ?)'
        params.extend([f'%{search}%', f'%{search}%'])

    query += ' ORDER BY order_count DESC, name'

    count_query = query.replace('SELECT *', 'SELECT COUNT(*)')
    total_items = conn.execute(count_query, params).fetchone()[0]
    total_pages = (total_items + per_page - 1) // per_page

    offset = (page - 1) * per_page
    query += f' LIMIT {per_page} OFFSET {offset}'

    food_items = conn.execute(query, params).fetchall()
    categories = conn.execute('SELECT DISTINCT category FROM food_items ORDER BY category').fetchall()

    recommended_items = []
    if 'user_id' in session and not session.get('is_admin'):
        user_categories = conn.execute('''
            SELECT f.category, COUNT(*) as cnt
            FROM order_items oi
            JOIN food_items f ON oi.food_id = f.id
            JOIN orders o ON oi.order_id = o.id
            WHERE o.user_id = ?
            GROUP BY f.category
            ORDER BY cnt DESC
            LIMIT 2
        ''', (session['user_id'],)).fetchall()

        if user_categories:
            cats = [c['category'] for c in user_categories]
            placeholders = ','.join('?' * len(cats))
            recommended_items = conn.execute(f'''
                SELECT DISTINCT f.*
                FROM food_items f
                WHERE f.category IN ({placeholders})
                AND f.id NOT IN (
                    SELECT DISTINCT oi.food_id
                    FROM order_items oi
                    JOIN orders o ON oi.order_id = o.id
                    WHERE o.user_id = ?
                )
                ORDER BY f.order_count DESC
                LIMIT 4
            ''', (*cats, session['user_id'])).fetchall()
        else:
            recommended_items = conn.execute('''
                SELECT DISTINCT f.*
                FROM food_items f
                WHERE f.id NOT IN (
                    SELECT DISTINCT oi.food_id FROM order_items oi
                    JOIN orders o ON oi.order_id = o.id
                    WHERE o.user_id = ?
                )
                ORDER BY f.order_count DESC, f.is_featured DESC LIMIT 4
            ''', (session['user_id'],)).fetchall()

    conn.close()
    return render_template('menu.html',
                         food_items=food_items,
                         categories=categories,
                         selected_category=category,
                         search_query=search,
                         recommended_items=recommended_items,
                         page=page,
                         total_pages=total_pages,
                         total_items=total_items)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html')

        if len(username) < 3:
            flash('Username must be at least 3 characters.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')

        conn = get_db()
        try:
            hashed_password = generate_password_hash(password)
            conn.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                        (username, email, hashed_password))
            conn.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username or email already exists.', 'danger')
        finally:
            conn.close()

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Please enter both username and password.', 'danger')
            return render_template('login.html')

        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = user['is_admin']
            flash(f'Welcome back, {user["username"]}! 🎉', 'success')

            if user['is_admin']:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/cart')
@login_required
def cart():
    cart_items = session.get('cart', {})

    if not cart_items:
        return render_template('cart.html', cart_items=[], subtotal=0, delivery_fee=DELIVERY_FEE, total=DELIVERY_FEE)

    conn = get_db()
    items_with_details = []
    subtotal = 0

    for food_id, quantity in cart_items.items():
        food = conn.execute('SELECT * FROM food_items WHERE id = ?', (food_id,)).fetchone()
        if food:
            item_total = food['price'] * quantity
            items_with_details.append({
                'id': food['id'],
                'name': food['name'],
                'price': food['price'],
                'quantity': quantity,
                'subtotal': item_total,
                'image_url': food['image_url']
            })
            subtotal += item_total

    conn.close()
    total = subtotal + DELIVERY_FEE
    return render_template('cart.html', cart_items=items_with_details, subtotal=subtotal, delivery_fee=DELIVERY_FEE, total=total)

@app.route('/add_to_cart/<int:food_id>', methods=['POST'])
@login_required
def add_to_cart(food_id):
    if 'cart' not in session:
        session['cart'] = {}

    cart = session['cart']
    food_id_str = str(food_id)

    if food_id_str in cart:
        cart[food_id_str] += 1
    else:
        cart[food_id_str] = 1

    session['cart'] = cart
    session.modified = True

    return jsonify({'success': True, 'cart_count': sum(cart.values())})

@app.route('/update_cart/<int:food_id>', methods=['POST'])
@login_required
def update_cart(food_id):
    quantity = request.json.get('quantity', 0)

    if 'cart' not in session:
        return jsonify({'success': False, 'message': 'Cart is empty'})

    cart = session['cart']
    food_id_str = str(food_id)

    if quantity > 0:
        cart[food_id_str] = quantity
    elif food_id_str in cart:
        del cart[food_id_str]

    session['cart'] = cart
    session.modified = True

    return jsonify({'success': True, 'cart_count': sum(cart.values())})

@app.route('/remove_from_cart/<int:food_id>', methods=['POST'])
@login_required
def remove_from_cart(food_id):
    if 'cart' in session:
        cart = session['cart']
        food_id_str = str(food_id)
        if food_id_str in cart:
            del cart[food_id_str]
            session['cart'] = cart
            session.modified = True

    return jsonify({'success': True})

@app.route('/checkout')
@login_required
def checkout():
    cart = session.get('cart', {})

    if not cart:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('cart'))

    conn = get_db()
    items_with_details = []
    subtotal = 0

    for food_id, quantity in cart.items():
        food = conn.execute('SELECT * FROM food_items WHERE id = ?', (food_id,)).fetchone()
        if food:
            item_total = food['price'] * quantity
            items_with_details.append({
                'id': food['id'],
                'name': food['name'],
                'price': food['price'],
                'quantity': quantity,
                'subtotal': item_total,
                'image_url': food['image_url']
            })
            subtotal += item_total

    conn.close()
    total = subtotal + DELIVERY_FEE

    return render_template('checkout.html',
                         cart_items=items_with_details,
                         subtotal=subtotal,
                         delivery_fee=DELIVERY_FEE,
                         total=total,
                         google_maps_api_key=GOOGLE_MAPS_API_KEY)

@app.route('/place_order', methods=['POST'])
@login_required
def place_order():
    cart = session.get('cart', {})

    if not cart:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('cart'))

    delivery_address = request.form.get('delivery_address', '').strip()
    delivery_lat = request.form.get('delivery_lat', '')
    delivery_lng = request.form.get('delivery_lng', '')

    if not delivery_address:
        flash('Please provide a delivery address.', 'warning')
        return redirect(url_for('checkout'))

    delivery_lat_lng = f"{delivery_lat},{delivery_lng}" if delivery_lat and delivery_lng else None

    conn = get_db()
    c = conn.cursor()

    try:
        total_amount = 0
        order_items = []

        for food_id, quantity in cart.items():
            food = conn.execute('SELECT * FROM food_items WHERE id = ?', (food_id,)).fetchone()
            if food:
                item_total = food['price'] * quantity
                total_amount += item_total
                order_items.append((int(food_id), quantity, food['price']))

        subtotal = total_amount
        total_amount += DELIVERY_FEE

        c.execute('''INSERT INTO orders (user_id, total_amount, delivery_fee, status, delivery_address, delivery_lat_lng)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                 (session['user_id'], total_amount, DELIVERY_FEE, 'Placed', delivery_address, delivery_lat_lng))
        order_id = c.lastrowid

        for food_id, quantity, price in order_items:
            c.execute('INSERT INTO order_items (order_id, food_id, quantity, price) VALUES (?, ?, ?, ?)',
                     (order_id, food_id, quantity, price))
            c.execute('UPDATE food_items SET order_count = order_count + ? WHERE id = ?',
                     (quantity, food_id))

        conn.commit()
        session['cart'] = {}
        session.modified = True

        flash('🎉 Order placed successfully! Your food will be delivered soon.', 'success')
        return redirect(url_for('order_details', order_id=order_id))

    except Exception as e:
        conn.rollback()
        flash(f'Error placing order: {str(e)}', 'danger')
        return redirect(url_for('checkout'))
    finally:
        conn.close()

@app.route('/order_history')
@login_required
def order_history():
    conn = get_db()
    orders = conn.execute('''
        SELECT o.*, COUNT(oi.id) as item_count
        FROM orders o
        LEFT JOIN order_items oi ON o.id = oi.order_id
        WHERE o.user_id = ?
        GROUP BY o.id
        ORDER BY o.order_date DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()

    return render_template('order_history.html', orders=orders)

@app.route('/order_details/<int:order_id>')
@login_required
def order_details(order_id):
    conn = get_db()

    # Allow admin to view any order, users only their own
    if session.get('is_admin'):
        order = conn.execute('SELECT * FROM orders WHERE id = ?', (order_id,)).fetchone()
    else:
        order = conn.execute('SELECT * FROM orders WHERE id = ? AND user_id = ?',
                            (order_id, session['user_id'])).fetchone()

    if not order:
        flash('Order not found.', 'danger')
        conn.close()
        return redirect(url_for('order_history'))

    items = conn.execute('''
        SELECT oi.*, f.name, f.image_url, f.description
        FROM order_items oi
        JOIN food_items f ON oi.food_id = f.id
        WHERE oi.order_id = ?
    ''', (order_id,)).fetchall()
    conn.close()

    return render_template('order_details.html', order=order, items=items)

@app.route('/recommendations')
@login_required
def recommendations():
    conn = get_db()

    user_categories = conn.execute('''
        SELECT f.category, COUNT(*) as count
        FROM order_items oi
        JOIN food_items f ON oi.food_id = f.id
        JOIN orders o ON oi.order_id = o.id
        WHERE o.user_id = ?
        GROUP BY f.category
        ORDER BY count DESC
        LIMIT 3
    ''', (session['user_id'],)).fetchall()

    if user_categories:
        categories = [cat['category'] for cat in user_categories]
        placeholders = ','.join('?' * len(categories))

        recommended = conn.execute(f'''
            SELECT DISTINCT f.*
            FROM food_items f
            WHERE f.category IN ({placeholders})
            AND f.id NOT IN (
                SELECT DISTINCT oi.food_id
                FROM order_items oi
                JOIN orders o ON oi.order_id = o.id
                WHERE o.user_id = ?
            )
            ORDER BY f.order_count DESC, f.is_featured DESC
            LIMIT 8
        ''', (*categories, session['user_id'])).fetchall()

        # If not enough category-based recommendations, pad with popular items not yet ordered
        if len(recommended) < 4:
            existing_ids = [r['id'] for r in recommended]
            extra = conn.execute('''
                SELECT * FROM food_items
                WHERE id NOT IN (
                    SELECT DISTINCT oi.food_id FROM order_items oi
                    JOIN orders o ON oi.order_id = o.id WHERE o.user_id = ?
                )
                ORDER BY order_count DESC LIMIT 8
            ''', (session['user_id'],)).fetchall()
            for item in extra:
                if item['id'] not in existing_ids and len(recommended) < 8:
                    recommended = list(recommended) + [item]
    else:
        recommended = conn.execute('''
            SELECT * FROM food_items
            ORDER BY order_count DESC, is_featured DESC
            LIMIT 8
        ''').fetchall()

    conn.close()
    return render_template('recommendations.html',
                         recommended_items=recommended,
                         user_categories=user_categories)

# ─── Admin Routes ──────────────────────────────────────────────────────────────

@app.route('/admin')
@admin_required
def admin_dashboard():
    conn = get_db()
    stats = {
        'total_users': conn.execute('SELECT COUNT(*) FROM users WHERE is_admin = 0').fetchone()[0],
        'total_orders': conn.execute('SELECT COUNT(*) FROM orders').fetchone()[0],
        'total_revenue': conn.execute('SELECT SUM(total_amount) FROM orders').fetchone()[0] or 0,
        'pending_orders': conn.execute("SELECT COUNT(*) FROM orders WHERE status = 'Placed'").fetchone()[0],
        'total_foods': conn.execute('SELECT COUNT(*) FROM food_items').fetchone()[0],
    }

    recent_orders = conn.execute('''
        SELECT o.*, u.username, COUNT(oi.id) as item_count
        FROM orders o
        JOIN users u ON o.user_id = u.id
        LEFT JOIN order_items oi ON o.id = oi.order_id
        GROUP BY o.id
        ORDER BY o.order_date DESC
        LIMIT 10
    ''').fetchall()

    conn.close()
    return render_template('admin_dashboard.html', stats=stats, recent_orders=recent_orders)

@app.route('/admin/foods')
@admin_required
def admin_foods():
    conn = get_db()
    food_items = conn.execute('SELECT * FROM food_items ORDER BY category, name').fetchall()
    conn.close()
    return render_template('admin_foods.html', food_items=food_items)

@app.route('/admin/add_food', methods=['POST'])
@admin_required
def add_food():
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    price = request.form.get('price', 0)
    category = request.form.get('category', '').strip()
    is_featured = 1 if request.form.get('is_featured') else 0

    if not name or not price or not category:
        flash('Name, price, and category are required.', 'danger')
        return redirect(url_for('admin_foods'))

    try:
        price = float(price)
        if price <= 0:
            raise ValueError()
    except ValueError:
        flash('Please enter a valid price.', 'danger')
        return redirect(url_for('admin_foods'))

    image_url = request.form.get('image_url', '').strip()

    if 'image_file' in request.files:
        file = request.files['image_file']
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_{filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            image_url = f'/static/uploads/{filename}'

    if not image_url:
        image_url = 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=400'

    conn = get_db()
    conn.execute('INSERT INTO food_items (name, description, price, category, image_url, is_featured) VALUES (?, ?, ?, ?, ?, ?)',
                (name, description, price, category, image_url, is_featured))
    conn.commit()
    conn.close()

    flash('Food item added successfully! 🍽️', 'success')
    return redirect(url_for('admin_foods'))

@app.route('/admin/update_food/<int:food_id>', methods=['POST'])
@admin_required
def update_food(food_id):
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    price = request.form.get('price', 0)
    category = request.form.get('category', '').strip()
    is_featured = 1 if request.form.get('is_featured') else 0

    try:
        price = float(price)
        if price <= 0:
            raise ValueError()
    except ValueError:
        flash('Please enter a valid price.', 'danger')
        return redirect(url_for('admin_foods'))

    conn = get_db()
    current_food = conn.execute('SELECT image_url FROM food_items WHERE id = ?', (food_id,)).fetchone()
    image_url = current_food['image_url'] if current_food else ''

    if 'image_file' in request.files:
        file = request.files['image_file']
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_{filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            image_url = f'/static/uploads/{filename}'

    url_input = request.form.get('image_url', '').strip()
    if url_input:
        image_url = url_input

    conn.execute('UPDATE food_items SET name=?, description=?, price=?, category=?, image_url=?, is_featured=? WHERE id=?',
                (name, description, price, category, image_url, is_featured, food_id))
    conn.commit()
    conn.close()

    flash('Food item updated successfully!', 'success')
    return redirect(url_for('admin_foods'))

@app.route('/admin/delete_food/<int:food_id>', methods=['POST'])
@admin_required
def delete_food(food_id):
    conn = get_db()
    conn.execute('DELETE FROM food_items WHERE id = ?', (food_id,))
    conn.commit()
    conn.close()
    flash('Food item deleted.', 'success')
    return redirect(url_for('admin_foods'))

@app.route('/admin/orders')
@admin_required
def admin_orders():
    page = request.args.get('page', 1, type=int)
    per_page = 15
    status_filter = request.args.get('status', '')

    conn = get_db()

    query = '''
        SELECT o.*, u.username, COUNT(oi.id) as item_count
        FROM orders o
        JOIN users u ON o.user_id = u.id
        LEFT JOIN order_items oi ON o.id = oi.order_id
    '''
    params = []

    if status_filter:
        query += ' WHERE o.status = ?'
        params.append(status_filter)

    query += ' GROUP BY o.id ORDER BY o.order_date DESC'

    count_q = f"SELECT COUNT(*) FROM orders" + (f" WHERE status = ?" if status_filter else "")
    total_orders = conn.execute(count_q, [status_filter] if status_filter else []).fetchone()[0]
    total_pages = (total_orders + per_page - 1) // per_page

    offset = (page - 1) * per_page
    query += f' LIMIT {per_page} OFFSET {offset}'

    orders = conn.execute(query, params).fetchall()
    conn.close()

    return render_template('admin_orders.html', orders=orders,
                         page=page, total_pages=total_pages,
                         status_filter=status_filter, total_orders=total_orders)

@app.route('/admin/update_order_status/<int:order_id>', methods=['POST'])
@admin_required
def update_order_status(order_id):
    status = request.form.get('status', 'Placed')
    valid_statuses = ['Placed', 'Preparing', 'Out for Delivery', 'Delivered', 'Cancelled']

    if status not in valid_statuses:
        return jsonify({'success': False, 'message': 'Invalid status'})

    conn = get_db()
    conn.execute('UPDATE orders SET status = ? WHERE id = ?', (status, order_id))
    conn.commit()
    conn.close()

    return jsonify({'success': True})

@app.context_processor
def utility_processor():
    def cart_count():
        return sum(session.get('cart', {}).values())
    return dict(cart_count=cart_count, delivery_fee=DELIVERY_FEE)

# Initialize database on startup (works with flask run, gunicorn, or direct python)
init_db()

if __name__ == '__main__':
    app.run(debug=True, port=5001)
