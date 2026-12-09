from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats


def run_phase3_root_cause_analysis(clean_data_path: Path, output_dir: Path) -> None:
    """
    Pha 3 (Double Diamond - Develop):
    Giải phẫu nguyên nhân gốc rễ cho 4 vấn đề (P1 - P4) từ Pha 2:
      1. P1: Bóc tách thành phần tương tác (Likes/Shares/Comments) & hiệu ứng mẫu số Views.
      2. P2: Phân rã đa chiều LinkedIn (Organic vs. Sponsored x Post_Type).
      3. P3: Kiểm định thống kê (Kruskal-Wallis & Spearman) xác định đòn bẩy thực sự của ER và CTR.
      4. P4: So sánh cơ cấu định dạng tại Germany vs. 7 thị trường còn lại & khung giờ vàng từng kênh.
    """
    if not clean_data_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy dữ liệu sạch tại: {clean_data_path}\n"
            "Vui lòng kiểm tra lại file data/cleaned_social_media_data.csv."
        )

    df = pd.read_csv(clean_data_path)
    output_dir.mkdir(parents=True, exist_ok=True)

    # =========================================================================
    # NHÁNH 1 (P1): GIẢI PHẪU LỆCH PHA ĐỘ PHỦ VS. TƯƠNG TÁC (DENOMINATOR EFFECT)
    # =========================================================================
    p1_decomp = (
        df.groupby(["Content_Category", "Post_Type"], as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Views=("Views", "mean"),
            Mean_Engagement=("Engagement", "mean"),
            Mean_Likes=("Likes", "mean"),
            Mean_Shares=("Shares", "mean"),
            Mean_Comments=("Comments", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values(["Content_Category", "Mean_Views"], ascending=[True, False])
    )
    for col in ["Mean_Views", "Mean_Engagement", "Mean_Likes", "Mean_Shares", "Mean_Comments"]:
        p1_decomp[col] = p1_decomp[col].round(0)
    p1_decomp["Mean_ER_Pct"] = p1_decomp["Mean_ER_Pct"].round(2)
    p1_decomp["Mean_CTR_Pct"] = p1_decomp["Mean_CTR_Pct"].round(2)

    p1_decomp["Likes_Share_Pct"] = (p1_decomp["Mean_Likes"] / p1_decomp["Mean_Engagement"] * 100).round(2)
    p1_decomp["Shares_Share_Pct"] = (p1_decomp["Mean_Shares"] / p1_decomp["Mean_Engagement"] * 100).round(2)
    p1_decomp["Comments_Share_Pct"] = (p1_decomp["Mean_Comments"] / p1_decomp["Mean_Engagement"] * 100).round(2)
    p1_decomp.to_csv(output_dir / "cause_p1_category_format_decomp.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # NHÁNH 2 (P2): BÓC TÁCH ĐA CHIỀU LINKEDIN (ORGANIC VS. SPONSORED)
    # =========================================================================
    li_df = df[df["Platform"] == "LinkedIn"].copy()
    p2_linkedin = (
        li_df.groupby(["Post_Type", "Content_Type"], as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Impressions=("Impressions", "mean"),
            Mean_Views=("Views", "mean"),
            Mean_Engagement=("Engagement", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Click_Tracked_Posts=("Has_Click_Tracking", "sum"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values(["Post_Type", "Content_Type"])
    )
    for col in ["Mean_Impressions", "Mean_Views", "Mean_Engagement"]:
        p2_linkedin[col] = p2_linkedin[col].round(0)
    p2_linkedin["Mean_ER_Pct"] = p2_linkedin["Mean_ER_Pct"].round(2)
    p2_linkedin["Mean_CTR_Pct"] = p2_linkedin["Mean_CTR_Pct"].round(2)
    p2_linkedin.to_csv(output_dir / "cause_p2_linkedin_deep_dive.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # NHÁNH 3 (P3 & KIỂM ĐỊNH THỐNG KÊ): ĐÒN BẨY THỰC SỰ CỦA ER VÀ CTR
    # =========================================================================
    test_rows: list[dict[str, object]] = []
    categorical_factors = [
        "Platform",
        "Content_Type",
        "Content_Category",
        "Post_Type",
        "Main_Hashtag",
        "Region",
        "Time_Slot",
        "Day_of_Week",
    ]

    for target_col, metric_label in [
        ("Engagement_Rate_Pct", "Engagement Rate (%)"),
        ("CTR_Pct", "Click-Through Rate (%)"),
    ]:
        sub_df = df.dropna(subset=[target_col])
        n_total = len(sub_df)

        for factor in categorical_factors:
            groups = [g[target_col].to_numpy() for _, g in sub_df.groupby(factor) if len(g) >= 2]
            if len(groups) < 2:
                continue
            res = stats.kruskal(*groups)
            h_stat = float(res.statistic)
            p_val = float(res.pvalue)
            eps_sq = h_stat / (n_total - 1) if n_total > 1 else 0.0

            if eps_sq >= 0.14:
                impact_level = "Strong Driver (Tác động mạnh)"
            elif eps_sq >= 0.06:
                impact_level = "Moderate Driver (Tác động trung bình)"
            elif p_val < 0.05:
                impact_level = "Weak Driver (Có ý nghĩa nhưng tác động nhỏ)"
            else:
                impact_level = "No Significant Effect (Không ảnh hưởng)"

            test_rows.append({
                "Target_Metric": metric_label,
                "Factor": factor,
                "Sample_Size": int(n_total),
                "Num_Groups": int(len(groups)),
                "Statistic_H_or_Rho": round(h_stat, 4),
                "P_Value": round(p_val, 6),
                "Effect_Size": round(eps_sq, 4),
                "Driver_Classification": impact_level,
            })

    numeric_pairs = [
        ("Views", "Engagement_Rate_Pct"),
        ("Views", "CTR_Pct"),
        ("Engagement_Rate_Pct", "CTR_Pct"),
        ("Post_Hour", "Engagement_Rate_Pct"),
        ("Post_Hour", "CTR_Pct"),
    ]
    for col_x, col_y in numeric_pairs:
        pair_df = df[[col_x, col_y]].dropna()
        sp_res = stats.spearmanr(pair_df[col_x].to_numpy(), pair_df[col_y].to_numpy())
        rho = float(sp_res.statistic) # type: ignore
        p_val = float(sp_res.pvalue) # type: ignore

        if abs(rho) >= 0.5:
            corr_label = "Strong Correlation"
        elif abs(rho) >= 0.3:
            corr_label = "Moderate Correlation"
        elif p_val < 0.05:
            corr_label = "Weak / Negligible Correlation"
        else:
            corr_label = "No Correlation"

        test_rows.append({
            "Target_Metric": f"Spearman: {col_x} vs {col_y}",
            "Factor": f"{col_x} -> {col_y}",
            "Sample_Size": int(len(pair_df)),
            "Num_Groups": 0,
            "Statistic_H_or_Rho": round(rho, 4),
            "P_Value": round(p_val, 6),
            "Effect_Size": round(rho ** 2, 4),
            "Driver_Classification": corr_label,
        })

    stat_tests_df = pd.DataFrame(test_rows)
    stat_tests_df.to_csv(output_dir / "cause_p3_statistical_drivers.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # NHÁNH 4 (P4): CẤU TRÚC THỊ TRƯỜNG ĐỨC (GERMANY) & KHUNG GIỜ VÀNG TỪNG KÊNH
    # =========================================================================
    df["Is_Germany"] = np.where(df["Region"] == "Germany", "Germany", "Other 7 Regions")
    germany_comp = (
        df.groupby(["Is_Germany", "Post_Type"], as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Views=("Views", "mean"),
            Mean_Live_Views=("Live_Stream_Views", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Click_Tracked_Posts=("Has_Click_Tracking", "sum"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
    )
    group_totals = germany_comp.groupby("Is_Germany")["Posts"].transform("sum")
    germany_comp["Post_Share_Pct"] = (germany_comp["Posts"] / group_totals * 100).round(2)
    germany_comp["Mean_Views"] = germany_comp["Mean_Views"].round(0)
    germany_comp["Mean_Live_Views"] = germany_comp["Mean_Live_Views"].round(0)
    germany_comp["Mean_ER_Pct"] = germany_comp["Mean_ER_Pct"].round(2)
    germany_comp["Mean_CTR_Pct"] = germany_comp["Mean_CTR_Pct"].round(2)
    germany_comp.to_csv(output_dir / "cause_p4_germany_structure.csv", index=False, encoding="utf-8-sig")

    platform_timing = (
        df.groupby(["Platform", "Time_Slot", "Is_Weekend"], as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Views=("Views", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values(["Platform", "Mean_ER_Pct"], ascending=[True, False])
    )
    platform_timing["Mean_Views"] = platform_timing["Mean_Views"].round(0)
    platform_timing["Mean_ER_Pct"] = platform_timing["Mean_ER_Pct"].round(2)
    platform_timing["Mean_CTR_Pct"] = platform_timing["Mean_CTR_Pct"].round(2)
    platform_timing.to_csv(output_dir / "cause_p4_platform_timing.csv", index=False, encoding="utf-8-sig")

    print(f"[OK] Hoàn tất Pha 3 (Phân tích nguyên nhân). Đã xuất 5 bảng chẩn đoán vào: {output_dir}")


if __name__ == "__main__":
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    DATA_PATH = PROJECT_ROOT / "data" / "cleaned_social_media_data.csv"
    OUTPUT_DIR = PROJECT_ROOT / "3. Phân tích nguyên nhân" / "outputs"
    run_phase3_root_cause_analysis(DATA_PATH, OUTPUT_DIR)