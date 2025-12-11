import heapq
import math
from re import A
import time
import msvcrt # Thư viện bắt phím ESC trên Windows

# ==========================================
# 1. CẤU TRÚC DỮ LIỆU & HÀM HỖ TRỢ
# ==========================================
class Node:
    __slots__ = ('name', 'parent', 'g', 'h', 'battery', 'x', 'y')
    def __init__(self, name, parent=None, g=0, h=0, battery=10, x=None, y=None):
        self.name = name
        self.parent = parent
        self.g = g
        self.h = h
        self.battery = battery
        self.x = x
        self.y = y
    
    # Hàm f() tính chi phí tổng
    # Với UCS: h luôn = 0 nên f = g
    # Với A*: f = g + h (hoặc h*2.0 để chạy nhanh hơn)
    def f(self): return self.g + (self.h * 2.0)
    def __lt__(self, other): return self.f() < other.f()

def euclidean_distance(G, node1, node2):
    """Tính khoảng cách chim bay (Dùng cho A*)"""
    x1, y1 = G.nodes[node1]['x'], G.nodes[node1]['y']
    x2, y2 = G.nodes[node2]['x'], G.nodes[node2]['y']
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)

def get_state_key(node_id, battery):
    """Làm tròn pin thành số nguyên để giảm không gian tìm kiếm"""
    return (node_id, int(battery))

# ==========================================
# 2. THUẬT TOÁN 1: UNIFORM COST SEARCH (UCS)
# ==========================================
def uniform_cost_search(G, start, goal, charging_stations,toll_nodes=set(), avoid_tolls=False, max_battery=10, consumption_rate=0.001):
    print(f"\n🚀 [UCS] Tìm đường {start} -> {goal} (Pin max: {max_battery})")
    
    start_x, start_y = G.nodes[start]['x'], G.nodes[start]['y']
    # UCS thì h = 0
    start_node = Node(start, g=0, h=0, battery=max_battery, x=start_x, y=start_y)
    
    open_set = [start_node]
    heapq.heapify(open_set)
    
    best_g = {}
    best_g[get_state_key(start, max_battery)] = 0
    
    while open_set:

        current_node = heapq.heappop(open_set)

        # 1. Kiểm tra đích
        if current_node.name == goal:
            print(f"✅ [UCS] ĐÃ TÌM THẤY! Pin: {current_node.battery:.2f}")
            path = []
            while current_node:
                path.append((current_node.name, current_node.battery, (current_node.x, current_node.y)))
                current_node = current_node.parent
            return path[::-1]

        # 2. Pruning
        state_key = get_state_key(current_node.name, current_node.battery)
        if state_key in best_g and best_g[state_key] < current_node.g: continue

        # 3. Logic Sạc (UCS)
        if current_node.name in charging_stations:
            if current_node.battery < (max_battery * 0.7):
                charge_levels = [max_battery]
                for level in charge_levels:
                    if current_node.battery < level:
                        penalty = (level - current_node.battery) * 2 
                        charged_node = Node(current_node.name, current_node.parent, 
                                            current_node.g + penalty, 
                                            0, # UCS h vẫn bằng 0
                                            level, current_node.x, current_node.y)
                        s_key = get_state_key(charged_node.name, charged_node.battery)
                        if s_key not in best_g or best_g[s_key] > charged_node.g:
                            best_g[s_key] = charged_node.g
                            heapq.heappush(open_set, charged_node)

        # 4. Di chuyển (UCS)
        for neighbor in G.neighbors(current_node.name):
            edge_data = G[current_node.name][neighbor][0]
            dist = edge_data.get('length', 1.0)
            needed = dist * consumption_rate
            if current_node.battery < needed: continue 

            new_g = current_node.g + dist
            if neighbor in toll_nodes:
                if avoid_tolls:
                    continue # Có thể dùng continue thay vì penalty lớn      
            new_batt = current_node.battery - needed            
            # A*: Tính h cho neighbor mới
            new_h = euclidean_distance(G, neighbor, goal)
            
            neighbor_node = Node(neighbor, current_node, new_g, new_h, new_batt, G.nodes[neighbor]['x'], G.nodes[neighbor]['y'])
            
            s_key = get_state_key(neighbor, new_batt)
            if s_key not in best_g or best_g[s_key] > new_g:
                best_g[s_key] = new_g
                heapq.heappush(open_set, neighbor_node)
    
    print("❌ [UCS] Không tìm thấy đường.")
    return None

