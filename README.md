# Social Media Marketing Analytics Pipeline & Performance Dashboard

> **Live Web Dashboard:** <https://social-media-marketing-analytics-pi.vercel.app/>

## 1. Mục tiêu Bài toán & Quy mô Dữ liệu

Dự án giải quyết bài toán tối ưu hiệu suất tiếp thị nội dung đa kênh bằng khung tư duy **Double Diamond** kết hợp phân rã **MECE** và kiểm định thống kê phi tham số (*Kruskal-Wallis H*, *Spearman*), nhằm tách bạch các mảng vận hành đạt chuẩn khỏi các điểm nghẽn chuyển đổi thực sự.

* **Quy mô dữ liệu gốc:** `5.600` bài đăng × `24` trường dữ liệu (`01/01/2024 – 01/05/2025`), chuẩn hóa thành `34` trường phục vụ phân tích.

* **Độ phủ đa kênh:** `6` nền tảng (`YouTube`, `TikTok`, `X.com`, `Instagram`, `LinkedIn`, `Facebook`).

* **Độ phủ địa lý:** `8` thị trường quốc tế (`USA`, `Canada`, `UK`, `Brazil`, `India`, `Australia`, `Japan`, `Germany`).

* **Xử lý chất lượng dữ liệu:** Khắc phục sai số làm tròn nguyên phần trăm trên `525` bản ghi LinkedIn; tách riêng `1.860` bài có theo dõi liên kết (`Has_Click_Tracking`) khỏi `3.740` bài thiếu dữ liệu nhấp theo thiết kế nền tảng.

## 2. Kiến trúc Hệ thống (System Architecture)

Pipeline được thiết kế theo luồng dữ liệu một chiều từ xử lý phân tích bằng Python sang ứng dụng web tĩnh tốc độ cao trên Vercel:

```
[Raw CSV (5,600 x 24)]
        │
        ▼  (01_eda -> 02_cleaning -> 03..06 Double Diamond Scripts)
[Cleaned Dataset (5,600 x 34) + 23 Analytical Output Tables]
        │
        ├──► [Plotly Dash App (5. Dashboard/app.py)] ──► Phân tích & kiểm thử local
        │
        ▼  (build_dashboard_data.py)
[Static JSON / JS (dashboard_data.json & dashboard_data.js)]
        │
        ▼  (index.html + Chart.js)
[Vercel Edge Deployment] ──► https://social-media-marketing-analytics-pi.vercel.app/
```

## 3. Ảnh chụp màn hình (Screenshots)

| Tổng quan  | Phân tích  | 
| ----- | ----- | 
|  |  | 

| Nguyên nhân | Mô phỏng | 
| ----- | ----- | 
|  |  | 

## 4. Key Insights & Đề xuất Hành động

### Phát hiện Cốt lõi (Key Findings)

1. **Lệch pha Độ phủ và Chiều sâu Tương tác (Hiệu ứng mẫu số):**

   * Nhóm **Product Promotion** (`1,39M` views/bài; `11,59%` ER) và **Entertainment** (`1,25M` views/bài; `7,51%` ER thấp nhất hệ thống) chiếm `40,4%` tổng sản lượng bài đăng để kéo lượt xem diện rộng, nhưng bị loãng tỷ lệ tương tác do mẫu số lượt xem phình lớn ($\rho = -0,3852$, $p < 0,0001$).

   * Ngược lại, **Educational** (`19,89%` ER) và **Customer Story** (`19,88%` ER) dẫn đầu về chiều sâu tương tác.

2. **Hiệu quả Ngân sách Trả phí (Paid Lift):**

   * Quảng cáo (`Sponsored`) giúp tăng trung bình **`+13,7%` đến `+22,1%` lượt xem** trên `Instagram`, `YouTube`, `TikTok` và `Facebook`.

   * Riêng **LinkedIn** ghi nhận tăng trưởng âm **`-10,60%` lượt xem** khi chạy `Sponsored` (`595,2K` so với `665,8K` Organic) trên toàn bộ các định dạng.

