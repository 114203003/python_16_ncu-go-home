import streamlit as st
from ai_parser import extract_trip_info
from route_logic import (
    load_routes,
    get_city_routes,
    calculate_route,
    rank_routes,
    find_best_route,
    get_reason
)

def show_result(best_route, reason, trip_info):
    """
    在 Streamlit 畫面上顯示 AI 解析結果與最佳推薦方案。
    輸入：best_route (dict), reason (字串), trip_info (dict)
    輸出：無
    """
    st.subheader("🤖 AI 需求解析結果")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("行程方向", trip_info["trip_type"])
    col2.metric("目標城市", trip_info["city"])
    col3.metric("優先偏好", trip_info["preference"])
    col4.metric("桃園端機車", "有" if trip_info["has_scooter"] else "無")

    st.divider()
    st.subheader(f"🏆 最佳推薦方案：{best_route['route_name']}")

    m1, m2, m3 = st.columns(3)
    m1.metric("預估總時間", f"{best_route['total_time']} 分鐘")
    m2.metric("預估總花費", f"{best_route['total_cost']} 元")
    m3.metric("轉乘次數", f"{best_route['total_transfer']} 次")

    st.info(f"💡 **推薦原因：** {reason}")
    st.write(f"🗺️ **完整路徑：** {best_route['path_detail']}")
    st.caption(f"🕒 固定參考班次：{best_route['reference_times']}")


def show_comparison_table(sorted_routes):
    """
    在 Streamlit 畫面上顯示最多前三名方案比較表。
    輸入：sorted_routes (list)
    輸出：無
    """
    st.subheader("📊 候選方案比較表（Top 3）")
    top3 = sorted_routes[:3]

    table_data = []
    rank = 1
    for r in top3:
        table_data.append({
            "排名": f"第 {rank} 名",
            "方案名稱": r["route_name"],
            "交通工具": r["transport"],
            "總時間(分)": r["total_time"],
            "總花費(元)": r["total_cost"],
            "轉乘次數": r["total_transfer"]
        })
        rank = rank + 1

    st.table(table_data)


def main():
    """
    控制整個 NCU HomeGo 系統的執行流程。
    輸入：無
    輸出：無
    """
    st.set_page_config(page_title="NCU HomeGo", page_icon="🚄")
    st.title("🚄 NCU HomeGo - 中央大學智慧返鄉／返校助手")
    st.write("請用一句話輸入你的交通需求，系統將自動為你規劃最佳門到門路線！")

    user_text = st.text_input(
        "請輸入需求（例如：我星期日晚上要從高雄回中央，希望最快到宿舍，我有機車。）",
        value="我星期日晚上要從高雄回中央，希望最快到宿舍，我有機車。"
    )

    if st.button("開始規劃路線"):
        if user_text.strip() == "":
            st.warning("請先輸入您的交通需求！")
            return

        # 1. AI 解析自然語言需求（呼叫組員 B）
        trip_info = extract_trip_info(user_text)

        # 2. 讀取資料庫並篩選城市路線（呼叫組員 A）
        routes, schedules = load_routes()
        city_routes = get_city_routes(routes, trip_info["city"])

        # 3. 計算完整路徑時間與花費（呼叫組員 B）
        calculated = calculate_route(city_routes, trip_info, schedules)

        # 4. 依偏好排序並取得最佳方案（呼叫組員 B）
        sorted_routes = rank_routes(calculated, trip_info["preference"])
        best_route = find_best_route(sorted_routes)

        # 5. 產生推薦原因並顯示結果（呼叫組員 B 與 C）
        if best_route is not None:
            reason = get_reason(best_route, trip_info)
            show_result(best_route, reason, trip_info)
            show_comparison_table(sorted_routes)
        else:
            st.error("找不到對應城市的路線資料，請確認輸入的城市名稱。")


if __name__ == "__main__":
    main()