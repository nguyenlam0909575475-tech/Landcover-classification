"""
Ứng dụng Web Demo Phân loại mục đích sử dụng đất qua ảnh vệ tinh (EuroSAT 64×64).
Xây dựng bằng Gradio 6, tập trung vào 3 cấu hình tối ưu của 3 thuật toán:
- KNN - HSV + LBP
- RF - HSV + LBP
- SVM - HSV + LBP + HOG
"""

from __future__ import annotations

import inspect
import os
from pathlib import Path
from typing import Any

# Đảm bảo Gradio kiểm tra startup-events trực tiếp trên localhost không bị kẹt qua HTTP Proxy hệ thống Windows
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
os.environ["no_proxy"] = "127.0.0.1,localhost"

import cv2
import gradio as gr
import numpy as np

from styles import CUSTOM_CSS, GOOGLE_FONTS_HEAD
from ui_renderer import (
    render_card_header,
    render_comparison_table,
    render_empty_result,
    render_feature_diagnostics,
    render_inline_class_legend,
    render_prediction_result,
    render_size_error_result,
    render_topbar,
)
from vision_engine import EuroSATInferenceHub

HUB = EuroSATInferenceHub()
QUICK_SAMPLES = HUB.get_quick_samples_by_class()
LEGEND_URIS = HUB.get_legend_samples()
MODEL_CHOICES = [label for label, _ in HUB.CHAMPION_MODELS]


def _read_rgb_from_filepath(filepath: str | None) -> np.ndarray | None:
    if not filepath or not os.path.isfile(filepath):
        return None
    raw_bytes = np.fromfile(filepath, dtype=np.uint8)
    bgr = cv2.imdecode(raw_bytes, cv2.IMREAD_COLOR)
    if bgr is None:
        return None
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def on_image_change(filepath: str | None):
    """Kiểm tra kích thước gốc 64×64 của ảnh vừa tải lên hoặc đặt về trạng thái chờ khi xóa ảnh."""
    if not filepath:
        return (
            render_empty_result(ready=False),
            render_feature_diagnostics(None, None),
            "",
        )

    rgb = _read_rgb_from_filepath(filepath)
    if rgb is None:
        return (
            render_empty_result(ready=False),
            render_feature_diagnostics(None, None),
            "",
        )

    patch, s_info = HUB.validate_and_prepare_patch(rgb, crop_mode="strict")
    if patch is None:
        h, w = s_info.get("orig_shape", rgb.shape[:2])
        return (
            render_size_error_result((h, w)),
            render_feature_diagnostics(None, None),
            "",
        )

    return (
        render_empty_result(ready=True),
        render_feature_diagnostics(None, None),
        "",
    )


def run_analysis(filepath: str | None, model_label: str):
    """Thực thi trích xuất đặc trưng tương ứng với mô hình đã chọn + dự đoán kết quả."""
    if not filepath:
        return (
            render_empty_result(ready=False),
            render_feature_diagnostics(None, None),
        )

    rgb = _read_rgb_from_filepath(filepath)
    if rgb is None:
        return (
            render_empty_result(ready=False),
            render_feature_diagnostics(None, None),
        )

    patch, s_info = HUB.validate_and_prepare_patch(rgb, crop_mode="strict")
    if patch is None:
        h, w = s_info.get("orig_shape", rgb.shape[:2])
        return (
            render_size_error_result((h, w)),
            render_feature_diagnostics(None, None),
        )

    fname = Path(filepath).name
    gt_info = HUB.lookup_ground_truth(fname)
    model_id = HUB.by_dropdown.get(model_label, "knn_2")

    pred = HUB.predict_single(patch, model_id)
    diag = HUB.extract_visual_diagnostics(patch, pred["meta"]["feature_cols"])

    result_html = render_prediction_result(pred, gt_info)
    feat_html = render_feature_diagnostics(diag, pred)
    return result_html, feat_html


def run_compare_all(filepath: str | None, model_label: str):
    """Chạy phân tích mô hình hiện tại kèm bảng đối chiếu đồng thời cả 3 mô hình."""
    result_html, feat_html = run_analysis(filepath, model_label)
    if not filepath:
        return result_html, feat_html, ""

    rgb = _read_rgb_from_filepath(filepath)
    if rgb is None:
        return result_html, feat_html, ""

    patch, _ = HUB.validate_and_prepare_patch(rgb, crop_mode="strict")
    if patch is None:
        return result_html, feat_html, ""

    fname = Path(filepath).name
    gt_info = HUB.lookup_ground_truth(fname)
    model_id = HUB.by_dropdown.get(model_label, "knn_2")
    comp_rows = HUB.compare_all_models(patch)
    comp_html = render_comparison_table(comp_rows, selected_model_id=model_id, gt_info=gt_info)
    return result_html, feat_html, comp_html


