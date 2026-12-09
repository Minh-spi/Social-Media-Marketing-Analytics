from pathlib import Path
import numpy as np
import pandas as pd


def categorize_time_slot(hour: int) -> str:
    """Phân nhóm khung giờ đăng bài (dữ liệu gốc từ 08:00 đến 19:59)."""
    if 8 <= hour <= 11:
        return "Morning (08:00-11:59)"
    if 12 <= hour <= 16:
        return "Afternoon (12:00-16:59)"
    return "Evening (17:00-19:59)"


def clean_social_media_data(input_path: str | Path, output_path: str | Path) -> pd.DataFrame:
    """Làm sạch dữ liệu, chuẩn hóa định dạng và khắc phục sai số làm tròn của LinkedIn."""
    df = pd.read_csv(input_path)
    df_clean = df.copy()

    # 1. Chuẩn hóa chuỗi phân loại trước để xác định chính xác nhóm LinkedIn
    text_cols = [
        "Platform",
        "Content_Type",
        "Content_Category",
        "Post_Type",
        "Region",
        "Main_Hashtag",
        "Engagement_Level",
    ]
    for col in text_cols:
        df_clean[col] = df_clean[col].astype(str).str.strip()

    # 2. Chuẩn hóa Engagement_Rate và Click_Through_Rate:
    # - Giữ nguyên số thập phân gốc ở 5 nền tảng (tránh sai số cắt lẻ int ở Engagement/Clicks)
    # - Riêng LinkedIn (bị làm tròn nguyên % trong file thô) tính lại từ Engagement/Views và Clicks/Impressions
    is_linkedin = df_clean["Platform"] == "LinkedIn"

    for raw_col, num_col, den_col in [
        ("Engagement_Rate", "Engagement", "Views"),
        ("Click_Through_Rate", "Clicks", "Impressions"),
    ]:
        parsed_orig = (
            df_clean[raw_col]
            .astype(str)
            .str.strip()
            .str.replace("%", "", regex=False)
            .str.replace(",", ".", regex=False)
            .replace({"nan": np.nan, "None": np.nan, "": np.nan})
            .astype(float)
        )
        exact_calc = df_clean[num_col] / df_clean[den_col]
        df_clean[raw_col] = np.where(is_linkedin, exact_calc, parsed_orig)

    # Tạo phiên bản thang 0-100 (%) phục vụ trực quan hóa
    df_clean["Engagement_Rate_Pct"] = (df_clean["Engagement_Rate"] * 100).round(4)
    df_clean["CTR_Pct"] = (df_clean["Click_Through_Rate"] * 100).round(4)

    # 3. Chuẩn hóa tọa độ địa lý (Longitude, Latitude)
    for col in ["Longitude", "Latitude"]:
        df_clean[col] = (
            df_clean[col]
            .astype(str)
            .str.strip()
            .str.replace(",", ".", regex=False)
            .astype(float)
        )

    # 4. Chuẩn hóa ngày và giờ (Xử lý cả chuẩn ISO và định dạng Excel tiếng Việt 'SA'/'CH' của LinkedIn)
    df_clean["Post_Date"] = pd.to_datetime(df_clean["Post_Date"], format="mixed")

    is_vn_format = df_clean["Post_Published_At"].astype(str).str.contains("SA|CH", na=False)
    time_vn_converted = (
        df_clean.loc[is_vn_format, "Post_Published_At"]
        .astype(str)
        .str.replace("SA", "AM", regex=False)
        .str.replace("CH", "PM", regex=False)
    )
    combined_vn_dt = pd.to_datetime(
        df_clean.loc[is_vn_format, "Post_Date"].dt.strftime("%Y-%m-%d") + " " + time_vn_converted, # type: ignore
        format="%Y-%m-%d %I:%M:%S %p",
    )

    dt_clean = pd.to_datetime(df_clean["Post_Published_At"], errors="coerce")
    dt_clean.loc[is_vn_format] = combined_vn_dt
    df_clean["Post_Published_At"] = dt_clean

    # 5. Trích xuất đặc trưng thời gian & gắn cờ theo dõi Click
    pub_dt = pd.DatetimeIndex(df_clean["Post_Published_At"])

    df_clean["Year"] = pub_dt.year
    df_clean["Month"] = pub_dt.month
    df_clean["Month_Name"] = pub_dt.strftime("%b")
    df_clean["Day_of_Week"] = pub_dt.day_name()
    df_clean["Day_Num"] = pub_dt.dayofweek  # 0 = Thứ Hai, 6 = Chủ Nhật
    df_clean["Is_Weekend"] = df_clean["Day_Num"].isin([5, 6])
    df_clean["Time_Slot"] = df_clean["Post_Hour"].apply(categorize_time_slot)
    df_clean["Has_Click_Tracking"] = df_clean["Clicks"].notnull()


    # 6. Kiểm tra chất lượng dữ liệu (Sanity Checks)
    assert df_clean.duplicated().sum() == 0, "Phát hiện dòng trùng lặp!"
    assert (pub_dt.hour != df_clean["Post_Hour"]).sum() == 0, "Lệch giờ đăng bài!"
    assert (df_clean["Clicks"] > df_clean["Impressions"]).sum() == 0, "Clicks vượt quá Impressions!"
    assert (df_clean["Views"] > df_clean["Impressions"]).sum() == 0, "Views vượt quá Impressions!"
    assert (df_clean["Engagement"] > df_clean["Views"]).sum() == 0, "Engagement vượt quá Views!"

    # 7. Lưu file sạch
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"[OK] Đã làm sạch và lưu file tại: {output_path}")
    print(f"     Kích thước dữ liệu: {df_clean.shape[0]:,} dòng x {df_clean.shape[1]} cột")
    print(f"     Khoảng thời gian:   {df_clean['Post_Date'].min().date()} -> {df_clean['Post_Date'].max().date()}")
    return df_clean


if __name__ == "__main__":
    # Cập nhật đường dẫn thư mục cho khớp với repo của bạn nếu cần
    INPUT_FILE = Path("data/Social_Media_Content_Performance_Dataset.csv")
    OUTPUT_FILE = Path("data/cleaned_social_media_data.csv")

    clean_social_media_data(INPUT_FILE, OUTPUT_FILE)