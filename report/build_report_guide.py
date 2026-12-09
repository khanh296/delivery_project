from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3), Cm(2), Cm(2.5), Cm(2.5)

# ---- styles
st = doc.styles["Normal"]
st.font.name = "Times New Roman"; st.font.size = Pt(13)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.line_spacing = 1.3
st.paragraph_format.space_after = Pt(6)
for name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 13)):
    h = doc.styles[name]
    h.font.name = "Times New Roman"; h.font.size = Pt(size); h.font.bold = True
    h.font.color.rgb = RGBColor(0, 0, 0)
    h.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    h.paragraph_format.space_before = Pt(12); h.paragraph_format.space_after = Pt(6)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def P(text="", bold=False, italic=False, align=None, size=None, style=None):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align == "c": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p


def rich(text, style=None):
    """**bold** inline markup."""
    p = doc.add_paragraph(style=style)
    for i, part in enumerate(text.split("**")):
        r = p.add_run(part); r.bold = (i % 2 == 1)
    return p


def B(items, style="List Bullet"):
    for t in items:
        rich(t, style=style)


def H(text, lvl=1):
    return doc.add_heading(text, level=lvl)


def table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(11.5)
        shade(c, "D9E2F3")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(v); r.font.size = Pt(11.5)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def callout(label, text, color="FFF2CC"):
    t = doc.add_table(rows=1, cols=1); t.style = "Table Grid"
    c = t.rows[0].cells[0]; shade(c, color); c.text = ""
    p = c.paragraphs[0]
    r = p.add_run(label + " "); r.bold = True; r.font.size = Pt(12)
    r2 = p.add_run(text); r2.font.size = Pt(12)
    doc.add_paragraph()


def field(paragraph, instr):
    run = paragraph.add_run()
    for kind, txt in (("begin", None), (None, instr), ("separate", None), ("text", "(Nhấn chuột phải → Update Field để cập nhật)"), ("end", None)):
        if kind in ("begin", "separate", "end"):
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind); run._r.append(e)
        elif kind is None:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; run._r.append(e)
        else:
            e = OxmlElement("w:t"); e.text = txt; run._r.append(e)


def pagebreak():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def chapter(title, purpose, must, subs, figs, sample, source_note):
    H(title, 2)
    H("1. Mục đích của chương", 3); rich(purpose)
    H("2. Nội dung bắt buộc phải viết", 3); B(must)
    H("3. Các đề mục nhỏ nên có", 3); B(subs)
    H("4. Hình ảnh, biểu đồ, bảng biểu nên đưa vào", 3)
    table(["Loại", "Nội dung", "Nguồn lấy"], figs, [2.2, 8, 5.8])
    H("5. Ví dụ nội dung viết mẫu", 3)
    for s in sample:
        p = rich(s); p.paragraph_format.left_indent = Cm(0.8)
        for r in p.runs: r.italic = True
    callout("Phân biệt lý thuyết / thực nghiệm:", source_note, "E2EFDA")


# =====================================================================
# TRANG BÌA (của tài liệu hướng dẫn)
# =====================================================================
P("TRƯỜNG ĐẠI HỌC ……………………………", True, align="c", size=14)
P("KHOA ……………………………", True, align="c", size=14)
for _ in range(3): P()
P("HƯỚNG DẪN XÂY DỰNG BÁO CÁO ĐỒ ÁN", True, align="c", size=20)
P("MÔN KHOA HỌC DỮ LIỆU", True, align="c", size=16)
P()
P("Đề tài: Dự báo độ trễ giao hàng thương mại điện tử", True, align="c", size=15)
P("trên bộ dữ liệu Brazilian E-Commerce (Olist)", True, align="c", size=15)
for _ in range(3): P()
P("Nhóm thực hiện: 3 sinh viên", align="c")
P("Giảng viên hướng dẫn: ……………………………", align="c")
P("Học kỳ / Năm học: ……………………………", align="c")
P()
callout("Cách dùng tài liệu này:",
        "Đây là bản KHUNG HƯỚNG DẪN (không phải báo cáo hoàn chỉnh). Mỗi chương gồm: mục đích → nội dung bắt buộc → "
        "đề mục → hình/bảng → ví dụ viết mẫu. Các ô [ĐIỀN SỐ] phải được thay bằng số liệu thật từ notebook "
        "notebooks/1.ipynb. Khi viết xong từng chương, hãy gửi lại để được góp ý trước khi sang chương kế tiếp.")
pagebreak()

