from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


def run_phase4_solution_and_simulation(
    phase3_dir: Path,
    clean_data_path: Path,
    output_dir: Path,
) -> None:
    """
    Pha 4 (Double Diamond - Deliver):
    Chuyển hóa nguyên nhân gốc rễ (Pha 3) thành:
      1. Playbook công thức nội dung tối ưu theo 3 mục tiêu (Reach / Engagement / CTR) cho 6 kênh.
      2. Chiến lược bản địa hóa cho 8 thị trường (đặc biệt tối ưu Live Stream tại Germany).
      3. Bộ quy tắc Hashtag phân tách theo từng tầng phễu.
      4. Mô phỏng kịch bản tái phân bổ nguồn lực (What-if Simulation) giải quyết P1 - P4.
    """
    if not clean_data_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy dữ liệu sạch tại: {clean_data_path}\n"
            "Vui lòng kiểm tra lại file data/cleaned_social_media_data.csv."
        )

    df = pd.read_csv(clean_data_path)
    p3_timing = pd.read_csv(phase3_dir / "cause_p4_platform_timing.csv")
    output_dir.mkdir(parents=True, exist_ok=True)

    # =========================================================================
    # 1. PLAYBOOK CÔNG THỨC NỘI DUNG THEO KÊNH & MỤC TIÊU (P1, P2, P3)
    # =========================================================================
    combos = (
        df.groupby(["Platform", "Post_Type", "Content_Category"], as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Views=("Views", "mean"),
            Mean_Engagement=("Engagement", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Click_Tracked_Posts=("Has_Click_Tracking", "sum"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
    )

    playbook_rows: list[dict[str, object]] = []
    for plat in sorted(df["Platform"].unique()):
        sub = combos[(combos["Platform"] == plat) & (combos["Posts"] >= 5)]

        # Mục tiêu 1: Tối đa độ phủ (Top-of-Funnel Reach)
        best_reach = sub.sort_values("Mean_Views", ascending=False).iloc[0]
        # Mục tiêu 2: Tối đa tương tác sâu (Mid-Funnel Engagement)
        best_er = sub.sort_values("Mean_ER_Pct", ascending=False).iloc[0]

        # Khung giờ vàng của nền tảng này từ Pha 3
        best_slot_row = (
            p3_timing[p3_timing["Platform"] == plat]
            .sort_values("Mean_ER_Pct", ascending=False)
            .iloc[0]
        )
        day_type = "Cuối tuần (T7-CN)" if bool(best_slot_row["Is_Weekend"]) else "Ngày thường (T2-T6)"
        golden_window = f"{best_slot_row['Time_Slot']} | {day_type}"

        # Cơ chế ngân sách đề xuất cho từng nền tảng
        if plat == "LinkedIn":
            paid_strategy = "Cắt giảm Sponsored (-10.6% Views lift); tập trung Organic Article/PDF & Carousel"
        elif plat == "X.com":
            paid_strategy = "Thử nghiệm Sponsored quy mô nhỏ trên Video/Image để khai phá kênh trắng"
        else:
            paid_strategy = "Duy trì Sponsored (+13.7% đến +22.1% Views lift) kết hợp Organic chất lượng cao"

        row_dict: dict[str, object] = {
            "Platform": plat,
            "Goal_1_Reach_Combo": f"{best_reach['Post_Type']} + {best_reach['Content_Category']}",
            "Reach_Expected_Views": round(float(best_reach["Mean_Views"]), 0),
            "Goal_2_Engagement_Combo": f"{best_er['Post_Type']} + {best_er['Content_Category']}",
            "Engagement_Expected_ER_Pct": round(float(best_er["Mean_ER_Pct"]), 2),
            "Golden_Time_Window": golden_window,
            "Paid_Allocation_Rule": paid_strategy,
        }

        # Mục tiêu 3: Tối đa chuyển đổi nhấp (Bottom-of-Funnel CTR) nếu nền tảng có tracking Clicks
        sub_ctr = sub[sub["Click_Tracked_Posts"] >= 5]
        if not sub_ctr.empty:
            best_ctr = sub_ctr.sort_values("Mean_CTR_Pct", ascending=False).iloc[0]
            row_dict["Goal_3_CTR_Combo"] = f"{best_ctr['Post_Type']} + {best_ctr['Content_Category']}"
            row_dict["CTR_Expected_Pct"] = round(float(best_ctr["Mean_CTR_Pct"]), 2)
        else:
            row_dict["Goal_3_CTR_Combo"] = "N/A (Nền tảng không hỗ trợ Click tracking)"
            row_dict["CTR_Expected_Pct"] = np.nan

        playbook_rows.append(row_dict)

    playbook_df = pd.DataFrame(playbook_rows)
    playbook_df.to_csv(output_dir / "sol1_channel_content_playbook.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # 2. CHIẾN LƯỢC BẢN ĐỊA HÓA 8 THỊ TRƯỜNG QUỐC TẾ (GIẢI QUYẾT P4)
    # =========================================================================
    reg_cat = (
        df.groupby(["Region", "Content_Category"], as_index=False)
        .agg(
            Mean_Views=("Views", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
    )
    reg_rows: list[dict[str, object]] = []
    for reg in sorted(df["Region"].unique()):
        sub_r = df[df["Region"] == reg]
        sub_rc = reg_cat[reg_cat["Region"] == reg]
        top_er_cat = sub_rc.sort_values("Mean_ER_Pct", ascending=False).iloc[0]
        top_ctr_cat = sub_rc.sort_values("Mean_CTR_Pct", ascending=False).iloc[0]

        mean_live = float(sub_r["Live_Stream_Views"].mean())
        mean_vid = float(sub_r["Video_Views"].mean())

        if reg == "Germany":
            market_role = "Conversion & Live Hub (Ưu tiên Live Stream & Chiến dịch kéo Clicks)"
            action = "Tăng tỷ trọng Live Stream từ 19.0% lên 28.0%; dùng Image/Article chốt chuyển đổi CTR"
        elif mean_vid >= 680000:
            market_role = "High-Reach Video Market (Thị trường kéo độ phủ Video)"
            action = f"Đẩy mạnh Video chủ đề {top_er_cat['Content_Category']} để tối đa độ phủ & ER"
        else:
            market_role = "Core Engagement Market (Thị trường giữ chân & nuôi dưỡng)"
            action = (
                f"Tập trung {top_er_cat['Content_Category']} ({top_er_cat['Mean_ER_Pct']:.2f}% ER) "
                f"& {top_ctr_cat['Content_Category']} kéo CTR"
            )

        reg_rows.append({
            "Region": reg,
            "Market_Strategic_Role": market_role,
            "Current_Mean_Views": round(float(sub_r["Views"].mean()), 0),
            "Current_Mean_ER_Pct": round(float(sub_r["Engagement_Rate_Pct"].mean()), 2),
            "Current_Mean_CTR_Pct": round(float(sub_r["CTR_Pct"].mean()), 2),
            "Current_Mean_Live_Views": round(mean_live, 0),
            "Top_ER_Category": f"{top_er_cat['Content_Category']} ({top_er_cat['Mean_ER_Pct']:.2f}%)",
            "Top_CTR_Category": f"{top_ctr_cat['Content_Category']} ({top_ctr_cat['Mean_CTR_Pct']:.2f}%)",
            "Recommended_Action": action,
        })

    reg_strategy_df = pd.DataFrame(reg_rows)
    reg_strategy_df.to_csv(output_dir / "sol2_regional_localization_strategy.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # 3. BỘ QUY TẮC HASHTAG PHÂN TÁCH THEO MỤC TIÊU PHỄU (GIẢI QUYẾT P1 & P3)
    # =========================================================================
    ht = (
        df.groupby("Main_Hashtag", as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Impressions=("Impressions", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Click_Tracked_Posts=("Has_Click_Tracking", "sum"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
    )
    ht_valid = ht[ht["Posts"] >= 15].copy()
    med_imp = float(ht_valid["Mean_Impressions"].median())
    med_er = float(ht_valid["Mean_ER_Pct"].median())

    def classify_hashtag(row: pd.Series) -> str:
        if pd.notna(row["Mean_CTR_Pct"]) and row["Click_Tracked_Posts"] >= 15 and row["Mean_CTR_Pct"] >= 2.0:
            return "Bottom-Funnel Converter (Ưu tiên gắn kèm link kéo CTR >= 2.0%)"
        if row["Mean_Impressions"] >= med_imp and row["Mean_ER_Pct"] >= med_er:
            return "All-Rounder Star (Vừa kéo Reach vừa giữ ER cao)"
        if row["Mean_Impressions"] >= med_imp:
            return "Top-Funnel Reach Driver (Dùng cho chiến dịch mở rộng độ phủ)"
        if row["Mean_ER_Pct"] >= med_er:
            return "Community Builder (Dùng nuôi dưỡng tương tác sâu)"
        return "Secondary / Niche Tag (Giảm tần suất sử dụng)"

    ht_valid["Hashtag_Role"] = ht_valid.apply(classify_hashtag, axis=1)
    ht_valid["Mean_Impressions"] = ht_valid["Mean_Impressions"].round(0)
    ht_valid["Mean_ER_Pct"] = ht_valid["Mean_ER_Pct"].round(2)
    ht_valid["Mean_CTR_Pct"] = ht_valid["Mean_CTR_Pct"].round(2)
    ht_valid = ht_valid.sort_values(["Hashtag_Role", "Mean_Impressions"], ascending=[True, False])
    ht_valid.to_csv(output_dir / "sol3_hashtag_action_rules.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # 4. MÔ PHỎNG KỊCH BẢN TÁI PHÂN BỔ NGUỒN LỰC (WHAT-IF SIMULATION)
    # =========================================================================
    li_org_views = float(df[(df["Platform"] == "LinkedIn") & (df["Content_Type"] == "Organic")]["Views"].mean())
    li_spn_views = float(df[(df["Platform"] == "LinkedIn") & (df["Content_Type"] == "Sponsored")]["Views"].mean())
    li_spn_count = int(len(df[(df["Platform"] == "LinkedIn") & (df["Content_Type"] == "Sponsored")]))

    ig_org_views = float(df[(df["Platform"] == "Instagram") & (df["Content_Type"] == "Organic")]["Views"].mean())
    ig_spn_views = float(df[(df["Platform"] == "Instagram") & (df["Content_Type"] == "Sponsored")]["Views"].mean())
    ig_paid_lift = ig_spn_views - ig_org_views

    # SIM-01 (Giải quyết P2): Chuyển 127 slot Sponsored từ LinkedIn về Organic
    # & dồn 127 slot ngân sách sang Instagram Sponsored
    s1_li_recovery = li_spn_count * (li_org_views - li_spn_views)
    s1_ig_lift = li_spn_count * ig_paid_lift
    s1_total_views_gain = s1_li_recovery + s1_ig_lift

    # SIM-02 (Giải quyết P1): Chuyển dịch 25% bài Entertainment (219 bài) sang Educational & Customer Story
    ent_df = df[df["Content_Category"] == "Entertainment"]
    edu_cust_df = df[df["Content_Category"].isin(["Educational", "Customer Story"])]
    shifted_posts_s2 = int(round(len(ent_df) * 0.25))
    current_total_eng = float(df["Engagement"].sum())
    s2_eng_gain = shifted_posts_s2 * (float(edu_cust_df["Engagement"].mean()) - float(ent_df["Engagement"].mean()))
    new_mean_er_s2 = (
        float(df["Engagement_Rate_Pct"].sum())
        + shifted_posts_s2 * (float(edu_cust_df["Engagement_Rate_Pct"].mean()) - float(ent_df["Engagement_Rate_Pct"].mean()))
    ) / len(df)

    # SIM-03 (Giải quyết P3): Chuyển 25% bài gắn link (365 bài) từ Video/Live sang Image/Carousel/Article
    tracked_df = df[df["Has_Click_Tracking"]].copy()
    low_ctr_formats = tracked_df[tracked_df["Post_Type"].isin(["Video", "Live Stream"])]
    high_ctr_formats = tracked_df[tracked_df["Post_Type"].isin(["Image", "Carousel", "Article"])]
    shifted_posts_s3 = int(round(len(low_ctr_formats) * 0.25))
    current_mean_ctr = float(tracked_df["CTR_Pct"].mean())
    ctr_diff = float(high_ctr_formats["CTR_Pct"].mean()) - float(low_ctr_formats["CTR_Pct"].mean())
    new_mean_ctr_s3 = current_mean_ctr + (shifted_posts_s3 * ctr_diff) / len(tracked_df)
    current_total_clicks = float(tracked_df["Clicks"].sum())
    s3_clicks_gain = current_total_clicks * ((new_mean_ctr_s3 - current_mean_ctr) / current_mean_ctr)

    # SIM-04 (Giải quyết P4): Tăng tỷ trọng Live Stream tại Germany từ 19.0% lên 28.0% (+57 buổi Live)
    ger_df = df[df["Region"] == "Germany"]
    ger_live_mean = float(ger_df[ger_df["Post_Type"] == "Live Stream"]["Live_Stream_Views"].mean())
    added_live_sessions = int(round(len(ger_df) * 0.28)) - int(len(ger_df[ger_df["Post_Type"] == "Live Stream"]))
    s4_live_views_gain = added_live_sessions * ger_live_mean

    sim_df = pd.DataFrame([
        {
            "Scenario_ID": "SIM-01 (Giải quyết P2)",
            "Intervention": "Chuyển 127 slot Sponsored từ LinkedIn về Organic & dồn ngân sách sang Instagram Sponsored",
            "Target_Metric": "Tổng Views toàn hệ thống",
            "Baseline_Value": f"{int(df['Views'].sum()):,} views",
            "Projected_Value": f"{int(df['Views'].sum() + s1_total_views_gain):,} views",
            "Estimated_Gain": f"+{int(round(s1_total_views_gain)):,} views (+{s1_total_views_gain / df['Views'].sum() * 100:.2f}%)",
            "Confidence_Basis": "Dựa trên chênh lệch thực nghiệm Organic vs. Sponsored trên LinkedIn và Instagram",
        },
        {
            "Scenario_ID": "SIM-02 (Giải quyết P1)",
            "Intervention": f"Chuyển dịch 25% bài Entertainment ({shifted_posts_s2} bài) sang Educational & Customer Story",
            "Target_Metric": "Engagement Rate (ER) & Tổng tương tác",
            "Baseline_Value": f"ER {df['Engagement_Rate_Pct'].mean():.2f}% ({int(current_total_eng):,} eng)",
            "Projected_Value": f"ER {new_mean_er_s2:.2f}% ({int(current_total_eng + s2_eng_gain):,} eng)",
            "Estimated_Gain": f"+{new_mean_er_s2 - df['Engagement_Rate_Pct'].mean():.2f} điểm % ER (+{int(round(s2_eng_gain)):,} eng)",
            "Confidence_Basis": "Dựa trên mức sinh tương tác thực tế của Educational (19.89%) vs Entertainment (7.51%)",
        },
        {
            "Scenario_ID": "SIM-03 (Giải quyết P3)",
            "Intervention": f"Chuyển 25% bài gắn link ({shifted_posts_s3} bài) từ Video/Live sang Image/Carousel/Article",
            "Target_Metric": "Click-Through Rate (CTR) & Tổng Clicks",
            "Baseline_Value": f"CTR {current_mean_ctr:.2f}% ({int(current_total_clicks):,} clicks)",
            "Projected_Value": f"CTR {new_mean_ctr_s3:.2f}% ({int(current_total_clicks + s3_clicks_gain):,} clicks)",
            "Estimated_Gain": f"+{new_mean_ctr_s3 - current_mean_ctr:.2f} điểm % CTR (+{int(round(s3_clicks_gain)):,} clicks)",
            "Confidence_Basis": "Dựa trên kiểm định Kruskal-Wallis (p < 0.0001) xác nhận Post_Type & Hashtag dẫn dắt CTR",
        },
        {
            "Scenario_ID": "SIM-04 (Giải quyết P4)",
            "Intervention": f"Tăng tỷ trọng Live Stream tại Germany từ 19.0% lên 28.0% (+{added_live_sessions} buổi Live)",
            "Target_Metric": "Live Stream Views tại Germany",
            "Baseline_Value": f"{int(ger_df['Live_Stream_Views'].sum()):,} live views",
            "Projected_Value": f"{int(ger_df['Live_Stream_Views'].sum() + s4_live_views_gain):,} live views",
            "Estimated_Gain": f"+{int(round(s4_live_views_gain)):,} live views (+{s4_live_views_gain / ger_df['Live_Stream_Views'].sum() * 100:.1f}%)",
            "Confidence_Basis": "Dựa trên hiệu suất thực tế 671,469 views/buổi Live tại thị trường Đức",
        },
    ])
    sim_df.to_csv(output_dir / "sol4_what_if_simulations.csv", index=False, encoding="utf-8-sig")

    print(f"[OK] Hoàn tất Pha 4 (Đưa giải pháp). Đã xuất 4 bảng khuyến nghị & mô phỏng vào: {output_dir}")


if __name__ == "__main__":
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    PHASE3_OUTPUTS = PROJECT_ROOT / "3. Phân tích nguyên nhân" / "outputs"
    DATA_PATH = PROJECT_ROOT / "data" / "cleaned_social_media_data.csv"
    OUTPUT_DIR = PROJECT_ROOT / "4. Đưa giải pháp" / "outputs"

    run_phase4_solution_and_simulation(PHASE3_OUTPUTS, DATA_PATH, OUTPUT_DIR)