import os
import joblib
import numpy as np
import pandas as pd
import streamlit as st

# ==============================================================================
# 1. CẤU HÌNH TRANG & HẰNG SỐ ĐẦU VÀO
# ==============================================================================
st.set_page_config(
    page_title="Dự báo độ trễ giao hàng - Olist",
    page_icon="📦",
    layout="wide"
)

MODEL_PATH = os.path.join("models", "rf_final_model.joblib")

# Đúng 8 cột đầu vào và thứ tự đã dùng khi huấn luyện Pipeline
FEATURE_COLS = [
    "estimated_days", "purchase_month", "purchase_weekday", "purchase_hour",
    "customer_state", "item_count", "freight_value", "total_price"
]

NUM_COLS_TREE = [
    "estimated_days", "purchase_month", "purchase_weekday",
    "purchase_hour", "item_count", "freight_value", "total_price"
]

# Danh sách đúng 27 bang Brazil trong bộ dữ liệu Olist
BRAZIL_STATES = [
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO",
    "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR",
    "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO"
]

# Ánh xạ thứ trong tuần (khớp với pandas .dt.dayofweek: 0 = Thứ 2 ... 6 = Chủ nhật)
WEEKDAY_MAP = {
    "Thứ 2": 0, "Thứ 3": 1, "Thứ 4": 2, "Thứ 5": 3,
    "Thứ 6": 4, "Thứ 7": 5, "Chủ nhật": 6
}

# Các tháng cao điểm và bang rủi ro cao rút ra từ phân tích EDA & Giai đoạn 8
PEAK_MONTHS = {2, 3, 11, 12}
HIGH_RISK_STATES = {"RJ", "AL", "MA", "SE", "BA", "CE", "PA", "PI", "RN", "ES"}

# ==============================================================================
# 2. TẢI MÔ HÌNH (DÙNG CACHE ĐỂ KHÔNG TẢI LẠI MỖI LẦN TƯƠNG TÁC)
# ==============================================================================
@st.cache_resource
def load_model(path: str):
    if not os.path.exists(path):
        return None
    return joblib.load(path)

def classify_risk(pred_delay: float):
    """Phân loại mức rủi ro dựa trên dự báo delay_days và Test MAE (4.90 ngày)."""
    if pred_delay > 0:
        return "Nguy cơ giao trễ", "error"
    elif pred_delay >= -5.0:
        return "Cận hạn - Cần theo dõi", "warning"
    else:
        return "An toàn - Dự kiến giao sớm", "success"

model = load_model(MODEL_PATH)

# ==============================================================================
# 3. TIÊU ĐỀ & THANH BÊN (SIDEBAR)
# ==============================================================================
st.title("📦 Hệ thống Dự báo Độ trễ Giao hàng")
st.caption(
    "Đồ án Khoa học dữ liệu | Mô hình: Random Forest Regressor (Kịch bản A) | "
    "Dữ liệu: Brazilian E-Commerce (Olist, n = 96,470 đơn hàng)"
)

with st.sidebar:
    st.header("ℹ️ Thông tin nhanh")
    st.markdown(
        """
        **Quy ước biến mục tiêu (`delay_days`):**
        - **Số âm (< 0):** Giao **sớm** hơn ngày dự kiến.
        - **Bằng 0:** Giao **đúng** ngày dự kiến.
        - **Số dương (> 0):** Giao **trễ** so với dự kiến.

        **Hiệu năng kiểm thử (`n = 19,294`):**
        - **Test MAE:** `4.904 ngày`
        - **Test RMSE:** `7.728 ngày`
        - **Test R²:** `0.3920`
        - **Sai số trong ±5 ngày:** `66.45%` đơn
        """
    )
    st.info(
        "Mô hình sử dụng 8 đặc trưng tại thời điểm đặt hàng nên phù hợp "
        "để cảnh báo sớm xu hướng giao nhận; không dự báo được sự cố bất khả kháng phát sinh sau khi đặt."
    )

