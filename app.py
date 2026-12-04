import os
import uuid
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st


# =========================================================
# 1. 網頁基本設定
# =========================================================

st.set_page_config(
    page_title="個人消費紀錄與分析系統",
    page_icon="💰",
    layout="wide"
)

FILE_NAME = "expenses.csv"

COLUMNS = [
    "ID",
    "日期",
    "消費名稱",
    "消費類別",
    "金額",
    "付款方式",
    "備註"
]

CATEGORIES = ["飲食", "交通", "購物", "娛樂", "生活用品", "其他"]
PAYMENTS = ["現金", "信用卡", "電子支付", "轉帳", "其他"]


# =========================================================
# 2. 資料讀取、整理與儲存
# =========================================================

def load_data():
    """讀取 CSV；若檔案不存在或內容無效，回傳空資料表。"""

    if not os.path.exists(FILE_NAME):
        return pd.DataFrame(columns=COLUMNS)

    try:
        data = pd.read_csv(FILE_NAME, encoding="utf-8-sig")

        # 補齊缺少的欄位，避免舊版 CSV 造成程式錯誤
        for column in COLUMNS:
            if column not in data.columns:
                data[column] = ""

        data = data[COLUMNS].copy()

        # 整理資料型態
        data["ID"] = data["ID"].fillna("").astype(str)
        data["日期"] = pd.to_datetime(data["日期"], errors="coerce")
        data["消費名稱"] = data["消費名稱"].fillna("").astype(str)
        data["消費類別"] = data["消費類別"].fillna("其他").astype(str)
        data["金額"] = pd.to_numeric(
            data["金額"], errors="coerce"
        ).fillna(0)
        data["付款方式"] = data["付款方式"].fillna("其他").astype(str)
        data["備註"] = data["備註"].fillna("").astype(str)

        # 舊資料若沒有 ID，補上唯一 ID
        missing_id = data["ID"].str.strip() == ""
        data.loc[missing_id, "ID"] = [
            uuid.uuid4().hex[:8] for _ in range(missing_id.sum())
        ]

        return data

    except Exception as error:
        st.error(f"資料讀取失敗：{error}")
        return pd.DataFrame(columns=COLUMNS)


def save_data(data):
    """將資料儲存為 UTF-8 with BOM，方便 Excel 開啟中文 CSV。"""

    data = data[COLUMNS].copy()
    data.to_csv(
        FILE_NAME,
        index=False,
        encoding="utf-8-sig"
    )


def format_expense_option(expense_id, data):
    """將消費資料轉成下拉選單顯示文字。"""

    row = data.loc[data["ID"] == expense_id].iloc[0]

    if pd.notna(row["日期"]):
        expense_date = row["日期"].strftime("%Y-%m-%d")
    else:
        expense_date = "未知日期"

    return (
        f"{expense_date}｜{row['消費名稱']}｜"
        f"${row['金額']:,.0f}"
    )


# =========================================================
# 3. 載入 Session State 資料
# =========================================================

if "expenses" not in st.session_state:
    st.session_state.expenses = load_data()

df = st.session_state.expenses.copy()


# =========================================================
# 4. 網頁標題
# =========================================================

st.title("💰 個人消費紀錄與分析系統")

st.write(
    "記錄每日消費，分析金錢流向，"
    "幫助自己養成良好的理財習慣。"
)

st.divider()


# =========================================================
# 5. 功能分頁
# =========================================================

tab1, tab2, tab3 = st.tabs([
    "📝 新增消費",
    "📋 消費紀錄",
    "📊 消費分析"
])


# =========================================================
# 6. 新增消費紀錄
# =========================================================

with tab1:

    st.subheader("新增一筆消費")

    with st.form("expense_form", clear_on_submit=True):

        col1, col2 = st.columns(2)

        with col1:
            expense_date = st.date_input(
                "消費日期",
                value=date.today()
            )

            expense_name = st.text_input(
                "消費名稱",
                placeholder="例如：午餐、飲料"
            )

            category = st.selectbox(
                "消費類別",
                CATEGORIES
            )

        with col2:
            amount = st.number_input(
                "消費金額（NT$）",
                min_value=0.0,
                value=100.0,
                step=10.0
            )

            payment = st.selectbox(
                "付款方式",
                PAYMENTS
            )

            note = st.text_input(
                "備註（選填）",
                placeholder="輸入其他資訊"
            )

        submitted = st.form_submit_button(
            "➕ 新增消費紀錄",
            width="stretch"
        )

        if submitted:

            if not expense_name.strip():
                st.warning("請輸入消費名稱。")

            elif amount <= 0:
                st.warning("消費金額必須大於 0。")

            else:
                new_data = pd.DataFrame([{
                    "ID": uuid.uuid4().hex[:8],
                    "日期": pd.Timestamp(expense_date),
                    "消費名稱": expense_name.strip(),
                    "消費類別": category,
                    "金額": float(amount),
                    "付款方式": payment,
                    "備註": note.strip()
                }])

                updated_data = pd.concat(
                    [st.session_state.expenses, new_data],
                    ignore_index=True
                )

                updated_data["日期"] = pd.to_datetime(
                    updated_data["日期"], errors="coerce"
                )

                st.session_state.expenses = updated_data
                save_data(updated_data)

                st.success("消費紀錄新增成功！")
                st.rerun()


# =========================================================
# 7. 查看與刪除消費紀錄
# =========================================================

