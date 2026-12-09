import pandas as pd
import numpy as np

# 1. ĐỌC DỮ LIỆU
FILE_PATH = "data/Social_Media_Content_Performance_Dataset.csv"  # Cập nhật đúng tên file của bạn
df = pd.read_csv(FILE_PATH)

print("=== 1. TỔNG QUAN KÍCH THƯỚC & CỘT ===")
print(f"Số dòng: {df.shape[0]:,} | Số cột: {df.shape[1]}")
print("\nDanh sách cột & kiểu dữ liệu:")
print(df.dtypes)

print("\n=== 2. KIỂM TRA MISSING VALUES & DUPLICATES ===")
missing = df.isnull().sum()
missing_pct = (missing / len(df)) * 100
health_df = pd.DataFrame({
    "Missing_Count": missing,
    "Missing_Pct (%)": missing_pct.round(2),
    "Unique_Values": df.nunique()
})
print(health_df[health_df["Missing_Count"] > 0] if missing.sum() > 0 else "Không có giá trị Null!")
print(f"Số dòng trùng lặp hoàn toàn: {df.duplicated().sum()}")

print("\n=== 3. THỐNG KÊ MÔ TẢ BIẾN SỐ (NUMERICAL) ===")
print(df.describe().T[["count", "mean", "std", "min", "50%", "max"]])

print("\n=== 4. PHÂN BỐ BIẾN PHÂN LOẠI (CATEGORICAL) ===")
cat_cols = df.select_dtypes(include=["object", "category"]).columns
for col in cat_cols:
    # Bỏ qua các cột ID, text dài hoặc hashtag để tránh in tràn màn hình
    if df[col].nunique() <= 20:
        print(f"\n--- Phân bố cột: {col} ---")
        print(df[col].value_counts(dropna=False))