# ==========================================
# 3. THUẬT TOÁN 2: A* (A-STAR)
# ==========================================
def a_star(G, start, goal, charging_stations,toll_nodes=set(), avoid_tolls=False, max_battery=10, consumption_rate=0.001):
    print(f"\n🚀 [A*] Tìm đường {start} -> {goal} (Pin max: {max_battery})")
    
    start_x, start_y = G.nodes[start]['x'], G.nodes[start]['y']
    # A*: Tính h ngay từ đầu
    h_start = euclidean_distance(G, start, goal)
    start_node = Node(start, g=0, h=h_start, battery=max_battery, x=start_x, y=start_y)
    
    open_set = [start_node]
    heapq.heapify(open_set)
    
    best_g = {}
    best_g[get_state_key(start, max_battery)] = 0
    
    while open_set:

        current_node = heapq.heappop(open_set)

        # 1. Kiểm tra đích
        if current_node.name == goal:
            print(f"✅ [A*] ĐÃ TÌM THẤY! Pin: {current_node.battery:.2f}")
            path = []
            while current_node:
                path.append((current_node.name, current_node.battery, (current_node.x, current_node.y)))
                current_node = current_node.parent
            return path[::-1]

        # 2. Pruning
        state_key = get_state_key(current_node.name, current_node.battery)
        if state_key in best_g and best_g[state_key] < current_node.g: continue

        # 3. Logic Sạc (A*)
        if current_node.name in charging_stations:
            if current_node.battery < (max_battery * 0.7):
                charge_levels = [max_battery]
                for level in charge_levels:
                    if current_node.battery < level:
                        penalty = (level - current_node.battery) * 2 
                        charged_node = Node(current_node.name, current_node.parent, 
                                            current_node.g + penalty, 
                                            current_node.h, # Giữ nguyên h
                                            level, current_node.x, current_node.y)
                        s_key = get_state_key(charged_node.name, charged_node.battery)
                        if s_key not in best_g or best_g[s_key] > charged_node.g:
                            best_g[s_key] = charged_node.g
                            heapq.heappush(open_set, charged_node)

        # 4. Di chuyển (A*)
        for neighbor in G.neighbors(current_node.name):
            edge_data = G[current_node.name][neighbor][0]
            dist = edge_data.get('length', 1.0)
            needed = dist * consumption_rate
            if current_node.battery < needed: continue 

            new_g = current_node.g + dist
            if neighbor in toll_nodes:
                if avoid_tolls:
                    continue # Có thể dùng continue thay vì penalty lớn            

            new_batt = current_node.battery - needed            
            # A*: Tính h cho neighbor mới
            new_h = euclidean_distance(G, neighbor, goal)
            
            neighbor_node = Node(neighbor, current_node, new_g, new_h, new_batt, G.nodes[neighbor]['x'], G.nodes[neighbor]['y'])
            
            s_key = get_state_key(neighbor, new_batt)
            if s_key not in best_g or best_g[s_key] > new_g:
                best_g[s_key] = new_g
                heapq.heappush(open_set, neighbor_node)
    
    print("❌ [A*] Không tìm thấy đường.")
    return None