3. **Cơ chế Tách biệt giữa ER và CTR:**

   * Kiểm định *Kruskal-Wallis* chứng minh **Chủ đề nội dung** quyết định mạnh mẽ `ER` ($\varepsilon^2 = 0,8048$, $p < 0,0001$) nhưng hoàn toàn không tác động lên `CTR` ($p = 0,8261$).

   * Ba đòn bẩy thực sự mở khóa `CTR` (`1,84%` trung bình) là **Nền tảng** ($\varepsilon^2 = 0,0445$), **Hashtag** ($\varepsilon^2 = 0,0407$) và **Định dạng tĩnh** (`Image` đạt `2,12%` CTR; `Carousel` đạt `1,99%` CTR).

<<<<<<< HEAD
4. **Thị trường Ngách Chuyển đổi Cao:**

   * **Germany** đứng cuối về ER tổng (`14,63%`) nhưng dẫn đầu toàn bộ 8 quốc gia về **CTR (`1,91%`)** và lượt xem **Live Stream (`671.469` views/buổi**, vượt `+15,2%` trung bình 7 thị trường còn lại).

### Đề xuất Phân bổ Nguồn lực & Dự phóng (What-If Simulation)

Với giả định **giữ nguyên tổng ngân sách và tổng sản lượng bài đăng**:

* **Điều chuyển ngân sách kênh:** Cắt `127` slot `Sponsored` kém hiệu quả trên `LinkedIn` chuyển sang `Instagram Sponsored` $\rightarrow$ dự phóng **`+35,48M` lượt xem** (`+0,74%`).

* **Tái cân bằng danh mục:** Dịch chuyển `25%` sản lượng `Entertainment` (`219` bài) sang `Educational` & `Customer Story` $\rightarrow$ dự phóng **`+0,48` điểm % ER** (`+4,21M` lượt tương tác).
=======
Windows có thể báo đường dẫn quá dài khi cài JupyterLab vào folder project này. Dashboard không cần JupyterLab. Có thể dùng VS Code với kernel `.venv` để làm notebook; launcher chỉ cài dependencies dashboard, không cài JupyterLab.
```
>>>>>>> d682cd7df5b196f685c535f0b66567c76483a96f

* **Tối ưu định dạng chốt CTR:** Chuyển `25%` bài gắn link (`365` bài) sang `Image` / `Carousel` / `Article` kết hợp nhóm Hashtag chuyển đổi (`#MemeMonday` `2,37%`, `#NewRelease` `2,14%`, `#SaaSLaunch` `2,12%`) $\rightarrow$ dự phóng **`+0,04` điểm % CTR** (`+846,5K` lượt nhấp).

* **Bản địa hóa thị trường Đức:** Nâng tỷ trọng `Live Stream` tại `Germany` từ `19,0%` lên `28,0%` (`+57` buổi) $\rightarrow$ dự phóng **`+38,27M` Live Stream views** (`+47,9%`).

## 5. Những gì đã học được qua Dự án
* **Quản trị chất lượng dữ liệu & Nhận diện bẫy tỷ số:** Hiểu rõ bản chất dữ liệu thiếu theo thiết kế (*Missing by Design* — tuyệt đối không điền `0` cho các nền tảng không hỗ trợ gắn link) và nhận diện *Hiệu ứng mẫu số (Denominator Effect)* khi nội dung viral kéo lượt xem lớn làm loãng tỷ lệ ER dù tổng tương tác vẫn cao.
* **Tách bạch cơ chế từng tầng phễu bằng kiểm định thống kê:** Không áp dụng một công thức chung cho mọi mục tiêu; kiểm định phi tham số *Kruskal-Wallis* chứng minh yếu tố nuôi dưỡng tương tác (`Content_Category`) hoàn toàn độc lập với yếu tố thúc đẩy nhấp liên kết (`Platform`, `Post_Type`, `Hashtag`).
* **Thiết kế kiến trúc triển khai tinh gọn:** Chuyển đổi đầu ra từ pipeline phân tích Python sang dữ liệu tĩnh JSON/JS giúp giao diện web trên Vercel đạt tốc độ phản hồi tức thì, không cần duy trì server backend mà vẫn đảm bảo trải nghiệm lọc và mô phỏng tương tác mượt mà.