# =====================================================================
# PHẦN 0: NGUYÊN TẮC
# =====================================================================
H("PHẦN A. NGUYÊN TẮC VIẾT BÁO CÁO", 1)
H("A.1. Ba quy tắc trung thực học thuật", 2)
B([
    "**Không bịa số liệu:** mọi con số kết quả (MAE, RMSE, R², số dòng, tỷ lệ…) phải truy ngược được tới một ô lệnh trong notebook. "
    "Ghi cạnh mỗi số: (Notebook, Giai đoạn X).",
    "**Không bịa tài liệu tham khảo:** chỉ trích dẫn nguồn nhóm đã thực sự mở và đọc (sách giáo trình, tài liệu chính thức của scikit-learn, "
    "trang Kaggle của bộ dữ liệu…). Khi chưa kiểm tra được thông tin xuất bản, ghi rõ [CẦN KIỂM TRA] thay vì đoán.",
    "**Tách bạch lý thuyết và thực nghiệm:** lý thuyết (Chương 2) trả lời “phương pháp là gì”; thực nghiệm (Chương 3–6) trả lời "
    "“nhóm đã làm gì và thu được gì”. Không đưa kết quả riêng của đồ án vào chương lý thuyết.",
])
H("A.2. Sợi chỉ xuyên suốt giữa các chương", 2)
P("Để báo cáo liền mạch, mỗi chương mở đầu bằng 1–2 câu nối với chương trước và kết thúc bằng 1–2 câu dẫn sang chương sau. Chuỗi logic:")
table(["Chương", "Câu hỏi mà chương trả lời", "Đầu ra chuyển cho chương sau"], [
    ["1. Tổng quan", "Vì sao cần dự báo độ trễ? Mục tiêu là gì?", "Phát biểu bài toán: hồi quy delay_days"],
    ["2. Cơ sở lý thuyết", "Dùng phương pháp nào, đo bằng chỉ số nào?", "Danh sách mô hình & thước đo sẽ áp dụng"],
    ["3. Dữ liệu & tiền xử lý", "Dữ liệu từ đâu, làm sạch thế nào?", "Bảng dữ liệu sạch, định nghĩa biến mục tiêu"],
    ["4. Khám phá dữ liệu (EDA)", "Dữ liệu cho thấy quy luật gì?", "Giả thuyết & lựa chọn đặc trưng"],
    ["5. Xây dựng & đánh giá mô hình", "Mô hình nào tốt nhất, tốt đến đâu?", "Mô hình chọn + số đo trên tập test"],
    ["6. Phân tích sai số & triển khai", "Mô hình sai ở đâu? Dùng thực tế ra sao?", "Hạn chế, ứng dụng Streamlit"],
    ["Kết luận", "Đạt được mục tiêu chưa? Làm gì tiếp?", "—"],
], [3.2, 6.3, 6.5])
H("A.3. Quy cách trình bày gợi ý (kiểm tra lại với quy định của khoa)", 2)
B([
    "Khổ A4; lề trái 3 cm, các lề còn lại 2–2,5 cm; font Times New Roman 13; giãn dòng 1,3–1,5.",
    "Đánh số chương/mục theo Heading của Word (Heading 1/2/3) để tạo mục lục tự động.",
    "Hình: đánh số và chú thích bên DƯỚI (Hình 3.1…). Bảng: chú thích bên TRÊN (Bảng 3.1…). Dùng References → Insert Caption để Word tự sinh danh mục.",
    "Mọi hình/bảng phải được nhắc tới trong văn bản trước khi xuất hiện và có 1–2 câu nhận xét.",
    "Độ dài tham khảo: 40–60 trang (không tính phụ lục) — hỏi lại giảng viên về yêu cầu cụ thể.",
])
pagebreak()

# =====================================================================
# PHẦN B: CẤU TRÚC TỔNG THỂ
# =====================================================================
H("PHẦN B. CẤU TRÚC BÁO CÁO ĐỀ XUẤT", 1)
table(["Thứ tự", "Thành phần", "Nội dung chính", "Số trang gợi ý"], [
    ["1", "Trang bìa", "Tên trường/khoa, tên đề tài, danh sách 3 thành viên (MSSV), GVHD, năm học", "1"],
    ["2", "Lời cam đoan & Lời cảm ơn", "Cam đoan số liệu và kết quả là của nhóm; cảm ơn GVHD", "1–2"],
    ["3", "Mục lục", "Tự động (References → Table of Contents)", "1–2"],
    ["4", "Danh mục hình ảnh, bảng biểu, từ viết tắt", "Tự động từ Caption; bảng thuật ngữ (MAE, RMSE, EDA…)", "1–2"],
    ["5", "Mở đầu", "Lý do chọn đề tài, mục tiêu, đối tượng–phạm vi, phương pháp, bố cục, PHÂN CÔNG CÔNG VIỆC", "2–3"],
    ["6", "Chương 1: Tổng quan bài toán", "Bối cảnh, phát biểu bài toán, các nghiên cứu/ứng dụng liên quan", "3–5"],
    ["7", "Chương 2: Cơ sở lý thuyết", "Hồi quy, Linear Regression, Decision Tree, Random Forest, thước đo, chia tập/kiểm định", "6–9"],
    ["8", "Chương 3: Dữ liệu & tiền xử lý", "Mô tả bộ dữ liệu, ghép bảng, làm sạch, tạo biến", "6–9"],
    ["9", "Chương 4: Khám phá dữ liệu", "Phân tích mô tả, quy luật theo thời gian/khu vực, tương quan", "6–9"],
    ["10", "Chương 5: Xây dựng & đánh giá mô hình", "Pipeline, huấn luyện, tinh chỉnh, so sánh 3 mô hình", "6–9"],
    ["11", "Chương 6: Phân tích sai số & ứng dụng", "Phần dư, sai số theo nhóm, độ quan trọng đặc trưng, ứng dụng Streamlit", "5–8"],
    ["12", "Kết luận & hướng phát triển", "Tóm tắt kết quả, hạn chế, đề xuất", "2–3"],
    ["13", "Tài liệu tham khảo", "Chỉ nguồn thật đã đọc, theo một chuẩn thống nhất", "1–2"],
    ["14", "Phụ lục", "Bảng phân công chi tiết, từ điển dữ liệu, mã nguồn chính, ảnh chụp ứng dụng, hướng dẫn chạy", "tuỳ"],
], [1.4, 4.2, 8, 2.4])
pagebreak()

