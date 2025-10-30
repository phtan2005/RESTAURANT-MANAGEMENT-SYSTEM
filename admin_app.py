# admin_app.py
import tkinter as tk
from tkinter import ttk, messagebox
import api_client # Import file chúng ta vừa tạo

class AdminMenuApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Quản lý Menu (Admin)")
        self.root.geometry("800x600")

        # Biến lưu trữ _id của món đang chọn
        self.selected_item_id = None

        # --- Tạo Frame cho Form ---
        form_frame = ttk.Frame(root, padding="10")
        form_frame.pack(fill="x")
        
        # Cấu hình grid cho form
        form_frame.columnconfigure(1, weight=1)
        form_frame.columnconfigure(3, weight=1)
        
        # Cột 1
        ttk.Label(form_frame, text="Tên món:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(form_frame, textvariable=self.name_var, width=30)
        self.name_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        ttk.Label(form_frame, text="Giá:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.price_var = tk.DoubleVar()
        self.price_entry = ttk.Entry(form_frame, textvariable=self.price_var, width=30)
        self.price_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        # Cột 2
        ttk.Label(form_frame, text="Phân loại:").grid(row=0, column=2, padx=5, pady=5, sticky="w")
        self.category_var = tk.StringVar()
        self.category_entry = ttk.Entry(form_frame, textvariable=self.category_var, width=30)
        self.category_entry.grid(row=0, column=3, padx=5, pady=5, sticky="ew")

        ttk.Label(form_frame, text="Link ảnh:").grid(row=1, column=2, padx=5, pady=5, sticky="w")
        self.image_var = tk.StringVar()
        self.image_entry = ttk.Entry(form_frame, textvariable=self.image_var, width=30)
        self.image_entry.grid(row=1, column=3, padx=5, pady=5, sticky="ew")

        ttk.Label(form_frame, text="Sẵn có:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.available_var = tk.StringVar()
        self.available_combo = ttk.Combobox(form_frame, textvariable=self.available_var, values=["True", "False"])
        self.available_combo.grid(row=2, column=1, padx=5, pady=5, sticky="ew")
        self.available_combo.current(0) # Mặc định là True

        # --- Frame cho Nút bấm ---
        button_frame = ttk.Frame(root, padding="10")
        button_frame.pack(fill="x")

        ttk.Button(button_frame, text="Thêm", command=self.add_item).pack(side="left", padx=5)
        ttk.Button(button_frame, text="Cập nhật", command=self.update_item).pack(side="left", padx=5)
        ttk.Button(button_frame, text="Xóa", command=self.delete_item).pack(side="left", padx=5)
        ttk.Button(button_frame, text="Làm mới Form", command=self.clear_form).pack(side="left", padx=5)

        # --- Frame cho Treeview (Bảng) ---
        tree_frame = ttk.Frame(root, padding="10")
        tree_frame.pack(fill="both", expand=True)
        
        # Scrollbar
        tree_scroll = ttk.Scrollbar(tree_frame)
        tree_scroll.pack(side="right", fill="y")

        # Treeview
        self.tree = ttk.Treeview(tree_frame, yscrollcommand=tree_scroll.set, columns=("name", "price", "category", "available"), show="headings")
        self.tree.pack(fill="both", expand=True)
        tree_scroll.config(command=self.tree.yview)

        # Định nghĩa cột
        self.tree.heading("name", text="Tên món")
        self.tree.heading("price", text="Giá")
        self.tree.heading("category", text="Phân loại")
        self.tree.heading("available", text="Sẵn có")
        
        self.tree.column("name", width=200)
        self.tree.column("price", width=100)
        self.tree.column("category", width=100)
        self.tree.column("available", width=80)
        
        # Lưu trữ data (Mapping tree_id -> item_data)
        self.tree_data = {}

        # Gắn sự kiện click vào Treeview
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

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
            items = api_client.get_menu_items()
            if isinstance(items, dict) and "error" in items:
                 messagebox.showerror("Lỗi API", f"Không thể tải menu: {items['error']}")
                 return

            for item in items:
                values = (item['name'], item['price'], item['category'], item.get('available', True))
                
                # Chèn vào treeview
                tree_id = self.tree.insert("", "end", values=values)
                
                # Lưu data gốc (bao gồm _id)
                self.tree_data[tree_id] = item
                
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể kết nối tới server: {e}")

    def on_tree_select(self, event):
        """Khi click vào một dòng trong bảng"""
        try:
            selected_tree_id = self.tree.selection()[0] # Lấy id của dòng (vd: I001)
            item = self.tree_data[selected_tree_id]
            
            # Lưu _id của MongoDB
            self.selected_item_id = item['_id']['$oid']
            
            # Điền thông tin lên form
            self.name_var.set(item['name'])
            self.price_var.set(item['price'])
            self.category_var.set(item['category'])
            self.image_var.set(item.get('image_url', ''))
            self.available_var.set(str(item.get('available', True)))
        except IndexError:
            # Click vào khoảng trống, không làm gì
            pass

    def get_data_from_form(self):
        """Lấy dữ liệu từ các ô Entry"""
        return {
            "name": self.name_var.get(),
            "price": self.price_var.get(),
            "category": self.category_var.get(),
            "image_url": self.image_var.get(),
            "available": self.available_var.get()
        }

    def clear_form(self):
        """Xóa trắng các ô Entry"""
        self.name_var.set("")
        self.price_var.set(0.0)
        self.category_var.set("")
        self.image_var.set("")
        self.available_var.set("True")
        self.selected_item_id = None
        # Bỏ chọn trên treeview
        if self.tree.selection():
            self.tree.selection_remove(self.tree.selection()[0])

    def add_item(self):
        data = self.get_data_from_form()
        if not data['name'] or data['price'] <= 0:
            messagebox.showwarning("Thiếu thông tin", "Tên món và Giá là bắt buộc")
            return
            
        result = api_client.add_menu_item(data)
        if "error" in result:
            messagebox.showerror("Lỗi", f"Thêm thất bại: {result['error']}")
        else:
            messagebox.showinfo("Thành công", "Thêm món ăn thành công")
            self.populate_treeview()
            self.clear_form()

    def update_item(self):
        if not self.selected_item_id:
            messagebox.showwarning("Chưa chọn", "Vui lòng chọn một món ăn để cập nhật")
            return
            
        data = self.get_data_from_form()
        result = api_client.update_menu_item(self.selected_item_id, data)
        
        if "error" in result:
            messagebox.showerror("Lỗi", f"Cập nhật thất bại: {result['error']}")
        else:
            messagebox.showinfo("Thành công", "Cập nhật thành công")
            self.populate_treeview()
            self.clear_form()

    def delete_item(self):
        if not self.selected_item_id:
            messagebox.showwarning("Chưa chọn", "Vui lòng chọn một món ăn để xóa")
            return

        if messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn xóa món '{self.name_var.get()}'?"):
            result = api_client.delete_menu_item(self.selected_item_id)
            if "error" in result:
                messagebox.showerror("Lỗi", f"Xóa thất bại: {result['error']}")
            else:
                messagebox.showinfo("Thành công", "Xóa thành công")
                self.populate_treeview()
                self.clear_form()

# --- Hàm Main để chạy ứng dụng ---
if __name__ == "__main__":
    main_root = tk.Tk()
    app = AdminMenuApp(main_root)
    main_root.mainloop()