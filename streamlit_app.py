"""Run with: uv run --frozen --extra web streamlit run streamlit_app.py."""
import importlib

import streamlit as st

from scripts import streamlit_ux as ux
from scripts.demo_engine import SELECTIONS
from scripts.streamlit_service import (
    ROOT,
    assess_bytes,
    download_zip,
    examples,
    fingerprint,
    infer_bytes,
)

ux = importlib.reload(ux)

st.set_page_config(page_title='Phát hiện dầu tràn SAR', page_icon='🌊', layout='wide')
st.markdown(
    '''<style>
    [data-testid="stMain"] { overflow-y: scroll; scrollbar-gutter: stable; }
    [data-testid="stMainBlockContainer"] { max-width: 1180px; padding-top: 2rem; }
    </style>''',
    unsafe_allow_html=True,
)
st.title('Phát hiện dầu tràn trên ảnh SAR')

with st.container(border=True):
    left_col, right_col = st.columns([2.4, 1], gap='large')

    with left_col:
        selection_name = st.selectbox('Mô hình xử lý', list(SELECTIONS))
        selection = SELECTIONS[selection_name]
        ux.explain_config(selection)

        source = st.radio('Nguồn ảnh', ['Ảnh mẫu có nhãn', 'Tải ảnh của bạn'], horizontal=True)
        data, truth, input_name = None, None, None
        if source == 'Ảnh mẫu có nhãn':
            rows = examples()
            if rows:
                chosen = st.selectbox('Chọn ảnh mẫu', rows, format_func=lambda r: r['id'])
                data = (ROOT / chosen['image']).read_bytes()
                truth = (ROOT / chosen['mask']).read_bytes()
                input_name = chosen['id']
            else:
                st.info('Chưa có ảnh mẫu trên máy. Bạn có thể chuyển sang "Tải ảnh của bạn".')
        else:
            uploaded = st.file_uploader('Ảnh SAR (PNG/JPEG, 8-bit, tối đa 16 MB)', type=['png', 'jpg', 'jpeg'])
            if uploaded:
                data, input_name = uploaded.getvalue(), uploaded.name
            truth_upload = st.file_uploader('Mask nhãn tham chiếu (tùy chọn, PNG)', type=['png'])
            if truth_upload:
                truth = truth_upload.getvalue()

    with right_col:
        valid_input = ux.preview(data)
        try:
            identity = fingerprint(data, selection) if valid_input else None
        except (OSError, ValueError, KeyError) as exc:
            st.error(f'Không đọc được cấu hình hoặc mô hình: {exc}')
            identity = None

        if st.session_state.get('identity') != identity:
            st.session_state.pop('result', None)
            st.session_state['identity'] = identity

        if st.button('Phân tích ảnh', type='primary', width='stretch', disabled=identity is None):
            try:
                with st.spinner('Đang xử lý ảnh...'):
                    result = infer_bytes(data, selection)
                    result['metadata']['input_file'] = input_name
                    st.session_state['result'] = result
            except (OSError, ValueError, RuntimeError) as exc:
                st.error(f'Không thể phân tích: {exc}')

result = st.session_state.get('result')
if result is not None:
    st.subheader('Kết quả phân tích')
    ux.result_summary(result)

    regions = result['metadata']['regions']
    summary_cols = st.columns(3)
    summary_cols[0].metric('Vùng ứng viên', len(regions))
    summary_cols[1].metric('Vùng nghi dầu', sum(bool(r['oil']) for r in regions))
    summary_cols[2].metric('Thời gian xử lý', f"{result['metadata']['seconds_including_preview']:.3f} s")

    visual_tab, eval_tab, feature_tab = st.tabs(['Ảnh từng bước', 'Đối chiếu nhãn', 'Đặc trưng vùng'])

    with visual_tab:
        step_cols = st.columns(5)
        for col, (key, caption) in zip(
            step_cols,
            [
                ('image', '1. Ảnh đầu vào'),
                ('filtered', '2. Sau lọc nhiễu'),
                ('candidates', '3. Vùng tối ứng viên'),
                ('mask', '4. Mask phân đoạn'),
                ('overlay', '5. Vùng nghi dầu (đỏ)'),
            ],
        ):
            col.image(result[key].astype(float), caption=caption, clamp=True, width=190)

    evaluation = None
    with eval_tab:
        if truth:
            try:
                evaluation = assess_bytes(result, truth)
                metrics = evaluation['metrics']
                metric_cols = st.columns(3)
                for col, (key, label) in zip(
                    metric_cols,
                    [('precision', 'Precision'), ('recall', 'Recall'), ('f1', 'F1-score')],
                ):
                    value = metrics[key]
                    col.metric(label, 'Không xác định' if value is None else f'{value:.4f}')
                ux.metric_help(metrics)
                ux.truth_comparison(result, truth)
            except (OSError, ValueError) as exc:
                st.error(f'Không thể đối chiếu mask: {exc}')
        else:
            st.info('Chưa có mask tham chiếu cho ảnh này.')

    with feature_tab:
        st.dataframe(
            [{'id': r['id'], 'oil': r['oil'], 'score': r['score'], **r['features']} for r in regions],
            hide_index=True,
            width='stretch',
            column_config={
                'id': st.column_config.NumberColumn('Vùng', format='%d'),
                'oil': st.column_config.CheckboxColumn('Nghi dầu'),
                'score': st.column_config.NumberColumn('Điểm phân lớp', format='%.3f'),
                'area_fraction': st.column_config.NumberColumn('Diện tích tỉ đối', format='%.4f'),
                'elongation': st.column_config.NumberColumn('Độ thuôn dài', format='%.3f'),
                'extent': st.column_config.NumberColumn('Độ lấp đầy', format='%.3f'),
                'complexity': st.column_config.NumberColumn('Độ phức tạp biên', format='%.3f'),
                'mean': st.column_config.NumberColumn('Độ sáng TB', format='%.3f'),
                'std': st.column_config.NumberColumn('Độ lệch chuẩn', format='%.3f'),
                'boundary_gradient': st.column_config.NumberColumn('Gradient biên', format='%.3f'),
                'background_contrast': st.column_config.NumberColumn('Tương phản nền', format='%.3f'),
            },
        )
        ux.feature_help()

    st.download_button(
        'Tải kết quả (ZIP)',
        download_zip(result, evaluation),
        file_name='sar_result.zip',
        mime='application/zip',
    )