# =====================================================================
# PHẦN C: HƯỚNG DẪN TỪNG PHẦN
# =====================================================================
H("PHẦN C. HƯỚNG DẪN VIẾT TỪNG PHẦN", 1)

# ---- Phần mở đầu
H("C.0. Các trang đầu và Mở đầu", 2)
H("Trang bìa, Mục lục, Danh mục", 3)
B([
    "**Trang bìa:** quốc hiệu không bắt buộc với đồ án môn học — theo mẫu khoa. Bắt buộc: trường, khoa, tên môn, tên đề tài, GVHD, 3 họ tên + MSSV, thời gian.",
    "**Mục lục:** chèn tự động sau khi hoàn tất các Heading. Cập nhật (F9) trước khi nộp.",
    "**Danh mục hình/bảng:** References → Insert Table of Figures, chọn nhãn Figure/Table. Chỉ hoạt động nếu hình/bảng được chèn bằng Insert Caption.",
    "**Danh mục từ viết tắt:** MAE, RMSE, R², EDA, RF, OHE, BRL…",
])
H("Mở đầu — các ý bắt buộc", 3)
B([
    "Lý do chọn đề tài (1–2 đoạn): giao hàng trễ ảnh hưởng trải nghiệm khách hàng và chi phí vận hành của thương mại điện tử.",
    "Mục tiêu: nêu cụ thể, đo lường được (ví dụ: xây dựng mô hình dự báo delay_days từ thông tin có tại thời điểm đặt hàng; so sánh ít nhất 3 mô hình; triển khai ứng dụng demo).",
    "Đối tượng & phạm vi: dữ liệu Olist, các đơn hàng đã giao; không bao gồm sự cố phát sinh sau khi đặt hàng.",
    "Phương pháp nghiên cứu: quy trình khoa học dữ liệu (thu thập → làm sạch → EDA → mô hình hóa → đánh giá → triển khai).",
    "Bố cục báo cáo: 1 câu cho mỗi chương.",
    "**Phân công công việc của nhóm** (xem mục C.8 và Phụ lục).",
])
rich("**Ví dụ viết mẫu (đoạn mục tiêu):**").paragraph_format.space_before = Pt(6)
p = rich("“Mục tiêu của đồ án là xây dựng mô hình học máy dự báo số ngày chênh lệch giữa ngày giao thực tế và ngày giao dự kiến "
         "(delay_days) của một đơn hàng, chỉ sử dụng các thông tin đã biết tại thời điểm đặt hàng. Mô hình nhằm hỗ trợ cảnh báo "
         "sớm các đơn có nguy cơ giao trễ.”")
p.paragraph_format.left_indent = Cm(0.8)
for r in p.runs: r.italic = True

