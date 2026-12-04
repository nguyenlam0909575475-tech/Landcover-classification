# Phân loại lớp phủ bề mặt Trái Đất qua ảnh vệ tinh (EuroSAT)

Ứng dụng Web Demo xây dựng bằng **Gradio 6** phục vụ đồ án môn Thị giác máy tính (**CS231 — UIT**), thực hiện trích xuất đặc trưng thủ công kết hợp chuẩn hóa **Z-score (`StandardScaler`)** và đối chiếu trực tiếp **3 mô hình học máy tối ưu** trên ảnh vệ tinh EuroSAT (`64 × 64 px`, 10 lớp):

1. **`KNN - HSV + LBP`** (`352` chiều — $K = 11$, khoảng cách `Manhattan`, trọng số nghịch đảo khoảng cách)
2. **`RF - HSV + LBP`** (`352` chiều — `300` cây quyết định, `max_depth = 35`, `min_samples_split = 5`)
3. **`SVM - HSV + LBP + HOG`** (`2.116` chiều — `LinearSVC`, $C = 0.001$, điều chuẩn $L_2$)

---

## Tính năng chính

- **Kiểm tra nghiêm ngặt kích thước gốc `64 × 64 px`:** Không tự ý `resize` nội suy để bảo toàn tuyệt đối cấu trúc lưới ô `8 × 8` của đặc trưng biên `HOG` và kết cấu vi mô `LBP` khớp với quá trình huấn luyện.
- **Giải thích mô hình chuyên sâu:**
  - `KNN`: Đối chiếu trực tiếp $K = 11$ láng giềng gần nhất kèm khoảng cách `d`.
  - `Random Forest`: Thống kê số phiếu bầu thực tế trên tổng số `300` cây quyết định.
  - `SVM (LinearSVC)`: Biểu diễn khoảng cách có dấu tới 10 siêu phẳng phân lớp One-vs-Rest ($w \cdot z + b$).
- **Đối chiếu đồng thời 3 mô hình:** So sánh kết quả dự đoán, đối chiếu nhãn thực tế (`Đúng / Sai`), độ tin cậy và thời gian suy luận thực tế trên cùng một ảnh đầu vào.
- **Minh họa trích xuất đặc trưng trực quan:** Tự động hiển thị động các kênh phổ màu `HSV`, bản đồ kết cấu `LBP` và trường hướng gradient `HOG` tương ứng với mô hình đang chạy.

---

## Cài đặt & Khởi chạy

```bash
git clone https://github.com/nguyenlam0909575475-tech/Landcover-classification.git
cd Landcover-classification
pip install -r requirements.txt
python app.py
```

Sau khi khởi chạy, mở trình duyệt tại địa chỉ: **http://127.0.0.1:7860** (có thể thử nghiệm ngay với các ảnh kiểm thử mẫu từ tập Test trong thư mục `demo_cases/`).
