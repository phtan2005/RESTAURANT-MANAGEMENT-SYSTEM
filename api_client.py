# api_client.py
import requests
import json

BASE_URL = "http://localhost:5000/api"

def _handle_response(response):
    """Hàm helper để kiểm tra lỗi"""
    if response.status_code >= 200 and response.status_code < 300:
        return response.json()
    else:
        print(f"Lỗi API: {response.status_code}", response.text)
        return {"error": response.text, "status_code": response.status_code}

# --- Menu API ---
def get_menu_items():
    return _handle_response(requests.get(f"{BASE_URL}/menu_items"))

def add_menu_item(data):
    # Chuyển đổi 'available' sang boolean
    data['available'] = (data['available'] == 'True')
    return _handle_response(requests.post(f"{BASE_URL}/menu_items", json=data))

def update_menu_item(item_id, data):
    data['available'] = (data['available'] == 'True')
    return _handle_response(requests.put(f"{BASE_URL}/menu_items/{item_id}", json=data))

def delete_menu_item(item_id):
    return _handle_response(requests.delete(f"{BASE_URL}/menu_items/{item_id}"))

# --- Table API ---
def get_tables():
    return _handle_response(requests.get(f"{BASE_URL}/tables"))

# --- Order API ---
def create_order(order_data):
    return _handle_response(requests.post(f"{BASE_URL}/orders", json=order_data))

# --- Checkout API ---
def checkout_table(table_id, phone, payment_method):
    data = {
        "customer_phone": phone,
        "payment_method": payment_method
    }
    return _handle_response(requests.post(f"{BASE_URL}/checkout/table/{table_id}", json=data))

# --- Loyalty API (Mới) ---
def get_gifts():
    return _handle_response(requests.get(f"{BASE_URL}/gifts"))

def get_customer(phone):
    return _handle_response(requests.get(f"{BASE_URL}/customer/{phone}"))

def redeem_gift(phone, gift_id):
    data = {
        "customer_phone": phone,
        "gift_id": gift_id
    }
    return _handle_response(requests.post(f"{BASE_URL}/redeem", json=data))

# Test
if __name__ == "__main__":
    print("--- Đang test API client ---")
    items = get_menu_items()
    print(f"Lấy được {len(items)} món ăn")
    print("--------------------------")