# ---- Chương 1
chapter(
    "C.1. Chương 1 — Tổng quan bài toán",
    "Đặt người đọc vào bối cảnh, chứng minh bài toán đáng giải và phát biểu bài toán chính xác để các chương sau bám theo.",
    ["Bối cảnh thương mại điện tử và tầm quan trọng của giao hàng đúng hẹn.",
     "Phát biểu bài toán dạng toán học: đầu vào (8 đặc trưng), đầu ra (delay_days — số thực), loại bài toán (hồi quy).",
     "Định nghĩa biến mục tiêu và quy ước dấu (âm = sớm, 0 = đúng hạn, dương = trễ).",
     "Giới thiệu bộ dữ liệu ở mức tổng quan (nguồn, quy mô) — chi tiết để ở Chương 3.",
     "Khảo sát ngắn các hướng tiếp cận/nghiên cứu liên quan (chỉ nêu nguồn thật đã đọc)."],
    ["1.1. Bối cảnh và động lực", "1.2. Phát biểu bài toán", "1.3. Mục tiêu cụ thể và câu hỏi nghiên cứu",
     "1.4. Phạm vi và giả định (chỉ dùng thông tin tại thời điểm đặt hàng)", "1.5. Các nghiên cứu liên quan", "1.6. Quy trình thực hiện của đồ án"],
    [["Hình", "Sơ đồ quy trình khoa học dữ liệu của đồ án (vẽ bằng PowerPoint/draw.io)", "Nhóm tự vẽ"],
     ["Bảng", "Bảng tóm tắt đầu vào – đầu ra của bài toán (8 đặc trưng + biến mục tiêu)", "Danh sách cột trong app.py/notebook"],
     ["Hình", "Minh hoạ trục thời gian: ngày đặt – ngày dự kiến – ngày giao thực tế (vẽ tay/sơ đồ)", "Nhóm tự vẽ"]],
    ["“Với mỗi đơn hàng, sàn thương mại điện tử cam kết một ngày giao dự kiến. Gọi delay_days là hiệu số giữa ngày giao thực tế "
     "và ngày giao dự kiến: delay_days < 0 nghĩa là giao sớm, bằng 0 là đúng hẹn và > 0 là giao trễ. Bài toán của đồ án là hồi quy: "
     "dự đoán delay_days từ 8 đặc trưng gồm số ngày giao dự kiến, tháng/thứ/giờ đặt hàng, bang nhận hàng, số sản phẩm, phí vận chuyển và tổng tiền hàng.”"],
    "Chương này gần như hoàn toàn là mô tả bài toán. Chưa đưa kết quả mô hình vào đây; chỉ được nhắc kết quả chính (1 câu) nếu cần ở phần Mở đầu sau khi Chương 5 hoàn tất.",
)

# ---- Chương 2
chapter(
    "C.2. Chương 2 — Cơ sở lý thuyết",
    "Cung cấp kiến thức nền cần thiết để người đọc hiểu các lựa chọn kỹ thuật ở chương sau. Đây là chương LÝ THUYẾT THUẦN TÚY.",
    ["Bài toán hồi quy có giám sát.",
     "Linear Regression: giả định, hàm mất mát (bình phương tối thiểu), ưu/nhược điểm — vai trò mô hình cơ sở (baseline).",
     "Decision Tree Regressor: cách chia nút, các siêu tham số max_depth, min_samples_leaf, nguy cơ overfitting.",
     "Random Forest Regressor: bagging, lấy trung bình nhiều cây, giảm phương sai; độ quan trọng đặc trưng.",
     "Mã hoá biến phân loại (One-Hot Encoding) và Pipeline/ColumnTransformer.",
     "Thước đo: MAE, RMSE, R² — công thức, ý nghĩa, khi nào dùng.",
     "Chia tập train/test, chống rò rỉ dữ liệu (data leakage), kiểm định chéo."],
    ["2.1. Hồi quy có giám sát", "2.2. Linear Regression", "2.3. Decision Tree", "2.4. Random Forest",
     "2.5. Tiền xử lý: One-Hot Encoding, Pipeline", "2.6. Các thước đo đánh giá (MAE, RMSE, R²)", "2.7. Chia dữ liệu và rò rỉ dữ liệu", "2.8. Tóm tắt chương"],
    [["Công thức", "MAE, RMSE, R² (dùng Equation Editor của Word)", "Giáo trình/tài liệu scikit-learn đã đọc"],
     ["Hình", "Sơ đồ minh hoạ cây quyết định và rừng ngẫu nhiên (tự vẽ, hoặc dùng hình có trích nguồn)", "Tự vẽ hoặc nguồn có trích dẫn"],
     ["Bảng", "So sánh ưu/nhược điểm của 3 mô hình", "Tổng hợp từ lý thuyết"]],
    ["“Sai số tuyệt đối trung bình (MAE) là trung bình của giá trị tuyệt đối chênh lệch giữa giá trị dự báo và giá trị thực: "
     "MAE = (1/n) Σ |yᵢ − ŷᵢ|. MAE cùng đơn vị với biến mục tiêu nên có thể diễn giải trực tiếp là ‘trung bình mô hình lệch bao nhiêu ngày’. "
     "Ngược lại, RMSE phạt nặng các sai số lớn nhờ bình phương.”"],
    "TOÀN BỘ chương là lý thuyết: không đưa số MAE/R² của đồ án vào đây. Mỗi khái niệm cần nguồn trích dẫn thật; nếu chưa có, ghi [CẦN KIỂM TRA NGUỒN].",
)

