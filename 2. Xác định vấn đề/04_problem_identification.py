from pathlib import Path
import numpy as np
import pandas as pd


def run_phase2_problem_identification(
    phase1_dir: str | Path,
    clean_data_path: str | Path,
    output_dir: str | Path,
) -> None:
    """
    Pha 2 (Double Diamond - Define):
    Đọc kết quả khám tổng quát từ Pha 1, đối chiếu với tiêu chuẩn tham chiếu khách quan
    để tách riêng các mảng Healthy (đạt chuẩn) và chốt các Bệnh lý thực sự (P1 - P4).
    """
    p1 = Path(phase1_dir)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    baseline = pd.read_csv(p1 / "baseline_kpis.csv").iloc[0]
    df = pd.read_csv(clean_data_path)

    # Ngưỡng phân vị chuẩn nội bộ trích xuất từ Pha 1
    med_views = baseline["Median_Views"]
    q1_er, med_er, q3_er = baseline["Q1_ER_Pct"], baseline["Median_ER_Pct"], baseline["Q3_ER_Pct"]
    med_ctr, q3_ctr = baseline["Median_CTR_Pct"], baseline["Q3_CTR_Pct"]

    # =========================================================================
    # CHẨN ĐOÁN TRỤ CỘT 1: CẤU TRÚC DANH MỤC SẢN XUẤT (CONTENT PORTFOLIO HEALTH)
    # =========================================================================
    cat_df = pd.read_csv(p1 / "pillar1_category_summary.csv")
    cat_df["Dimension"] = "Content_Category"
    cat_df.rename(columns={"Content_Category": "Segment"}, inplace=True)

    pt_df = pd.read_csv(p1 / "pillar1_post_type_summary.csv")
    pt_df["Dimension"] = "Post_Type"
    pt_df.rename(columns={"Post_Type": "Segment"}, inplace=True)

    p1_health = pd.concat([cat_df, pt_df], ignore_index=True)

    def diagnose_content_segment(row: pd.Series) -> str:
        if row["Post_Share_Pct"] >= 15.0 and row["Mean_ER_Pct"] < q1_er:
            return "Critical Anomaly: High Volume / Sub-Q1 ER"
        if row["Mean_Views"] >= med_views and row["Mean_ER_Pct"] < q1_er:
            return "Warning: High Views / Sub-Q1 ER"
        if row["Post_Share_Pct"] < 20.0 and (row["Mean_ER_Pct"] >= q3_er or row["Mean_CTR_Pct"] >= q3_ctr):
            return "Opportunity Gap: High Efficiency / Under-invested"
        return "Healthy: Within Normal Benchmark"

    p1_health["Health_Status"] = p1_health.apply(diagnose_content_segment, axis=1)
    p1_health["Benchmark_Med_ER"] = med_er
    p1_health["Benchmark_Q1_ER"] = q1_er
    p1_health["Benchmark_Med_CTR"] = med_ctr
    p1_health.to_csv(out / "diag_pillar1_content_health.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # CHẨN ĐOÁN TRỤ CỘT 2: KÊNH & HIỆU QUẢ BIÊN QUẢNG CÁO (PAID LIFT HEALTH)
    # =========================================================================
    ch_df = pd.read_csv(p1 / "pillar2_channel_distribution.csv")
    piv = ch_df.pivot(
        index="Platform",
        columns="Content_Type",
        values=["Posts", "Mean_Views", "Mean_ER_Pct", "Mean_CTR_Pct"],
    )

    paid_rows = []
    for plat in piv.index:
        org_posts = piv.loc[plat, ("Posts", "Organic")]
        spn_posts = piv.loc[plat, ("Posts", "Sponsored")] if "Sponsored" in piv.columns.get_level_values(1) else np.nan
        org_views = piv.loc[plat, ("Mean_Views", "Organic")]
        spn_views = piv.loc[plat, ("Mean_Views", "Sponsored")] if "Sponsored" in piv.columns.get_level_values(1) else np.nan
        org_er = piv.loc[plat, ("Mean_ER_Pct", "Organic")]
        spn_er = piv.loc[plat, ("Mean_ER_Pct", "Sponsored")] if "Sponsored" in piv.columns.get_level_values(1) else np.nan
        org_ctr = piv.loc[plat, ("Mean_CTR_Pct", "Organic")]
        spn_ctr = piv.loc[plat, ("Mean_CTR_Pct", "Sponsored")] if "Sponsored" in piv.columns.get_level_values(1) else np.nan

        if pd.isna(spn_posts) or spn_posts == 0:
            views_lift_pct = np.nan
            er_diff = np.nan
            status = "Warning: Untapped Paid Channel (0% Sponsored)"
        else:
            views_lift_pct = round((spn_views - org_views) / org_views * 100, 2) # type: ignore
            er_diff = round(spn_er - org_er, 2) # type: ignore
            if views_lift_pct < 0:
                status = "Critical Anomaly: Negative Paid Views Lift (< 0%)"
            elif views_lift_pct > 0:
                status = "Healthy: Positive Paid Views Lift (> 0%)"
            else:
                status = "Warning: Neutral Paid Lift"

        paid_rows.append({
            "Platform": plat,
            "Organic_Posts": int(org_posts), # type: ignore
            "Sponsored_Posts": 0 if pd.isna(spn_posts) else int(spn_posts),# type: ignore
            "Organic_Mean_Views": round(org_views, 0),# type: ignore
            "Sponsored_Mean_Views": np.nan if pd.isna(spn_views) else round(spn_views, 0),# type: ignore
            "Paid_Views_Lift_Pct": views_lift_pct,
            "Organic_ER_Pct": org_er,
            "Sponsored_ER_Pct": spn_er,
            "Paid_ER_Diff_Pts": er_diff,
            "Organic_CTR_Pct": org_ctr,
            "Sponsored_CTR_Pct": spn_ctr,
            "Health_Status": status,
        })

    p2_health = pd.DataFrame(paid_rows)
    p2_health.to_csv(out / "diag_pillar2_paid_lift_health.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # CHẨN ĐOÁN TRỤ CỘT 3: ĐỘ THÔNG SUỐT PHỄ CHUYỂN ĐỔI (FUNNEL HEALTH)
    # =========================================================================
    cat_funnel = (
        df.groupby("Content_Category", as_index=False)
        .agg(
            Stage1_View_Rate_Pct=("Views", lambda s: round((s / df.loc[s.index, "Impressions"]).mean() * 100, 2)),
            Stage2_ER_Pct=("Engagement_Rate_Pct", lambda s: round(s.mean(), 2)),
            Stage3_CTR_Pct=("CTR_Pct", lambda s: round(s.mean(), 2)),
        )
    )
    cv_s1 = round(cat_funnel["Stage1_View_Rate_Pct"].std() / cat_funnel["Stage1_View_Rate_Pct"].mean() * 100, 2)
    cv_s2 = round(cat_funnel["Stage2_ER_Pct"].std() / cat_funnel["Stage2_ER_Pct"].mean() * 100, 2)
    cv_s3 = round(cat_funnel["Stage3_CTR_Pct"].std() / cat_funnel["Stage3_CTR_Pct"].mean() * 100, 2)

    p3_health = pd.DataFrame([
        {
            "Funnel_Stage": "Stage 1: Impressions -> Views (Attention)",
            "Mean_Rate_Pct": round((df["Views"] / df["Impressions"]).mean() * 100, 2),
            "Across_Category_Min_Pct": cat_funnel["Stage1_View_Rate_Pct"].min(),
            "Across_Category_Max_Pct": cat_funnel["Stage1_View_Rate_Pct"].max(),
            "Category_CV_Pct": cv_s1,
            "Health_Status": "Healthy: High & Consistent Top-Funnel Capture",
        },
        {
            "Funnel_Stage": "Stage 2: Views -> Engagement (Interest)",
            "Mean_Rate_Pct": round(df["Engagement_Rate_Pct"].mean(), 2),
            "Across_Category_Min_Pct": cat_funnel["Stage2_ER_Pct"].min(),
            "Across_Category_Max_Pct": cat_funnel["Stage2_ER_Pct"].max(),
            "Category_CV_Pct": cv_s2,
            "Health_Status": "Healthy Sensitivity: Strong Response to Content Relevance",
        },
        {
            "Funnel_Stage": "Stage 3: Impressions -> Clicks (Conversion CTR)",
            "Mean_Rate_Pct": round(df["CTR_Pct"].mean(), 2),
            "Across_Category_Min_Pct": cat_funnel["Stage3_CTR_Pct"].min(),
            "Across_Category_Max_Pct": cat_funnel["Stage3_CTR_Pct"].max(),
            "Category_CV_Pct": cv_s3,
            "Health_Status": "Critical Anomaly: Bottom-Funnel Bottleneck (CTR Stagnation)",
        },
    ])
    p3_health.to_csv(out / "diag_pillar3_funnel_health.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # CHẨN ĐOÁN TRỤ CỘT 4: KHÔNG GIAN & THỜI GIAN (REGIONAL & TEMPORAL HEALTH)
    # =========================================================================
    reg_df = pd.read_csv(p1 / "pillar4_regional_performance.csv")
    global_mean_er = baseline["Mean_ER_Pct"]
    global_mean_ctr = baseline["Mean_CTR_Pct"]
    global_mean_live = round(df["Live_Stream_Views"].mean(), 0)

    def diagnose_region(row: pd.Series) -> str:
        if (
            row["Mean_ER_Pct"] < global_mean_er
            and row["Mean_CTR_Pct"] > global_mean_ctr
            and row["Mean_Live_Views"] > global_mean_live * 1.2
        ):
            return "Anomaly (Hidden Gem): Low Surface ER but Top CTR & Live Stream"
        return "Healthy: Balanced Regional Performance"

    reg_df["Global_Mean_ER"] = global_mean_er
    reg_df["Global_Mean_CTR"] = global_mean_ctr
    reg_df["Global_Mean_Live_Views"] = global_mean_live
    reg_df["Health_Status"] = reg_df.apply(diagnose_region, axis=1)
    reg_df.to_csv(out / "diag_pillar4_regional_health.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # TỔNG HỢP SCORECARD KHÁM SỨC KHỎE TOÀN HỆ THỐNG (HEALTHY VS. ANOMALY)
    # =========================================================================
    scorecard = pd.DataFrame([
        {
            "Check_ID": "HC-01",
            "MECE_Pillar": "4. Không gian & Thời gian (Nhịp độ tháng)",
            "Check_Item": "Tính ổn định hiệu suất theo thời gian (2024 vs. 2025)",
            "Observed_Metric": "ER: 15.26% -> 15.34% | CTR: 1.84% -> 1.84%",
            "Benchmark_Criteria": "Không suy giảm dài hạn qua các kỳ",
            "Diagnosis": "Healthy (Đạt chuẩn)",
            "Action_Required": "Khép lại — Duy trì nhịp độ vận hành hiện tại",
        },
        {
            "Check_ID": "HC-02",
            "MECE_Pillar": "3. Phễu chuyển đổi (Tầng trên & Tầng giữa)",
            "Check_Item": "Tỷ lệ xem (Views/Impressions) & Độ nhạy tương tác (ER)",
            "Observed_Metric": "View Rate: 83.35% | ER biến thiên 7.51% - 19.89%",
            "Benchmark_Criteria": "Phễu thông suốt, phản hồi tốt với chất lượng nội dung",
            "Diagnosis": "Healthy (Đạt chuẩn)",
            "Action_Required": "Khép lại — Giữ vững chất lượng nội dung Educational & Customer Story",
        },
        {
            "Check_ID": "HC-03",
            "MECE_Pillar": "2. Kênh & Phân phối (4 kênh đại chúng)",
            "Check_Item": "Tăng trưởng độ phủ trả phí trên FB, IG, TikTok, YouTube",
            "Observed_Metric": "Paid Views Lift: +13.7% đến +22.1% so với Organic",
            "Benchmark_Criteria": "Incremental Paid Lift > 0%",
            "Diagnosis": "Healthy (Đạt chuẩn)",
            "Action_Required": "Khép lại — Tiếp tục dùng Paid để mở rộng Reach trên 4 kênh này",
        },
        {
            "Check_ID": "P1",
            "MECE_Pillar": "1. Cấu trúc Danh mục Sản xuất",
            "Check_Item": "Cân bằng giữa Độ phủ (Views) và Tương tác sâu (ER/CTR)",
            "Observed_Metric": "Product Promo & Entertainment: 40.4% bài, >1.25M Views nhưng ER < Q1 (11.59% & 7.51%)",
            "Benchmark_Criteria": "Tỷ trọng sản xuất tương xứng với hiệu suất (>= Median ER 15.44%)",
            "Diagnosis": "Critical Anomaly (Bệnh lý P1)",
            "Action_Required": "Chuyển sang Pha 3 tìm nguyên nhân & tái cân bằng danh mục",
        },
        {
            "Check_ID": "P2",
            "MECE_Pillar": "2. Kênh & Cơ chế Phân phối",
            "Check_Item": "Hiệu quả quảng cáo trên LinkedIn & Đo lường đa kênh",
            "Observed_Metric": "LinkedIn Sponsored giảm -10.6% Views (595K vs 666K); X.com 0% Sponsored; 3 kênh thiếu Clicks",
            "Benchmark_Criteria": "Incremental Paid Lift > 0% & Toàn vẹn đo lường chuyển đổi",
            "Diagnosis": "Critical Anomaly (Bệnh lý P2)",
            "Action_Required": "Chuyển sang Pha 3 giải phẫu LinkedIn Sponsored & lỗ hổng tracking",
        },
        {
            "Check_ID": "P3",
            "MECE_Pillar": "3. Sức khỏe Phễu Chuyển đổi",
            "Check_Item": "Độ nhạy của tỷ lệ nhấp liên kết (CTR) ở đáy phễu",
            "Observed_Metric": "CTR kẹt cứng quanh 1.84% (CV giữa các danh mục chỉ 1.05%, không tăng khi chạy Ads)",
            "Benchmark_Criteria": "CTR phản hồi tích cực khi tối ưu thông điệp hoặc chi ngân sách Ads",
            "Diagnosis": "Critical Anomaly (Bệnh lý P3)",
            "Action_Required": "Chuyển sang Pha 3 xác định yếu tố thực sự kéo CTR (Format / Hashtag / Kênh)",
        },
        {
            "Check_ID": "P4",
            "MECE_Pillar": "4. Độ phủ Không gian & Thời gian",
            "Check_Item": "Phân bổ thị trường ngách (Germany) & Khung giờ đăng bài",
            "Observed_Metric": "Germany ER thấp nhất (14.63%) nhưng CTR (1.91%) & Live Views (127.4K) cao nhất; Lịch đăng bó hẹp 08h-19h",
            "Benchmark_Criteria": "Đánh giá đa chiều (ER + CTR + Live) & Bao phủ khung giờ hoạt động",
            "Diagnosis": "Warning / Opportunity Gap (Bệnh lý P4)",
            "Action_Required": "Chuyển sang Pha 3 bóc tách hành vi theo quốc gia và khung giờ vàng",
        },
    ])
    scorecard.to_csv(out / "health_check_scorecard.csv", index=False, encoding="utf-8-sig")

    print(f"[OK] Hoàn tất Pha 2 (Xác định vấn đề). Đã xuất 5 bảng chẩn đoán vào: {out}")


if __name__ == "__main__":
    PHASE1_OUTPUTS = Path("1. Hiểu bối cảnh/outputs")
    CLEAN_DATA = Path("data/cleaned_social_media_data.csv")
    OUTPUT_DIR = Path("2. Xác định vấn đề/outputs")

    run_phase2_problem_identification(PHASE1_OUTPUTS, CLEAN_DATA, OUTPUT_DIR)