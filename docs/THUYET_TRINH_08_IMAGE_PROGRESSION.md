# Kịch Bản & Nội Dung Thuyết Trình Chi Tiết: Tiến Trình Biến Đổi Ảnh SAR Qua Từng Bước Xử Lý
**Tài liệu đi kèm Notebook:** [`notebooks/08_image_progression.ipynb`](../notebooks/08_image_progression.ipynb)  
**Cơ sở phương pháp luận:** [`notebooks/07_methodology_en.ipynb`](../notebooks/07_methodology_en.ipynb)

---

## 0. Mở Đầu Bài Thuyết Trình (Overview)

### Lời thoại gợi ý
> *"Kính chào thầy/cô và các bạn. Để minh họa rõ ràng cách hệ thống phát hiện vết dầu tràn trên ảnh vệ tinh radar khẩu độ tổng hợp (SAR) hoạt động từ dữ liệu thô đến kết quả cuối cùng, nhóm đã xây dựng notebook `08_image_progression.ipynb`. Thay vì chỉ đưa ra con số đánh giá cuối cùng, notebook này bóc tách toàn bộ pipeline lai (Hybrid Morphological & Region-based Machine Learning) thành **7 cell tương ứng với 6 giai đoạn biến đổi ảnh**, giúp quan sát trực tiếp ảnh SAR thay đổi như thế nào, nhiễu bị loại bỏ ở đâu, và bộ phân loại học máy ra quyết định giữ hay loại từng vùng ra sao."*

### Sơ đồ luồng xử lý tổng quát
```text
Ảnh SAR gốc I(x,y) 
  ──> [Cell 3: Lọc Lee 7×7 (L=4)] ──> Ảnh đã khử nhiễu đốm I_f(x,y)
  ──> [Cell 4: Phân ngưỡng toàn cục Otsu] ──> Mask nhị phân B(x,y) = [I_f < t*]
  ──> [Cell 5: Tỉa vùng nhỏ ≥ 64px & Gán nhãn 8-liên thông] ──> Tập ứng viên {Ω_i}
  ──> [Cell 6: Trích xuất 8 đặc trưng & Phân loại LinearSVM / CART] ──> Mask dự đoán cuối M̂(x,y)
  ──> [Cell 7: Đối chiếu Ground Truth & Bản đồ sai số TP / FP / FN]
```

---

## 1. Thành Phần 1 (Cell 1) — Khởi Tạo Môi Trường & Chọn Tập Ảnh Mẫu Đa Chế Độ

### Mục tiêu
- Nạp trực tiếp dữ liệu ảnh SAR gốc và nhãn Ground Truth từ bộ dữ liệu chuẩn **SOS (Sentinel-1 & ALOS PALSAR)** hoàn toàn độc lập, không phụ thuộc kết quả tính sẵn.
- Chọn **5 ảnh mẫu đại diện** trải đều cả 2 vệ tinh (**Sentinel-1 băng tần C** và **ALOS PALSAR băng tần L**) cùng các tỷ lệ phủ dầu từ rất nhỏ ($2.1\%$) đến rất lớn ($79.7\%$).

### Các hàm đánh giá cốt lõi trong Cell 1
- `core` & `models`: Toàn bộ thuật toán lọc, phân ngưỡng, gán nhãn liên thông, trích xuất 8 đặc trưng và huấn luyện `LinearSVM` / `CART` được cài đặt thuần NumPy.
- `evaluate_objects(pred_mask, gt_mask, iou_thresh=0.5)`: Đánh giá cấp độ đối tượng (Object-level) bằng **thuật toán ghép cặp tối ưu 1-1 Hungarian (`linear_sum_assignment`)** với ngưỡng $\text{IoU} \ge 0.5$, kết hợp chỉ số mức pixel (`Pixel IoU`, `Dice`).

