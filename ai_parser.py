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

    if "回中央" in user_text or "返校" in user_text or "回學校" in user_text:
        info["trip_type"] = "返校"

    for city in ["台北", "台中", "台南", "高雄"]:
        if city in user_text:
            info["city"] = city
            break

    if "省錢" in user_text or "便宜" in user_text or "預算" in user_text:
        info["preference"] = "省錢"
    elif "省麻煩" in user_text or "少轉乘" in user_text or "方便" in user_text:
        info["preference"] = "省麻煩"

    if "沒機車" in user_text or "沒有機車" in user_text:
        info["has_scooter"] = False
    elif "機車" in user_text:
        info["has_scooter"] = True

    return info