if model is None:
    st.error(
        f"Không tìm thấy file mô hình tại `{MODEL_PATH}`. "
        "Hãy copy file `rf_final_model.joblib` đã lưu ở Giai đoạn 8 vào thư mục `models/`."
    )
    st.stop()

# ==============================================================================
# 4. GIAO DIỆN 3 TAB CHÍNH
# ==============================================================================
tab1, tab2, tab3 = st.tabs([
    "🔮 Dự báo 1 đơn hàng",
    "📂 Dự báo hàng loạt (CSV)",
    "📊 Hiệu năng & Giải thích mô hình"
])

# ------------------------------------------------------------------------------
# TAB 1: DỰ BÁO 1 ĐƠN HÀNG
# ------------------------------------------------------------------------------
with tab1:
    st.subheader("Nhập thông tin đơn hàng tại thời điểm đặt mua")

    # Sử dụng st.form để app chỉ chạy dự báo khi người dùng bấm nút submit
    with st.form("single_order_form"):
        col1, col2, col3 = st.columns(3)

        with col1:
            estimated_days = st.number_input(
                "Số ngày giao dự kiến (estimated_days)",
                min_value=3, max_value=120, value=22, step=1,
                help="Khoảng cách từ ngày đặt hàng đến ngày sàn cam kết giao."
            )
            customer_state = st.selectbox(
                "Bang nhận hàng (customer_state)",
                options=BRAZIL_STATES,
                index=BRAZIL_STATES.index("SP")
            )
            item_count = st.number_input(
                "Số lượng sản phẩm trong đơn (item_count)",
                min_value=1, max_value=25, value=1, step=1
            )

        with col2:
            purchase_month = st.selectbox(
                "Tháng đặt hàng (purchase_month)",
                options=list(range(1, 13)),
                index=7  # Mặc định Tháng 8
            )
            weekday_label = st.selectbox(
                "Thứ trong tuần (purchase_weekday)",
                options=list(WEEKDAY_MAP.keys()),
                index=2  # Mặc định Thứ 4
            )
            purchase_hour = st.slider(
                "Giờ đặt hàng (purchase_hour)",
                min_value=0, max_value=23, value=14
            )

        with col3:
            freight_value = st.number_input(
                "Tổng phí vận chuyển - BRL (freight_value)",
                min_value=0.0, max_value=2000.0, value=15.0, step=1.0, format="%.2f"
            )
            total_price = st.number_input(
                "Tổng tiền hàng - BRL (total_price)",
                min_value=1.0, max_value=15000.0, value=90.0, step=5.0, format="%.2f"
            )

        submitted = st.form_submit_button("🚀 Dự báo độ trễ giao hàng", type="primary")

    if submitted:
        # Tạo DataFrame 1 dòng khớp đúng tên 8 cột đầu vào
        input_df = pd.DataFrame([{
            "estimated_days": int(estimated_days),
            "purchase_month": int(purchase_month),
            "purchase_weekday": WEEKDAY_MAP[weekday_label],
            "purchase_hour": int(purchase_hour),
            "customer_state": customer_state,
            "item_count": int(item_count),
            "freight_value": float(freight_value),
            "total_price": float(total_price)
        }])

        # Pipeline tự động OneHotEncode bang và đưa vào Random Forest
        pred_delay = float(model.predict(input_df)[0])
        est_actual_days = max(1.0, estimated_days + pred_delay)
        risk_label, risk_level = classify_risk(pred_delay)

        st.divider()
        st.subheader("Kết quả dự báo")

        m1, m2, m3 = st.columns(3)
        m1.metric(
            label="Độ lệch dự kiến (delay_days)",
            value=f"{pred_delay:+.2f} ngày",
            delta="Trễ hơn hạn" if pred_delay > 0 else "Sớm hơn hạn",
            delta_color="inverse"
        )
        m2.metric(
            label="Tổng thời gian giao ước tính",
            value=f"{est_actual_days:.1f} ngày",
            delta=f"So với hạn cam kết {estimated_days} ngày",
            delta_color="off"
        )
        m3.metric(
            label="Đánh giá mức rủi ro",
            value=risk_label
        )

        # Hiển thị thông điệp hành động rõ ràng
        if risk_level == "error":
            st.error(
                f"⚠️ **Cảnh báo giao trễ:** Đơn hàng dự kiến giao trễ khoảng **{pred_delay:.1f} ngày** "
                "so với ngày hẹn. Khuyến nghị ưu tiên bàn giao sớm cho đơn vị vận chuyển và chủ động thông báo khách hàng."
            )
        elif risk_level == "warning":
            st.warning(
                f"🟡 **Cận hạn — Cần theo dõi:** Mô hình dự báo độ lệch **{pred_delay:+.1f} ngày**. "
                "Tuy vẫn trong hạn dự kiến, nhưng do sai số trung bình (MAE) của mô hình là **±4.90 ngày**, "
                "đơn hàng này vẫn có rủi ro trượt sang giao trễ nếu khâu vận chuyển chậm."
            )
        else:
            st.success(
                f"✅ **Rủi ro thấp:** Đơn hàng dự kiến giao sớm hơn khoảng **{abs(pred_delay):.1f} ngày** "
                "so với thời hạn cam kết."
            )

        # Lưu ý ngữ cảnh vận hành rút ra trực tiếp từ Giai đoạn 8
        notes = []
        if purchase_month in PEAK_MONTHS:
            notes.append(
                f"Tháng **{purchase_month}** thuộc nhóm cao điểm có sai số và tỷ lệ trễ cao hơn trung bình "
                "(dữ liệu lịch sử ghi nhận tỷ lệ trễ tăng mạnh vào Tháng 2–3 và Tháng 11–12)."
            )
        if customer_state in HIGH_RISK_STATES:
            notes.append(
                f"Bang **{customer_state}** thuộc nhóm khu vực có tỷ lệ giao trễ thực tế cao (>10%), "
                "cần theo dõi sát tiến độ trung chuyển."
            )
        if estimated_days > 36:
            notes.append(
                "Đơn có thời gian cam kết dài (**> 36 ngày**) thường có độ bất định lớn hơn "
                "(MAE lịch sử nhóm này là 7.23 ngày)."
            )
        if notes:
            st.markdown("**Lưu ý vận hành theo dữ liệu lịch sử:**")
            for n in notes:
                st.markdown(f"- {n}")

