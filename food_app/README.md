# Food Ordering Web Application

A modern, professional food ordering web application built with Flask. This project demonstrates a complete e-commerce platform for food delivery with user authentication, shopping cart, order management, and admin dashboard.

## 🌟 Features

### User Features
- **User Authentication**: Secure registration and login system with password hashing
- **Browse Menu**: View all available food items with category filtering and search
- **Shopping Cart**: Add items, update quantities, and manage cart before checkout
- **Place Orders**: Complete checkout process with order confirmation
- **Order History**: View past orders with detailed information
- **Personalized Recommendations**: Get food suggestions based on order history and popular items
- **Responsive Design**: Works seamlessly on desktop, tablet, and mobile devices

### Admin Features
- **Dashboard**: Overview of key metrics (users, orders, revenue)
- **Manage Food Items**: Add, edit, delete menu items
- **Order Management**: View all orders and update their status
- **Track Popularity**: See which items are ordered most frequently

## 🎨 Design Improvements

### Frontend Enhancements
- Modern, clean UI with professional color scheme
- Smooth animations and transitions
- Responsive grid layouts for food items
- Professional card designs with hover effects
- Intuitive navigation with sticky header
- Visual feedback for user actions
- Empty state designs for better UX

### UX Improvements
- Category-based filtering
- Real-time search functionality
- Featured items section
- Popular items based on order count
- Interactive cart with quantity controls
- Visual order status indicators
- Toast notifications for actions

## 🔧 Technical Improvements

### Backend
- Admin credentials stored in database (not hardcoded)
- Secret key loaded from environment variables
- Comprehensive input validation
- Improved error handling
- Proper SQL injection prevention
- Session management
- Password hashing with Werkzeug

### Database
- Well-structured relational database
- Foreign key constraints
- Order tracking with items
- User roles (admin/regular)
- Food popularity tracking (order_count)

### Recommendation System
- Dynamic recommendations based on:
  - User's order history categories
  - Items not yet ordered by the user
  - Overall popularity (order count)
  - Featured items
- Falls back to popular items for new users

## 📁 Project Structure

```
food_ordering_app/
├── app.py                      # Main Flask application
├── requirements.txt            # Python dependencies
├── food_ordering.db           # SQLite database (auto-created)
├── static/
│   ├── css/
│   │   └── style.css          # Modern CSS styles
│   └── js/
│       └── main.js            # Client-side JavaScript
└── templates/
    ├── base.html              # Base template with navbar
    ├── index.html             # Homepage with hero and featured items
    ├── menu.html              # Menu page with filters and search
    ├── cart.html              # Shopping cart
    ├── login.html             # Login page
    ├── register.html          # Registration page
    ├── order_history.html     # User's order history
    ├── order_details.html     # Detailed order view
    ├── recommendations.html   # Personalized recommendations
    ├── admin_dashboard.html   # Admin dashboard
    ├── admin_foods.html       # Manage food items
    └── admin_orders.html      # Manage orders
```

## 🚀 Installation & Setup

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Steps

1. **Navigate to the project directory**
   ```bash
   cd food_ordering_app
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **(Optional) Set environment variable for secret key**
   ```bash
   # Linux/Mac
   export FLASK_SECRET_KEY='your-secret-key-here'
   
   # Windows
   set FLASK_SECRET_KEY=your-secret-key-here
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Access the application**
   - Open your browser and go to: `http://127.0.0.1:5000`

## 👤 Demo Accounts

### Admin Account
- **Username**: admin
- **Password**: admin123

### Test User Account
You can create your own account via the registration page, or use these demo credentials if you create them:
- **Username**: user
- **Password**: password

## 📱 Usage Guide

### For Regular Users

1. **Browse and Search**
   - Visit the Menu page
   - Use category filters to narrow down options
   - Search for specific items using the search box

2. **Add to Cart**
   - Click "Add to Cart" on any food item
   - View cart by clicking the cart icon in the navbar
   - Adjust quantities or remove items as needed

3. **Place Order**
   - Review your cart
   - Click "Place Order" to complete the purchase
   - View order confirmation and status

4. **View History**
   - Access "Orders" from the navbar
   - Click on any order to see details

5. **Get Recommendations**
   - Click "For You" in the navbar
   - See personalized suggestions based on your ordering patterns

### For Administrators

1. **Access Admin Panel**
   - Login with admin credentials
   - Navigate to "Admin" from the navbar

2. **Manage Food Items**
   - Add new items with name, category, price, description, and image
   - Edit existing items
   - Delete items no longer available
   - Mark items as "Featured" to highlight them

3. **Manage Orders**
   - View all customer orders
   - Update order status (Pending → Preparing → Out for Delivery → Delivered)
   - View order details

## 🔒 Security Features

- Password hashing using Werkzeug's security utilities
- Session-based authentication
- Protected routes with login_required decorator
- Admin-only access with admin_required decorator
- SQL injection prevention through parameterized queries
- Input validation on both client and server side
- CSRF protection through Flask sessions

## 💡 Key Learning Points

This project demonstrates:
- Full-stack web development with Flask
- Database design and relationships
- User authentication and authorization
- Session management
- RESTful routing
- Dynamic content rendering
- Responsive web design
- Client-side interactivity with JavaScript
- AJAX requests for cart functionality
- Recommendation algorithms
- Admin panel development

## 🎯 Future Enhancements

Potential improvements for further development:
- Payment gateway integration
- Email notifications for orders
- Real-time order tracking
- Customer reviews and ratings
- Delivery address management
- Multiple payment methods
- Coupon/discount system
- Order analytics and reports
- Image upload for food items
- Multi-language support

## 📝 Notes

- This is a **student project** designed for learning purposes
- The database is reset when you delete `food_ordering.db`
- All images are loaded from external URLs (Unsplash)
- The application uses SQLite for simplicity (consider PostgreSQL/MySQL for production)
- No payment processing is implemented (this is a demo)

## 🤝 Contributing

This is a student project, but suggestions and improvements are welcome!

## 📄 License

This project is created for educational purposes as part of a Project-Based Learning (PBL) course.

---

**Built with ❤️ for learning Flask and web development**