### Lời thoại gợi ý khi chiếu Cell 1
> *"Ở Cell đầu tiên, chúng em khởi tạo môi trường thực nghiệm độc lập và nạp 5 mẫu ảnh SAR tiêu biểu từ tập kiểm định (validation) của bộ dữ liệu SOS. Năm mẫu này đại diện cho các tình huống khó thực tế: từ vết dầu nhỏ nội vùng (`sentinel_1.png`, 2.06% dầu), vết dầu hẹp bị phân mảnh (`sentinel_25.png`, 9.90% dầu), ảnh đa mục tiêu trên vệ tinh PALSAR (`palsar_1.png`, 18.54% dầu), cho tới các vết dầu loang diện rộng (`palsar_10.png` và `sentinel_0.png`)."*

---

## 2. Thành Phần 2 (Cell 2 / Stage 1) — Ảnh SAR Gốc $I(x, y)$ & Nhãn Thực Nghiệm Ground Truth

### Bản chất vật lý & Vấn đề của ảnh gốc
- Trên ảnh SAR, vết dầu làm giảm sức căng bề mặt nước biển, triệt tiêu sóng mao dẫn Bragg nên xuất hiện dưới dạng **vùng tối (cường độ tán xạ ngược thấp)**.
- Tuy nhiên, ảnh SAR thô $I(x, y) \in [0, 1]^{256 \times 256}$ chịu ảnh hưởng nặng của **nhiễu đốm nhân tính (Multiplicative Speckle Noise)** khiến cả vùng nước biển lẫn vùng dầu đều bị lấm tấm hạt sáng tối.

### Hướng dẫn chỉ hình trên Output Cell 2
- **Hàng 1 (Top Row):** Ảnh SAR gốc thang xám $I(x, y)$. Có thể thấy bề mặt biển rất gồ ghề, nhiễu hạt dày đặc với độ lệch chuẩn toàn ảnh cao ($\text{Std}$ từ $0.16$ đến $0.26$).
- **Hàng 2 (Bottom Row):** Lớp phủ nhãn Ground Truth màu đỏ cam bán trong suốt, cho biết vị trí và số lượng vùng dầu thực tế (`GT Objects`).

### Số liệu điểm nhấn từ Bảng Cell 2
| Ảnh mẫu | Cảm biến | Tỷ lệ dầu GT | Số vùng dầu GT | Cường độ TB vùng dầu | Cường độ TB vùng biển |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `sentinel_1.png` | SENTINEL-1 | $2.06\%$ | $4$ | $0.3902$ | $0.5933$ |
| `sentinel_25.png` | SENTINEL-1 | $9.90\%$ | $24$ | $0.2782$ | $0.5621$ |
| `palsar_1.png` | ALOS PALSAR | $18.54\%$ | $14$ | $0.2887$ | $0.5995$ |
| `palsar_10.png` | ALOS PALSAR | $38.86\%$ | $1$ | $0.1008$ | $0.4027$ |
| `sentinel_0.png` | SENTINEL-1 | $79.72\%$ | $2$ | $0.1428$ | $0.4016$ |

### Lời thoại gợi ý khi chiếu Cell 2
> *"Quan sát kết quả Cell 2, mặc dù cường độ trung bình của pixel dầu luôn thấp hơn rõ rệt so với nước biển (ví dụ trên `sentinel_25.png`, trung bình vùng dầu là 0.278 so với vùng biển là 0.562), nhưng do nhiễu đốm speckle có độ lệch chuẩn lớn (tới 0.218), rất nhiều điểm ảnh nước biển bị sụt cường độ xuống thấp ngang với vết dầu. Nếu phân ngưỡng ngay trên ảnh thô này, các hạt nhiễu sẽ biến thành hàng trăm báo động giả."*

---

## 3. Thành Phần 3 (Cell 3 / Stage 2) — Lọc Nhiễu Đốm Thích Nghi Lee $7 \times 7$ ($L=4$)

