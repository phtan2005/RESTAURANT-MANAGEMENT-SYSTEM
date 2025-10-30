# admin_tables_app.py
import tkinter as tk
from tkinter import ttk, messagebox
import api_client # File client API của chúng ta
from datetime import datetime

class AdminTablesApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Quản lý Bàn (Admin)")
        self.root.geometry("800x600")

        # Biến lưu trữ {tree_id: table_data}
        self.tree_data = {}
        self.selected_tree_id = None
        self.selected_table_id = None # MongoDB _id

        # --- Frame cho Treeview (Bảng) ---
        tree_frame = ttk.Frame(root, padding="10")
        tree_frame.pack(fill="both", expand=True, side="top")
        
        # Scrollbar
        tree_scroll = ttk.Scrollbar(tree_frame)
        tree_scroll.pack(side="right", fill="y")

        # Treeview
        self.tree = ttk.Treeview(tree_frame, yscrollcommand=tree_scroll.set, 
                                 columns=("number", "floor", "status", "info"), 
                                 show="headings")
        self.tree.pack(fill="both", expand=True)
        tree_scroll.config(command=self.tree.yview)

        # Định nghĩa cột
        self.tree.heading("number", text="Số Bàn")
        self.tree.heading("floor", text="Tầng")
        self.tree.heading("status", text="Trạng thái")
        self.tree.heading("info", text="Thông tin (Đặt bàn/Khách)")
        
        self.tree.column("number", width=80, anchor="center")
        self.tree.column("floor", width=80, anchor="center")
        self.tree.column("status", width=120)
        self.tree.column("info", width=300)
        
        # Gắn sự kiện click
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        # --- Frame Cập nhật (Form) ---
        update_frame = ttk.Frame(root, padding="10")
        update_frame.pack(fill="x", side="bottom")

        self.selected_table_label = ttk.Label(update_frame, text="Chưa chọn bàn", font=("Arial", 12, "bold"))
        self.selected_table_label.pack(side="left", padx=10)

        ttk.Label(update_frame, text="Đổi trạng thái:").pack(side="left", padx=(10, 0))
        
        self.status_var = tk.StringVar()
        self.status_combo = ttk.Combobox(update_frame, textvariable=self.status_var, 
                                         values=["available", "occupied", "reserved"], 
                                         state="disabled") # Bị vô hiệu hóa cho đến khi chọn 1 bàn
        self.status_combo.pack(side="left", padx=5)
        
        self.update_button = ttk.Button(update_frame, text="Cập nhật", state="disabled", command=self.update_table_status)
        self.update_button.pack(side="left", padx=10)

        self.refresh_button = ttk.Button(update_frame, text="Tải lại 🔄", command=self.populate_treeview)
        self.refresh_button.pack(side="right", padx=10)

        # Tải dữ liệu lần đầu
        self.populate_treeview()

    def populate_treeview(self):
        """Tải dữ liệu từ API và hiển thị lên bảng"""
        # Xóa dữ liệu cũ
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.tree_data.clear()
        
        # Tải dữ liệu mới
        try:
            tables = api_client.get_tables()
            if isinstance(tables, dict) and "error" in tables:
                 messagebox.showerror("Lỗi API", f"Không thể tải danh sách bàn: {tables['error']}")
                 return

            for table in tables:
                status = table.get('status', 'N/A')
                info = ""
                
                # Hiển thị thông tin đặt bàn (nếu có)
                if status == 'reserved' and 'reservation_info' in table:
                    info_data = table['reservation_info']
                    try:
                        # Chuyển đổi $date (string) sang datetime object rồi format
                        time_obj = datetime.fromisoformat(info_data['reservation_time']['$date'].replace("Z", "+00:00"))
                        time_str = time_obj.strftime('%H:%M %d/%m')
                        info = f"[RESERVED] {info_data['customer_name']} - {time_str}"
                    except Exception:
                        info = f"[RESERVED] {info_data['customer_name']}"
                
                elif status == 'occupied':
                    info = "(Đang có khách)"

                values = (table['table_number'], table.get('floor', 1), status, info)
                
                # Chèn vào treeview
                tree_id = self.tree.insert("", "end", values=values)
                
                # Lưu data gốc (bao gồm _id)
                self.tree_data[tree_id] = table
                
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể kết nối tới server: {e}")
        
        # Xóa lựa chọn cũ
        self.clear_selection()

    def on_tree_select(self, event):
        """Khi click vào một dòng trong bảng"""
        try:
            self.selected_tree_id = self.tree.selection()[0] # Lấy id của dòng (vd: I001)
            table = self.tree_data[self.selected_tree_id]
            
            # Lưu _id của MongoDB
            self.selected_table_id = table['_id']['$oid']
            
            # Cập nhật form
            self.selected_table_label.config(text=f"Đang chọn: Bàn {table['table_number']}")
            self.status_var.set(table['status'])
            
            # Kích hoạt nút
            self.status_combo.config(state="readonly")
            self.update_button.config(state="normal")
            
        except IndexError:
            # Click vào khoảng trống
            self.clear_selection()

    def clear_selection(self):
        """Xóa trắng form và vô hiệu hóa nút"""
        self.selected_table_label.config(text="Chưa chọn bàn")
        self.status_var.set("")
        self.status_combo.config(state="disabled")
        self.update_button.config(state="disabled")
        self.selected_tree_id = None
        self.selected_table_id = None
        
        if self.tree.selection():
            self.tree.selection_remove(self.tree.selection()[0])

    def update_table_status(self):
        """Gọi API để cập nhật trạng thái bàn"""
        if not self.selected_table_id:
            messagebox.showwarning("Lỗi", "ID bàn không hợp lệ.")
            return

        new_status = self.status_var.get()
        if not new_status:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn trạng thái mới.")
            return

        try:
            # Chúng ta cần thêm hàm này vào api_client.py
            import requests
            url = f"{api_client.BASE_URL}/tables/{self.selected_table_id}"
            response = requests.put(url, json={"status": new_status})
            
            result = response.json()
            if response.status_code != 200:
                raise Exception(result.get("message", response.text))

            messagebox.showinfo("Thành công", f"Cập nhật trạng thái thành công!")
            # Tải lại bảng
            self.populate_treeview() 
            # (API đã tự động gửi SocketIO cho POS)
            
        except Exception as e:
            messagebox.showerror("Lỗi", f"Cập nhật thất bại: {e}")


# --- Hàm Main để chạy ứng dụng ---
if __name__ == "__main__":
    main_root = tk.Tk()
    app = AdminTablesApp(main_root)
    main_root.mainloop()