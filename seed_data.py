from pymongo import MongoClient
from datetime import datetime

# -------------------------------
# 1️⃣ Kết nối MongoDB
# -------------------------------
client = MongoClient("mongodb://localhost:27017/")  # đổi URI nếu bạn dùng MongoDB Atlas
db = client["restaurant_db"]

# -------------------------------
# 2️⃣ Xóa dữ liệu cũ (nếu có)
# -------------------------------
db.users.drop()
db.menu_items.drop()
db.tables.drop()
db.orders.drop()
db.sales.drop()
db.gifts.drop()
db.customers.drop()

# -------------------------------
# 3️⃣ Tạo dữ liệu mẫu
# -------------------------------

# 👤 USERS
users = [
    {"username": "admin", "password": "admin123", "role": "admin"},
    {"username": "cashier1", "password": "cashier123", "role": "cashier"},
    {"username": "waiter1", "password": "waiter123", "role": "waiter"},
]

# 🍽️ MENU ITEMS
menu_items = [
    {"name": "Pizza ", "price": 120000, "category": "Pizza", "image_url": "images/pizza.jpg", "available": True},
    {"name": "Spaghetti ", "price": 110000, "category": "Pasta", "image_url": "images/spaghetti.jpg", "available": True},
    {"name": "Salad", "price": 80000, "category": "Salad", "image_url": "images/salad.jpg", "available": True},
    {"name": "Coca Cola", "price": 20000, "category": "Drink", "image_url": "images/coke.jpg", "available": True},
    {"name": "Lemon Juice", "price": 25000, "category": "Drink", "image_url": "images/lemon.jpg", "available": True},
]

# 🪑 TABLES
tables = [
    {"table_number": 1, "status": "available", "floor": 1},
    {"table_number": 2, "status": "available", "floor": 1},
    {"table_number": 3, "status": "reserved", "floor": 1},
    {"table_number": 4, "status": "occupied", "floor": 1},
    {"table_number": 5, "status": "available", "floor": 2},
]

# 🧾 ORDERS
orders = [
    {
        "table_id": 4,
        "items": [
            {"menu_name": "Pizza Margherita", "quantity": 2, "price": 120000},
            {"menu_name": "Coca Cola", "quantity": 2, "price": 20000},
        ],
        "total_amount": 280000,
        "status": "preparing",
        "created_at": datetime.now(),
    },
    {
        "table_id": 3,
        "items": [
            {"menu_name": "Spaghetti Carbonara", "quantity": 1, "price": 110000},
            {"menu_name": "Lemon Juice", "quantity": 1, "price": 25000},
        ],
        "total_amount": 135000,
        "status": "served",
        "created_at": datetime.now(),
    },
]

# 💵 SALES
sales = [
    {"order_id": 1, "amount": 280000, "payment_method": "cash", "date": datetime(2025, 10, 17)},
    {"order_id": 2, "amount": 135000, "payment_method": "card", "date": datetime(2025, 10, 16)},
]

# 🎁 GIFTS
gifts = [
    {"name": "Miễn phí Coca Cola", "points_cost": 50, "available": True},
    {"name": "Miễn phí Spaghetti", "points_cost": 200, "available": True},
    {"name": "Voucher giảm 50.000 VNĐ", "points_cost": 500, "available": True},
]

# 🙍‍♂️ CUSTOMERS (Tạo sẵn 1 khách mẫu)
customers = [
    {"phone": "0909123456", "name": "Khách VIP 1", "points": 150},
]

# -------------------------------
# 4️⃣ Chèn dữ liệu vào MongoDB
# -------------------------------
db.users.insert_many(users)
db.menu_items.insert_many(menu_items)
db.tables.insert_many(tables)
db.orders.insert_many(orders)
db.sales.insert_many(sales)
db.gifts.insert_many(gifts)
db.customers.insert_many(customers)


print("✅ Dữ liệu mẫu đã được khởi tạo thành công!")


##