### Cơ sở toán học
Bộ lọc Lee ước lượng bình phương tối thiểu trung bình (MMSE) dựa trên kỳ vọng cục bộ $m(x, y)$ và phương sai cục bộ $v(x, y)$ trong cửa sổ $7 \times 7$ (tính trong thời gian $\mathcal{O}(HW)$ bằng Ảnh Tích Phân — Integral Image):
$$I_f(x, y) = m(x, y) + W(x, y)\cdot\big[I(x, y) - m(x, y)\big], \quad W(x, y) = \max\left(0, \frac{v(x, y) - m(x, y)^2 / L}{\max(v(x, y), 10^{-12})}\right)$$
- **Tại vùng đồng nhất (lòng biển hoặc lòng vết dầu):** Phương sai cục bộ $v(x, y)$ nhỏ $\implies W(x, y) \to 0 \implies I_f(x, y) \approx m(x, y)$ (nhiễu đốm bị san phẳng).
- **Tại biên vết dầu:** Phương sai cục bộ $v(x, y)$ vọt lên cao $\implies W(x, y) \to 1 \implies I_f(x, y) \approx I(x, y)$ (bảo toàn sắc nét đường biên vết dầu).

### Hướng dẫn chỉ hình trên Output Cell 3 (5 cột trực quan)
1. **Cột 1 (`Raw I(x,y)`):** Ảnh gốc nhiều hạt nhiễu.
2. **Cột 2 (`Adaptive Weight W(x,y)`):** Bản đồ trọng số của bộ lọc Lee. Vùng màu tím sẫm ($W \approx 0$) là nơi bộ lọc đang làm mịn mạnh; các đường viền sáng xanh/vàng ($W$ cao) bám sát rìa vết dầu chính là nơi bộ lọc giữ nguyên độ sắc nét của biên.
3. **Cột 3 (`Lee 7x7 Filtered I_f`):** Ảnh sau khi lọc — nền biển trở nên mượt và đồng nhất, trong khi hình dáng vết dầu không bị nhòe.
4. **Cột 4 (`Removed Speckle |I - I_f|`):** Bản đồ sai khác tuyệt đối hiển thị chính xác **lượng nhiễu đốm cao tần đã bị bóc tách khỏi ảnh gốc**.
5. **Cột 5 (`Intensity Histogram Shift`):** Biểu đồ phân bố cường độ trước (đỏ) và sau khi lọc (xanh đậm). Sau khi lọc Lee, các đỉnh phân bố thu hẹp lại rõ rệt, tạo thung lũng tách biệt giữa vùng dầu và vùng biển.

### Số liệu điểm nhấn từ Bảng Cell 3
- Hệ số biến thiên nhiễu nền biển ($\text{Sea CV} = \sigma_{\text{sea}} / \mu_{\text{sea}}$) giảm mạnh trên cả 5 ảnh:
  - `sentinel_0.png`: giảm **$63.8\%$** (từ $0.4649$ xuống $0.1683$).
  - `sentinel_1.png`: giảm **$58.3\%$** (từ $0.2867$ xuống $0.1195$).
  - `sentinel_25.png`: giảm **$53.1\%$** (từ $0.3583$ xuống $0.1682$).
  - `palsar_1.png`: giảm **$49.1\%$** (từ $0.2906$ xuống $0.1480$).

### Lời thoại gợi ý khi chiếu Cell 3
> *"Cell 3 cho thấy sự thay đổi mang tính quyết định của bước lọc Lee 7x7. Nhìn vào cột thứ 2 (bản đồ trọng số W) và cột thứ 4 (bản đồ sai khác |I - I_f|), ta thấy bộ lọc Lee hoạt động cực kỳ thông minh: nó chỉ triệt tiêu nhiễu hạt ở các vùng đồng nhất và giữ nguyên hình thái biên vết dầu. Nhìn sang cột thứ 5, histogram màu xanh sau khi lọc đã co gọn lại, giúp giảm từ 49% đến hơn 63% hệ số biến thiên nhiễu trên mặt biển, tạo tiền đề lý tưởng cho bước phân ngưỡng."*

---

## 4. Thành Phần 4 (Cell 4 / Stage 3) — Phân Ngưỡng Toàn Cục Otsu ($I_f < t^*$)