# ------------------------------------------------------------------------------
# TAB 2: DỰ BÁO HÀNG LOẠT TỪ FILE CSV
# ------------------------------------------------------------------------------
with tab2:
    st.subheader("Dự báo cùng lúc nhiều đơn hàng từ file CSV")
    st.markdown(
        "File CSV tải lên cần chứa đầy đủ **8 cột bắt buộc**: "
        "`estimated_days`, `purchase_month`, `purchase_weekday`, `purchase_hour`, "
        "`customer_state`, `item_count`, `freight_value`, `total_price`."
    )

    # Tạo sẵn 3 đơn mẫu để người dùng tải về test nhanh
    sample_df = pd.DataFrame([
        {"estimated_days": 22, "purchase_month": 8,  "purchase_weekday": 2, "purchase_hour": 14, "customer_state": "SP", "item_count": 1, "freight_value": 15.0, "total_price": 90.0},
        {"estimated_days": 14, "purchase_month": 11, "purchase_weekday": 4, "purchase_hour": 16, "customer_state": "RJ", "item_count": 2, "freight_value": 35.0, "total_price": 180.0},
        {"estimated_days": 15, "purchase_month": 3,  "purchase_weekday": 1, "purchase_hour": 18, "customer_state": "RJ", "item_count": 1, "freight_value": 40.0, "total_price": 200.0},
    ])

    st.download_button(
        label="⬇️ Tải file CSV mẫu (3 đơn hàng kiểm thử)",
        data=sample_df.to_csv(index=False).encode("utf-8-sig"),
        file_name="sample_orders_input.csv",
        mime="text/csv"
    )

    uploaded_file = st.file_uploader("Chọn file CSV đơn hàng cần dự báo", type=["csv"])

    if uploaded_file is not None:
        batch_df = pd.read_csv(uploaded_file)
        missing_cols = [c for c in FEATURE_COLS if c not in batch_df.columns]

        if missing_cols:
            st.error(f"File CSV bị thiếu các cột bắt buộc: `{missing_cols}`")
        else:
            preds = model.predict(batch_df[FEATURE_COLS])
            result_df = batch_df.copy()
            result_df["pred_delay_days"] = np.round(preds, 2)
            result_df["est_actual_days"] = np.round(np.maximum(1.0, result_df["estimated_days"] + preds), 1)
            result_df["risk_level"] = [classify_risk(p)[0] for p in preds]

            # Thống kê nhanh kết quả lô đơn
            c1, c2, c3 = st.columns(3)
            c1.metric("Tổng số đơn đã dự báo", len(result_df))
            c2.metric("Đơn cảnh báo trễ (> 0 ngày)", int((result_df["pred_delay_days"] > 0).sum()))
            c3.metric("Đơn cận hạn (-5 đến 0 ngày)", int(((result_df["pred_delay_days"] >= -5) & (result_df["pred_delay_days"] <= 0)).sum()))

            st.dataframe(result_df, use_container_width=True)

            st.download_button(
                label="💾 Tải xuống bảng kết quả dự báo (.csv)",
                data=result_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="delivery_delay_predictions.csv",
                mime="text/csv"
            )