# ==========================================
# 4. MÔ PHỎNG THỰC TẾ (SẠC VỚI PHÍM ESC)
# ==========================================
class Color:
    GREEN = "\033[92m"      # Xanh lá sáng
    YELLOW = "\033[93m"     # Vàng sáng
    CYAN = "\033[96m"       # Xanh dương sáng
    RED = "\033[91m"        # Đỏ sáng
    BOLD = "\033[1m"        # In đậm
    RESET = "\033[0m"       # Reset về màu thường

def perform_charging_effect(current_battery, target_battery):
    print(f"   {Color.YELLOW}🔌 Đã cắm sạc... (Mục tiêu: {target_battery:.2f}%){Color.RESET}")
    print(f"   👉 [TIP] Bấm phím {Color.RED}'ESC'{Color.RESET} để NGẮT SẠC NGAY.")
    
    curr = float(current_battery)
    target = float(target_battery)
    
    # Xóa bộ nhớ đệm phím thừa
    while msvcrt.kbhit():
        msvcrt.getch()

    while curr < target:
        # Check phím ESC (10 lần/giây)
        for _ in range(5): 
            time.sleep(0.2) 
            if msvcrt.kbhit():
                key = msvcrt.getch()
                if key == b'\x1b': # ESC Key
                    print(f"\n   {Color.RED}🛑 ĐÃ NGẮT SẠC! Pin dừng ở: {curr:.2f}%{Color.RESET}")
                    time.sleep(0.5) 
                    return float(curr)
        
        curr += 1.0     
        if curr > target: curr = target
        print(f"   ... Đang sạc: {Color.GREEN}{curr:.2f}%{Color.RESET}")
    time.sleep(2)
    print(f"   ✅ Sạc hoàn tất! pin hiện tại là {curr:.2f}% Rút dây sạc.")
    return float(curr)