### Cơ sở toán học
Thuật toán Otsu tự động tìm ngưỡng tối ưu $t^* \in [0, 1]$ trên histogram 256 mức xám của ảnh đã lọc $I_f$ sao cho phương sai giữa hai lớp (lớp tối $\omega_0$ và lớp nền sáng $\omega_1$) đạt cực đại:
$$t^* = \arg\max_{t \in [0, 1]} \sigma_B^2(t) = \omega_0(t)\omega_1(t)\big[\mu_0(t) - \mu_1(t)\big]^2$$
đi kèm hệ số tách biệt hai đỉnh $\eta = \sigma_B^2(t^*) / \sigma_T^2 \in [0, 1]$.

### Hướng dẫn chỉ hình trên Output Cell 4 (4 cột trực quan)
1. **Cột 1 (`Lee 7x7 I_f`):** Ảnh đầu vào của bộ phân ngưỡng.
2. **Cột 2 (`Histogram & Otsu`):** Phân bố thực tế của pixel dầu (màu đỏ) và pixel biển (màu xanh) cùng vạch đứt màu đen chỉ vị trí ngưỡng $t^*$. Ngưỡng $t^*$ luôn rơi đúng vào giao điểm phân tách hai phân bố với chỉ số tách biệt $\eta$ cao ($0.60 \to 0.85$).
3. **Cột 3 (`Otsu on Raw SAR`):** Minh họa đối chứng nếu áp dụng Otsu trực tiếp lên ảnh gốc chưa qua lọc Lee — mặt nạ bị vỡ vụn thành hàng trăm đến hàng nghìn đốm nhỏ.
4. **Cột 4 (`Otsu on Lee 7x7`):** Mặt nạ nhị phân $B(x, y) = [I_f(x, y) < t^*]$ liền mạch, định hình rõ các vùng dầu ứng viên.

### Số liệu điểm nhấn từ Bảng Cell 4 (So sánh số vùng liên thông trước và sau khi có lọc Lee)
- `palsar_1.png`: Otsu trên ảnh thô sinh ra **$1,489$ vùng**, nhưng khi kết hợp Lee $7\times 7$ + Otsu chỉ còn **$20$ vùng** (giảm $98.6\%$ số mảnh nhiễu).
- `sentinel_25.png`: Giảm từ **$904$ vùng** (ảnh thô) xuống còn **$66$ vùng** (Lee + Otsu).
- `sentinel_0.png`: Giảm từ **$283$ vùng** xuống chỉ còn **$16$ vùng** với hệ số tách biệt $\eta = 0.8498$.

### Lời thoại gợi ý khi chiếu Cell 4
> *"Tại Cell 4, chúng em đặt cạnh nhau kết quả phân ngưỡng Otsu trên ảnh gốc (Cột 3) và Otsu trên ảnh đã lọc Lee 7x7 (Cột 4). Sự khác biệt là rất rõ ràng: trên ảnh `palsar_1.png`, nếu không có lọc Lee, Otsu tạo ra tới 1.489 mảnh nhiễu rời rạc; trong khi sau khi lọc Lee, số vùng liên thông giảm xuống chỉ còn 20 vùng với chỉ số tách biệt histogram η đạt 0.767. Vạch ngưỡng T* trên cột 2 cũng cắt chính xác ngay thung lũng giữa phân bố dầu màu đỏ và phân bố nước biển màu xanh."*

---

## 5. Thành Phần 5 (Cell 5 / Stage 4) — Tỉa Vùng Nhiễu Nhỏ ($\ge 64\text{ px}$) & Gán Nhãn 8-Liên Thông

### Cơ chế xử lý
- Sau phân ngưỡng Otsu, vẫn còn một số đốm tối cục bộ kích thước nhỏ do sóng lăn tăn hoặc nhiễu dư.
- Hệ thống áp dụng bước lọc diện tích tối thiểu `min_area = 64` pixel (không dùng phép đóng/mở hình thái để tránh làm biến dạng hoặc đứt gãy các dải dầu hẹp), sau đó chạy thuật toán **gán nhãn thành phần liên thông 8 hướng (8-Connected Component Labeling)** để tách rời từng đối tượng ứng viên $\{\Omega_1, \Omega_2, \dots, \Omega_K\}$.

