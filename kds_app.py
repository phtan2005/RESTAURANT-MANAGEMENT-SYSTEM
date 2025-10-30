# kds_app.py
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox 
import socketio
import threading
import queue
from datetime import datetime

SERVER_URL = "http://localhost:5000"

# Hàng đợi (Queue) để giao tiếp an toàn giữa thread SocketIO và thread GUI (Tkinter)
update_queue = queue.Queue()

class KdsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Màn hình Bếp (KDS)")
        self.root.geometry("1200x800")
        self.root.configure(bg="#333333") # Nền đen

        # --- Cấu hình style cho các "ticket" ---
        self.style = ttk.Style()
        self.style.configure("Ticket.TFrame", background="#f4f4f4", borderwidth=1, relief="solid")
        # Header cho đơn tại bàn
        self.style.configure("InStore.TLabel", background="#ffc107", font=("Arial", 12, "bold"), padding=10)
        # Header cho đơn Online
        self.style.configure("Online.TLabel", background="#007bff", foreground="white", font=("Arial", 12, "bold"), padding=10)
        self.style.configure("Item.TLabel", background="#f4f4f4", font=("Arial", 11))
        self.style.configure("Done.TButton", font=("Arial", 10, "bold"), padding=10)

        # Frame chính chứa các ticket
        self.main_frame = tk.Frame(root, bg="#333333")
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Khởi động SocketIO
        self.start_socketio()
        
        # Bắt đầu kiểm tra queue
        self.process_queue()

    def process_queue(self):
        """Kiểm tra queue 100ms/lần để cập nhật GUI an toàn"""
        try:
            while True:
                # Lấy 1 order từ queue (nếu có)
                order_type, data = update_queue.get_nowait()
                
                if order_type == 'new_order':
                    self.add_instore_ticket(data)
                elif order_type == 'new_online_order':
                    self.add_online_ticket(data)
                    
        except queue.Empty:
            pass # Không có gì trong queue, tiếp tục
        finally:
            # Lặp lại sau 100ms
            self.root.after(100, self.process_queue)

    def add_instore_ticket(self, order):
        """Vẽ ticket cho đơn TẠI BÀN"""
        order_id = order['_id']['$oid']
        table_id = order.get('table_id', 'N/A') # Lấy table_id
        
        # TODO: Bạn có thể gọi api_client.get_tables() 1 lần lúc khởi động
        # để tra cứu tên bàn, ở đây tôi dùng tạm table_id
        header_text = f"BÀN: {table_id[-4:]}" # Hiển thị 4 số cuối ID bàn
        
        ticket_frame = self.create_ticket_frame(order, header_text, "InStore.TLabel", "red")
        
        # Nút Hoàn thành
        btn = ttk.Button(ticket_frame, text="HOÀN THÀNH", style="Done.TButton",
                         command=lambda o_id=order_id, t_frame=ticket_frame: self.complete_order(o_id, t_frame, "served"))
        btn.pack(fill="x", padx=10, pady=10)
        
    def add_online_ticket(self, order):
        """Vẽ ticket cho đơn ONLINE"""
        order_id = order['_id']['$oid']
        customer_info = order.get('customer_info', {})
        header_text = f"ONLINE (GIAO HÀNG)"
        
        ticket_frame = self.create_ticket_frame(order, header_text, "Online.TLabel", "blue")
        
        # Thêm thông tin khách hàng
        customer_frame = ttk.Frame(ticket_frame, style="Ticket.TFrame", padding=(10, 0))
        ttk.Label(customer_frame, text=f"Khách: {customer_info.get('name')}", style="Item.TLabel").pack(anchor="w")
        ttk.Label(customer_frame, text=f"Địa chỉ: {customer_info.get('address')}", style="Item.TLabel", wraplength=280).pack(anchor="w")
        customer_frame.pack(fill="x")
        
        # Nút Hoàn thành (cho đơn online -> completed)
        btn = ttk.Button(ticket_frame, text="HOÀN THÀNH (ĐÃ GIAO)", style="Done.TButton",
                         command=lambda o_id=order_id, t_frame=ticket_frame: self.complete_order(o_id, t_frame, "completed"))
        btn.pack(fill="x", padx=10, pady=10)

    def create_ticket_frame(self, order, header_text, header_style, color):
        """Hàm chung để tạo 1 ticket"""
        order_id = order['_id']['$oid']
        
        # Khung chính của ticket
        ticket_frame = ttk.Frame(self.main_frame, width=300, style="Ticket.TFrame")
        ticket_frame.pack(side="left", fill="y", padx=5, pady=5, anchor="n")
        
        # 1. Header (Tên bàn / Online)
        time_str = datetime.fromisoformat(order['created_at']['$date']).strftime("%H:%M:%S")
        header_frame = ttk.Frame(ticket_frame)
        ttk.Label(header_frame, text=header_text, style=header_style).pack(side="left", fill="x", expand=True)
        ttk.Label(header_frame, text=time_str, style=header_style).pack(side="right")
        header_frame.pack(fill="x")
        
        # 2. Body (Danh sách món)
        body_frame = ttk.Frame(ticket_frame, style="Ticket.TFrame", padding=10)
        for item in order['items']:
            item_text = f"{item['quantity']} x   {item['menu_name']}"
            ttk.Label(body_frame, text=item_text, font=("Arial", 12), background="#f4f4f4").pack(anchor="w", pady=2)
        body_frame.pack(fill="x")
        
        return ticket_frame # Trả về frame để thêm nút

    def complete_order(self, order_id, ticket_frame, new_status):
        """Gọi API để cập nhật trạng thái và xóa ticket khỏi GUI"""
        try:
            # Chúng ta cần thêm hàm này vào api_client.py
            # (Tạm thời dùng requests trực tiếp)
            import requests
            url = f"{SERVER_URL}/api/orders/{order_id}/status"
            response = requests.put(url, json={"status": new_status})
            
            if response.status_code == 200:
                ticket_frame.destroy() # Xóa ticket khỏi màn hình
            else:
                messagebox.showerror("Lỗi", f"Không thể cập nhật order: {response.text}")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi kết nối khi cập nhật: {e}")

    def start_socketio(self):
        """Khởi động client SocketIO trong một thread riêng"""
        sio = socketio.Client()

        @sio.event
        def connect():
            print("KDS đã kết nối tới server!")

        @sio.event
        def disconnect():
            print("KDS đã ngắt kết nối!")

        @sio.event
        def new_order(data):
            """Lắng nghe đơn TẠI BÀN"""
            print(">>> KDS nhận (tại bàn):", data['table_id'])
            update_queue.put(('new_order', data)) # Đẩy vào queue

        @sio.event
        def new_online_order(data):
            """Lắng nghe đơn ONLINE"""
            print(">>> KDS nhận (ONLINE):", data['customer_info']['name'])
            update_queue.put(('new_online_order', data)) # Đẩy vào queue

        # Hàm chạy client trong thread
        def run_client():
            try:
                sio.connect(SERVER_URL)
                sio.wait()
            except Exception as e:
                print(f"Lỗi SocketIO: {e}")
                # An toàn cập nhật GUI
                update_queue.put(('error', str(e))) 

        # Bắt đầu thread
        socket_thread = threading.Thread(target=run_client, daemon=True)
        socket_thread.start()


# --- Hàm Main để chạy ứng dụng ---
if __name__ == "__main__":
    root = tk.Tk()
    app = KdsApp(root)
    root.mainloop()