from flask import Flask, request, jsonify, render_template, send_file
from pymongo import MongoClient
from bson import json_util, ObjectId
import json
from datetime import datetime
from flask_socketio import SocketIO, emit
import os

# -------------------------------
# 1️⃣ KHỞI TẠO ỨNG DỤNG VÀ CSDL
# -------------------------------
STATIC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), 'static'))
app = Flask(__name__, static_folder=STATIC_DIR) # <-- SỬA DÒNG NÀY
app.config['SECRET_KEY'] = 'your-very-secret-key-cho-socketio'
socketio = SocketIO(app) 

# Kết nối MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["restaurant_db"]

# Helper function
def parse_json(data):
    return json.loads(json_util.dumps(data))

# -------------------------------
# 1.1 KHỞI TẠO MODULE IN PDF (PHASE 4)
# -------------------------------
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

try:
    # Đảm bảo file DejaVuSans.ttf nằm cùng cấp với app.py
    pdfmetrics.registerFont(TTFont('DejaVuSans', 'DejaVuSans.ttf'))
    FONT_NAME = "DejaVuSans"
    print("Đã tải font DejaVuSans.ttf cho PDF.")
except:
    print("!! LỖI: Không tìm thấy font 'DejaVuSans.ttf'. Hóa đơn PDF sẽ lỗi font.")
    FONT_NAME = "Helvetica" 

# -------------------------------
# 2️⃣ GUI ROUTES (PHỤC VỤ FILE HTML)
# -------------------------------
@app.route('/')
def index():
    """Trang chủ, chuyển hướng đến POS"""
    return render_template('pos.html')

@app.route('/pos')
def pos_page():
    return render_template('pos.html')

@app.route('/kitchen')
def kitchen_page():
    return render_template('kitchen.html')

@app.route('/dashboard')
def dashboard_page():
    return render_template('dashboard.html')

@app.route('/menu') # (PHASE 5)
def public_menu_page():
    return render_template('public_menu.html')

@app.route('/reservation') # (PHASE 5)
def reservation_page():
    return render_template('reservation.html')

# -------------------------------
# 3️⃣ API CHO ADMIN (PHASE 2)
# -------------------------------

# --- API QUẢN LÝ MENU ---
@app.route('/api/menu_items', methods=['POST'])
def add_menu_item():
    data = request.json
    db.menu_items.insert_one(data)
    return jsonify({"message": "Thêm món thành công"}), 201

@app.route('/api/menu_items', methods=['GET'])
def get_all_menu_items():
    # Sửa lại: Lấy TẤT CẢ món cho admin, nhưng POS sẽ chỉ lấy món 'available'
    # Sửa: hàm get_all_menu_items ở POS (file pos.html) sẽ tự lọc
    items = db.menu_items.find()
    return jsonify(parse_json(items)), 200

@app.route('/api/menu_items/<id>', methods=['GET'])
def get_menu_item(id):
    item = db.menu_items.find_one({"_id": ObjectId(id)})
    if item:
        return jsonify(parse_json(item)), 200
    return jsonify({"message": "Không tìm thấy món"}), 404

@app.route('/api/menu_items/<id>', methods=['PUT'])
def update_menu_item(id):
    data = request.json
    result = db.menu_items.update_one({"_id": ObjectId(id)}, {"$set": data})
    if result.matched_count:
        return jsonify({"message": "Cập nhật thành công"}), 200
    return jsonify({"message": "Không tìm thấy món"}), 404

@app.route('/api/menu_items/<id>', methods=['DELETE'])
def delete_menu_item(id):
    result = db.menu_items.delete_one({"_id": ObjectId(id)})
    if result.deleted_count:
        return jsonify({"message": "Xóa thành công"}), 200
    return jsonify({"message": "Không tìm thấy món"}), 404

# --- API QUẢN LÝ BÀN ---
@app.route('/api/tables', methods=['GET'])
def get_all_tables():
    tables = db.tables.find().sort("table_number", 1)
    return jsonify(parse_json(tables)), 200

