from __future__ import annotations

from pathlib import Path
import pandas as pd


def run_phase1_context(clean_data_path: Path, output_dir: Path) -> None:
    """
    Pha 1 (Double Diamond - Discover):
    Khám tổng quát & đo sinh hiệu hệ thống qua 4 Trụ cột MECE,
    đồng thời thiết lập ngưỡng phân vị chuẩn nội bộ (Q1, Median, Q3).
    """
    if not clean_data_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy file dữ liệu sạch tại: {clean_data_path}\n"
            "Hãy chạy file 02_data_cleaning.py trước để tạo file data/cleaned_social_media_data.csv."
        )

    df = pd.read_csv(clean_data_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    total_posts = len(df)

    # =========================================================================
    # 0. HỒ SƠ SINH HIỆU TỔNG THỂ & NGƯỠNG PHÂN VỊ CHUẨN NỘI BỘ (Q1, MEDIAN, Q3)
    # =========================================================================
    baseline = pd.DataFrame([
        {
            "Total_Posts": int(total_posts),
            "Date_Start": str(df["Post_Date"].min())[:10],
            "Date_End": str(df["Post_Date"].max())[:10],
            "Total_Impressions": int(float(df["Impressions"].sum())),
            "Mean_Impressions": round(float(df["Impressions"].mean()), 0),
            "Total_Views": int(float(df["Views"].sum())),
            "Mean_Views": round(float(df["Views"].mean()), 0),
            "Q1_Views": round(float(df["Views"].quantile(0.25)), 0),
            "Median_Views": round(float(df["Views"].median()), 0),
            "Q3_Views": round(float(df["Views"].quantile(0.75)), 0),
            "Total_Engagement": int(float(df["Engagement"].sum())),
            "Mean_ER_Pct": round(float(df["Engagement_Rate_Pct"].mean()), 2),
            "Q1_ER_Pct": round(float(df["Engagement_Rate_Pct"].quantile(0.25)), 2),
            "Median_ER_Pct": round(float(df["Engagement_Rate_Pct"].median()), 2),
            "Q3_ER_Pct": round(float(df["Engagement_Rate_Pct"].quantile(0.75)), 2),
            "Click_Tracked_Posts": int(float(df["Has_Click_Tracking"].sum())),
            "Mean_CTR_Pct": round(float(df["CTR_Pct"].mean()), 2),
            "Q1_CTR_Pct": round(float(df["CTR_Pct"].quantile(0.25)), 2),
            "Median_CTR_Pct": round(float(df["CTR_Pct"].median()), 2),
            "Q3_CTR_Pct": round(float(df["CTR_Pct"].quantile(0.75)), 2),
        }
    ])
    baseline.to_csv(output_dir / "baseline_kpis.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # TRỤ CỘT 1: CẤU TRÚC DANH MỤC SẢN XUẤT (CATEGORY, POST_TYPE, HASHTAG)
    # =========================================================================
    cat_summary = (
        df.groupby("Content_Category", as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Views=("Views", "mean"),
            Median_Views=("Views", "median"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Click_Tracked_Posts=("Has_Click_Tracking", "sum"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values("Posts", ascending=False)
    )
    cat_summary["Post_Share_Pct"] = (cat_summary["Posts"] / total_posts * 100).round(2)
    cat_summary["Mean_Views"] = cat_summary["Mean_Views"].round(0)
    cat_summary["Median_Views"] = cat_summary["Median_Views"].round(0)
    cat_summary["Mean_ER_Pct"] = cat_summary["Mean_ER_Pct"].round(2)
    cat_summary["Mean_CTR_Pct"] = cat_summary["Mean_CTR_Pct"].round(2)
    cat_summary = cat_summary[
        [
            "Content_Category",
            "Posts",
            "Post_Share_Pct",
            "Mean_Views",
            "Median_Views",
            "Mean_ER_Pct",
            "Click_Tracked_Posts",
            "Mean_CTR_Pct",
        ]
    ]
    cat_summary.to_csv(output_dir / "pillar1_category_summary.csv", index=False, encoding="utf-8-sig")

    post_type_summary = (
        df.groupby("Post_Type", as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Views=("Views", "mean"),
            Mean_Video_Views=("Video_Views", "mean"),
            Mean_Live_Views=("Live_Stream_Views", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Click_Tracked_Posts=("Has_Click_Tracking", "sum"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values("Posts", ascending=False)
    )
    post_type_summary["Post_Share_Pct"] = (post_type_summary["Posts"] / total_posts * 100).round(2)
    for col in ["Mean_Views", "Mean_Video_Views", "Mean_Live_Views"]:
        post_type_summary[col] = post_type_summary[col].round(0)
    post_type_summary["Mean_ER_Pct"] = post_type_summary["Mean_ER_Pct"].round(2)
    post_type_summary["Mean_CTR_Pct"] = post_type_summary["Mean_CTR_Pct"].round(2)
    post_type_summary = post_type_summary[
        [
            "Post_Type",
            "Posts",
            "Post_Share_Pct",
            "Mean_Views",
            "Mean_Video_Views",
            "Mean_Live_Views",
            "Mean_ER_Pct",
            "Click_Tracked_Posts",
            "Mean_CTR_Pct",
        ]
    ]
    post_type_summary.to_csv(output_dir / "pillar1_post_type_summary.csv", index=False, encoding="utf-8-sig")

    hashtag_summary = (
        df.groupby("Main_Hashtag", as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Impressions=("Impressions", "mean"),
            Mean_Views=("Views", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Click_Tracked_Posts=("Has_Click_Tracking", "sum"),
            Mean_Clicks=("Clicks", "mean"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values("Mean_Impressions", ascending=False)
    )
    for col in ["Mean_Impressions", "Mean_Views", "Mean_Clicks"]:
        hashtag_summary[col] = hashtag_summary[col].round(0)
    hashtag_summary["Mean_ER_Pct"] = hashtag_summary["Mean_ER_Pct"].round(2)
    hashtag_summary["Mean_CTR_Pct"] = hashtag_summary["Mean_CTR_Pct"].round(2)
    hashtag_summary.to_csv(output_dir / "pillar1_hashtag_summary.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # TRỤ CỘT 2: HẠ TẦNG KÊNH & CƠ CHẾ PHÂN PHỐI (PLATFORM x ORGANIC/SPONSORED)
    # =========================================================================
    channel_dist = (
        df.groupby(["Platform", "Content_Type"], as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Impressions=("Impressions", "mean"),
            Mean_Views=("Views", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Click_Tracked_Posts=("Has_Click_Tracking", "sum"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values(["Platform", "Content_Type"])
    )
    channel_dist["Mean_Impressions"] = channel_dist["Mean_Impressions"].round(0)
    channel_dist["Mean_Views"] = channel_dist["Mean_Views"].round(0)
    channel_dist["Mean_ER_Pct"] = channel_dist["Mean_ER_Pct"].round(2)
    channel_dist["Mean_CTR_Pct"] = channel_dist["Mean_CTR_Pct"].round(2)
    channel_dist.to_csv(output_dir / "pillar2_channel_distribution.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # TRỤ CỘT 3: HIỆU SUẤT PHỄU CHUYỂN ĐỔI KHÁN GIẢ (3 NẤC PHỄU)
    # =========================================================================
    df["View_Through_Rate_Pct"] = (df["Views"] / df["Impressions"]) * 100
    funnel_by_platform = (
        df.groupby("Platform", as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Impressions=("Impressions", "mean"),
            Mean_Views=("Views", "mean"),
            Stage1_View_Rate_Pct=("View_Through_Rate_Pct", "mean"),
            Stage2_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Click_Tracked_Posts=("Has_Click_Tracking", "sum"),
            Stage3_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values("Mean_Views", ascending=False)
    )
    funnel_by_platform["Mean_Impressions"] = funnel_by_platform["Mean_Impressions"].round(0)
    funnel_by_platform["Mean_Views"] = funnel_by_platform["Mean_Views"].round(0)
    funnel_by_platform["Stage1_View_Rate_Pct"] = funnel_by_platform["Stage1_View_Rate_Pct"].round(2)
    funnel_by_platform["Stage2_ER_Pct"] = funnel_by_platform["Stage2_ER_Pct"].round(2)
    funnel_by_platform["Stage3_CTR_Pct"] = funnel_by_platform["Stage3_CTR_Pct"].round(2)
    funnel_by_platform.to_csv(output_dir / "pillar3_audience_funnel.csv", index=False, encoding="utf-8-sig")

    # =========================================================================
    # TRỤ CỘT 4: ĐỘ PHỦ KHÔNG GIAN & THỜI GIAN (8 THỊ TRƯỜNG & CHU KỲ)
    # =========================================================================
    regional_perf = (
        df.groupby(["Region", "Latitude", "Longitude"], as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Views=("Views", "mean"),
            Mean_Video_Views=("Video_Views", "mean"),
            Mean_Live_Views=("Live_Stream_Views", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Click_Tracked_Posts=("Has_Click_Tracking", "sum"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values("Mean_Views", ascending=False)
    )
    for col in ["Mean_Views", "Mean_Video_Views", "Mean_Live_Views"]:
        regional_perf[col] = regional_perf[col].round(0)
    regional_perf["Mean_ER_Pct"] = regional_perf["Mean_ER_Pct"].round(2)
    regional_perf["Mean_CTR_Pct"] = regional_perf["Mean_CTR_Pct"].round(2)
    regional_perf.to_csv(output_dir / "pillar4_regional_performance.csv", index=False, encoding="utf-8-sig")

    pub_dt = pd.DatetimeIndex(pd.to_datetime(df["Post_Published_At"]))
    df["YearMonth"] = pub_dt.to_period("M").astype(str)
    monthly_trend = (
        df.groupby("YearMonth", as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Views=("Views", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values("YearMonth")
    )
    monthly_trend["Mean_Views"] = monthly_trend["Mean_Views"].round(0)
    monthly_trend["Mean_ER_Pct"] = monthly_trend["Mean_ER_Pct"].round(2)
    monthly_trend["Mean_CTR_Pct"] = monthly_trend["Mean_CTR_Pct"].round(2)
    monthly_trend.to_csv(output_dir / "pillar4_monthly_trend.csv", index=False, encoding="utf-8-sig")

    schedule_perf = (
        df.groupby(["Day_Num", "Day_of_Week", "Post_Hour"], as_index=False)
        .agg(
            Posts=("Post_ID", "count"),
            Mean_Views=("Views", "mean"),
            Mean_ER_Pct=("Engagement_Rate_Pct", "mean"),
            Mean_CTR_Pct=("CTR_Pct", "mean"),
        )
        .sort_values(["Day_Num", "Post_Hour"])
    )
    schedule_perf["Mean_Views"] = schedule_perf["Mean_Views"].round(0)
    schedule_perf["Mean_ER_Pct"] = schedule_perf["Mean_ER_Pct"].round(2)
    schedule_perf["Mean_CTR_Pct"] = schedule_perf["Mean_CTR_Pct"].round(2)
    schedule_perf.to_csv(output_dir / "pillar4_publishing_schedule.csv", index=False, encoding="utf-8-sig")

    print(f"[OK] Hoàn tất Pha 1 (Hiểu bối cảnh). Đã xuất 9 bảng MECE vào: {output_dir}")


if __name__ == "__main__":
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    DATA_PATH = PROJECT_ROOT / "data" / "cleaned_social_media_data.csv"
    OUTPUT_DIR = PROJECT_ROOT / "1. Hiểu bối cảnh" / "outputs"
    run_phase1_context(DATA_PATH, OUTPUT_DIR)