# Ứng dụng Thuật toán Học máy trong Dự báo Độ trễ Giao hàng

Đồ án học phần **Khoa học dữ liệu** – Xây dựng bài toán hồi quy dự báo độ lệch ngày giao hàng (`delay_days`) trên bộ dữ liệu thương mại điện tử **Olist (Brazil)** và triển khai ứng dụng minh họa bằng **Streamlit**.

## 1. Thành viên nhóm

- **[Họ tên SV 1]** – MSSV: `[...]` (Nhóm trưởng – EDA & Tiền xử lý)
- **[Họ tên SV 2]** – MSSV: `[...]` (Mô hình, Tinh chỉnh & Error Analysis)
- **[Họ tên SV 3]** – MSSV: `[...]` (Lý thuyết, Ứng dụng Web Streamlit & Slide)

## 2. Dữ liệu sử dụng

- **Nguồn:** [Brazilian E-Commerce Public Dataset by Olist (Kaggle)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
- **Ba bảng gốc:** `olist_orders_dataset.csv`, `olist_customers_dataset.csv`, `olist_order_items_dataset.csv`.
- **Quy mô sau làm sạch:** `96,470` đơn hàng đã giao thành công (`0` giá trị thiếu, `0` trùng lặp), sử dụng `8` đặc trưng tại thời điểm đặt hàng để dự báo biến mục tiêu `delay_days` (âm = giao sớm, dương = giao trễ).

## 3. Kết quả thực nghiệm (Tập kiểm thử chung n = 19,294)

| Mô hình (Kịch bản A – Dữ liệu gốc)                             | Test MAE (ngày) | Test RMSE (ngày) |  Test R²   |
| :------------------------------------------------------------- | :-------------: | :--------------: | :--------: |
| Linear Regression (Baseline)                                   |      5.090      |      7.886       |   0.3669   |
| Decision Tree (`max_depth=10, min_samples_leaf=50`)            |      5.081      |      7.938       |   0.3585   |
| **Random Forest (`n=100, max_depth=14, min_samples_leaf=15`)** |    **4.904**    |    **7.728**     | **0.3920** |

- **66.45%** đơn hàng có sai số dự báo trong phạm vi `±5 ngày`; **79.62%** trong phạm vi `±7 ngày`.
- Mô hình chốt được đóng gói trọn bộ `Pipeline` (`ColumnTransformer` + `RandomForestRegressor`) tại `models/rf_final_model.joblib` (`6.43 MB`).

## 4. Hướng dẫn cài đặt và chạy ứng dụng Streamlit

```bash
# 1. Tải kho mã nguồn
git clone [https://github.com/](https://github.com/)<ten-tai-khoan>/<ten-repo>.git
cd <ten-repo>

# 2. Cài đặt thư viện
pip install -r requirements.txt

# 3. Khởi chạy ứng dụng web
streamlit run app.py
```