### Hướng dẫn chỉ hình trên Output Cell 5 (4 cột trực quan)
1. **Cột 1 (`Before Pruning`):** Mặt nạ nhị phân ngay sau bước Otsu.
2. **Cột 2 (`Removed Specks <64px in Red`):** **Các đốm màu đỏ sáng** hiển thị chính xác những mảnh nhiễu nhỏ ($< 64\text{ px}$) bị bước này cắt bỏ, trên nền xám là các vùng lớn được giữ lại.
3. **Cột 3 (`Pruned Mask ≥64px`):** Mặt nạ ứng viên sạch $M_{\text{cand}}$.
4. **Cột 4 (`8-Connected Candidate Labels {Ω_i}`):** Bản đồ đa sắc (`nipy_spectral`), trong đó mỗi màu riêng biệt đại diện cho một đối tượng ứng viên $\Omega_i$ độc lập chuẩn bị đưa vào trích xuất đặc trưng học máy.

### Số liệu điểm nhấn từ Bảng Cell 5
- Tỷ lệ cắt giảm số vùng nhiễu nhỏ (`Region Reduction`):
  - `palsar_10.png`: Loại bỏ $146 / 151$ vùng nhiễu nhỏ (**giảm $96.7\%$ số vùng**), chỉ giữ lại đúng **$K = 5$ vùng ứng viên** lớn.
  - `sentinel_0.png`: Loại bỏ $14 / 16$ vùng nhỏ (**giảm $87.5\%$**), giữ lại đúng **$K = 2$ vùng dầu chính**.
  - `sentinel_1.png`: Loại bỏ $186 / 219$ vùng nhỏ (**giảm $84.9\%$**), còn $K = 33$ vùng ứng viên.
  - `sentinel_25.png`: Loại bỏ $40 / 66$ vùng nhỏ (**giảm $60.6\%$**), còn $K = 26$ vùng ứng viên.

### Lời thoại gợi ý khi chiếu Cell 5
> *"Sang Cell 5, để loại bỏ nốt các chấm nhiễu dư sau phân ngưỡng mà không làm biến dạng biên vết dầu, hệ thống thực hiện tỉa các vùng liên thông có diện tích dưới 64 pixel. Cột thứ 2 tô màu đỏ chính xác các đốm nhiễu đã bị loại bỏ. Nhờ bước này, từ 60% đến 96,7% số vùng nhiễu vụn đã bị xóa sổ hoàn toàn. Ở cột thứ 4, các vùng ứng viên còn lại được gán nhãn 8-liên thông thành từng đối tượng Ω_i có màu sắc riêng biệt để chuyển sang bước học máy."*

---

## 6. Thành Phần 6 (Cell 6 / Stage 5) — Trích Xuất 8 Đặc Trưng Vùng & Phân Loại Học Máy (`LinearSVM` & `CART`)

### Cơ sở toán học & 8 Đặc trưng vùng
Mỗi vùng ứng viên $\Omega_i$ được biểu diễn bởi vector đặc trưng $\mathbf{x}_i \in \mathbb{R}^8$ gồm 4 đặc trưng hình học và 4 đặc trưng bức xạ:
1. $f_0$ (`area_fraction`): Tỷ lệ diện tích vùng $A_i / (HW)$.
2. $f_1$ (`elongation`): Độ thuôn dài tính từ tỷ số trị riêng ma trận hiệp phương sai tọa độ $\sqrt{(\lambda_2 + \epsilon)/(\lambda_1 + \epsilon)}$.
3. $f_2$ (`extent`): Tỷ lệ lấp đầy khung bao chữ nhật $A_i / (W_i H_i)$.
4. $f_3$ (`complexity`): Độ phức tạp hình học chu vi – diện tích $P_i^2 / (4\pi A_i)$.
5. $f_4$ (`mean`): Cường độ tán xạ trung bình bên trong vùng $\mu_{\text{slick}}$.
6. $f_5$ (`std`): Độ lệch chuẩn cường độ nội vùng.
7. $f_6$ (`boundary_gradient`): Độ lớn gradient Sobel trung bình dọc theo biên $\partial\Omega_i$.
8. $f_7$ (`background_contrast`): Độ tương phản cục bộ so với vành đai nền giãn nở 5 pixel xung quanh:
   $$C_{\text{contrast}} = \frac{\mu_{\text{bg}} - \mu_{\text{slick}}}{|\mu_{\text{bg}}| + 10^{-6}}$$

