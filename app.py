from flask import Flask, request, jsonify, render_template
import osmnx as ox
from osmnx import distance
import requests
import os

# --- QUAN TRỌNG: Import từ file algo.py ---
from algo import a_star, uniform_cost_search, move_along_path

app = Flask(__name__)

# ==========================================
# 1. KHỞI TẠO BẢN ĐỒ & TRẠM SẠC
# ==========================================
GRAPH_FILENAME = "hcmc_map.graphml"
CHARGING_FILENAME = "charging.txt"

print("--- ⏳ ĐANG KHỞI ĐỘNG SERVER ---")

# 1.1 Load hoặc Tải bản đồ
if os.path.exists(GRAPH_FILENAME):
    print(f"-> ✅ Đang đọc bản đồ từ file '{GRAPH_FILENAME}' (Sẽ rất nhanh)...")
    G = ox.load_graphml(GRAPH_FILENAME)
else:
    print(f"-> ⚠️ Chưa có file bản đồ. Đang tải từ Internet (Mất vài phút)...")
    place = "Ho Chi Minh City, Vietnam"
    G = ox.graph_from_place(place, network_type='drive', retain_all=True)
    distance.add_edge_lengths(G)
    ox.save_graphml(G, GRAPH_FILENAME)
    print("-> ✅ Đã tải và lưu bản đồ xong.")
#load trạm thu phí
def load_toll_stations(filename="toll.txt"):
    """Đọc tọa độ các trạm thu phí từ file và trả về danh sách."""
    stations = []
    try:
        with open(filename, 'r') as f:
            for line in f:
                cleaned_line = line.strip()
                if not cleaned_line or cleaned_line.startswith('#'): # Bỏ qua dòng trống hoặc chú thích
                    continue
                # Giả định dữ liệu là Lat Lon, tách ra 2 giá trị
                lat_str, lon_str = cleaned_line.split() 
                lat = float(lat_str)
                lon = float(lon_str)
                stations.append({
                    "lat": lat,
                    "lon": lon
                })
    except FileNotFoundError:
        print(f"CẢNH BÁO: Không tìm thấy file {filename}. Khởi tạo danh sách trạm thu phí rỗng.")
    except ValueError:
        print(f"LỖI DỮ LIỆU: Cú pháp không hợp lệ trong file {filename}.")
    return stations

toll_stations = load_toll_stations()

# 1.2 Load trạm sạc
charging_nodes = set()
if os.path.exists(CHARGING_FILENAME):
    lats, lons = [], []
    with open(CHARGING_FILENAME, 'r') as f:
        for line in f:
            try:
                parts = line.strip().split()
                if len(parts) >= 2:
                    lats.append(float(parts[0]))
                    lons.append(float(parts[1]))
            except: pass
    if lats:
        # Map tọa độ lat/lon thành Node ID trên bản đồ
        charging_nodes = set(ox.nearest_nodes(G, lons, lats))
        print(f"-> ✅ Đã load {len(charging_nodes)} trạm sạc.")
else:
    print("-> ⚠️ Cảnh báo: Không tìm thấy file charging.txt.")

print("--- 🚀 SERVER ĐÃ SẴN SÀNG ---")


# ==========================================
# 2. CÁC ROUTE XỬ LÝ (WEB API)
# ==========================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/a_star', methods=['POST'])
def aStar():
    # 1. Nhận tọa độ từ Web
    data = request.get_json()
    lat1, lon1 = data['start']
    lat2, lon2 = data['end']
    avoid_tolls = False;
    avoid_tolls = data['avoid_tolls']

    print(f"\n🌍 [WEB REQUEST A*]: ({lat1}, {lon1}) -> ({lat2}, {lon2})")
    orig = ox.nearest_nodes(G, lon1, lat1)
    dest = ox.nearest_nodes(G, lon2, lat2)
    

    # 2. Chạy thuật toán để tìm đường
    route = a_star(G, orig, dest, charging_stations = charging_nodes, toll_nodes=toll_nodes, avoid_tolls=avoid_tolls)

    if route is None:
        return jsonify({'error': 'Không tìm được đường đi phù hợp'}), 404

    # 3. KÍCH HOẠT MÔ PHỎNG TRÊN CONSOLE (Web sẽ chờ)
    print("\n" + "!"*60)
    print("⚠️  THÔNG BÁO: Đã tìm thấy đường!")
    print("👉  Vui lòng tương tác trên cửa sổ TERMINAL này để sạc pin.")
    print("!"*60)
   
    move_along_path(G, route, charging_nodes, toll_nodes=toll_nodes, avoid_tolls=avoid_tolls)

    print("\n✅ Mô phỏng hoàn tất. Đang gửi kết quả về Web để vẽ...")

    # 4. Trả kết quả về Web
    route_coords = [[G.nodes[n]['y'], G.nodes[n]['x']] for n, _, _ in route]
    return jsonify({'route': route_coords})


