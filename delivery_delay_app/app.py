import io
import os

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st

# ==============================================================================
# 1. CẤU HÌNH TRANG & HẰNG SỐ
# ==============================================================================
st.set_page_config(
    page_title="Dự báo độ trễ giao hàng - Olist",
    page_icon="📦",
    layout="wide",
)

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(APP_DIR)

# Tìm model theo đường dẫn tuyệt đối -> chạy được từ bất kỳ thư mục nào
MODEL_CANDIDATES = [
    os.path.join(APP_DIR, "models", "rf_final_model.joblib"),
    os.path.join(PROJECT_DIR, "models", "rf_final_model.joblib"),
]
FIGURES_DIR = os.path.join(PROJECT_DIR, "figures")

FEATURE_COLS = [
    "estimated_days", "purchase_month", "purchase_weekday", "purchase_hour",
    "customer_state", "item_count", "freight_value", "total_price",
]
NUM_COLS_TREE = [
    "estimated_days", "purchase_month", "purchase_weekday",
    "purchase_hour", "item_count", "freight_value", "total_price",
]

BRAZIL_STATES = [
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO",
    "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR",
    "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
]
STATE_NAMES = {
    "AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá", "BA": "Bahia",
    "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás",
    "MA": "Maranhão", "MG": "Minas Gerais", "MS": "Mato Grosso do Sul",
    "MT": "Mato Grosso", "PA": "Pará", "PB": "Paraíba", "PE": "Pernambuco",
    "PI": "Piauí", "PR": "Paraná", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RO": "Rondônia", "RR": "Roraima", "RS": "Rio Grande do Sul",
    "SC": "Santa Catarina", "SE": "Sergipe", "SP": "São Paulo", "TO": "Tocantins",
}

# pandas .dt.dayofweek: 0 = Thứ 2 ... 6 = Chủ nhật
WEEKDAY_LABELS = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]

PEAK_MONTHS = {2, 3, 11, 12}
HIGH_RISK_STATES = {"RJ", "AL", "MA", "SE", "BA", "CE", "PA", "PI", "RN", "ES"}

TEST_MAE = 4.904
WARN_THRESHOLD = -5.0  # delay trong [-5, 0] => cận hạn

# Mô tả các mức rủi ro: nhãn, màu, emoji
RISK_LEVELS = {
    "late":  {"label": "Nguy cơ giao trễ",        "emoji": "🔴", "color": "#e5484d"},
    "watch": {"label": "Cận hạn - Cần theo dõi",  "emoji": "🟡", "color": "#f5a524"},
    "safe":  {"label": "An toàn - Dự kiến sớm",   "emoji": "🟢", "color": "#30a46c"},
}
RISK_ORDER = ["late", "watch", "safe"]

# ==============================================================================
# 2. CSS TÙY CHỈNH
# ==============================================================================
st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem; padding-bottom: 2rem;}
    .hero {
        padding: 1.2rem 1.5rem; border-radius: 14px; margin-bottom: 1rem;
        background: linear-gradient(120deg, rgba(56,132,255,.16), rgba(48,164,108,.12));
        border: 1px solid rgba(128,128,128,.18);
    }
    .hero h1 {margin: 0; font-size: 1.9rem;}
    .hero p {margin: .35rem 0 0 0; opacity: .8;}
    .risk-card {
        padding: 1.1rem 1.3rem; border-radius: 12px; height: 100%;
        border: 1px solid rgba(128,128,128,.2); border-left: 6px solid var(--c);
        background: color-mix(in srgb, var(--c) 10%, transparent);
    }
    .risk-card .t {font-size: .85rem; opacity: .75; margin-bottom: .2rem;}
    .risk-card .v {font-size: 1.45rem; font-weight: 700; color: var(--c);}
    .risk-card .s {font-size: .9rem; margin-top: .35rem; opacity: .85;}
    div[data-testid="stMetric"] {
        border: 1px solid rgba(128,128,128,.2); border-radius: 12px;
        padding: .8rem 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# 3. HÀM TIỆN ÍCH
# ==============================================================================
@st.cache_resource(show_spinner="Đang tải mô hình...")
def load_model():
    for path in MODEL_CANDIDATES:
        if os.path.exists(path):
            return joblib.load(path), path
    return None, None


def risk_key(pred_delay: float) -> str:
    if pred_delay > 0:
        return "late"
    if pred_delay >= WARN_THRESHOLD:
        return "watch"
    return "safe"


def risk_text(key: str) -> str:
    r = RISK_LEVELS[key]
    return f"{r['emoji']} {r['label']}"


def predict_with_trees(model, X: pd.DataFrame):
    """Trả về (dự báo trung bình, tỷ lệ cây dự báo trễ, P10, P90) cho từng dòng."""
    prep = model.named_steps["prep"]
    rf = model.named_steps["model"]
    Xt = np.asarray(prep.transform(X[FEATURE_COLS]), dtype=np.float32)
    tree_preds = np.stack([t.predict(Xt) for t in rf.estimators_])  # (n_trees, n_rows)
    mean_pred = tree_preds.mean(axis=0)
    pct_late = (tree_preds > 0).mean(axis=0)
    p10, p90 = np.percentile(tree_preds, [10, 90], axis=0)
    return mean_pred, pct_late, p10, p90


def risk_card(title: str, value: str, sub: str, color: str):
    st.markdown(
        f"""<div class="risk-card" style="--c:{color}">
              <div class="t">{title}</div><div class="v">{value}</div>
              <div class="s">{sub}</div></div>""",
        unsafe_allow_html=True,
    )


def read_uploaded_csv(uploaded) -> pd.DataFrame:
    raw = uploaded.getvalue()
    last_err = None
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(raw), sep=None, engine="python", encoding=enc)
        except Exception as e:  # noqa: BLE001
            last_err = e
    raise ValueError(f"Không đọc được file CSV: {last_err}")


