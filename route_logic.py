import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

def load_routes():
    """
    讀取交通方案與各類固定時刻表資料。
    輸入：無
    輸出：routes (list), schedules (dict)
    """
    with open(BASE_DIR / "menu.json", "r", encoding="utf-8") as f:
        routes = json.load(f)
    with open(BASE_DIR / "bus_schedule.json", "r", encoding="utf-8") as f:
        bus_data = json.load(f)
    with open(BASE_DIR / "hsr_schedule.json", "r", encoding="utf-8") as f:
        hsr_data = json.load(f)
    with open(BASE_DIR / "train_schedule.json", "r", encoding="utf-8") as f:
        train_data = json.load(f)
    with open(BASE_DIR / "coach_schedule.json", "r", encoding="utf-8") as f:
        coach_data = json.load(f)

    schedules = {
        "bus": bus_data,
        "hsr": hsr_data,
        "train": train_data,
        "coach": coach_data
    }
    return routes, schedules


def get_city_routes(routes, city):
    """
    從所有路線中篩選出指定城市的交通方案。
    輸入：routes (list), city (字串)
    輸出：city_routes (list)
    """
    city_routes = []
    for route in routes:
        if route["city"] == city:
            city_routes.append(route)
    return city_routes
def extract_trip_info(user_text):
    """
    從使用者的自然語言輸入中，擷取行程方向、城市、偏好與是否有機車。
    輸入：user_text (字串)
    輸出：包含 trip_type, city, preference, has_scooter 的字典
    """
    info = {
        "trip_type": "回家",
        "city": "台北",
        "preference": "省時間",
        "has_scooter": False
    }

    # 1. 判斷回家或返校
    if "回中央" in user_text or "返校" in user_text or "回學校" in user_text:
        info["trip_type"] = "返校"
    else:
        info["trip_type"] = "回家"

    # 2. 判斷目標城市
    cities = ["台北", "台中", "台南", "高雄"]
    for c in cities:
        if c in user_text:
            info["city"] = c
            break

    # 3. 判斷使用者偏好
    if "省錢" in user_text or "便宜" in user_text or "預算" in user_text:
        info["preference"] = "省錢"
    elif "省麻煩" in user_text or "少轉乘" in user_text or "方便" in user_text:
        info["preference"] = "省麻煩"
    else:
        info["preference"] = "省時間"

    # 4. 判斷是否有機車
    if "沒機車" in user_text or "沒有機車" in user_text:
        info["has_scooter"] = False
    elif "機車" in user_text:
        info["has_scooter"] = True

    return info

def calculate_route(city_routes, trip_info, schedules):
    """
    根據高鐵、台鐵、客運與中央公車時刻表及機車規則，計算完整路程。
    機車規則：僅限桃園端（中央大學 <-> 車站/轉運站），外縣市不可騎機車。
    輸入：city_routes (list), trip_info (dict), schedules (dict)
    輸出：calculated_routes (list)
    """
    station_map = {
        "台北": "台北車站/轉運站",
        "台中": "台中車站/轉運站",
        "台南": "台南車站/轉運站",
        "高雄": "高雄車站/轉運站"
    }
    target_station = station_map[trip_info["city"]]
    bus_data = schedules["bus"]
    calculated_routes = []

    for r in city_routes:
        item = r.copy()
        hub = item["hub_type"]

        # 判斷桃園端接駁方式（機車 vs 公車，支援高鐵、台鐵、客運）
        if trip_info["has_scooter"]:
            if hub == "hsr":
                ncu_leg = "騎機車 (20分鐘) ↔ 桃園高鐵站"
                extra_time = 20
            elif hub == "train":
                ncu_leg = "騎機車 (25分鐘) ↔ 桃園火車站"
                extra_time = 25
            else:
                ncu_leg = "騎機車 (15分鐘) ↔ 中壢客運轉運站"
                extra_time = 15
            extra_cost = 10
            extra_transfer = 0
        else:
            bus_info = bus_data[hub]
            ncu_leg = f"搭{bus_info['bus_name']} ({bus_info['time']}分鐘)"
            extra_time = bus_info["time"]
            extra_cost = bus_info["cost"]
            extra_transfer = 1

        # 取得該交通工具的固定參考班次
        sample_times = ", ".join(schedules[hub]["departures"][:3])

        # 計算總時間、總花費、總轉乘
        item["total_time"] = item["time"] + extra_time
        item["total_cost"] = item["cost"] + extra_cost
        item["total_transfer"] = item["transfer"] + extra_transfer
        item["reference_times"] = sample_times

        # 組合回家或返校的完整路徑文字
        if trip_info["trip_type"] == "回家":
            item["path_detail"] = f"中央大學 ➔ {ncu_leg} ➔ 搭乘{item['transport']} ➔ {target_station} ➔ 步行回家"
        else:
            item["path_detail"] = f"家裡出發 ➔ {target_station} ➔ 搭乘{item['transport']} ➔ {ncu_leg} ➔ 中央大學"

        calculated_routes.append(item)

    return calculated_routes


def rank_routes(routes, preference):
    """
    依照使用者偏好執行主次條件多層排序。
    輸入：routes (list), preference (字串)
    輸出：sorted_routes (list)
    """
    if preference == "省錢":
        return sorted(routes, key=lambda x: (x["total_cost"], x["total_time"]))
    elif preference == "省麻煩":
        return sorted(routes, key=lambda x: (x["total_transfer"], x["total_time"]))
    else:
        return sorted(routes, key=lambda x: (x["total_time"], x["total_transfer"]))


def find_best_route(sorted_routes):
    """
    取得排序後的第一名最佳方案。
    輸入：sorted_routes (list)
    輸出：best_route (dict 或 None)
    """
    if len(sorted_routes) > 0:
        return sorted_routes[0]
    return None


def get_reason(best_route, trip_info):
    """
    根據最佳方案與使用者條件，產生白話推薦原因。
    輸入：best_route (dict), trip_info (dict)
    輸出：reason_text (字串)
    """
    pref = trip_info["preference"]
    scooter_text = "利用停放在中央的機車接駁，省去等公車時間" if trip_info["has_scooter"] else "搭配中央公車接駁"

    if pref == "省錢":
        return f"符合您的「省錢」需求，此方案總花費僅 {best_route['total_cost']} 元為所有選項最低，並{scooter_text}。"
    elif pref == "省麻煩":
        return f"符合您的「省麻煩」需求，全程僅需轉乘 {best_route['total_transfer']} 次最為輕鬆，並{scooter_text}。"
    else:
        return f"符合您的「省時間」需求，總耗時僅需 {best_route['total_time']} 分鐘最快抵達，並{scooter_text}。"