with tab2:

    st.subheader("消費紀錄總覽")

    df = st.session_state.expenses.copy()

    if not df.empty:

        display_df = df.drop(columns=["ID"]).copy()
        display_df["日期"] = pd.to_datetime(
            display_df["日期"], errors="coerce"
        ).dt.strftime("%Y-%m-%d")

        st.dataframe(
            display_df,
            width="stretch",
            hide_index=True
        )

        st.divider()
        st.subheader("刪除消費紀錄")

        selected_id = st.selectbox(
            "選擇要刪除的紀錄",
            df["ID"].tolist(),
            format_func=lambda expense_id: format_expense_option(
                expense_id, df
            )
        )

        if st.button("🗑️ 刪除選取紀錄"):

            updated_data = df[
                df["ID"] != selected_id
            ].copy()

            st.session_state.expenses = updated_data
            save_data(updated_data)

            st.success("紀錄已刪除！")
            st.rerun()

    else:
        st.info("目前沒有消費紀錄，請先新增資料。")


# =========================================================
# 8. 消費統計與分析
# =========================================================

with tab3:

    st.subheader("消費統計分析")

    df = st.session_state.expenses.copy()

    if not df.empty:

        # 確保日期與金額格式正確
        df["日期"] = pd.to_datetime(
            df["日期"], errors="coerce"
        )
        df["金額"] = pd.to_numeric(
            df["金額"], errors="coerce"
        ).fillna(0)

        # 只使用日期有效的資料進行月份分析
        valid_df = df.dropna(subset=["日期"]).copy()

        # -------------------------------------------------
        # 8-1. 本月統計
        # -------------------------------------------------

        today = pd.Timestamp.today()

        month_df = valid_df[
            (valid_df["日期"].dt.year == today.year) &
            (valid_df["日期"].dt.month == today.month)
        ].copy()

        total_amount = month_df["金額"].sum()
        total_count = len(month_df)

        average_amount = (
            total_amount / total_count
            if total_count > 0 else 0
        )

        if not month_df.empty:
            category_totals = (
                month_df.groupby("消費類別")["金額"].sum()
            )
            highest_category = category_totals.idxmax()
        else:
            highest_category = "無資料"

        # 顯示四項統計卡片
        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "本月總支出",
            f"NT$ {total_amount:,.0f}"
        )

        col2.metric(
            "本月消費筆數",
            f"{total_count} 筆"
        )

        col3.metric(
            "平均單筆消費",
            f"NT$ {average_amount:,.0f}"
        )

        col4.metric(
            "最高消費類別",
            highest_category
        )

        st.divider()

        # -------------------------------------------------
        # 8-2. 各類別消費比例圓餅圖
        # -------------------------------------------------

        st.subheader("各類別消費比例")

        if not month_df.empty:

            category_data = (
                month_df.groupby("消費類別")["金額"]
                .sum()
                .reset_index()
            )

            category_data = category_data[
                category_data["金額"] > 0
            ]

            if not category_data.empty:

                fig1 = px.pie(
                    category_data,
                    names="消費類別",
                    values="金額",
                    hole=0.4,
                    title="本月消費類別分布"
                )

                fig1.update_traces(
                    textposition="inside",
                    textinfo="percent+label"
                )

                st.plotly_chart(
                    fig1,
                    width="stretch"
                )

            else:
                st.info("本月尚無可供分析的消費金額。")

        else:
            st.info("本月尚無消費資料。")

        st.divider()

        # -------------------------------------------------
        # 8-3. 每月消費金額長條圖
        # -------------------------------------------------

        st.subheader("每月消費金額分析")

        if not valid_df.empty:

            monthly_data = valid_df.copy()

            # 將日期轉成 YYYY-MM 字串，避免 Plotly
            # 把月份誤判為日期時間軸
            monthly_data["月份"] = (
                monthly_data["日期"].dt.strftime("%Y-%m")
            )

            monthly_total = (
                monthly_data.groupby("月份", as_index=False)["金額"]
                .sum()
                .sort_values("月份")
            )

            fig2 = px.bar(
                monthly_total,
                x="月份",
                y="金額",
                text_auto=",.0f",
                title="每月總消費金額",
                labels={
                    "月份": "月份",
                    "金額": "消費金額（NT$）"
                }
            )

            # 強制 X 軸使用類別軸，確保月份顯示為
            # 2026-11、2026-12，而不是時間刻度
            fig2.update_layout(
                xaxis=dict(
                    type="category",
                    title="月份",
                    categoryorder="array",
                    categoryarray=monthly_total["月份"].tolist()
                ),
                yaxis_title="消費金額（NT$）",
                showlegend=False
            )

            fig2.update_traces(
                textposition="outside"
            )

            st.plotly_chart(
                fig2,
                width="stretch"
            )

        else:
            st.info("目前沒有有效日期的消費資料，無法產生每月分析圖表。")

        st.divider()

# ==============================
# 8-4. CSV 消費紀錄下載
# ==============================

st.subheader("下載消費紀錄")

# 使用 UTF-8 BOM，確保 Excel 中文正常顯示
csv_data = df.to_csv(
    index=False
).encode("utf-8-sig")

st.download_button(
    label="📥 下載 CSV 消費紀錄",
    data=csv_data,
    file_name="我的消費紀錄.csv",
    mime="text/csv",
    width="stretch"
)


# =========================================================
# 9. 網頁底部
# =========================================================

st.divider()

st.caption(
    "個人消費紀錄與分析系統 | "
    "使用 Python、Streamlit、Pandas 與 Plotly 開發"
)