def validate_batch(df: pd.DataFrame):
    """Chuẩn hóa kiểu dữ liệu, tách các dòng hợp lệ / không hợp lệ kèm lý do."""
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    for c in NUM_COLS_TREE:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["customer_state"] = df["customer_state"].astype(str).str.strip().str.upper()

    reasons = pd.Series("", index=df.index)

    def flag(mask, msg):
        nonlocal reasons
        reasons = reasons.where(~mask, reasons + msg + "; ")

    flag(df[NUM_COLS_TREE].isna().any(axis=1), "thiếu/sai kiểu số")
    flag(~df["customer_state"].isin(BRAZIL_STATES), "mã bang không hợp lệ")
    flag(~df["purchase_month"].between(1, 12), "tháng ngoài 1-12")
    flag(~df["purchase_weekday"].between(0, 6), "thứ ngoài 0-6")
    flag(~df["purchase_hour"].between(0, 23), "giờ ngoài 0-23")
    flag(df["estimated_days"] <= 0, "estimated_days <= 0")
    flag(df["item_count"] < 1, "item_count < 1")
    flag((df["freight_value"] < 0) | (df["total_price"] < 0), "giá trị tiền âm")

    bad = reasons != ""
    invalid = df[bad].assign(loi=reasons[bad].str.rstrip("; "))
    return df[~bad], invalid


@st.cache_data(show_spinner="Đang dự báo...")
def run_batch(_model, df: pd.DataFrame) -> pd.DataFrame:
    mean_pred, pct_late, p10, p90 = predict_with_trees(_model, df)
    out = df.copy()
    out["pred_delay_days"] = np.round(mean_pred, 2)
    out["est_actual_days"] = np.round(np.maximum(1.0, out["estimated_days"] + mean_pred), 1)
    out["tree_late_ratio"] = np.round(pct_late, 3)
    out["p10_delay"] = np.round(p10, 2)
    out["p90_delay"] = np.round(p90, 2)
    out["risk_key"] = [risk_key(p) for p in mean_pred]
    out["risk_level"] = out["risk_key"].map(risk_text)
    return out


model, model_path = load_model()