# ---- Chương 3
chapter(
    "C.3. Chương 3 — Dữ liệu và tiền xử lý",
    "Chứng minh dữ liệu đáng tin và mô tả minh bạch mọi bước biến đổi để người khác tái lập được kết quả. Đây là chương THỰC NGHIỆM.",
    ["Nguồn dữ liệu, giấy phép, các bảng đã dùng (trong project: customers, orders, order_items).",
     "Kích thước dữ liệu thô và dữ liệu sau làm sạch (ghi số dòng thực tế từ notebook).",
     "Cách ghép bảng (khoá nối, cách gộp theo đơn hàng).",
     "Quy tắc lọc: loại đơn chưa giao, thiếu ngày, giá trị bất thường… — mỗi quy tắc kèm SỐ DÒNG BỊ LOẠI.",
     "Cách tạo biến: delay_days, estimated_days, purchase_month/weekday/hour, item_count, freight_value, total_price.",
     "Giải thích vì sao chỉ dùng thông tin tại thời điểm đặt hàng (tránh rò rỉ dữ liệu).",
     "Chia train/test (tỷ lệ, random_state, có phân tầng hay không)."],
    ["3.1. Giới thiệu bộ dữ liệu", "3.2. Ghép bảng và tổng hợp theo đơn hàng", "3.3. Làm sạch dữ liệu (giá trị thiếu, trùng, ngoại lai)",
     "3.4. Xây dựng biến (feature engineering)", "3.5. Từ điển dữ liệu sau xử lý", "3.6. Chia tập huấn luyện – kiểm thử", "3.7. Tóm tắt chương"],
    [["Bảng", "Mô tả các bảng nguồn (tên, số dòng, số cột, vai trò)", "df.shape / df.info() trong notebook"],
     ["Bảng", "Nhật ký làm sạch: bước – lý do – số dòng trước/sau", "Tự tổng hợp từ các ô lệnh Giai đoạn 3–4"],
     ["Bảng", "Từ điển 8 đặc trưng + biến mục tiêu (tên, kiểu, ý nghĩa, đơn vị)", "FEATURE_COLS trong app.py + notebook"],
     ["Hình", "Sơ đồ ghép bảng (ERD đơn giản)", "Tự vẽ"]],
    ["“Dữ liệu sau khi ghép và làm sạch gồm [ĐIỀN SỐ] đơn hàng đã giao thành công. Biến mục tiêu delay_days được tính bằng số ngày chênh lệch "
     "giữa ngày giao thực tế đến khách hàng và ngày giao dự kiến do sàn cam kết. Chúng tôi loại [ĐIỀN SỐ] đơn do thiếu ngày giao thực tế (Bảng 3.2).”"],
    "Mọi con số trong chương này phải khớp notebook. Phần nào là QUYẾT ĐỊNH của nhóm (ví dụ ngưỡng loại ngoại lai) phải nêu lý do. "
    "Lưu ý: tài liệu app đang ghi n = 96,470 đơn, test n = 19,294 — hãy đối chiếu lại với notebook trước khi ghi vào báo cáo.",
)

# ---- Chương 4
chapter(
    "C.4. Chương 4 — Khám phá dữ liệu (EDA)",
    "Rút ra các quy luật từ dữ liệu để biện minh cho lựa chọn đặc trưng và mô hình. Mỗi biểu đồ phải dẫn tới một nhận xét hoặc quyết định.",
    ["Phân phối biến mục tiêu delay_days (lệch, đuôi dài, tỷ lệ trễ).",
     "Tỷ lệ trễ và delay_days trung bình theo tháng, thứ, giờ đặt hàng.",
     "Tỷ lệ trễ theo bang nhận hàng (nhóm bang rủi ro cao).",
     "Quan hệ giữa estimated_days, freight_value, total_price, item_count với delay_days.",
     "Ma trận tương quan các biến số.",
     "Tổng kết: những phát hiện chính và ảnh hưởng tới bước mô hình hoá."],
    ["4.1. Thống kê mô tả", "4.2. Phân phối biến mục tiêu", "4.3. Yếu tố thời gian", "4.4. Yếu tố địa lý", "4.5. Yếu tố giá trị đơn hàng",
     "4.6. Tương quan giữa các biến", "4.7. Nhận xét tổng hợp"],
    [["Hình", "Histogram delay_days (có đường dọc tại 0)", "Notebook, Giai đoạn EDA"],
     ["Hình", "Biểu đồ cột/đường tỷ lệ trễ theo tháng", "Notebook"],
     ["Hình", "Biểu đồ tỷ lệ trễ theo bang (sắp xếp giảm dần)", "Notebook"],
     ["Hình", "Heatmap tương quan", "Notebook"],
     ["Bảng", "Thống kê mô tả (mean, std, min, quartile, max)", "df.describe()"]],
    ["“Hình 4.3 cho thấy tỷ lệ giao trễ tăng rõ rệt vào các tháng [ĐIỀN THÁNG THEO BIỂU ĐỒ]. Điều này gợi ý purchase_month là đặc trưng có thông tin "
     "và cần được đưa vào mô hình.”  (Chỉ viết nhận xét sau khi đã nhìn biểu đồ thật của nhóm.)"],
    "Chương này 100% là kết quả của dữ liệu thực. Dùng từ thận trọng (‘gợi ý’, ‘cho thấy’) — tương quan không chứng minh nhân quả. "
    "Ứng dụng đang nêu các tháng cao điểm {2, 3, 11, 12} và 10 bang rủi ro cao: chỉ giữ lại nếu số liệu EDA của nhóm xác nhận.",
)