@app.route('/api/tables/<id>', methods=['PUT'])
def update_table_status(id):
    data = request.json
    new_status = data.get('status')
    if not new_status:
        return jsonify({"message": "Thiếu 'status'"}), 400
    
    result = db.tables.update_one({"_id": ObjectId(id)}, {"$set": {"status": new_status}})
    if result.matched_count:
        # SOCKETIO: Thông báo cho các client POS khác biết bàn đổi trạng thái
        socketio.emit('table_status_update', {'table_id': id, 'status': new_status})
        return jsonify({"message": "Cập nhật trạng thái bàn thành công"}), 200
    return jsonify({"message": "Không tìm thấy bàn"}), 404

# -------------------------------
# 4️⃣ API VẬN HÀNH (POS & KDS - PHASE 3)
# -------------------------------

@app.route('/api/orders', methods=['POST'])
def create_order():
    data = request.json
    table_id = data.get('table_id')
    items = data.get('items')
    total_amount = data.get('total_amount')

    if not table_id or not items:
        return jsonify({"message": "Thiếu thông tin bàn hoặc món ăn"}), 400

    new_order = {
        "table_id": table_id, 
        "items": items,
        "total_amount": total_amount,
        "status": "preparing", # Trạng thái ban đầu
        "created_at": datetime.now()
    }
    result = db.orders.insert_one(new_order)
    
    # Cập nhật trạng thái bàn thành "occupied"
    db.tables.update_one({"_id": ObjectId(table_id)}, {"$set": {"status": "occupied"}})

    # Thông báo cho Bếp (KDS) qua SocketIO
    order_data_for_kitchen = parse_json(new_order)
    socketio.emit('new_order', order_data_for_kitchen)
    
    # Thông báo cho các máy POS khác cập nhật trạng thái bàn
    socketio.emit('table_status_update', {'table_id': table_id, 'status': 'occupied'})

    return jsonify({"message": "Tạo order thành công", "order": parse_json(new_order)}), 201

@app.route('/api/orders/<id>/status', methods=['PUT'])
def update_order_status(id):
    data = request.json
    new_status = data.get('status') # vd: "served", "completed"

    if not new_status:
        return jsonify({"message": "Thiếu 'status'"}), 400

    result = db.orders.update_one({"_id": ObjectId(id)}, {"$set": {"status": new_status}})
    
    if result.matched_count:
        # SOCKETIO: Thông báo cho POS/Waiter biết món đã xong
        socketio.emit('order_status_update', {'order_id': id, 'status': new_status})
        return jsonify({"message": f"Cập nhật trạng thái order thành {new_status}"}), 200
    
    return jsonify({"message": "Không tìm thấy order"}), 404
    
@app.route('/api/orders/table/<table_id>', methods=['GET'])
def get_orders_by_table(table_id):
    """Lấy các order CHƯA thanh toán của 1 bàn"""
    orders = db.orders.find({
        "table_id": table_id,
        "status": {"$in": ["preparing", "served"]} # Chỉ lấy order đang làm hoặc đã xong
    })
    return jsonify(parse_json(orders)), 200

# -------------------------------
# 5️⃣ API THANH TOÁN, HÓA ĐƠN, BÁO CÁO (PHASE 4)
# -------------------------------

# -------------------------------
# 5️⃣ ✨ (NÂNG CẤP) API THANH TOÁN (CHECKOUT) VỚI TÍNH NĂNG TÍCH ĐIỂM
# -------------------------------