# ==============================================================================
# 4. HEADER & SIDEBAR
# ==============================================================================
st.markdown(
    """
    <div class="hero">
      <h1>📦 Hệ thống Dự báo Độ trễ Giao hàng</h1>
      <p>Đồ án Khoa học dữ liệu · Random Forest Regressor (Kịch bản A) ·
         Dữ liệu Brazilian E-Commerce (Olist, n = 96,470 đơn hàng)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("ℹ️ Thông tin mô hình")
    s1, s2 = st.columns(2)
    s1.metric("Test MAE", "4.90 ngày")
    s2.metric("Test R²", "0.392")
    s1.metric("Test RMSE", "7.73 ngày")
    s2.metric("Trong ±5 ngày", "66.5%")
    st.caption("Đánh giá trên tập kiểm thử n = 19,294 đơn.")

    st.divider()
    st.subheader("📏 Quy ước `delay_days`")
    st.markdown(
        "- **< 0**: giao **sớm** hơn ngày hẹn\n"
        "- **= 0**: giao **đúng** ngày hẹn\n"
        "- **> 0**: giao **trễ** so với ngày hẹn"
    )
    st.subheader("🚦 Ngưỡng rủi ro")
    st.markdown(
        f"- {risk_text('late')}: dự báo > 0 ngày\n"
        f"- {risk_text('watch')}: từ −5 đến 0 ngày\n"
        f"- {risk_text('safe')}: < −5 ngày"
    )
    st.divider()
    st.info(
        "Mô hình chỉ dùng 8 đặc trưng có tại thời điểm đặt hàng → phù hợp cảnh báo sớm; "
        "không lường trước sự cố phát sinh sau khi đặt."
    )

if model is None:
    st.error(
        "Không tìm thấy file mô hình `rf_final_model.joblib`. Đã tìm ở:\n\n"
        + "\n".join(f"- `{p}`" for p in MODEL_CANDIDATES)
    )
    st.stop()

# ==============================================================================
# 5. GIAO DIỆN 3 TAB
# ==============================================================================
tab1, tab2, tab3 = st.tabs([
    "🔮 Dự báo 1 đơn hàng",
    "📂 Dự báo hàng loạt (CSV)",
    "📊 Hiệu năng & Giải thích mô hình",
])

# ------------------------------------------------------------------------------
# TAB 1: DỰ BÁO 1 ĐƠN HÀNG
# ------------------------------------------------------------------------------
with tab1:
    with st.form("single_order_form", border=True):
        st.markdown("##### 📝 Thông tin đơn hàng tại thời điểm đặt mua")
        c1, c2, c3 = st.columns(3, gap="large")

        with c1:
            st.markdown("**🚚 Giao nhận**")
            estimated_days = st.number_input(
                "Số ngày giao cam kết", min_value=1, max_value=120, value=22, step=1,
                help="Khoảng cách từ ngày đặt hàng đến ngày sàn cam kết giao (estimated_days).",
            )
            customer_state = st.selectbox(
                "Bang nhận hàng", options=BRAZIL_STATES,
                index=BRAZIL_STATES.index("SP"),
                format_func=lambda s: f"{s} – {STATE_NAMES[s]}",
            )

        with c2:
            st.markdown("**🗓️ Thời điểm đặt**")
            purchase_month = st.selectbox(
                "Tháng đặt hàng", options=list(range(1, 13)), index=7,
                format_func=lambda m: f"Tháng {m}" + ("  🔥 cao điểm" if m in PEAK_MONTHS else ""),
            )
            purchase_weekday = st.selectbox(
                "Thứ trong tuần", options=list(range(7)), index=2,
                format_func=lambda d: WEEKDAY_LABELS[d],
            )
            purchase_hour = st.slider("Giờ đặt hàng", 0, 23, 14, format="%d h")

        with c3:
            st.markdown("**💰 Giá trị đơn**")
            item_count = st.number_input("Số lượng sản phẩm", min_value=1, max_value=25, value=1, step=1)
            freight_value = st.number_input(
                "Tổng phí vận chuyển (BRL)", min_value=0.0, max_value=2000.0,
                value=15.0, step=1.0, format="%.2f",
            )
            total_price = st.number_input(
                "Tổng tiền hàng (BRL)", min_value=1.0, max_value=15000.0,
                value=90.0, step=5.0, format="%.2f",
            )

        submitted = st.form_submit_button(
            "🚀 Dự báo độ trễ giao hàng", type="primary", width="stretch",
        )

    if submitted:
        st.session_state["single_input"] = {
            "estimated_days": int(estimated_days),
            "purchase_month": int(purchase_month),
            "purchase_weekday": int(purchase_weekday),
            "purchase_hour": int(purchase_hour),
            "customer_state": customer_state,
            "item_count": int(item_count),
            "freight_value": float(freight_value),
            "total_price": float(total_price),
        }

    inp = st.session_state.get("single_input")
    if inp is None:
        st.info("👆 Nhập thông tin đơn hàng và bấm **Dự báo** để xem kết quả.")
    else:
        input_df = pd.DataFrame([inp])[FEATURE_COLS]
        mean_pred, pct_late, p10, p90 = predict_with_trees(model, input_df)
        pred = float(mean_pred[0])
        late_ratio = float(pct_late[0])
        est = inp["estimated_days"]
        est_actual = max(1.0, est + pred)
        rk = risk_key(pred)
        r = RISK_LEVELS[rk]

        st.markdown("#### 📈 Kết quả dự báo")
        k1, k2, k3 = st.columns([1.3, 1, 1])
        with k1:
            if pred > 0:
                sub = f"Dự kiến trễ khoảng <b>{pred:.1f} ngày</b> so với hạn."
            else:
                sub = f"Dự kiến sớm khoảng <b>{abs(pred):.1f} ngày</b> so với hạn."
            risk_card("Đánh giá mức rủi ro", f"{r['emoji']} {r['label']}", sub, r["color"])
        with k2:
            st.metric(
                "Độ lệch dự kiến (delay_days)", f"{pred:+.2f} ngày",
                delta=round(pred, 2), delta_color="inverse",
                help=f"Âm = sớm hơn hạn, dương = trễ hơn hạn. Sai số trung bình (MAE) ≈ ±{TEST_MAE:.1f} ngày.",
            )
        with k3:
            st.metric(
                "Thời gian giao ước tính", f"{est_actual:.1f} ngày",
                delta=f"Hạn cam kết: {est} ngày", delta_color="off", delta_arrow="off",
            )

        g1, g2 = st.columns([1, 1], gap="large")
        with g1:
            st.markdown("**⏱️ So sánh hạn cam kết và ước tính**")
            timeline = pd.DataFrame({
                "Mốc": ["Hạn cam kết", "Ước tính (mô hình)"],
                "Số ngày": [est, round(est_actual, 1)],
            })
            bars = alt.Chart(timeline).mark_bar(cornerRadiusEnd=6, height=28).encode(
                x=alt.X("Số ngày:Q", title="Số ngày kể từ lúc đặt"),
                y=alt.Y("Mốc:N", title=None, sort=None),
                color=alt.Color(
                    "Mốc:N", legend=None,
                    scale=alt.Scale(domain=timeline["Mốc"].tolist(), range=["#8b8d98", r["color"]]),
                ),
                tooltip=["Mốc", "Số ngày"],
            )
            labels = bars.mark_text(align="left", dx=4).encode(text="Số ngày:Q", color=alt.value("#888"))
            st.altair_chart((bars + labels).properties(height=130), width="stretch")
        with g2:
            st.markdown("**🌲 Mức đồng thuận giữa các cây**")
            st.progress(
                late_ratio,
                text=f"{late_ratio:.0%} số cây trong Random Forest dự báo đơn này **giao trễ**",
            )
            st.caption(
                f"Khoảng dự báo của các cây (P10–P90): **{p10[0]:+.1f} → {p90[0]:+.1f} ngày**. "
                "Đây là chỉ báo mức đồng thuận của mô hình, không phải xác suất đã hiệu chỉnh; "
                f"sai số thực tế trung bình vẫn khoảng ±{TEST_MAE:.1f} ngày."
            )

        # Khuyến nghị hành động
        if rk == "late":
            st.error(
                "⚠️ **Khuyến nghị:** ưu tiên bàn giao sớm cho đơn vị vận chuyển, "
                "chủ động thông báo khách hàng hoặc cân nhắc nới ngày cam kết."
            )
        elif rk == "watch":
            st.warning(
                f"🟡 **Khuyến nghị:** vẫn trong hạn, nhưng với MAE ≈ ±{TEST_MAE:.1f} ngày đơn này có thể "
                "trượt sang giao trễ nếu khâu vận chuyển chậm — nên theo dõi tiến độ."
            )
        else:
            st.success("✅ **Rủi ro thấp:** đơn hàng nhiều khả năng giao trước hạn cam kết.")

        notes = []
        if inp["purchase_month"] in PEAK_MONTHS:
            notes.append(
                f"Tháng **{inp['purchase_month']}** thuộc nhóm cao điểm (Tháng 2–3, 11–12) "
                "với tỷ lệ trễ và sai số cao hơn trung bình."
            )
        if inp["customer_state"] in HIGH_RISK_STATES:
            notes.append(
                f"Bang **{inp['customer_state']}** thuộc nhóm có tỷ lệ giao trễ thực tế cao (>10%)."
            )
        if est > 36:
            notes.append("Thời gian cam kết dài (**> 36 ngày**) có độ bất định lớn hơn (MAE nhóm này ≈ 7.23 ngày).")
        if notes:
            with st.container(border=True):
                st.markdown("**📌 Lưu ý vận hành theo dữ liệu lịch sử**")
                for n in notes:
                    st.markdown(f"- {n}")

        # Phân tích độ nhạy (what-if)
        with st.expander("🔍 Phân tích độ nhạy: nếu thay đổi tháng đặt hàng hoặc bang nhận hàng?"):
            st.caption("Giữ nguyên các thông tin khác của đơn, chỉ thay đổi một yếu tố để xem dự báo thay đổi thế nào.")
            w1, w2 = st.columns(2, gap="large")

            months_df = pd.DataFrame([{**inp, "purchase_month": m} for m in range(1, 13)])[FEATURE_COLS]
            months_df["pred"] = model.predict(months_df)
            months_df["Hiện tại"] = months_df["purchase_month"] == inp["purchase_month"]
            states_df = pd.DataFrame([{**inp, "customer_state": s} for s in BRAZIL_STATES])[FEATURE_COLS]
            states_df["pred"] = model.predict(states_df)
            states_df["Hiện tại"] = states_df["customer_state"] == inp["customer_state"]

            def sens_chart(df, x_field, x_title, sort):
                base = alt.Chart(df)
                bars_ = base.mark_bar().encode(
                    x=alt.X(f"{x_field}:O", title=x_title, sort=sort),
                    y=alt.Y("pred:Q", title="delay_days dự báo"),
                    color=alt.condition("datum.pred > 0", alt.value("#e5484d"), alt.value("#3884ff")),
                    opacity=alt.condition("datum['Hiện tại']", alt.value(1.0), alt.value(0.45)),
                    tooltip=[x_field, alt.Tooltip("pred:Q", format="+.2f", title="delay_days")],
                )
                zero = base.mark_rule(color="#888", strokeDash=[4, 4]).encode(y=alt.datum(0))
                return (bars_ + zero).properties(height=260)

            with w1:
                st.markdown("**Theo tháng đặt hàng**")
                st.altair_chart(sens_chart(months_df, "purchase_month", "Tháng", None), width="stretch")
            with w2:
                st.markdown("**Theo bang nhận hàng** (sắp xếp theo mức trễ)")
                st.altair_chart(sens_chart(states_df, "customer_state", "Bang", "-y"), width="stretch")

# ------------------------------------------------------------------------------
# TAB 2: DỰ BÁO HÀNG LOẠT
# ------------------------------------------------------------------------------
with tab2:
    left, right = st.columns([2, 1], gap="large")
    with left:
        st.markdown("##### 📂 Dự báo cùng lúc nhiều đơn hàng từ file CSV")
        st.markdown(
            "File cần đủ **8 cột**: `estimated_days`, `purchase_month`, `purchase_weekday` (0 = Thứ 2 … 6 = CN), "
            "`purchase_hour`, `customer_state`, `item_count`, `freight_value`, `total_price`. "
            "Các cột khác (vd. `order_id`) sẽ được giữ nguyên trong kết quả."
        )
    with right:
        sample_df = pd.DataFrame([
            {"order_id": "DEMO-001", "estimated_days": 22, "purchase_month": 8,  "purchase_weekday": 2, "purchase_hour": 14, "customer_state": "SP", "item_count": 1, "freight_value": 15.0, "total_price": 90.0},
            {"order_id": "DEMO-002", "estimated_days": 14, "purchase_month": 11, "purchase_weekday": 4, "purchase_hour": 16, "customer_state": "RJ", "item_count": 2, "freight_value": 35.0, "total_price": 180.0},
            {"order_id": "DEMO-003", "estimated_days": 15, "purchase_month": 3,  "purchase_weekday": 1, "purchase_hour": 18, "customer_state": "RJ", "item_count": 1, "freight_value": 40.0, "total_price": 200.0},
            {"order_id": "DEMO-004", "estimated_days": 30, "purchase_month": 6,  "purchase_weekday": 0, "purchase_hour": 10, "customer_state": "MG", "item_count": 1, "freight_value": 20.0, "total_price": 120.0},
            {"order_id": "DEMO-005", "estimated_days": 12, "purchase_month": 2,  "purchase_weekday": 5, "purchase_hour": 21, "customer_state": "BA", "item_count": 3, "freight_value": 55.0, "total_price": 310.0},
        ])
        st.download_button(
            "⬇️ Tải file CSV mẫu", data=sample_df.to_csv(index=False).encode("utf-8-sig"),
            file_name="sample_orders_input.csv", mime="text/csv", width="stretch",
        )
        use_sample = st.toggle("Dùng thử dữ liệu mẫu", value=False)

    uploaded_file = st.file_uploader("Chọn file CSV đơn hàng cần dự báo", type=["csv"])

    batch_df = None
    if uploaded_file is not None:
        try:
            batch_df = read_uploaded_csv(uploaded_file)
        except ValueError as e:
            st.error(str(e))
    elif use_sample:
        batch_df = sample_df

    if batch_df is not None:
        batch_df.columns = [str(c).strip() for c in batch_df.columns]
        missing_cols = [c for c in FEATURE_COLS if c not in batch_df.columns]
        if missing_cols:
            st.error("File CSV bị thiếu các cột bắt buộc: " + ", ".join(f"`{c}`" for c in missing_cols))
        elif batch_df.empty:
            st.warning("File CSV không có dòng dữ liệu nào.")
        else:
            valid_df, invalid_df = validate_batch(batch_df)
            if not invalid_df.empty:
                st.warning(f"⚠️ Bỏ qua **{len(invalid_df)}** dòng không hợp lệ (xem chi tiết bên dưới).")
                with st.expander(f"Chi tiết {len(invalid_df)} dòng lỗi"):
                    st.dataframe(invalid_df, hide_index=False)

            if valid_df.empty:
                st.error("Không có dòng hợp lệ nào để dự báo.")
            else:
                result_df = run_batch(model, valid_df.reset_index(drop=True))
                n = len(result_df)
                counts = result_df["risk_key"].value_counts()

                st.markdown("#### 📊 Tổng quan lô đơn")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Tổng số đơn", f"{n:,}")
                m2.metric(f"{RISK_LEVELS['late']['emoji']} Nguy cơ trễ", f"{counts.get('late', 0):,}",
                          delta=f"{counts.get('late', 0) / n:.1%}", delta_color="off", delta_arrow="off")
                m3.metric(f"{RISK_LEVELS['watch']['emoji']} Cận hạn", f"{counts.get('watch', 0):,}",
                          delta=f"{counts.get('watch', 0) / n:.1%}", delta_color="off", delta_arrow="off")
                m4.metric(f"{RISK_LEVELS['safe']['emoji']} An toàn", f"{counts.get('safe', 0):,}",
                          delta=f"{counts.get('safe', 0) / n:.1%}", delta_color="off", delta_arrow="off")

                risk_scale = alt.Scale(
                    domain=[RISK_LEVELS[k]["label"] for k in RISK_ORDER],
                    range=[RISK_LEVELS[k]["color"] for k in RISK_ORDER],
                )
                chart_df = result_df.assign(risk_label=result_df["risk_key"].map(lambda k: RISK_LEVELS[k]["label"]))

                ch1, ch2 = st.columns(2, gap="large")
                with ch1:
                    st.markdown("**Phân bố độ lệch dự báo**")
                    hist = alt.Chart(chart_df).mark_bar().encode(
                        x=alt.X("pred_delay_days:Q", bin=alt.Bin(maxbins=40), title="delay_days dự báo"),
                        y=alt.Y("count():Q", title="Số đơn"),
                        color=alt.Color("risk_label:N", scale=risk_scale, title="Mức rủi ro",
                                        legend=alt.Legend(orient="bottom")),
                        tooltip=[alt.Tooltip("count():Q", title="Số đơn")],
                    )
                    rules = alt.Chart(pd.DataFrame({"x": [WARN_THRESHOLD, 0]})).mark_rule(
                        strokeDash=[4, 4], color="#888").encode(x="x:Q")
                    st.altair_chart((hist + rules).properties(height=280), width="stretch")
                with ch2:
                    st.markdown("**Số đơn theo bang & mức rủi ro** (top 15 bang)")
                    top_states = result_df["customer_state"].value_counts().head(15).index
                    by_state = chart_df[chart_df["customer_state"].isin(top_states)]
                    stacked = alt.Chart(by_state).mark_bar().encode(
                        y=alt.Y("customer_state:N", title=None, sort="-x"),
                        x=alt.X("count():Q", title="Số đơn"),
                        color=alt.Color("risk_label:N", scale=risk_scale, title="Mức rủi ro",
                                        legend=alt.Legend(orient="bottom")),
                        tooltip=["customer_state", "risk_label", alt.Tooltip("count():Q", title="Số đơn")],
                    )
                    st.altair_chart(stacked.properties(height=280), width="stretch")

                st.markdown("#### 📋 Bảng kết quả chi tiết")
                f1, f2 = st.columns([2, 1])
                with f1:
                    sel = st.multiselect(
                        "Lọc theo mức rủi ro", options=RISK_ORDER, default=RISK_ORDER,
                        format_func=risk_text,
                    )
                with f2:
                    sort_late = st.toggle("Sắp xếp đơn rủi ro cao lên đầu", value=True)

                view = result_df[result_df["risk_key"].isin(sel)]
                if sort_late:
                    view = view.sort_values("pred_delay_days", ascending=False)

                extra_cols = [c for c in view.columns if c not in FEATURE_COLS and c not in {
                    "pred_delay_days", "est_actual_days", "tree_late_ratio", "p10_delay",
                    "p90_delay", "risk_key", "risk_level"}]
                display_cols = extra_cols + ["risk_level", "pred_delay_days", "tree_late_ratio",
                                             "est_actual_days"] + FEATURE_COLS
                st.dataframe(
                    view[display_cols],
                    hide_index=True,
                    height=min(420, 38 + 35 * max(len(view), 1)),
                    column_config={
                        "risk_level": st.column_config.TextColumn("Mức rủi ro"),
                        "pred_delay_days": st.column_config.NumberColumn("Độ lệch dự báo", format="%+.2f ngày"),
                        "tree_late_ratio": st.column_config.ProgressColumn(
                            "Tỷ lệ cây báo trễ", min_value=0.0, max_value=1.0, format="percent",
                            help="Tỷ lệ cây trong Random Forest dự báo đơn này giao trễ."),
                        "est_actual_days": st.column_config.NumberColumn("Ước tính giao", format="%.1f ngày"),
                        "estimated_days": st.column_config.NumberColumn("Hạn cam kết", format="%d ngày"),
                        "purchase_month": st.column_config.NumberColumn("Tháng"),
                        "purchase_weekday": st.column_config.NumberColumn("Thứ (0=T2)"),
                        "purchase_hour": st.column_config.NumberColumn("Giờ"),
                        "customer_state": st.column_config.TextColumn("Bang"),
                        "item_count": st.column_config.NumberColumn("Số SP"),
                        "freight_value": st.column_config.NumberColumn("Phí ship", format="R$ %.2f"),
                        "total_price": st.column_config.NumberColumn("Tiền hàng", format="R$ %.2f"),
                    },
                )

                export_df = result_df.drop(columns=["risk_key"])
                d1, d2 = st.columns(2)
                d1.download_button(
                    "💾 Tải toàn bộ kết quả (.csv)",
                    data=export_df.to_csv(index=False).encode("utf-8-sig"),
                    file_name="delivery_delay_predictions.csv", mime="text/csv",
                    type="primary", width="stretch",
                )
                d2.download_button(
                    "🚨 Chỉ tải các đơn nguy cơ trễ (.csv)",
                    data=export_df[result_df["risk_key"] == "late"].to_csv(index=False).encode("utf-8-sig"),
                    file_name="delivery_delay_high_risk.csv", mime="text/csv",
                    width="stretch", disabled=counts.get("late", 0) == 0,
                )

# ------------------------------------------------------------------------------
# TAB 3: HIỆU NĂNG & GIẢI THÍCH MÔ HÌNH
# ------------------------------------------------------------------------------
with tab3:
    st.markdown("##### 1. So sánh 3 thuật toán trên tập kiểm thử chung (Kịch bản A, n = 19,294)")
    comparison_df = pd.DataFrame([
        {"Thuật toán": "Linear Regression (Baseline)", "MAE": 5.090, "RMSE": 7.886, "R²": 0.3669, "Ghi chú": "Mô hình cơ sở"},
        {"Thuật toán": "Decision Tree (max_depth=10, min_samples_leaf=50)", "MAE": 5.081, "RMSE": 7.938, "R²": 0.3585, "Ghi chú": "Đã tinh chỉnh"},
        {"Thuật toán": "Random Forest (max_depth=14, min_samples_leaf=15)", "MAE": 4.904, "RMSE": 7.728, "R²": 0.3920, "Ghi chú": "✅ Mô hình được chọn"},
    ])
    t1, t2 = st.columns([3, 2], gap="large")
    with t1:
        st.dataframe(
            comparison_df.style.highlight_min(subset=["MAE", "RMSE"], color="rgba(48,164,108,.3)")
                               .highlight_max(subset=["R²"], color="rgba(48,164,108,.3)")
                               .format({"MAE": "{:.3f}", "RMSE": "{:.3f}", "R²": "{:.4f}"}),
            hide_index=True,
            column_config={
                "MAE": st.column_config.NumberColumn("Test MAE (ngày)"),
                "RMSE": st.column_config.NumberColumn("Test RMSE (ngày)"),
                "R²": st.column_config.NumberColumn("Test R²"),
            },
        )
        st.caption("Ô được tô xanh = giá trị tốt nhất của từng chỉ số.")
    with t2:
        cmp_long = comparison_df.assign(Model=["Linear", "Decision Tree", "Random Forest"])
        mae_chart = alt.Chart(cmp_long).mark_bar(cornerRadiusEnd=4).encode(
            y=alt.Y("Model:N", title=None, sort=None),
            x=alt.X("MAE:Q", title="Test MAE (ngày) — thấp hơn là tốt hơn", scale=alt.Scale(zero=False, domain=[4.7, 5.2])),
            color=alt.condition("datum.Model == 'Random Forest'", alt.value("#30a46c"), alt.value("#8b8d98")),
            tooltip=["Thuật toán", alt.Tooltip("MAE:Q", format=".3f")],
        )
        st.altair_chart(mae_chart.properties(height=160), width="stretch")

    st.markdown("##### 2. Độ quan trọng đặc trưng (trích xuất trực tiếp từ mô hình đang chạy)")
    rf_names = model.named_steps["prep"].get_feature_names_out()
    rf_imp = pd.Series(model.named_steps["model"].feature_importances_, index=rf_names)
    agg_imp = {col: rf_imp[f"num__{col}"] for col in NUM_COLS_TREE}
    agg_imp["customer_state (27 bang)"] = rf_imp[rf_imp.index.str.startswith("cat__customer_state_")].sum()
    imp_df = pd.DataFrame({
        "Đặc trưng": list(agg_imp.keys()),
        "Độ quan trọng (%)": [round(v * 100, 2) for v in agg_imp.values()],
    }).sort_values("Độ quan trọng (%)", ascending=False)

    i1, i2 = st.columns([2, 1], gap="large")
    with i1:
        imp_bars = alt.Chart(imp_df).mark_bar(cornerRadiusEnd=4, color="#3884ff").encode(
            y=alt.Y("Đặc trưng:N", sort="-x", title=None),
            x=alt.X("Độ quan trọng (%):Q"),
            tooltip=["Đặc trưng", "Độ quan trọng (%)"],
        )
        imp_text = imp_bars.mark_text(align="left", dx=4, color="#888").encode(
            text=alt.Text("Độ quan trọng (%):Q", format=".1f"))
        st.altair_chart((imp_bars + imp_text).properties(height=300), width="stretch")
    with i2:
        st.dataframe(
            imp_df, hide_index=True,
            column_config={"Độ quan trọng (%)": st.column_config.ProgressColumn(
                "Độ quan trọng", min_value=0, max_value=float(imp_df["Độ quan trọng (%)"].max()),
                format="%.2f%%")},
        )
        st.caption("Độ quan trọng của `customer_state` là tổng của 27 cột one-hot.")

    fig_files = [
        ("stage8_residuals_analysis.png", "Phân tích phần dư (residuals) trên tập kiểm thử"),
        ("stage8_error_by_month_state.png", "Sai số theo tháng và theo bang"),
    ]
    existing = [(os.path.join(FIGURES_DIR, f), cap) for f, cap in fig_files
                if os.path.exists(os.path.join(FIGURES_DIR, f))]
    if existing:
        st.markdown("##### 3. Phân tích sai số (Giai đoạn 8)")
        for path, cap in existing:
            with st.expander(cap, expanded=False):
                st.image(path, width="stretch")

    st.caption(f"Mô hình đang dùng: `{os.path.relpath(model_path, PROJECT_DIR)}`")