@app.route('/ucs', methods=['POST'])
def ucs():
    # 1. Nhận tọa độ từ Web
    data = request.get_json()
    lat1, lon1 = data['start']
    lat2, lon2 = data['end']
    avoid_tolls = False;
    avoid_tolls = data['avoid_tolls']
    print(f"\n🌍 [WEB REQUEST UCS]: ({lat1}, {lon1}) -> ({lat2}, {lon2})")

    orig = ox.nearest_nodes(G, lon1, lat1)
    dest = ox.nearest_nodes(G, lon2, lat2)

    # 2. Chạy thuật toán
    route = uniform_cost_search(G, orig, dest, charging_stations=charging_nodes, toll_nodes=toll_nodes, avoid_tolls=avoid_tolls)

    if route is None:
        return jsonify({'error': 'Không tìm được đường đi phù hợp'}), 404

    # 3. KÍCH HOẠT MÔ PHỎNG TRÊN CONSOLE
    print("\n" + "!"*60)
    print("⚠️  THÔNG BÁO: Đã tìm thấy đường!")
    print("👉  Vui lòng tương tác trên cửa sổ TERMINAL này để sạc pin.")
    print("!"*60)


    move_along_path(G, route, charging_nodes, toll_nodes=toll_nodes, avoid_tolls=avoid_tolls)

    print("\n✅ Mô phỏng hoàn tất. Đang gửi kết quả về Web để vẽ...")

    # 4. Trả kết quả về Web
    route_coords = [[G.nodes[n]['y'], G.nodes[n]['x']] for n, _, _ in route]
    return jsonify({'route': route_coords})


@app.route('/geocode', methods=['POST'])
def geocode():
    data = request.get_json()
    address = data['address']
    
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": address, "format": "json", "limit": 1}
    headers = {"User-Agent": "TTNT/1.0"}
    
    try:
        response = requests.get(url, params=params, headers=headers)
        data = response.json()
        if data:
            return jsonify({"lat": float(data[0]["lat"]), "lon": float(data[0]["lon"])})
    except:
        pass
    return jsonify({"error": "Không tìm thấy địa chỉ"}), 404

@app.route('/charging', methods=['GET'])
def load_charging_route():
    # Trả về list tọa độ trạm sạc gốc để vẽ marker
    stations = []
    if os.path.exists(CHARGING_FILENAME):
         with open(CHARGING_FILENAME, 'r') as f:
            for line in f:
                try:
                    parts = line.strip().split()
                    if len(parts) >= 2:
                        stations.append({"lat": float(parts[0]), "lon": float(parts[1])})
                except: continue
    return jsonify(stations)

@app.route('/tolls', methods=['GET'])
def get_tolls():
    """Trả về danh sách trạm thu phí dưới dạng JSON."""
    return jsonify(toll_stations)
toll_lats = [s["lat"] for s in toll_stations]
toll_lons = [s["lon"] for s in toll_stations]
# Map tọa độ lat/lon thành Node ID trên bản đồ
toll_nodes = set(ox.nearest_nodes(G, toll_lons, toll_lats))
print(f"-> ✅ Đã load {len(toll_nodes)} trạm thu phí.")

if __name__ == '__main__':
    # use_reloader=False là BẮT BUỘC để tránh lỗi khi nhập input() từ bàn phím
    app.run(debug=True, use_reloader=False)