@app.route('/api/checkout/table/<table_id_str>', methods=['POST'])
def checkout_table(table_id_str):
    try:
        table_oid = ObjectId(table_id_str)
    except:
        return jsonify({"message": "Table ID không hợp lệ"}), 400

    # (SỬA) Lấy SĐT và Phương thức TT từ body
    data = request.json or {}
    customer_phone = data.get('customer_phone')
    payment_method = data.get('payment_method', 'cash') # Mặc định là 'cash'

    # 1. Tìm tất cả order chưa thanh toán
    pending_orders_cursor = db.orders.find({
        "table_id": table_id_str,
        "status": {"$in": ["preparing", "served"]}
    })
    pending_orders = list(pending_orders_cursor) 
    
    if not pending_orders:
        return jsonify({"message": "Không có order nào để thanh toán"}), 400

    pending_order_ids = [order["_id"] for order in pending_orders]
    
    # 2. Tính tổng tiền
    total_sale_amount = sum(order.get('total_amount', 0) for order in pending_orders)
    
    # 3. Xử lý điểm thưởng (Loyalty)
    customer_id = None
    points_earned = 0
    if customer_phone:
        customer = db.customers.find_one_and_update(
            {"phone": customer_phone},
            {"$setOnInsert": {"phone": customer_phone, "name": "Khách vãng lai", "points": 0}},
            upsert=True, 
            return_document=True 
        )
        customer_id = customer['_id']
        points_earned = int(total_sale_amount / 10000)
        db.customers.update_one(
            {"_id": customer_id},
            {"$inc": {"points": points_earned}}
        )
    
    # 4. Tạo giao dịch 'sale'
    new_sale = {
        "table_id": table_id_str,
        "cleared_order_ids": pending_order_ids,
        "amount": total_sale_amount,
        "payment_method": payment_method, # (SỬA) Dùng biến payment_method
        "date": datetime.now(),
        "customer_id": customer_id, 
        "points_earned": points_earned
    }
    sale_result = db.sales.insert_one(new_sale)
    new_sale_id = sale_result.inserted_id 

    # 5. Cập nhật trạng thái order
    db.orders.update_many(
        {"_id": {"$in": pending_order_ids}},
        {"$set": {"status": "completed"}}
    )
    
    # 6. Cập nhật trạng thái bàn
    db.tables.update_one(
        {"_id": table_oid},
        {"$set": {"status": "available"}}
    )

    # 7. SOCKETIO
    socketio.emit('table_status_update', {'table_id': table_id_str, 'status': 'available'})

    # 8. Trả về
    return jsonify({
        "message": "Thanh toán thành công!", 
        "sale_id": str(new_sale_id), 
        "total_amount": total_sale_amount,
        "points_earned": points_earned
    }), 200

@app.route('/api/invoice/<sale_id_str>', methods=['GET'])
def get_invoice_pdf(sale_id_str):
    try:
        sale_oid = ObjectId(sale_id_str)
    except:
        return jsonify({"message": "Sale ID không hợp lệ"}), 400

    sale = db.sales.find_one({"_id": sale_oid})
    if not sale:
        return jsonify({"message": "Không tìm thấy giao dịch"}), 404

    table = db.tables.find_one({"_id": ObjectId(sale["table_id"])})
    table_name = f"Bàn {table['table_number']}" if table else "Bàn không xác định"

    cleared_orders = db.orders.find({"_id": {"$in": sale["cleared_order_ids"]}})

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    p.setFont(FONT_NAME, 12) 
    
    x = 2 * cm
    y = 27 * cm 

    p.setFont(FONT_NAME, 18)
    p.drawString(x, y, "HÓA ĐƠN BÁN LẺ")
    y -= 1 * cm
    
    p.setFont(FONT_NAME, 12)
    p.drawString(x, y, f"Ngày: {sale['date'].strftime('%d/%m/%Y %H:%M')}")
    y -= 0.7 * cm
    p.drawString(x, y, f"Bàn: {table_name}")
    y -= 1 * cm
    
    p.drawString(x, y, "----------------------------------------------------------")
    y -= 0.7 * cm

    p.setFont(FONT_NAME, 10)
    for order in cleared_orders:
        for item in order["items"]:
            line = f"{item['quantity']} x {item['menu_name']}"
            p.drawString(x, y, line)
            
            price_str = f"{item['price'] * item['quantity']:,.0f} VNĐ"
            p.drawRightString(A4[0] - x, y, price_str) # Căn phải
            y -= 0.6 * cm

    y -= 0.5 * cm
    p.drawString(x, y, "----------------------------------------------------------")
    y -= 1 * cm
    
    p.setFont(FONT_NAME, 14)
    total_str = f"{sale['amount']:,.0f} VNĐ"
    p.drawString(x, y, "TỔNG CỘNG:")
    p.drawRightString(A4[0] - x, y, total_str)
    y -= 1 * cm

    p.setFont(FONT_NAME, 10)
    p.drawCentredString(A4[0]/2, y, "Cảm ơn quý khách!")

    p.showPage()
    p.save()
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True, 
        download_name=f"hoa_don_{sale_id_str}.pdf",
        mimetype='application/pdf'
    )