# ---- Chương 5
chapter(
    "C.5. Chương 5 — Xây dựng và đánh giá mô hình",
    "Trình bày công bằng cách huấn luyện, tinh chỉnh và so sánh các mô hình, rồi chọn mô hình cuối cùng có căn cứ.",
    ["Pipeline tiền xử lý: biến số giữ nguyên, customer_state mã hoá One-Hot (handle_unknown='ignore').",
     "Mô hình cơ sở Linear Regression.",
     "Decision Tree và Random Forest: không gian siêu tham số đã thử, cách chọn (ví dụ GridSearch/RandomSearch/CV — ghi đúng điều nhóm đã làm).",
     "Bảng so sánh 3 mô hình trên CÙNG tập test: MAE, RMSE, R².",
     "Lý do chọn Random Forest (cấu hình cuối trong project: max_depth=14, min_samples_leaf=15, random_state=42).",
     "Thảo luận trung thực: R² chỉ ở mức vừa phải thì nói rõ; không thổi phồng."],
    ["5.1. Thiết lập thực nghiệm", "5.2. Mô hình cơ sở", "5.3. Decision Tree", "5.4. Random Forest",
     "5.5. Tinh chỉnh siêu tham số", "5.6. So sánh và lựa chọn mô hình", "5.7. Thảo luận", "5.8. Tóm tắt chương"],
    [["Bảng", "So sánh 3 mô hình (MAE/RMSE/R² trên test)", "Notebook, Giai đoạn 7"],
     ["Bảng", "Siêu tham số đã thử và giá trị tốt nhất", "Notebook, Giai đoạn 7"],
     ["Hình", "Cột so sánh MAE của 3 mô hình", "Vẽ lại từ bảng so sánh"],
     ["Hình", "Biểu đồ giá trị dự báo – giá trị thực (scatter)", "Notebook"]],
    ["“Trên tập kiểm thử gồm [ĐIỀN SỐ] đơn hàng, Random Forest đạt MAE = [ĐIỀN] ngày, thấp hơn mô hình cơ sở Linear Regression ([ĐIỀN] ngày). "
     "Mức cải thiện [ĐIỀN]% cho thấy quan hệ phi tuyến giữa các đặc trưng và độ trễ có đóng góp, tuy nhiên R² = [ĐIỀN] cho biết phần lớn biến thiên vẫn chưa được giải thích.”"],
    "Con số kết quả CHỈ lấy từ notebook. Gợi ý: app hiện có bảng số (LR 5.090/7.886/0.3669; DT 5.081/7.938/0.3585; RF 4.904/7.728/0.3920) — "
    "bắt buộc đối chiếu lại với đầu ra thật trong notebook trước khi đưa vào báo cáo. Phần mô tả thuật toán chỉ tham chiếu về Chương 2, không lặp lại.",
)

# ---- Chương 6
chapter(
    "C.6. Chương 6 — Phân tích sai số và triển khai ứng dụng",
    "Cho thấy hiểu biết sâu về mô hình (nó sai khi nào, dựa vào đâu để dự báo) và chứng minh tính ứng dụng qua sản phẩm demo.",
    ["Phân tích phần dư: phân phối, thiên lệch (bias), sai số lớn ở đuôi.",
     "Sai số theo nhóm: theo tháng, theo bang, theo nhóm estimated_days.",
     "Độ quan trọng đặc trưng của Random Forest và nhận xét (lưu ý: không đồng nghĩa nhân quả).",
     "Cách chuyển dự báo thành mức rủi ro (ngưỡng > 0, −5…0, < −5) và lý do chọn ngưỡng dựa trên MAE.",
     "Ứng dụng Streamlit: kiến trúc, chức năng 3 tab, cách chạy, ảnh chụp màn hình.",
     "Hạn chế: chỉ dùng thông tin lúc đặt hàng, không có dữ liệu thời tiết/hãng vận chuyển/sự cố; sai số trung bình còn lớn."],
    ["6.1. Phân tích phần dư", "6.2. Sai số theo tháng và theo bang", "6.3. Độ quan trọng đặc trưng", "6.4. Phân mức rủi ro",
     "6.5. Ứng dụng Streamlit (kiến trúc, chức năng, giao diện)", "6.6. Hạn chế của mô hình", "6.7. Tóm tắt chương"],
    [["Hình", "Phân tích phần dư (đã có figures/stage8_residuals_analysis.png)", "Thư mục figures/"],
     ["Hình", "Sai số theo tháng/bang (figures/stage8_error_by_month_state.png)", "Thư mục figures/"],
     ["Hình", "Biểu đồ độ quan trọng đặc trưng", "Tab 3 của app hoặc notebook"],
     ["Hình", "Ảnh chụp 3 tab ứng dụng Streamlit", "Chụp màn hình khi chạy app"],
     ["Bảng", "Bảng ngưỡng phân mức rủi ro", "Hàm risk_key trong app.py"]],
    ["“Biểu đồ phần dư (Hình 6.1) cho thấy [ĐIỀN NHẬN XÉT THEO HÌNH THẬT]. Mô hình có xu hướng [ĐIỀN] ở các đơn có thời gian cam kết dài. "
     "Do đó, ứng dụng không trình bày dự báo như một giá trị chắc chắn mà đi kèm mức rủi ro và khoảng sai số trung bình.”"],
    "Mục 6.1–6.4 là KẾT QUẢ THỰC NGHIỆM. Mục 6.5 là mô tả SẢN PHẨM. Với chỉ số ‘tỷ lệ cây dự báo trễ’ trong app, phải nói rõ đây là mức đồng thuận của các cây, "
    "không phải xác suất đã hiệu chỉnh.",
)

