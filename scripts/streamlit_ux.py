"""User-facing UI helpers for SAR oil spill segmentation."""
import io
import json

import numpy as np
from PIL import Image
import streamlit as st

from scripts.streamlit_service import MAX_UPLOAD


def preview(data):
    """Validate input image bytes and render a compact preview."""
    if not data:
        st.info('Chọn ảnh mẫu hoặc tải ảnh SAR (PNG/JPEG) để bắt đầu.')
        return False
    try:
        if len(data) > MAX_UPLOAD:
            raise ValueError('Ảnh vượt quá 16 MB.')
        with Image.open(io.BytesIO(data)) as image:
            if image.mode not in {'L', 'RGB', 'RGBA', 'P'}:
                raise ValueError('Cần ảnh hiển thị 8-bit (PNG/JPEG).')
            width, height = image.size
            if width * height > 1024 * 1024 or min(width, height) < 2:
                raise ValueError('Kích thước ảnh từ 2×2 đến tối đa 1.048.576 pixel.')
            image.load()
            st.image(image, caption=f'Xem trước · {width} × {height} px', width=256)
        return True
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        st.error(f'Không đọc được ảnh: {exc} Hãy chọn tệp PNG/JPEG 8-bit hợp lệ.')
        return False


def explain_config(selection):
    try:
        config = json.loads(selection.read_text(encoding='utf-8'))['config']
        filt = config['filter']['name'].upper()
        threshold = config['threshold']['name'].upper()
        st.caption(f'Chuỗi xử lý: Lọc {filt} → Ngưỡng {threshold} → 8 đặc trưng vùng → Phân lớp')
    except (OSError, KeyError, ValueError):
        st.caption('Không đọc được cấu hình mô hình.')


def result_summary(result):
    regions = result['metadata']['regions']
    oil = sum(bool(row['oil']) for row in regions)
    if oil:
        st.info(f'Mô hình phát hiện {oil}/{len(regions)} vùng nghi dầu (tô đỏ trên ảnh kết quả).')
    else:
        st.info(f'Mô hình không phát hiện vùng nghi dầu nào trong {len(regions)} vùng tối ứng viên.')


def metric_help(metrics):
    st.markdown(
        f"**Phát hiện đúng:** {metrics['tp']} vùng · "
        f"**Báo nhầm:** {metrics['fp']} vùng · "
        f"**Bỏ sót:** {metrics['fn']} vùng"
    )


def truth_comparison(result, data):
    with Image.open(io.BytesIO(data)) as image:
        truth = np.asarray(image.convert('L')) >= 128
    prediction = result['mask'].astype(bool)
    overlay = np.repeat(result['image'][..., None], 3, axis=2) * 0.35
    overlay[truth & prediction] = [0.0, 0.8, 0.65]
    overlay[prediction & ~truth] = [1.0, 0.55, 0.1]
    overlay[truth & ~prediction] = [0.65, 0.35, 1.0]
    left, right, _ = st.columns([1, 1, 0.5])
    left.image(truth.astype(float), caption='Nhãn tham chiếu (trắng = dầu)', width=320)
    right.image(
        overlay,
        caption='So sánh trực quan (xanh ngọc = đúng · cam = báo nhầm · tím = bỏ sót)',
        width=320,
    )
    st.caption(
        'Bản đồ màu thể hiện giao nhau theo pixel; chỉ số Precision/Recall/F1 được chấm theo đối tượng (IoU ≥ 0,5), không phải đếm pixel màu.'
    )


def feature_help():
    with st.expander('Ý nghĩa các cột đặc trưng'):
        st.markdown(
            '''- **Diện tích tỉ đối (`area_fraction`):** Tỉ lệ diện tích vùng trên toàn ảnh.
- **Độ thuôn dài (`elongation`):** Mức độ kéo dài của vết dầu.
- **Độ lấp đầy (`extent`):** Tỉ lệ lấp đầy khung chữ nhật bao quanh vùng.
- **Độ phức tạp biên (`complexity`):** Mức độ gấp khúc của đường viền.
- **Độ sáng TB / Độ lệch chuẩn (`mean` / `std`):** Cường độ phản xạ trung bình và độ đồng nhất bên trong vùng.
- **Gradient biên (`boundary_gradient`):** Độ sắc nét của ranh giới giữa vùng tối và nền biển.
- **Tương phản nền (`background_contrast`):** Độ chênh lệch cường độ so với vùng nước xung quanh.'''
        )