@app.route('/api/reports/sales')
def get_sales_report():
    pipeline = [
        {"$project": {"dateStr": {"$dateToString": { "format": "%Y-%m-%d", "date": "$date" }}, "amount": "$amount"}},
        {"$group": {"_id": "$dateStr", "totalAmount": { "$sum": "$amount" }}},
        {"$sort": { "_id": 1 }}
    ]
    report = list(db.sales.aggregate(pipeline))
    return jsonify(parse_json(report)), 200

# -------------------------------
# 6️⃣ API TÍNH NĂNG MỚI (PHASE 5)
# -------------------------------

@app.route('/api/reserve', methods=['POST'])
def reserve_table():
    data = request.json
    table_id_str = data.get('table_id')
    customer_name = data.get('name')
    customer_phone = data.get('phone')
    reservation_time = data.get('time') 
    
    if not all([table_id_str, customer_name, customer_phone, reservation_time]):
        return jsonify({"message": "Vui lòng nhập đủ thông tin"}), 400
        
    try:
        table_oid = ObjectId(table_id_str)
    except:
        return jsonify({"message": "Table ID không hợp lệ"}), 400

    table = db.tables.find_one({"_id": table_oid})
    if table['status'] != 'available':
        return jsonify({"message": "Bàn này đã có người đặt hoặc đang được sử dụng"}), 409
        
    reservation_info = {
        "customer_name": customer_name,
        "customer_phone": customer_phone,
        "reservation_time": datetime.fromisoformat(reservation_time)
    }

    db.tables.update_one(
        {"_id": table_oid},
        {"$set": {
            "status": "reserved",
            "reservation_info": reservation_info
        }}
    )
    
    socketio.emit('table_status_update', {'table_id': table_id_str, 'status': 'reserved'})
    return jsonify({"message": "Đặt bàn thành công!"}), 201

# ✨ (MỚI) Route cho trang Giỏ hàng Online
@app.route('/cart')
def cart_page():
    return render_template('cart.html')

# -------------------------------
# (MỚI) API CHO ĐẶT HÀNG ONLINE
# -------------------------------

@app.route('/api/online_order', methods=['POST'])
def create_online_order():
    """Nhận đơn đặt hàng online từ khách"""
    data = request.json
    
    # 1. Lấy thông tin khách
    customer_info = data.get('customer_info') # {name: ..., phone: ..., address: ...}
    items = data.get('items') # [{menu_name: ..., quantity: ..., price: ...}]

    if not customer_info or not items:
        return jsonify({"message": "Thiếu thông tin khách hàng hoặc món ăn"}), 400

    # 2. Tính tổng tiền (Nên tính lại ở server để đảm bảo an toàn)
    total_amount = 0
    for item in items:
        # Tìm giá gốc từ DB
        menu_item = db.menu_items.find_one({"name": item['menu_name']})
        if not menu_item:
            return jsonify({"message": f"Không tìm thấy món: {item['menu_name']}"}), 400
        
        # Đảm bảo giá là số (float hoặc int)
        try:
            item_price = float(menu_item['price'])
            item_quantity = int(item['quantity'])
            total_amount += item_price * item_quantity
        except ValueError:
            return jsonify({"message": f"Lỗi định dạng giá hoặc số lượng của món: {item['menu_name']}"}), 400

    # 3. Tạo đơn hàng
    new_order = {
        "type": "ONLINE_DELIVERY", # Phân biệt với order tại bàn
        "customer_info": customer_info,
        "items": items,
        "total_amount": total_amount,
        "status": "online_pending", # Trạng thái mới: "Chờ xác nhận"
        "created_at": datetime.now()
    }
    result = db.orders.insert_one(new_order)

    # 4. THÔNG BÁO CHO BẾP (KDS) QUA SOCKETIO
    order_data_for_kitchen = parse_json(new_order)
    socketio.emit('new_online_order', order_data_for_kitchen)

    # (QUAN TRỌNG) Trả về JSON với mã 201 (Created)
    return jsonify({
        "message": "Đặt hàng thành công! Đơn hàng của bạn đang được xử lý.",
        "order_id": str(result.inserted_id)
    }), 201

# -------------------------------
# 7️⃣ CHẠY SERVER
# -------------------------------
if __name__ == '__main__':
    print("Khởi chạy server tại http://localhost:5000")
    # Luôn dùng socketio.run để bật real-time
    socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)