# ------------------------------------------------------------------------------
# TAB 3: TỔNG QUAN HIỆU NĂNG & GIẢI THÍCH MÔ HÌNH
# ------------------------------------------------------------------------------
with tab3:
    st.subheader("1. Bảng so sánh 3 thuật toán trên tập kiểm thử chung (Kịch bản A, n = 19,294)")
    # Số liệu khớp 100% với kết quả thực nghiệm Giai đoạn 7
    comparison_df = pd.DataFrame([
        {"Thuật toán": "Linear Regression (Baseline)", "Test MAE (ngày)": 5.090, "Test RMSE (ngày)": 7.886, "Test R²": 0.3669, "Trạng thái": "Mô hình cơ sở"},
        {"Thuật toán": "Decision Tree (max_depth=10, min_samples_leaf=50)", "Test MAE (ngày)": 5.081, "Test RMSE (ngày)": 7.938, "Test R²": 0.3585, "Trạng thái": "Đã tinh chỉnh"},
        {"Thuật toán": "Random Forest (max_depth=14, min_samples_leaf=15)", "Test MAE (ngày)": 4.904, "Test RMSE (ngày)": 7.728, "Test R²": 0.3920, "Trạng thái": "✅ Mô hình được chọn"},
    ])
    st.dataframe(comparison_df, use_container_width=True, hide_index=True)

    st.subheader("2. Độ quan trọng đặc trưng (trích xuất trực tiếp từ mô hình đang chạy)")
    rf_names = model.named_steps["prep"].get_feature_names_out()
    rf_imp = pd.Series(model.named_steps["model"].feature_importances_, index=rf_names)

    agg_imp = {col: rf_imp[f"num__{col}"] for col in NUM_COLS_TREE}
    agg_imp["customer_state (27 bang)"] = rf_imp[rf_imp.index.str.startswith("cat__customer_state_")].sum()

    imp_df = pd.DataFrame({
        "Đặc trưng": list(agg_imp.keys()),
        "Độ quan trọng (%)": [round(v * 100, 2) for v in agg_imp.values()]
    }).sort_values("Độ quan trọng (%)", ascending=False)

    col_chart, col_tbl = st.columns([2, 1])
    with col_chart:
        st.bar_chart(imp_df.set_index("Đặc trưng"))
    with col_tbl:
        st.dataframe(imp_df, use_container_width=True, hide_index=True)