def build_demo() -> tuple[gr.Blocks, dict[str, Any]]:
    blocks_sig = inspect.signature(gr.Blocks.__init__).parameters
    blocks_kwargs: dict[str, Any] = {"title": "Phân loại lớp phủ bề mặt Trái Đất qua ảnh vệ tinh — EuroSAT"}
    launch_extras: dict[str, Any] = {}

    if "css" in blocks_sig:
        blocks_kwargs["css"] = CUSTOM_CSS
    else:
        launch_extras["css"] = CUSTOM_CSS

    if "head" in blocks_sig:
        blocks_kwargs["head"] = GOOGLE_FONTS_HEAD
    else:
        launch_extras["head"] = GOOGLE_FONTS_HEAD

    init_val = MODEL_CHOICES[0]  # KNN - HSV + LBP

    demo_root = Path(__file__).resolve().parent
    fallback_res = demo_root / "assets" / "legend_samples" / "Residential.jpg"
    init_sample_path = next(
        (s["abs_path"] for s in QUICK_SAMPLES if s["class_name"] == "Residential"),
        QUICK_SAMPLES[0]["abs_path"]
        if QUICK_SAMPLES
        else (str(fallback_res) if fallback_res.is_file() else None),
    )

    if init_sample_path:
        init_result_val, init_feat_val = run_analysis(init_sample_path, init_val)
    else:
        init_result_val = render_empty_result(ready=False)
        init_feat_val = render_feature_diagnostics(None, None)

    with gr.Blocks(**blocks_kwargs) as demo:
        # Thanh tiêu đề đầu trang
        gr.HTML(render_topbar())

        # Bố cục 2 ô trắng bao bọc đối xứng (01. Ảnh đầu vào | 02. Chọn mô hình & Kết quả)
        with gr.Row(equal_height=True):
            # ==================== CỘT 01: ẢNH ĐẦU VÀO & CHÚ GIẢI 10 LỚP ====================
            with gr.Column(scale=10, elem_classes=["es-white-card"]):
                gr.HTML(
                    render_card_header(
                        "01",
                        "Ảnh đầu vào",
                        "Tải ảnh vệ tinh chuẩn bộ dữ liệu EuroSAT (64×64 px)",
                    )
                )

                img_input = gr.Image(
                    value=init_sample_path,
                    type="filepath",
                    sources=["upload"],
                    height=186,
                    show_label=False,
                    elem_classes=["es-dropzone-wrap"],
                )

                upload_btn = gr.UploadButton(
                    "Tải ảnh lên",
                    file_types=["image"],
                    elem_classes=["es-upload-btn"],
                )

                # Chú giải 10 lớp mục đích sử dụng & lớp phủ mặt đất
                gr.HTML(render_inline_class_legend(LEGEND_URIS))

            # ==================== CỘT 02: CHỌN MÔ HÌNH & KẾT QUẢ ====================
            with gr.Column(scale=12, elem_classes=["es-white-card"]):
                gr.HTML(
                    render_card_header(
                        "02",
                        "Chọn mô hình",
                        "Ba cấu hình tối ưu của KNN, Random Forest và SVM",
                    )
                )

                model_choice = gr.Radio(
                    choices=MODEL_CHOICES,
                    value=init_val,
                    show_label=False,
                    container=False,
                    elem_classes=["es-segmented"],
                )

                with gr.Row():
                    analyze_btn = gr.Button("Phân tích ảnh vệ tinh", scale=3, elem_classes=["es-btn-primary"])
                    compare_btn = gr.Button("Đối chiếu 3 mô hình", scale=2, elem_classes=["es-btn-secondary"])

                result_panel_html = gr.HTML(init_result_val)

        # ==================== BẢNG ĐỐI CHIẾU 3 MÔ HÌNH ====================
        compare_panel_html = gr.HTML("")

        # ==================== KHỐI 03: TRÍCH XUẤT ĐẶC TRƯNG TRỰC QUAN ====================
        with gr.Column(elem_classes=["es-white-card"]):
            gr.HTML(
                render_card_header(
                    "03",
                    "Minh họa trích xuất đặc trưng trực quan",
                    "Hiển thị trực quan các đặc trưng hình ảnh tương ứng với mô hình vừa chạy.",
                )
            )
            feature_panel_html = gr.HTML(init_feat_val)

        # ==================== SỰ KIỆN TƯƠNG TÁC ====================
        upload_btn.upload(
            fn=lambda fp: (fp, *on_image_change(fp)),
            inputs=[upload_btn],
            outputs=[img_input, result_panel_html, feature_panel_html, compare_panel_html],
            show_progress="minimal",
        )

        img_input.upload(
            fn=on_image_change,
            inputs=[img_input],
            outputs=[result_panel_html, feature_panel_html, compare_panel_html],
            show_progress="minimal",
        )
        img_input.clear(
            fn=lambda: on_image_change(None),
            inputs=[],
            outputs=[result_panel_html, feature_panel_html, compare_panel_html],
            show_progress="hidden",
        )

        analyze_btn.click(
            fn=run_analysis,
            inputs=[img_input, model_choice],
            outputs=[result_panel_html, feature_panel_html],
            show_progress="minimal",
        )

        compare_btn.click(
            fn=run_compare_all,
            inputs=[img_input, model_choice],
            outputs=[result_panel_html, feature_panel_html, compare_panel_html],
            show_progress="minimal",
        )

    return demo, launch_extras


if __name__ == "__main__":
    app, extras = build_demo()
    port = int(os.environ.get("PORT", "7860"))
    demo_dir = Path(__file__).resolve().parent
    app.launch(
        server_name="127.0.0.1",
        server_port=port,
        allowed_paths=[
            str(demo_dir.parent / "Dataset"),
            str(demo_dir / "demo_cases"),
            str(demo_dir / "assets"),
        ],
        **extras,
    )