Bộ phân loại **`LinearSVM`** tối ưu hàm mất mát Squared-Hinge có điều chuẩn $L_2$ ($C = 10.0$) bằng thuật toán **Nesterov Accelerated Gradient** (hội tụ sau 210 vòng lặp trên 1.262 vùng huấn luyện), song song với cây quyết định **`CART`** (`max_depth=3`, `min_leaf=5`).

### Hướng dẫn chỉ hình trên Output Cell 6 (4 cột trực quan + 2 bảng)
1. **Cột 1 (`All Candidates`):** Toàn bộ $K$ vùng ứng viên đầu vào.
2. **Cột 2 (`SVM Region Filter: Kept(Grn)/Rej(Red)`):** Bản đồ quyết định trực quan của `LinearSVM`:
   - **Vùng màu xanh lá (`Green`):** Các vùng có $\text{SVM Score} > 0$, được giữ lại là **Vết dầu thật (Oil)**.
   - **Vùng màu đỏ (`Red`):** Các vùng có $\text{SVM Score} \le 0$, bị bộ phân loại bác bỏ là **Báo động giả / Nhiễu nền (Look-Alike / Sea Clutter)**.
3. **Cột 3 (`CART Final Mask`):** Mặt nạ dự đoán cuối cùng của cây quyết định `CART`.
4. **Cột 4 (`LinearSVM Final Mask M̂(x,y)`):** Mặt nạ dự đoán cuối cùng của `LinearSVM`.

### Số liệu điểm nhấn từ 2 Bảng trong Cell 6
- Trên `sentinel_1.png` (ảnh có vùng tối giả lớn ở góc): Trong $33$ vùng ứng viên sau khi tỉa, `LinearSVM` đã **bác bỏ $31$ vùng báo động giả (màu đỏ)** và chỉ giữ lại $2$ vùng; `CART` bác bỏ $32$ vùng và giữ lại $1$ vùng.
- Trên `palsar_1.png`: Trong $9$ vùng ứng viên, `LinearSVM` **loại bỏ chính xác cả $4$ vùng nhiễu nền** và giữ lại đúng $5$ vùng dầu thật.
- **Bảng giải phẫu 8 đặc trưng trên `sentinel_25.png` (Bảng thứ 2 của Cell 6):**
  - Vùng $\Omega_2$ ($6,060\text{ px}$, độ thuôn `Elongation` $= 3.19$, tương phản nền `Bg Contrast` cao $= 0.5001$, trùng khớp GT $50.2\%$) đạt điểm $\text{SVM Score} = +3.0417 \implies$ **`KEEP (Oil)`**.
  - Ngược lại, các vùng $\Omega_3, \Omega_7, \Omega_8$ có cường độ trung bình cao hơn ($\approx 0.40$), độ tương phản nền yếu ($\approx 0.21 - 0.22$) và trùng khớp GT $0.0\%$ đều nhận điểm âm ($\text{SVM Score}$ từ $-0.1186$ đến $-0.4238$) $\implies$ **`REJECT (Clutter)`**.

