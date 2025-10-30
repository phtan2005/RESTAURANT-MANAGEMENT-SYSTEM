import qrcode
import os

# URL mà QR code sẽ trỏ tới
# (Đây là route /menu chúng ta tạo trong app.py)
url = "http://localhost:5000/menu" 

# Nếu bạn muốn QR code trỏ đến IP mạng LAN (để điện thoại quét được)
# 1. Tìm IP của bạn (vd: 192.168.1.10)
# 2. Chạy server Flask: python app.py --host=0.0.0.0
# 3. Đổi URL ở dưới:
# url = "http://192.168.1.10:5000/menu"

img = qrcode.make(url)
filename = "menu_qr_code.png"
img.save(filename)

print(f"✅ Đã tạo mã QR thành công!")
print(f"File được lưu tại: {os.path.abspath(filename)}")
print(f"Bạn có thể in file này và đặt tại bàn.")    