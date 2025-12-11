# -*- coding: utf-8 -*-
import osmnx as ox
import sys

# Đảm bảo in ra màn hình không bị lỗi font
sys.stdout.reconfigure(encoding='utf-8')

def download_fuel_and_charging(filename="test.txt"):
    print(f"--- 🌍 ĐANG TẢI DỮ LIỆU: TRẠM SẠC + CÂY XĂNG ---")
    print("Khu vực: Ho Chi Minh City")
    
    # Chỉ lấy đúng 2 loại này
    tags = {
        #'amenity': ['charging_station', 'fuel']  # Thêm 'fuel' để lấy cây xăng1
        #'barrier': ['toll_booth']                 # Thêm dòng này để lấy trạm thu phí
        'highway': ['motorway', 'motorway_link'] # Cao tốc và đường dẫn lên/xuống
    }
    
    try:
        print("⏳ Đang gửi yêu cầu lên OpenStreetMap (Chờ xíu)...")
        
        # Tải dữ liệu
        gdf = ox.features_from_place("Ho Chi Minh City, Vietnam", tags)
        
        if gdf.empty:
            print("❌ Không tìm thấy dữ liệu nào.")
            return

        print(f"✅ Tìm thấy tổng cộng: {len(gdf)} địa điểm.")

        count = 0
        # Ghi vào file text.txt với mã hóa utf-8
        with open(filename, "w", encoding="utf-8") as f:
            for idx, row in gdf.iterrows():
                geom = row.geometry
                lat, lon = 0, 0
                
                # Xử lý tọa độ
                if geom.geom_type == 'Point':
                    lat, lon = geom.y, geom.x
                else:
                    # Nếu là vùng (Polygon) thì lấy tâm
                    lat, lon = geom.centroid.y, geom.centroid.x
                
                f.write(f"{lat} {lon}\n")
                count += 1
        
        print(f"🎉 Đã lưu {count} trạm vào file '{filename}' thành công!")
        print("👉 Bạn hãy chạy lại app.py để cập nhật bản đồ nhé.")
        
    except Exception as e:
        print(f"❌ Có lỗi xảy ra: {e}")

if __name__ == "__main__":
    download_fuel_and_charging()