### Lời thoại gợi ý khi chiếu Cell 6
> *"Cell 6 minh họa rõ nhất vai trò của Học máy dựa trên vùng. Thay vì phân loại từng pixel rời rạc, hệ thống trích xuất 8 đặc trưng hình học và bức xạ trên từng vùng ứng viên Ω_i. Trên cột thứ 2, màu xanh lá là các vùng được LinearSVM giữ lại làm dầu tràn, còn màu đỏ là các vùng tối giả bị SVM loại bỏ. Đặc biệt, bảng dữ liệu thứ hai bên dưới trích xuất trực tiếp vector đặc trưng và điểm quyết định SVM của từng vùng trên ảnh `sentinel_25.png`: những vùng dầu thật như Ω_1, Ω_2, Ω_6 có độ tương phản nền cao (0.28–0.50) và độ thuôn lớn đều nhận điểm SVM dương (+0.79 đến +3.04) và được giữ lại; trong khi các đốm nhiễu biển như Ω_3, Ω_7, Ω_8 (0% trùng với Ground Truth) có tương phản nền thấp quanh 0.22 đều nhận điểm âm và bị loại bỏ chính xác."*

---

## 7. Thành Phần 7 (Cell 7 / Stage 6) — Chuỗi Biến Đổi Tổng Hợp 6 Giai Đoạn & Bản Đồ Sai Số Cuối Cùng (`Error Map`)

### Ý nghĩa tổng kết
Cell 7 ghép toàn bộ hành trình của bức ảnh SAR thành một dải 6 cột liên tiếp từ trái sang phải, đi kèm bản đồ đối chiếu sai số pixel và bảng thống kê sự tiến bộ của các chỉ số qua từng giai đoạn.

### Hướng dẫn chỉ hình trên Output Cell 7 (Dải 6 cột từ trái qua phải)
1. **Cột 1 (`1. Raw`):** Ảnh SAR thô ban đầu.
2. **Cột 2 (`2. Lee 7x7 Filtered`):** Ảnh sau khi làm mịn nhiễu đốm, giữ biên.
3. **Cột 3 (`3. Otsu`):** Mặt nạ nhị phân phân ngưỡng toàn cục.
4. **Cột 4 (`4. Pruned ≥64px`):** Mặt nạ sau khi tỉa các mảnh nhiễu $< 64\text{ px}$.
5. **Cột 5 (`5. LinearSVM Final`):** Mặt nạ dự đoán cuối cùng sau khi lọc qua `LinearSVM`.
6. **Cột 6 (`6. Error Map: TP(G)/FP(R)/FN(B)`):**
   - **Màu xanh lá (`Green — TP`):** Điểm ảnh dầu tràn dự đoán đúng.
   - **Màu đỏ (`Red — FP`):** Điểm ảnh báo động giả còn sót lại.
   - **Màu xanh dương (`Blue — FN`):** Điểm ảnh dầu bị bỏ sót (thường là các mảnh dầu quá nhỏ hoặc quá mờ ở rìa).

### Số liệu điểm nhấn từ Bảng Tổng Kết Cell 7
| Ảnh mẫu | FP Objects (Stage 3: Otsu) | FP Objects (Stage 4: Pruned) | FP Objects (Stage 5: SVM) | Pixel IoU (Otsu $\to$ SVM) | Final Dice | Final Object F1 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `sentinel_1.png` | $219$ | $33$ | **$2$** | $0.0553 \to 0.0881$ | $0.1619$ | $0.0000$ |
| `sentinel_25.png` | $62$ | $22$ | **$17$** | $0.3987 \to 0.4194$ | $0.5909$ | $0.1778$ |
| `palsar_1.png` | $13$ | $2$ | **$0$** | $0.6791 \to 0.6821$ | **$0.8110$** | **$0.5263$** |
| `palsar_10.png` | $150$ | $4$ | **$4$** | $0.6381 \to 0.6481$ | **$0.7865$** | $0.3333$ |
| `sentinel_0.png` | $14$ | $0$ | **$0$** | $0.9237 \to 0.9252$ | **$0.9612$** | **$1.0000$** |

