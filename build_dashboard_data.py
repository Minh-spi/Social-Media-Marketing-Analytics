"""Build real dashboard data payload from the 5-step Social Media Analytics pipeline.

Reads validated artifacts from Steps 2, 3, and 4 without modifying any prior outputs,
and exports `dashboard_data.js` (for direct file:// or HTTP loading) and `dashboard_data.json`.
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
STEP2_ARTIFACTS = ROOT / "2. Xác định vấn đề" / "artifacts"
STEP3_TABLES = ROOT / "3. Phân tích nguyên nhân" / "artifacts" / "tables"
STEP4_ARTIFACTS = ROOT / "4. Đưa giải pháp" / "artifacts"

PLATFORM_META = {
    "TikTok": {"color": "#2A9D8F", "bgSoft": "bg-teal-50 dark:bg-teal-950/30", "icon": "music-2", "enabled": True},
    "Instagram": {"color": "#E76F51", "bgSoft": "bg-orange-50 dark:bg-orange-950/30", "icon": "instagram", "enabled": True},
    "YouTube": {"color": "#E9C46A", "bgSoft": "bg-amber-50 dark:bg-amber-950/30", "icon": "youtube", "enabled": True},
    "Facebook": {"color": "#457B9D", "bgSoft": "bg-sky-50 dark:bg-sky-950/30", "icon": "facebook", "enabled": True},
    "X.com": {"color": "#7B61FF", "bgSoft": "bg-purple-50 dark:bg-purple-950/30", "icon": "twitter", "enabled": False},
    "LinkedIn": {"color": "#0EA5E9", "bgSoft": "bg-blue-50 dark:bg-blue-950/30", "icon": "linkedin", "enabled": False},
}

REGION_META = {
    "USA": {"code": "USA", "flag": "🇺🇸"},
    "Canada": {"code": "CAN", "flag": "🇨🇦"},
    "UK": {"code": "UK", "flag": "🇬🇧"},
    "Brazil": {"code": "BRA", "flag": "🇧🇷"},
    "India": {"code": "IND", "flag": "🇮🇳"},
    "Australia": {"code": "AUS", "flag": "🇦🇺"},
    "Japan": {"code": "JPN", "flag": "🇯🇵"},
    "Germany": {"code": "DEU", "flag": "🇩🇪"},
}

CATEGORY_COLORS = {
    "Educational": "bg-teal-500",
    "Customer Story": "bg-emerald-500",
    "Event / Webinar": "bg-sky-500",
    "Product Promotion": "bg-amber-500",
    "Entertainment": "bg-kelpo-primary",
}

WEEKDAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WEEKDAY_SHORT = {"Monday": "Mon", "Tuesday": "Tue", "Wednesday": "Wed", "Thursday": "Thu", "Friday": "Fri", "Saturday": "Sat", "Sunday": "Sun"}
HOUR_SLOTS = [
    ("8–9", 8, 9),
    ("10–11", 10, 11),
    ("12–14", 12, 14),
    ("15–16", 15, 16),
    ("17–19", 17, 19),
]


def fmt_compact(num: float | int) -> str:
    """Format large numbers into compact human-readable strings."""
    if num >= 1_000_000_000:
        return f"{num / 1_000_000_000:.2f}B"
    if num >= 1_000_000:
        return f"{num / 1_000_000:.2f}M"
    if num >= 1_000:
        return f"{num / 1_000:.1f}k"
    return f"{int(round(num)):,}"


def compute_scope_summary(df: pd.DataFrame) -> dict:
    """Compute baseline KPIs and platform breakdowns for a filtered dataframe."""
    total_records = int(len(df))
    unique_posts = int(df["Post_ID"].nunique())
    total_views = int(df["Views"].sum())
    total_impressions = int(df["Impressions"].sum())
    total_engagement = int(df["Engagement"].sum())
    mean_er = float(df["Engagement_Rate"].mean() * 100) if total_records else 0.0
    median_er = float(df["Engagement_Rate"].median() * 100) if total_records else 0.0

    valid_clicks = df["Clicks"].dropna()
    valid_ctr = df["Click_Through_Rate"].dropna()
    clicks_count = int(len(valid_clicks))
    total_clicks = int(valid_clicks.sum()) if clicks_count else 0
    mean_ctr = float(valid_ctr.mean() * 100) if len(valid_ctr) else None
    click_coverage_pct = round(clicks_count / total_records * 100, 2) if total_records else 0.0

    platforms = []
    for plat_name, meta in PLATFORM_META.items():
        sub = df[df["Platform"] == plat_name]
        p_views = int(sub["Views"].sum())
        p_eng = int(sub["Engagement"].sum())
        p_posts = int(len(sub))
        p_er = float(sub["Engagement_Rate"].mean() * 100) if p_posts else 0.0
        p_ctr_series = sub["Click_Through_Rate"].dropna()
        p_ctr = float(p_ctr_series.mean() * 100) if len(p_ctr_series) else None
        p_share = round(p_views / total_views * 100, 1) if total_views else 0.0
        platforms.append({
            "id": plat_name,
            "name": plat_name,
            "views": fmt_compact(p_views),
            "viewsNum": p_views,
            "engagements": fmt_compact(p_eng),
            "sharePct": p_share,
            "posts": f"{p_posts:,}",
            "postsNum": p_posts,
            "er": f"{p_er:.2f}%",
            "erNum": round(p_er, 2),
            "ctr": f"{p_ctr:.2f}%" if p_ctr is not None else "N/A",
            "ctrNum": round(p_ctr, 2) if p_ctr is not None else None,
            "color": meta["color"],
            "bgSoft": meta["bgSoft"],
            "icon": meta["icon"],
            "enabled": meta["enabled"],
        })

    # Monthly time series per platform (sorted chronologically)
    months = sorted(df["Month"].unique().tolist())
    monthly_series: dict[str, dict[str, list]] = {
        "views": {},
        "engagement": {},
        "er": {},
        "clicks": {},
    }
    for plat_name in PLATFORM_META:
        sub = df[df["Platform"] == plat_name]
        grp = sub.groupby("Month", as_index=True)
        views_map = grp["Views"].sum().to_dict()
        eng_map = grp["Engagement"].sum().to_dict()
        er_map = (grp["Engagement_Rate"].mean() * 100).to_dict()
        clicks_map = grp["Clicks"].sum().to_dict()

        monthly_series["views"][plat_name] = [round(views_map.get(m, 0) / 1_000_000, 2) for m in months]
        monthly_series["engagement"][plat_name] = [round(eng_map.get(m, 0) / 1_000_000, 2) for m in months]
        monthly_series["er"][plat_name] = [round(er_map.get(m, 0), 2) for m in months]
        monthly_series["clicks"][plat_name] = [round(clicks_map.get(m, 0) / 1_000, 1) for m in months]

    return {
        "kpis": {
            "records": total_records,
            "uniquePosts": unique_posts,
            "views": fmt_compact(total_views),
            "viewsRaw": total_views,
            "impressions": fmt_compact(total_impressions),
            "engagement": fmt_compact(total_engagement),
            "engagementRaw": total_engagement,
            "meanEr": round(mean_er, 2),
            "medianEr": round(median_er, 2),
            "clicks": fmt_compact(total_clicks) if clicks_count else "N/A",
            "clicksCount": clicks_count,
            "clickCoveragePct": click_coverage_pct,
            "meanCtr": round(mean_ctr, 2) if mean_ctr is not None else None,
        },
        "platforms": platforms,
        "months": months,
        "monthlySeries": monthly_series,
    }


def build_heatmap(df: pd.DataFrame) -> dict:
    """Build Weekday x Hour-slot mean Engagement Rate matrix from real records."""
    slots_labels = [s[0] for s in HOUR_SLOTS]
    matrix = []
    best_cell = {"day": "", "slot": "", "er": 0.0}
    for wd in WEEKDAY_ORDER:
        row_vals = []
        for label, h_min, h_max in HOUR_SLOTS:
            sub = df[(df["Weekday"] == wd) & (df["Post_Hour"] >= h_min) & (df["Post_Hour"] <= h_max)]
            val = round(float(sub["Engagement_Rate"].mean() * 100), 2) if len(sub) else 0.0
            row_vals.append(val)
            if val > best_cell["er"]:
                best_cell = {"day": WEEKDAY_SHORT[wd], "slot": label, "er": val}
        matrix.append(row_vals)
    return {
        "days": [WEEKDAY_SHORT[w] for w in WEEKDAY_ORDER],
        "slots": slots_labels,
        "matrix": matrix,
        "best": best_cell,
    }


def build_categories(df: pd.DataFrame) -> list[dict]:
    """Compute category ranking sorted by mean source ER descending."""
    total_views = float(df["Views"].sum())
    total_eng = float(df["Engagement"].sum())
    rows = []
    for cat, sub in df.groupby("Content_Category"):
        er = float(sub["Engagement_Rate"].mean() * 100)
        med_er = float(sub["Engagement_Rate"].median() * 100)
        views = int(sub["Views"].sum())
        eng = int(sub["Engagement"].sum())
        rows.append({
            "name": cat,
            "er": round(er, 2),
            "medianEr": round(med_er, 2),
            "records": int(len(sub)),
            "views": fmt_compact(views),
            "viewsShare": round(views / total_views * 100, 2) if total_views else 0.0,
            "engShare": round(eng / total_eng * 100, 2) if total_eng else 0.0,
            "color": CATEGORY_COLORS.get(cat, "bg-slate-500"),
        })
    rows.sort(key=lambda r: r["er"], reverse=True)
    max_er = rows[0]["er"] if rows else 1.0
    for r in rows:
        r["share"] = round(r["er"] / max_er * 100, 1)
    return rows


def build_markets(df: pd.DataFrame) -> list[dict]:
    """Compute regional market metrics from real records."""
    rows = []
    for reg, sub in df.groupby("Region"):
        meta = REGION_META.get(reg, {"code": reg[:3].upper(), "flag": "🌐"})
        views = int(sub["Views"].sum())
        er = float(sub["Engagement_Rate"].mean() * 100)
        top_plat = sub.groupby("Platform")["Views"].sum().idxmax()
        top_cat = sub.groupby("Content_Category")["Views"].sum().idxmax()
        rows.append({
            "name": reg,
            "code": meta["code"],
            "flag": meta["flag"],
            "records": int(len(sub)),
            "reach": fmt_compact(views),
            "reachNum": views,
            "er": f"{er:.2f}%",
            "erNum": round(er, 2),
            "topPlatform": top_plat,
            "topCat": top_cat,
        })
    rows.sort(key=lambda r: r["erNum"], reverse=True)
    # Assign descriptive tags based on real rank
    max_records = max((r["records"] for r in rows), default=1)
    for idx, r in enumerate(rows):
        if idx == 0:
            r["tag"] = "Highest ER"
            r["tagStyle"] = "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-400"
        elif r["records"] == max_records:
            r["tag"] = "Top Volume"
            r["tagStyle"] = "bg-rose-50 text-kelpo-primary dark:bg-rose-950/60"
        elif idx == len(rows) - 1:
            r["tag"] = "Lowest ER"
            r["tagStyle"] = "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-400"
        else:
            r["tag"] = "Active"
            r["tagStyle"] = "bg-sky-50 text-sky-700 dark:bg-sky-950/60 dark:text-sky-400"
    return rows


def build_post_types(df: pd.DataFrame) -> list[dict]:
    """Compute Post_Type breakdown from real records."""
    total_views = float(df["Views"].sum())
    rows = []
    for pt, sub in df.groupby("Post_Type"):
        views = int(sub["Views"].sum())
        er = float(sub["Engagement_Rate"].mean() * 100)
        ctr_s = sub["Click_Through_Rate"].dropna()
        ctr = round(float(ctr_s.mean() * 100), 2) if len(ctr_s) else None
        rows.append({
            "name": pt,
            "records": int(len(sub)),
            "viewsShare": round(views / total_views * 100, 2) if total_views else 0.0,
            "er": round(er, 2),
            "ctr": ctr,
        })
    rows.sort(key=lambda r: r["records"], reverse=True)
    return rows


def build_top_posts(df: pd.DataFrame, limit: int = 5) -> list[dict]:
    """Extract top posts by Views from real dataset."""
    top = df.sort_values(by=["Views", "Engagement"], ascending=False).head(limit)
    max_views = float(top["Views"].max()) if len(top) else 1.0
    bg_map = {
        "TikTok": "bg-teal-50 text-teal-600 dark:bg-teal-950/60",
        "Instagram": "bg-orange-50 text-orange-600 dark:bg-orange-950/60",
        "YouTube": "bg-amber-50 text-amber-600 dark:bg-amber-950/60",
        "Facebook": "bg-sky-50 text-sky-600 dark:bg-sky-950/60",
        "X.com": "bg-purple-50 text-purple-600 dark:bg-purple-950/60",
        "LinkedIn": "bg-blue-50 text-blue-600 dark:bg-blue-950/60",
    }
    posts = []
    for rank, (_, r) in enumerate(top.iterrows(), start=1):
        er_pct = float(r["Engagement_Rate"] * 100)
        views = int(r["Views"])
        posts.append({
            "rank": rank,
            "title": f"{r['Post_ID']} · {r['Main_Hashtag']}",
            "meta": f"{r['Content_Category']} · {r['Post_Type']} · {r['Region']} · {str(r['Post_Date'])[:10]}",
            "platform": r["Platform"],
            "reach": fmt_compact(views),
            "er": f"{er_pct:.2f}%",
            "pct": round(views / max_views * 100),
            "iconBg": bg_map.get(r["Platform"], "bg-gray-100 text-gray-600"),
        })
    return posts


def build_explorer_records(df: pd.DataFrame) -> list[dict]:
    """Export compact row-level records for the interactive Data Explorer."""
    records = []
    for _, r in df.iterrows():
        ctr_val = None if pd.isna(r["Click_Through_Rate"]) else round(float(r["Click_Through_Rate"] * 100), 2)
        records.append({
            "id": str(r["Post_ID"]),
            "platform": str(r["Platform"]),
            "market": str(r["Region"]),
            "category": str(r["Content_Category"]),
            "format": str(r["Post_Type"]),
            "contentType": str(r["Content_Type"]),
            "date": str(r["Post_Date"])[:10],
            "reach": int(r["Views"]),
            "engagements": int(r["Engagement"]),
            "er": round(float(r["Engagement_Rate"] * 100), 2),
            "ctr": ctr_val,
        })
    return records


def build_analysis_steps(df: pd.DataFrame) -> dict:
    """Package verified outputs from all 5 analytical steps."""
    driver_df = pd.read_csv(STEP3_TABLES / "driver_effect_summary.csv")
    robust_df = pd.read_csv(STEP3_TABLES / "robustness_overall.csv")
    rec_df = pd.read_csv(STEP4_ARTIFACTS / "recommendation_matrix.csv")

    drivers = []
    for _, r in driver_df.iterrows():
        drivers.append({
            "driver": str(r["driver"]),
            "eligibleCells": int(r["eligible_cells"]),
            "coverageEPct": round(float(r["coverage_E_pct"]), 2),
            "coverageRPct": round(float(r["coverage_R_pct"]), 2),
            "subsetGapPp": round(float(r["supported_subset_gap_pp"]), 2),
            "compositionPp": round(float(r["composition_pp"]), 3),
            "withinSegmentPp": round(float(r["within_segment_pp"]), 2),
            "standardizedGapPp": round(float(r["E_mix_standardized_gap_pp"]), 2),
        })

    robustness = []
    for _, r in robust_df.iterrows():
        robustness.append({
            "check": str(r["check"]),
            "nE": int(r["n_E"]),
            "nR": int(r["n_R"]),
            "meanEPct": round(float(r["mean_E_pct"]), 2),
            "meanRPct": round(float(r["mean_R_pct"]), 2),
            "meanGapPp": round(float(r["mean_gap_pp"]), 2),
            "medianGapPp": round(float(r["median_gap_pp"]), 2),
        })

    recommendations = []
    for _, r in rec_df.iterrows():
        recommendations.append({
            "id": str(r["recommendation_id"]),
            "opportunityId": str(r["opportunity_id"]),
            "actionType": str(r["action_type"]),
            "action": str(r["action"]),
            "evidence": str(r["evidence"]),
            "expectedEffect": str(r["expected_effect"]),
            "confidence": str(r["confidence"]),
            "score": int(r["total_score"]),
            "priority": str(r["priority"]),
            "experimentId": "" if pd.isna(r["experiment_id"]) else str(r["experiment_id"]),
            "owner": str(r["accountable_role"]),
        })

    # Entertainment vs Rest monthly series (16 full months)
    ent_monthly_df = pd.read_csv(STEP2_ARTIFACTS / "tables" / "entertainment_monthly_evidence.csv")
    ent_monthly = []
    for _, r in ent_monthly_df.iterrows():
        ent_monthly.append({
            "month": str(r["Month"]),
            "entEr": round(float(r["ent_er_pct"]), 2),
            "restEr": round(float(r["rest_er_pct"]), 2),
            "gapPp": round(float(r["gap_pp"]), 2),
        })

    return {
        "step1": {
            "title": "Bước 1 — Hiểu bối cảnh",
            "summary": "Công ty IT toàn cầu; dữ liệu Onyx gồm 5,600 records (5,000 Post_ID duy nhất), 6 platforms, 8 regions từ 01/01/2024–01/05/2025.",
            "flow": ["Content Decision", "Publish", "Exposure", "Engagement", "Action (Clicks)"],
            "limitations": [
                "Click & CTR thiếu 66.79% (chỉ 1,860/5,600 record có dữ liệu).",
                "Chưa có KPI target chính thức, chi phí (spend), doanh thu hoặc conversion sau click.",
                "Công thức source ER và cửa sổ đo performance chưa xác nhận; phân tích mô tả khác biệt quan sát, chưa khẳng định nhân quả.",
            ],
        },
        "step2": {
            "title": "Bước 2 — Xác định vấn đề",
            "primaryProblem": "Entertainment có Mean source ER 7.51%, thấp hơn 9.21 điểm phần trăm so với 16.73% của phần còn lại (chiếm 22.81% Views nhưng chỉ 12.66% Engagement; thấp hơn trong 16/16 tháng trọn).",
            "secondaryProblem": "Product Promotion có Mean source ER 11.59%, thấp hơn 4.90 pp so với 16.50% của phần còn lại (chiếm 40.12% Views và 34.55% Engagement).",
            "candidates": [
                {"id": "P1", "name": "Entertainment (Source ER)", "magnitude": 4, "scope": 3, "relevance": 4, "data": 3, "total": 14, "priority": "Chính"},
                {"id": "P2", "name": "Product Promotion (Source ER)", "magnitude": 3, "scope": 4, "relevance": 4, "data": 3, "total": 14, "priority": "Secondary"},
                {"id": "P3", "name": "Video vs Image", "magnitude": 2, "scope": 4, "relevance": 4, "data": 3, "total": 13, "priority": "Candidate"},
                {"id": "P4", "name": "LinkedIn vs Instagram", "magnitude": 1, "scope": 2, "relevance": 4, "data": 3, "total": 10, "priority": "Thấp hơn"},
                {"id": "P5", "name": "Tháng 04/2024 vs 03/2024", "magnitude": 1, "scope": 2, "relevance": 3, "data": 2, "total": 8, "priority": "Thấp hơn"},
            ],
            "entertainmentMonthly": ent_monthly,
        },
        "step3": {
            "title": "Bước 3 — Phân tích nguyên nhân",
            "conclusion": "ER thấp của Entertainment là category-associated residual (gap 9.21 pp trên 16 tháng trọn; 8.65 pp sau chuẩn hóa Platform × Post Type). Mix nền tảng, khu vực, thời điểm hầu như không giải thích gap (~0 pp); Post Type chỉ giải thích 0.213 pp.",
            "drivers": drivers,
            "robustness": robustness,
        },
        "step4": {
            "title": "Bước 4 — Đưa giải pháp",
            "summary": "Ưu tiên Direct Action chuẩn hóa đo lường (R1) & xác nhận mục tiêu category (R2), sau đó chạy thử nghiệm kiểm chứng có kiểm soát (E1–E5). Chưa đủ bằng chứng để scale ngân sách hay đổi lịch đăng hàng loạt.",
            "recommendations": recommendations,
        },
        "step5": {
            "title": "Bước 5 — Dashboard & Kiểm chứng",
            "summary": "Plotly Dash app 4 trang (Overview, Performance Explorer, Problem Diagnosis, Recommendations) đọc trực tiếp artifact bước 1–4, giữ nguyên quy ước KPI và không tự sửa nguồn.",
            "validation": {
                "testsPassed": "18/18 data & Dash HTTP/callback tests pass",
                "priorHashCount": 88,
                "kpiConventions": [
                    "Absolute metrics = tổng record theo scope (5,600 records / 5,000 unique Post_ID).",
                    "ER & CTR = mean source rate × 100 (không dùng ratio of totals).",
                    "Missing Clicks/CTR (66.79%) giữ nguyên là N/A, không fill bằng 0.",
                ],
            },
        },
    }


def main() -> None:
    df = pd.read_csv(STEP2_ARTIFACTS / "analysis_ready.csv")

    scopes = {"ALL": compute_scope_summary(df)}
    for reg in sorted(df["Region"].unique()):
        scopes[reg] = compute_scope_summary(df[df["Region"] == reg])

    payload = {
        "meta": {
            "datasetName": "Social_Media_Content_Performance_Dataset.csv",
            "totalRecords": int(len(df)),
            "uniquePostIds": int(df["Post_ID"].nunique()),
            "dateRange": f"{str(df['Post_Date'].min())[:10]} → {str(df['Post_Date'].max())[:10]}",
            "featuresCount": 24,
            "platformsCount": int(df["Platform"].nunique()),
            "regionsCount": int(df["Region"].nunique()),
        },
        "scopes": scopes,
        "categories": build_categories(df),
        "markets": build_markets(df),
        "postTypes": build_post_types(df),
        "heatmap": build_heatmap(df),
        "topPosts": build_top_posts(df, limit=5),
        "explorerRecords": build_explorer_records(df),
        "analysisSteps": build_analysis_steps(df),
    }

    json_path = ROOT / "dashboard_data.json"
    js_path = ROOT / "dashboard_data.js"

    json_text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    json_path.write_text(json_text, encoding="utf-8")
    js_path.write_text(f"window.DASHBOARD_DATA = {json_text};\n", encoding="utf-8")

    print(f"Generated {js_path.name} ({js_path.stat().st_size / 1024:.1f} KB) and {json_path.name}")


if __name__ == "__main__":
    main()