# ---- Kết luận
H("C.7. Kết luận và hướng phát triển", 2)
H("1. Mục đích", 3); P("Khép lại báo cáo: đối chiếu kết quả với mục tiêu đã đặt ở Mở đầu và nêu hướng đi tiếp.")
H("2. Nội dung bắt buộc", 3)
B(["Tóm tắt kết quả chính (số liệu lấy từ Chương 5–6) — không đưa thông tin mới chưa xuất hiện trong thân bài.",
   "Đối chiếu từng mục tiêu: đạt / đạt một phần / chưa đạt và lý do.",
   "Đóng góp của đồ án.", "Hạn chế (dữ liệu, mô hình, đánh giá).",
   "Hướng phát triển cụ thể: bổ sung đặc trưng (khoảng cách địa lý, hãng vận chuyển, ngày lễ), thử Gradient Boosting, hiệu chỉnh xác suất trễ, chuyển sang bài toán phân loại trễ/không trễ — chỉ là ĐỀ XUẤT, chưa thực hiện."])
H("3. Đề mục nhỏ", 3); B(["Kết luận chung", "Hạn chế", "Hướng phát triển"])
H("4. Hình/bảng", 3); P("Có thể dùng 1 bảng ‘Mục tiêu – Mức độ đạt được – Minh chứng (chương/hình/bảng)’.")
H("5. Ví dụ viết mẫu", 3)
p = rich("“Đồ án đã đáp ứng mục tiêu xây dựng và triển khai mô hình dự báo độ trễ giao hàng (Chương 5, 6). Tuy nhiên, sai số trung bình [ĐIỀN] ngày cho thấy "
         "mô hình mới phù hợp làm công cụ cảnh báo sớm, chưa đủ để thay thế ước tính của đơn vị vận chuyển.”")
p.paragraph_format.left_indent = Cm(0.8)
for r in p.runs: r.italic = True

# ---- Phân công
H("C.8. Phân công công việc của nhóm 3 người", 2)
P("Đặt trong phần Mở đầu (bảng tóm tắt) và Phụ lục A (bảng chi tiết). Dưới đây là đề xuất bám theo các giai đoạn thực tế của project; "
  "nhóm điền tên và điều chỉnh theo đúng thực tế đã làm — KHÔNG ghi nhận phần việc chưa có người làm.")
table(["Thành viên", "Vai trò", "Công việc kỹ thuật", "Phần báo cáo phụ trách"], [
    ["Thành viên 1\n(Họ tên – MSSV)", "Dữ liệu & EDA",
     "Thu thập, ghép bảng, làm sạch, tạo biến, EDA (Giai đoạn 1–4)", "Chương 1, Chương 3, Chương 4"],
    ["Thành viên 2\n(Họ tên – MSSV)", "Mô hình hoá",
     "Xây Pipeline, huấn luyện LR/DT/RF, tinh chỉnh, so sánh (Giai đoạn 5–7)", "Chương 2, Chương 5"],
    ["Thành viên 3\n(Họ tên – MSSV)", "Phân tích sai số & triển khai",
     "Phân tích phần dư/sai số (Giai đoạn 8), xây ứng dụng Streamlit, kiểm thử", "Chương 6, Kết luận, Phụ lục"],
    ["Cả nhóm", "Tích hợp", "Viết Mở đầu, rà soát số liệu chéo, định dạng Word, tài liệu tham khảo, chuẩn bị bảo vệ", "Mở đầu, Tài liệu tham khảo, hiệu đính"],
], [3.2, 3, 6, 3.8])
callout("Gợi ý:",
        "Mỗi thành viên nên đọc lại và ký xác nhận số liệu của chương người khác (peer review) để tránh mâu thuẫn giữa các chương. "
        "Có thể thêm cột ‘Tỷ lệ đóng góp (%)’ nếu giảng viên yêu cầu — chỉ ghi khi nhóm đã thống nhất.")
pagebreak()