def move_along_path(G, path, charging_stations, toll_nodes=set(), avoid_tolls=False, max_battery=10, consumption_rate=0.001):
    print("\n" + "="*50)
    print(f"{Color.BOLD}🚗  BẮT ĐẦU MÔ PHỎNG (CONSOLE MODE){Color.RESET}")
    print(f"    MAX BATTERY: {max_battery}")
    print("="*50)

    if not path:
        print("❌ Lỗi: Không có lộ trình.")
        return

    total_distance_m = 0.0
    total_charged_amount = 0.0 # Tổng số % pin đã nạp thêm
    charge_count = 0

    current_node_name = path[0][0]
    current_battery = path[0][1] 

    cnt = 0;
    print(f"📍 Xuất phát: {current_node_name} | Pin: {current_battery:.2f}/{max_battery}")

    for i in range(len(path) - 1):
        this_node = path[i][0]
        next_node = path[i+1][0]


        if this_node in toll_nodes:
            station_name = G.nodes[this_node].get('name', f"Trạm {this_node}")
            if avoid_tolls:
                print(f"{Color.CYAN}⚠️ [TOLL] Đã né trạm thu phí tại {this_node}.{Color.RESET}")
            else:
                cnt += 1;
                print(f"{Color.CYAN}💵 [TOLL] Đang qua trạm thu phí tại: {station_name}.{Color.RESET}")
                #print(f"{Color.CYAN}💵 [TOLL] Đang qua trạm thu phí tại {this_node}.{Color.RESET}")

        # --- LOGIC TẠI TRẠM SẠC ---
        if this_node in charging_stations:
            print(f"\n{Color.YELLOW}⚡ [TRẠM SẠC] Tại {this_node}. Pin: {current_battery:.2f}{Color.RESET}")
            
            # Tính toán pin cần thiết
            needed_battery = 0
            target_label = "Đích" 
            for j in range(i, len(path) - 1):
                u, v = path[j][0], path[j+1][0]
                needed_battery += G[u][v][0].get('length', 1.0) * consumption_rate
                if v in charging_stations: target_label = "Trạm sau"; break

            # === LOGIC TỰ ĐỘNG BỎ QUA ===
            low_battery_threshold = max_battery * 0.2

            if current_battery > low_battery_threshold and current_battery > needed_battery:
                print(f"{Color.GREEN}   ⏩ Đủ pin tới {target_label}. Tự động đi tiếp.{Color.RESET}\n")

            else:
                # Nếu không đủ (hoặc dư ít) -> Hiện menu hỏi
                if current_battery <= low_battery_threshold:
                    print(f"\n   {Color.RED}⚠️  CẢNH BÁO: Pin yếu (Dưới 20%)! Nên sạc ngay.{Color.RESET}")
                if current_battery < needed_battery:
                    print(f"   {Color.RED}⚠️  CẢNH BÁO: Không đủ pin tới {target_label}!{Color.RESET}")
                while True:
                    print(f"\n   ℹ️  Cần: {needed_battery:.2f} tới {target_label}")
                    print(f"   [1] Sạc đầy")
                    print(f"   [2] Sạc một phần")
                    print(f"   [3] Đi tiếp")
                    
                    choice = input("   >> Chọn: ")
                    temp_battery = current_battery 

                    charged_amount = 0.0

                    if choice == '1':
                        temp_battery = perform_charging_effect(current_battery, max_battery)
                        charged_amount = temp_battery - current_battery
                    elif choice == '2':
                        try:
                            amount = float(input("   >> Thêm bao nhiêu: "))
                            target = min(max_battery, current_battery + amount)
                            temp_battery = perform_charging_effect(current_battery, target)
                            charged_amount = temp_battery - current_battery
                        except: continue
                    elif choice == '3': pass
                    else: continue

                    if charged_amount > 0:
                        charge_count += 1
                        total_charged_amount += charged_amount

                    current_battery = temp_battery
                    
                    if current_battery < needed_battery:
                        print(f"   {Color.RED}⚠️ CẢNH BÁO: Pin ({current_battery:.2f}) KHÔNG ĐỦ để tới {target_label}{Color.RESET}")
                        confirm = input("      Vẫn muốn đi tiếp? (y/n): ").lower()
                        if confirm == 'y': break 
                        else: continue 
                    else: 
                        print("   ✅ Đủ pin. Lên đường!")
                        break 

        # --- DI CHUYỂN ---
        edge_data = G[this_node][next_node][0]
        dist = edge_data.get('length', 1.0)
        cost = dist * consumption_rate
        
        distance_m = edge_data.get('length', 1.0)
        total_distance_m += dist
        current_battery -= cost

        road_name = edge_data.get('name', 'Đường không tên')
        if isinstance(road_name, list):
            road_name = " / ".join(str(n) for n in road_name)

        print(f"⬇ Đi {road_name} ({distance_m:.0f}m) - Tốn {cost:.2f}% - Còn: {current_battery:.2f}%Pin")
        time.sleep(0.2)  # Giả lập thời gian di chuyển

        if current_battery < 0:
            print(f"{Color.RED}💀 HẾT PIN! (Âm {abs(current_battery):.2f}){Color.RESET}")
            print(f"❌ XE DỪNG TẠI CHỖ. TỔNG QUÃNG ĐƯỜNG ĐÃ ĐI: {total_distance_m/1000:.2f} KM")
            return


    print(f"{Color.RED}🏁  {Color.GREEN}CHÚC MỪNG! ĐÃ ĐẾN ĐÍCH AN TOÀN.")
    print(f"{Color.CYAN}    🚗 Tổng hành trình:  {total_distance_m/1000:.2f} km")
    print(f"{Color.YELLOW}    🔋 Pin còn lại:      {current_battery:.2f} / {max_battery}")
    print(f"{Color.YELLOW}    ⚡ Số lần sạc:       {charge_count} lần")
    print(f"{Color.YELLOW}    🔌 Tổng pin đã nạp:  {total_charged_amount:.2f} %")
    print(f"{Color.CYAN}    🛣️  Tổng số trạm thu phí đã qua: {cnt}");
    print(f"{Color.GREEN}" + "="*50 + Color.RESET)