### Lời thoại gợi ý khi chiếu Cell 7 (Kết luận)
> *"Cuối cùng, Cell 7 tổng hợp toàn bộ 6 bước biến đổi trên cùng một khung hình để thấy rõ giá trị cộng hưởng của từng thành phần trong pipeline. Nhìn vào bảng số liệu, số đối tượng báo động giả (FP Objects) giảm theo cấp số nhân qua từng bước: chẳng hạn trên `sentinel_1.png`, báo động giả giảm từ 219 vùng (sau Otsu) xuống 33 vùng (sau khi tỉa ≥64px) và chỉ còn đúng 2 vùng sau LinearSVM; hay trên `palsar_1.png` và `sentinel_0.png`, báo động giả giảm về 0 hoàn toàn với hệ số Dice đạt lần lượt 0.811 và 0.961. Bản đồ sai số ở cột thứ 6 với sắc xanh lá (True Positive) chiếm chủ đạo khẳng định pipeline lai vừa nhẹ, vừa giải thích được tường minh từng bước biến đổi, vừa hoạt động hiệu quả trên cả hai băng tần radar Sentinel-1 và ALOS PALSAR."*

---

## 8. Gợi Ý Trả Lời Câu Hỏi Phản Biện (Q&A) Khi Demo Notebook

1. **Câu hỏi:** *Tại sao ở bước hậu xử lý (Cell 5), nhóm chỉ tỉa theo diện tích `min_area = 64` mà không dùng các phép đóng/mở hình thái học (Morphological Closing/Opening)?*
   - **Trả lời:** Như quan sát trên ảnh `sentinel_25.png` (Cell 2 & Cell 5), các vết dầu tràn ngoài khơi thường kéo dài thành các dải hẹp hoặc bị sóng gió xé lẻ. Nếu dùng phép Mở (Opening), các dải dầu mảnh sẽ bị xóa mất; nếu dùng phép Đóng (Closing), các vùng tối sát nhau sẽ bị dính chập làm sai lệch đặc trưng hình học (`elongation`, `complexity`) và giảm điểm ghép cặp 1-1 Hungarian. Tỉa thuần túy các vùng $< 64\text{ px}$ giúp loại bỏ $60\%–97\%$ đốm nhiễu mà vẫn giữ nguyên vẹn $100\%$ hình thái biên của các vùng ứng viên lớn.

2. **Câu hỏi:** *Đặc trưng nào đóng vai trò quan trọng nhất giúp `LinearSVM` phân biệt được vết dầu thật và vùng nhiễu tối ở Cell 6?*
   - **Trả lời:** Nhìn vào bảng phân tích đặc trưng của các vùng $\Omega_1 \dots \Omega_8$ ở cuối Cell 6, hai đặc trưng có sức phân biệt mạnh nhất là **Độ tương phản so với vành đai nền (`background_contrast`)** và **Gradient biên Sobel (`boundary_gradient`)** kết hợp với hình học (`elongation`, `complexity`). Vết dầu thật tạo ra sự sụt giảm tán xạ đột ngột so với vùng nước ngay sát rìa của nó (`Bg Contrast` từ $0.28$ đến $0.50$), trong khi vùng tối do gió yếu hoặc nhiễu nền chuyển tiếp mờ nhạt hơn (`Bg Contrast` chỉ quanh $0.21–0.22$), nên bị `LinearSVM` đánh điểm âm và loại bỏ.

3. **Câu hỏi:** *Tại sao trên mẫu `sentinel_1.png` ở Cell 7, mặc dù giảm được báo động giả từ 219 xuống 2 vùng nhưng `Pixel IoU` và `Object F1` vẫn thấp?*
   - **Trả lời:** Đây là trường hợp đặc trưng của chế độ R1 (vết dầu cực nhỏ chỉ chiếm $2.06\%$ diện tích ảnh), trong khi góc phải bên dưới của ảnh `sentinel_1.png` có một vùng biển lặng gió (look-alike) diện tích lớn và tối sâu hơn cả ngưỡng toàn cục Otsu. Điều này minh họa giới hạn tự nhiên của bộ phân ngưỡng toàn cục khi ảnh có vùng look-alike diện rộng, đồng thời làm nổi bật tính trung thực của thực nghiệm khi nhóm báo cáo đầy đủ cả các ca thành công cao (`sentinel_0.png` đạt $\text{F1}=1.0$, `palsar_1.png` đạt $\text{Dice}=0.811$) lẫn ca thách thức ở chế độ dầu cực nhỏ.