# ---- Tài liệu tham khảo, phụ lục
H("C.9. Tài liệu tham khảo", 2)
B(["Chỉ liệt kê nguồn nhóm đã THỰC SỰ truy cập. Thống nhất một chuẩn (APA hoặc IEEE) cho toàn bộ danh mục.",
   "Nhóm nguồn nên có: (1) trang/dataset gốc của Olist trên Kaggle (kiểm tra tác giả, năm, URL, ngày truy cập); (2) tài liệu chính thức scikit-learn "
   "(Linear Regression, Decision Tree, Random Forest, metrics); (3) tài liệu chính thức pandas/Streamlit/Altair; (4) giáo trình môn học do giảng viên cung cấp.",
   "Mỗi nguồn trong danh mục phải được trích dẫn ít nhất một lần trong văn bản và ngược lại.",
   "Không tự thêm bài báo/sách mà chưa mở đọc; không ‘đoán’ năm xuất bản hay số trang — dùng ghi chú [CẦN KIỂM TRA] đến khi xác minh."])
table(["STT", "Nguồn (điền khi đã xác minh)", "Dùng ở chương", "Đã đọc? (Tên SV)"],
      [["1", "[CẦN ĐIỀN — dataset Olist]", "Ch.1, Ch.3", ""], ["2", "[CẦN ĐIỀN — tài liệu scikit-learn]", "Ch.2, Ch.5", ""],
       ["3", "[CẦN ĐIỀN — giáo trình môn học]", "Ch.2", ""]], [1.2, 8, 3.2, 3.6])

H("C.10. Phụ lục", 2)
table(["Phụ lục", "Nội dung", "Nguồn trong project"], [
    ["A", "Bảng phân công chi tiết theo tuần/giai đoạn (có xác nhận của các thành viên)", "Nhóm tự lập"],
    ["B", "Từ điển dữ liệu đầy đủ", "Notebook"],
    ["C", "Mã nguồn chính (đoạn tạo Pipeline, huấn luyện) — trích đoạn, không dán toàn bộ", "notebooks/1.ipynb"],
    ["D", "Mã nguồn ứng dụng Streamlit và hướng dẫn chạy (conda activate delivery_ml; streamlit run delivery_delay_app/app.py)", "delivery_delay_app/"],
    ["E", "Ảnh chụp giao diện ứng dụng", "Chụp khi chạy app"],
    ["F", "Bảng kết quả bổ sung (sai số theo bang/tháng đầy đủ)", "Notebook, Giai đoạn 8"],
], [2.2, 9, 4.8])
pagebreak()

# =====================================================================
# PHẦN D: TRANG MẪU ĐỂ NHÓM VIẾT
# =====================================================================
H("PHẦN D. CÁC TRANG SẼ CÓ TRONG BÁO CÁO CHÍNH THỨC", 1)
P("Hai trang dưới đây là mẫu để nhóm sao chép vào file báo cáo thật; mục lục và danh mục sẽ tự sinh.")
H("D.1. Mục lục (tự động)", 2)
field(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u')
H("D.2. Danh mục hình ảnh và bảng biểu (tự động)", 2)
P("Danh mục hình ảnh:", bold=True); field(doc.add_paragraph(), 'TOC \\h \\z \\c "Figure"')
P("Danh mục bảng biểu:", bold=True); field(doc.add_paragraph(), 'TOC \\h \\z \\c "Table"')
pagebreak()

H("PHẦN E. QUY TRÌNH LÀM VIỆC ĐỀ XUẤT & CHECKLIST", 1)
B(["Bước 1: Mỗi thành viên rà soát notebook phần mình phụ trách, lập bảng ‘con số → ô lệnh’.",
   "Bước 2: Viết Chương 3 → 4 → 5 → 6 (có số liệu) trước; viết Chương 2 song song; Chương 1, Mở đầu, Kết luận viết SAU CÙNG.",
   "Bước 3: Gửi từng chương để được góp ý theo hướng dẫn trên; sửa; rồi mới sang chương kế.",
   "Bước 4: Hiệu đính chéo, cập nhật mục lục, kiểm tra caption, trích dẫn, đánh số."], style="List Number")
P("Checklist trước khi nộp:", bold=True)
B(["☐ Mọi số liệu khớp notebook.", "☐ Không còn ô [ĐIỀN SỐ]/[CẦN KIỂM TRA].", "☐ Mỗi hình/bảng có caption, được nhắc trong văn bản và có nhận xét.",
   "☐ Chương 2 không chứa kết quả của đồ án; Chương 5–6 không giải thích lại lý thuyết dài dòng.",
   "☐ Tài liệu tham khảo đều là nguồn thật, thống nhất định dạng.", "☐ Có bảng phân công và mỗi thành viên đã xác nhận.",
   "☐ Mục lục/danh mục đã Update Field."])

# page numbers in footer
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
field(fp, "PAGE")

out = r"c:\Users\khanh\Desktop\delivery_project\report\Huong_dan_bao_cao_do_an_KHDL.docx"
doc.save(out)
print("saved", out)
