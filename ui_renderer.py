"""
Bộ kết xuất HTML & Inline SVG độ phân giải cao cho ứng dụng phân loại ảnh vệ tinh EuroSAT.
- Hiển thị đúng tên lớp gốc trong bộ dữ liệu EuroSAT (AnnualCrop, Forest, ...).
- Chú giải 10 lớp tích hợp gọn trong cột 01 (ảnh minh họa + tên tiếng Anh in đậm + tên tiếng Việt nhạt hơn).
- Minh họa trích xuất đặc trưng hiển thị động đúng theo tổ hợp đang chọn (HSV / HSV + LBP / HSV + LBP + HOG).
"""

from __future__ import annotations

import base64
import html
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from vision_engine import CLASS_INFO

HERO_SCENE_PATH = Path(__file__).resolve().parent / "assets" / "eurosat_scene.jpg"
HERO_RENDERED_PATH = Path(__file__).resolve().parent / "assets" / "hero_rendered.jpg"
_CACHED_HERO_URI: str | None = None


def _load_patch_tile(rel_glob_dir: str, size: tuple[int, int], fallback_bgr: tuple[int, int, int]) -> np.ndarray:
    cls_dir = Path(__file__).resolve().parent.parent / "Dataset" / "EuroSAT" / rel_glob_dir
    if cls_dir.is_dir():
        files = sorted(cls_dir.glob("*.jpg"))
        if files:
            raw = np.fromfile(str(files[min(12, len(files) - 1)]), dtype=np.uint8)
            im = cv2.imdecode(raw, cv2.IMREAD_COLOR)
            if im is not None:
                return cv2.resize(im, size, interpolation=cv2.INTER_NEAREST)
    out = np.empty((size[1], size[0], 3), dtype=np.uint8)
    out[:] = fallback_bgr
    return out


def _get_hero_scene_uri() -> str:
    """Ghép dải ảnh vệ tinh có lưới tọa độ mảnh hai cánh + ảnh chú thích 5 lớp ở trung tâm phải."""
    global _CACHED_HERO_URI
    if _CACHED_HERO_URI is not None:
        return _CACHED_HERO_URI
    if not (Path(__file__).resolve().parent.parent / "Dataset" / "EuroSAT").is_dir() and HERO_RENDERED_PATH.is_file():
        raw_b64 = base64.b64encode(HERO_RENDERED_PATH.read_bytes()).decode("ascii")
        _CACHED_HERO_URI = f"data:image/jpeg;base64,{raw_b64}"
        return _CACHED_HERO_URI
    if not HERO_SCENE_PATH.is_file():
        return ""

    bgr = cv2.imread(str(HERO_SCENE_PATH), cv2.IMREAD_COLOR)
    if bgr is None:
        return ""

    target_h = 264
    half_h = target_h // 2
    scale = target_h / bgr.shape[0]
    scene_w = int(round(bgr.shape[1] * scale))
    scene = cv2.resize(bgr, (scene_w, target_h), interpolation=cv2.INTER_AREA)

    pad_l, pad_r = 156, 156
    l_top = _load_patch_tile("River", (pad_l, half_h), (48, 62, 26))
    l_bot = _load_patch_tile("Forest", (pad_l, target_h - half_h), (38, 52, 22))
    left_mosaic = np.vstack([l_top, l_bot])

    r_top = _load_patch_tile("Forest", (pad_r, half_h), (34, 46, 20))
    r_bot = _load_patch_tile("SeaLake", (pad_r, target_h - half_h), (48, 34, 16))
    right_mosaic = np.vstack([r_top, r_bot])

    canvas = np.hstack([left_mosaic, scene, right_mosaic]).astype(np.float32)
    total_w = canvas.shape[1]

    pine_bgr = np.array([44.0, 58.0, 19.0], dtype=np.float32)
    x_l = np.linspace(0.0, 1.0, pad_l, dtype=np.float32)
    alpha_l = (0.5 - 0.5 * np.cos(np.pi * x_l)) * 0.62
    for c in range(3):
        canvas[:, :pad_l, c] = (1.0 - alpha_l)[None, :] * pine_bgr[c] + alpha_l[None, :] * canvas[:, :pad_l, c]

    dark_bgr = np.array([34.0, 40.0, 14.0], dtype=np.float32)
    canvas[:, pad_l + scene_w :, :] = canvas[:, pad_l + scene_w :, :] * 0.48 + dark_bgr[None, None, :] * 0.52

    out_u8 = np.clip(canvas, 0, 255).astype(np.uint8)
    grid_mask = np.zeros((target_h, total_w), dtype=np.float32)
    grid_mask[:, ::26] = 1.0
    grid_mask[::26, :] = 1.0
    w_profile = np.ones(total_w, dtype=np.float32) * 0.085
    w_profile[pad_l : pad_l + scene_w] = 0.0
    w_profile[:60] *= np.linspace(0.0, 1.0, 60, dtype=np.float32)
    blend_grid = (grid_mask * w_profile[None, :])[..., None]
    out_u8 = np.clip(out_u8.astype(np.float32) * (1.0 - blend_grid) + 255.0 * blend_grid, 0, 255).astype(np.uint8)

    ok, buf = cv2.imencode(".jpg", out_u8, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    if not ok:
        return ""
    _CACHED_HERO_URI = f"data:image/jpeg;base64,{base64.b64encode(buf.tobytes()).decode('ascii')}"
    return _CACHED_HERO_URI


def render_topbar() -> str:
    scene_uri = _get_hero_scene_uri()
    scene_img_html = (
        f'<img class="es-hero-scene-img" src="{scene_uri}" alt="Minh họa các lớp đất vệ tinh EuroSAT" />'
        if scene_uri
        else ""
    )
    return f"""
    <header class="es-hero-banner">
      <div class="es-hero-content">
        <div class="es-hero-eyebrow">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#9ED0BA" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="7"></circle>
            <ellipse cx="12" cy="12" rx="11" ry="4.2" transform="rotate(-24 12 12)"></ellipse>
          </svg>
          <span>EUROSAT</span>
        </div>
        <h1>Phân loại lớp phủ bề mặt Trái Đất<br>qua ảnh vệ tinh</h1>
        <p>Quan sát đặc trưng ảnh, xem dự đoán và đối chiếu kết quả giữa các mô hình.</p>
      </div>

      <div class="es-hero-visual">
        {scene_img_html}
        <span class="es-hero-corner-tag mono-num">64 × 64 PX / 10 LỚP</span>
      </div>
    </header>
    """


def render_card_header(step_num: str | None, title: str, subtitle: str) -> str:
    step_html = f'<div class="es-step-num">{html.escape(step_num)}</div>' if step_num else ""
    return f"""
    <div class="es-card-head">
      <div class="es-card-head-left">
        {step_html}
        <div>
          <h2 class="es-card-title">{html.escape(title)}</h2>
          <p class="es-card-sub">{html.escape(subtitle)}</p>
        </div>
      </div>
    </div>
    """


def render_inline_class_legend(sample_uris: dict[str, str]) -> str:
    """Chú giải 10 lớp đặt ngay bên dưới khung ảnh 01: hình minh họa + tên tiếng Anh in đậm + tên tiếng Việt nhạt hơn."""
    cards = []
    ordered = sorted(CLASS_INFO.items(), key=lambda kv: kv[1]["index"])
    for cname, info in ordered:
        uri = sample_uris.get(cname, "")
        img_html = (
            f'<img class="es-inline-legend-thumb" src="{uri}" alt="{html.escape(cname)}" />'
            if uri
            else f'<div class="es-inline-legend-thumb" style="background:{info["color"]};"></div>'
        )
        cards.append(
            f"""
            <div class="es-inline-legend-card">
              {img_html}
              <div class="es-inline-legend-text">
                <div class="es-inline-legend-en" title="{html.escape(cname)}">
                  <span class="es-dot-sm" style="background:{info['color']};"></span>
                  <span>{html.escape(cname)}</span>
                </div>
                <div class="es-inline-legend-vi" title="{html.escape(info['vi'])}">{html.escape(info['vi'])}</div>
              </div>
            </div>
            """
        )

    return f"""
    <div class="es-inline-legend-wrap">
      <div class="es-inline-legend-heading">10 lớp phủ bề mặt Trái Đất</div>
      <div class="es-inline-legend-grid">
        {''.join(cards)}
      </div>
    </div>
    """


def render_empty_result(ready: bool = False) -> str:
    if ready:
        title = "Ảnh đã sẵn sàng để phân tích"
        sub = "Chọn mô hình KNN, Random Forest hoặc SVM rồi nhấn «Phân tích ảnh vệ tinh»."
    else:
        title = "Chờ ảnh vệ tinh đầu vào"
        sub = "Tải một ảnh vệ tinh chuẩn bộ dữ liệu EuroSAT lên khung 01 để bắt đầu phân tích."
    return f"""
    <div class="es-result-box">
      <div class="es-empty-state">
        <div class="es-empty-icon">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="3" y="3" width="18" height="18" rx="3"></rect>
            <circle cx="8.5" cy="8.5" r="1.5"></circle>
            <path d="M21 15l-5-5L5 21"></path>
          </svg>
        </div>
        <div style="font-size:15px; font-weight:600; color:var(--text-primary);">{title}</div>
        <div style="font-size:12.5px; max-width:340px; line-height:1.45;">{sub}</div>
      </div>
    </div>
    """


def render_size_error_result(orig_shape: tuple[int, int]) -> str:
    h, w = orig_shape
    return f"""
    <div class="es-result-box">
      <div class="es-empty-state">
        <span class="es-badge es-badge-err">Sai kích thước chuẩn bộ dữ liệu ({w}×{h} px)</span>
        <div style="font-size:15px; font-weight:600; color:var(--text-primary); margin-top:4px;">
          Ảnh đầu vào không đúng kích thước gốc 64×64 px của EuroSAT
        </div>
        <div style="font-size:12.5px; max-width:400px; line-height:1.5; color:var(--text-secondary);">
          Vui lòng tải ảnh vệ tinh đúng kích thước chuẩn 64×64 px từ bộ dữ liệu EuroSAT để bảo toàn cấu trúc đặc trưng biên và kết cấu.
        </div>
      </div>
    </div>
    """


def _render_expanded_model_evidence(explanation: dict[str, Any]) -> str:
    """Khối bằng chứng nội tại chuyên sâu đặt bên trong Phần mở rộng cho cả KNN, Random Forest và SVM."""
    etype = explanation.get("type")

    # 1) KNN: Lưới K láng giềng gần nhất + tham số tối ưu
    if etype == "knn_neighbors":
        nbrs = explanation.get("neighbors", [])
        if not nbrs:
            return ""
        k_val = explanation["k_model"]
        weights_str = explanation.get("weights", "distance")
        cards = []
        for idx, n in enumerate(nbrs, 1):
            img_tag = f'<img src="{n["thumb"]}" alt="{html.escape(n["class_name"])}" />' if n.get("thumb") else ""
            cards.append(
                f'<div class="es-knn-card" title="#{idx} {html.escape(n["class_name"])} — d={n["dist"]:.2f}">'
                f"{img_tag}"
                f'<div class="es-knn-card-info">'
                f'  <div class="es-knn-card-cls">#{idx} {html.escape(n["class_name"])}</div>'
                f'  <div class="mono-num es-knn-card-dist">d = {n["dist"]:.2f}</div>'
                f"</div>"
                f"</div>"
            )
        return (
            f'<div class="es-knn-expanded-wrap">'
            f'  <div class="es-evidence-head">'
            f'    <span class="es-knn-expanded-title">Đối chiếu {k_val} láng giềng gần nhất</span>'
            f'    <div class="es-param-pills">'
            f'      <span class="es-param-chip mono-num">K = {k_val}</span>'
            f'      <span class="es-param-chip mono-num">{html.escape(explanation["metric"])}</span>'
            f'      <span class="es-param-chip mono-num">weights = {html.escape(weights_str)}</span>'
            f"    </div>"
            f"  </div>"
            f'  <div class="es-knn-grid-full">{"".join(cards)}</div>'
            f"</div>"
        )

    # 2) RANDOM FOREST: Thống kê phiếu bầu thực tế của 300 cây quyết định + tỷ trọng đặc trưng
    if etype == "rf_importance":
        n_trees = explanation["n_trees"]
        max_depth = explanation.get("max_depth")
        depth_str = "None" if max_depth is None else str(max_depth)
        min_split = explanation.get("min_samples_split", 2)

        vote_cards = []
        for v in explanation.get("tree_votes", []):
            vote_cards.append(
                f'<div class="es-rf-vote-card">'
                f'  <div class="es-rf-vote-top">'
                f'    <span style="display:inline-flex; align-items:center; gap:6px; font-weight:600; color:var(--text-primary);">'
                f'      <span class="es-dot-sm" style="background:{v["color"]};"></span>'
                f'      {html.escape(v["class_name"])}'
                f"    </span>"
                f'    <span class="mono-num es-rf-vote-count">{v["votes"]}/{n_trees} cây</span>'
                f"  </div>"
                f'  <div class="es-bar-track" style="height:6px; margin-top:5px;">'
                f'    <div class="es-bar-fill" style="width:{max(v["pct"], 1.5):.1f}%; background:{v["color"]};"></div>'
                f"  </div>"
                f"</div>"
            )

        return (
            f'<div class="es-knn-expanded-wrap">'
            f'  <div class="es-evidence-head">'
            f'    <span class="es-knn-expanded-title">Thống kê bầu phiếu của {n_trees} cây quyết định</span>'
            f'    <div class="es-param-pills">'
            f'      <span class="es-param-chip mono-num">trees = {n_trees}</span>'
            f'      <span class="es-param-chip mono-num">max_depth = {depth_str}</span>'
            f'      <span class="es-param-chip mono-num">min_split = {min_split}</span>'
            f"    </div>"
            f"  </div>"
            f'  <div class="es-rf-vote-grid">{"".join(vote_cards)}</div>'
            f"</div>"
        )

    # 3) SVM (LinearSVC): Bảng điểm khoảng cách siêu phẳng lưỡng cực (- / 0 / +)
    if etype == "svm_margin_decomp":
        c_val = explanation.get("C", 1.0)
        class_margins = explanation.get("class_margins", [])
        max_abs = max((abs(m["margin"]) for m in class_margins), default=1.0)
        max_abs = max(max_abs, 0.25)

        margin_rows = []
        for idx, m in enumerate(class_margins):
            val = m["margin"]
            ratio = min(abs(val) / max_abs, 1.0) * 50.0
            if val >= 0:
                bar_style = f"left:50%; width:{max(ratio, 1.2):.2f}%; background:{m['color']};"
                val_cls = "is-pos"
            else:
                bar_style = f"left:{50.0 - max(ratio, 1.2):.2f}%; width:{max(ratio, 1.2):.2f}%; background:#94A3B8;"
                val_cls = "is-neg"

            top_cls = "is-top1" if idx == 0 else ""
            margin_rows.append(
                f'<div class="es-svm-row {top_cls}">'
                f'  <div class="es-prob-label">'
                f'    <span class="es-dot-sm" style="background:{m["color"]};"></span>'
                f'    <span>{html.escape(m["class_name"])}</span>'
                f"  </div>"
                f'  <div class="es-bipolar-track">'
                f'    <div class="es-bipolar-zero"></div>'
                f'    <div class="es-bipolar-fill" style="{bar_style}"></div>'
                f"  </div>"
                f'  <div class="mono-num es-svm-score {val_cls}">{val:+.2f}</div>'
                f"</div>"
            )

        return (
            f'<div class="es-knn-expanded-wrap">'
            f'  <div class="es-evidence-head">'
            f'    <span class="es-knn-expanded-title">Điểm khoảng cách tới 10 siêu phẳng One-vs-Rest (w·z + b)</span>'
            f'    <div class="es-param-pills">'
            f'      <span class="es-param-chip mono-num">LinearSVC</span>'
            f'      <span class="es-param-chip mono-num">C = {c_val:g}</span>'
            f"    </div>"
            f"  </div>"
            f'  <div class="es-svm-list">{"".join(margin_rows)}</div>'
            f"</div>"
        )

    return ""


def _render_prob_row(item: dict[str, Any]) -> str:
    pct = item["prob"] * 100.0
    w_pct = max(pct, 1.2) if pct > 0.05 else 0.0
    top_cls = "is-top1" if item["rank"] == 1 else ""
    return (
        f'<div class="es-prob-row {top_cls}">'
        f'  <div class="es-prob-label" title="{html.escape(item["class_name"])} — {html.escape(item["vi_name"])}">'
        f'    <span class="es-dot-sm" style="background:{item["color"]};"></span>'
        f'    <span>{html.escape(item["class_name"])}</span>'
        f"  </div>"
        f'  <div class="es-bar-track">'
        f'    <div class="es-bar-fill" style="width:{w_pct:.2f}%; background:{item["color"]};"></div>'
        f"  </div>"
        f'  <div class="es-prob-pct">{pct:.1f}%</div>'
        f"</div>"
    )


def render_prediction_result(pred: dict[str, Any], gt_info: dict[str, Any] | None) -> str:
    p_cls = pred["pred_class"]
    cinfo = CLASS_INFO[p_cls]
    conf_pct = pred["confidence"] * 100.0

    # Huy hiệu đối chiếu nhãn thực tế
    if gt_info:
        gt_cls = gt_info["class_name"]
        if gt_cls == p_cls:
            match_badge = (
                f'<span class="es-badge es-badge-ok">✓ Đối chiếu chính xác · Nhãn thực tế: {html.escape(gt_cls)}</span>'
            )
        else:
            match_badge = (
                f'<span class="es-badge es-badge-err">✗ Đối chiếu sai · Nhãn thực tế: {html.escape(gt_cls)}</span>'
            )
    else:
        match_badge = '<span class="es-badge es-badge-neutral">Ảnh tải lên ngoài danh mục đối chiếu</span>'

    ranked = pred.get("ranked_classes", pred["top5"])
    first_5_html = "".join(_render_prob_row(it) for it in ranked[:5])
    rest_5_html = "".join(_render_prob_row(it) for it in ranked[5:10])

    explanation = pred.get("explanation", {})
    expanded_evidence_html = _render_expanded_model_evidence(explanation)

    etype = explanation.get("type")
    if etype == "knn_neighbors":
        k_val = explanation["k_model"]
        open_label = f"Xem thêm 5 lớp còn lại & {k_val} láng giềng gần nhất (K={k_val})"
    elif etype == "rf_importance":
        n_trees = explanation["n_trees"]
        open_label = f"Xem thêm 5 lớp còn lại & bầu phiếu của {n_trees} cây quyết định"
    elif etype == "svm_margin_decomp":
        c_val = explanation.get("C", 1.0)
        open_label = f"Xem thêm 5 lớp còn lại & điểm siêu phẳng (C={c_val:g})"
    else:
        open_label = "Xem thêm 5 lớp còn lại"

    expand_block_html = f"""
    <details class="es-more-details">
      <summary class="es-more-btn">
        <span class="es-more-label-closed">{html.escape(open_label)}</span>
        <span class="es-more-label-open">Thu gọn chi tiết</span>
        <svg class="es-more-chevron" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="6 9 12 15 18 9"></polyline>
        </svg>
      </summary>
      <div class="es-more-body">
        <div class="es-top5-list">
          {rest_5_html}
        </div>
        {expanded_evidence_html}
      </div>
    </details>
    """

    return f"""
    <div class="es-result-box">
      <div>
        <div class="es-pred-header">
          <div class="es-pred-main">
            <div class="es-swatch-lg" style="background:{cinfo['color']};"></div>
            <div>
              <div class="es-kicker">Kết quả dự đoán</div>
              <div class="es-pred-name">{html.escape(p_cls)}</div>
              <div class="es-pred-vi-sub">{html.escape(cinfo['vi'])}</div>
            </div>
          </div>
          <div class="es-conf-block">
            <div class="es-kicker">Độ tin cậy</div>
            <div class="es-conf-value">{conf_pct:.1f}%</div>
          </div>
        </div>

        <div class="es-match-row">
          {match_badge}
        </div>

        <div class="es-top5-title">
          <span>Xác suất dự đoán từng lớp</span>
        </div>
        <div class="es-top5-list">
          {first_5_html}
        </div>

        {expand_block_html}
      </div>

      <div class="es-result-footer">
        <span class="mono-num">
          Thời gian suy luận: <strong>{pred['total_ms']:.2f} ms</strong>
          (Trích xuất {pred['extract_ms']:.2f} ms · Phân lớp {pred['predict_ms']:.2f} ms)
        </span>
      </div>
    </div>
    """


def _svg_hsv_histogram(v_hsv: list[float]) -> str:
    w, h = 360, 76
    vmax = max(max(v_hsv), 1e-4)
    bw = w / 96.0
    rects = []
    colors = ("#D9534F", "#2E9E6B", "#2B7BBA")
    for i, val in enumerate(v_hsv):
        ch = i // 32
        bh = (val / vmax) * (h - 16)
        x = i * bw
        y = (h - 14) - bh
        rects.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(bw-0.4, 1.8):.2f}" height="{max(bh, 0.8):.2f}" fill="{colors[ch]}" />')
    return f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="76" role="img" aria-label="Biểu đồ HSV">
      <line x1="0" y1="{h-14}" x2="{w}" y2="{h-14}" stroke="#CBD5E1" stroke-width="1" />
      <line x1="{w/3:.1f}" y1="2" x2="{w/3:.1f}" y2="{h-14}" stroke="#E2E8F0" stroke-dasharray="2,2" />
      <line x1="{2*w/3:.1f}" y1="2" x2="{2*w/3:.1f}" y2="{h-14}" stroke="#E2E8F0" stroke-dasharray="2,2" />
      {''.join(rects)}
      <text x="4" y="{h-2}" font-size="9.5" fill="#647687" font-family="JetBrains Mono, monospace">Hue</text>
      <text x="{w/3 + 4:.1f}" y="{h-2}" font-size="9.5" fill="#647687" font-family="JetBrains Mono, monospace">Saturation</text>
      <text x="{2*w/3 + 4:.1f}" y="{h-2}" font-size="9.5" fill="#647687" font-family="JetBrains Mono, monospace">Value</text>
    </svg>
    """


def _svg_lbp_histogram(v_lbp: list[float]) -> str:
    w, h = 360, 76
    scaled = [val ** 0.65 for val in v_lbp]
    vmax = max(max(scaled), 1e-4)
    bw = w / 256.0
    rects = []
    for i, sval in enumerate(scaled):
        bh = (sval / vmax) * (h - 16)
        if bh < 0.5:
            continue
        x = i * bw
        y = (h - 14) - bh
        rects.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(bw, 1.1):.2f}" height="{bh:.2f}" fill="#334554" />')
    return f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="76" role="img" aria-label="Biểu đồ LBP">
      <line x1="0" y1="{h-14}" x2="{w}" y2="{h-14}" stroke="#CBD5E1" stroke-width="1" />
      {''.join(rects)}
      <text x="4" y="{h-2}" font-size="9.5" fill="#647687" font-family="JetBrains Mono, monospace">Phân bố mã nhị phân cục bộ LBP (P=8, R=1, chuẩn hóa L1)</text>
    </svg>
    """


def _svg_hog_orientations(orient_energy: list[float]) -> str:
    w, h = 360, 76
    vmax = max(max(orient_energy), 1e-4)
    angles = ["0°", "20°", "40°", "60°", "80°", "100°", "120°", "140°", "160°"]
    slot = w / 9.0
    elems = []
    for i, val in enumerate(orient_energy):
        bh = (val / vmax) * (h - 20)
        bx = i * slot + 6
        bw = slot - 12
        by = (h - 15) - bh
        elems.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{max(bh, 1.5):.1f}" rx="2" fill="#164E43" />')
        elems.append(
            f'<text x="{i*slot + slot/2:.1f}" y="{h-2}" text-anchor="middle" font-size="9" fill="#647687" font-family="JetBrains Mono, monospace">{angles[i]}</text>'
        )
    return f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="76" role="img" aria-label="Phân bố năng lượng 9 hướng HOG">
      <line x1="0" y1="{h-15}" x2="{w}" y2="{h-15}" stroke="#CBD5E1" stroke-width="1" />
      {''.join(elems)}
    </svg>
    """


def render_feature_diagnostics(diag: dict[str, Any] | None, pred: dict[str, Any] | None = None) -> str:
    """Chỉ hiển thị trực quan đúng những khối đặc trưng thuộc mô hình đang chọn (HSV / HSV+LBP / HSV+LBP+HOG)."""
    if not diag:
        return """
        <div style="padding:26px; text-align:center; color:var(--text-muted); background:var(--bg-subtle); border-radius:14px; border:1px solid var(--border-card); font-size:13px;">
          Khi nhấn <strong>«Phân tích ảnh vệ tinh»</strong>, hệ thống sẽ minh họa trực quan các đặc trưng tương ứng với mô hình đã chọn ngay tại đây.
        </div>
        """

    active = set(diag["active_cols"])
    blocks: list[str] = []

    if "HSV" in active:
        hm = diag["hsv_means"]
        blocks.append(
            f"""
            <div class="es-feat-card">
              <div class="es-feat-head">
                <div>
                  <div class="es-feat-name">Đặc trưng màu sắc HSV</div>
                  <div class="es-feat-sub">Tách kênh Hue · Saturation · Value (64×64 px)</div>
                </div>
              </div>
              <div class="es-feat-visuals">
                <div class="es-vis-tile">
                  <img src="{diag['rgb_uri']}" alt="RGB gốc" />
                  <span class="es-vis-caption">RGB gốc</span>
                </div>
                <div class="es-vis-tile">
                  <img src="{diag['hue_uri']}" alt="Kênh Hue" />
                  <span class="es-vis-caption">Hue ({hm['H']:.0f})</span>
                </div>
                <div class="es-vis-tile">
                  <img src="{diag['sat_uri']}" alt="Kênh Saturation" />
                  <span class="es-vis-caption">Sat ({hm['S']:.0f})</span>
                </div>
                <div class="es-vis-tile">
                  <img src="{diag['val_uri']}" alt="Kênh Value" />
                  <span class="es-vis-caption">Val ({hm['V']:.0f})</span>
                </div>
              </div>
              {_svg_hsv_histogram(diag['v_hsv'])}
            </div>
            """
        )

    if "LBP" in active:
        blocks.append(
            f"""
            <div class="es-feat-card">
              <div class="es-feat-head">
                <div>
                  <div class="es-feat-name">Đặc trưng kết cấu LBP</div>
                  <div class="es-feat-sub">Ảnh xám · LBP cổ điển (P=8, R=1)</div>
                </div>
              </div>
              <div class="es-feat-visuals">
                <div class="es-vis-tile">
                  <img src="{diag['gray_uri']}" alt="Ảnh xám" />
                  <span class="es-vis-caption">Grayscale</span>
                </div>
                <div class="es-vis-tile">
                  <img src="{diag['lbp_uri']}" alt="Bản đồ LBP" />
                  <span class="es-vis-caption">Bản đồ LBP</span>
                </div>
                <div class="es-feat-desc">
                  Biểu diễn độ nhám và quy luật lặp vi mô của bề mặt ảnh vệ tinh.
                </div>
              </div>
              {_svg_lbp_histogram(diag['v_lbp'])}
            </div>
            """
        )

    if "HOG" in active:
        blocks.append(
            f"""
            <div class="es-feat-card">
              <div class="es-feat-head">
                <div>
                  <div class="es-feat-name">Đặc trưng hình thái biên HOG</div>
                  <div class="es-feat-sub">Ảnh xám · Cell 8×8 · Block 2×2 · 9 hướng</div>
                </div>
              </div>
              <div class="es-feat-visuals">
                <div class="es-vis-tile">
                  <img src="{diag['gray_uri']}" alt="Ảnh xám" />
                  <span class="es-vis-caption">Grayscale</span>
                </div>
                <div class="es-vis-tile">
                  <img src="{diag['hog_uri']}" alt="Trường hướng HOG" />
                  <span class="es-vis-caption">Trường gradient</span>
                </div>
                <div class="es-feat-desc">
                  Nắm bắt cấu trúc biên cạnh định hướng như đường cao tốc, bờ sông, thửa ruộng.
                </div>
              </div>
              {_svg_hog_orientations(diag['hog_orient_energy'])}
            </div>
            """
        )

    n_cols = max(1, min(3, len(blocks)))
    return f"""
    <div class="es-feat-grid es-feat-cols-{n_cols}">
      {''.join(blocks)}
    </div>
    """


def render_comparison_table(
    rows: list[dict[str, Any]] | None,
    selected_model_id: str | None = None,
    gt_info: dict[str, Any] | None = None,
) -> str:
    if not rows:
        return ""

    votes: dict[str, int] = {}
    for r in rows:
        votes[r["pred_class"]] = votes.get(r["pred_class"], 0) + 1
    top_vote_cls, top_vote_cnt = max(votes.items(), key=lambda kv: kv[1])

    gt_cls = gt_info["class_name"] if gt_info else None
    correct_cnt = sum(1 for r in rows if gt_cls and r["pred_class"] == gt_cls)

    total_models = len(rows)
    summary_right = (
        f'<span class="es-badge es-badge-ok">Khớp nhãn thực tế ({html.escape(gt_cls)}): {correct_cnt}/{total_models} mô hình</span>'
        if gt_cls
        else f'<span class="es-badge es-badge-neutral">Đồng thuận cao nhất: {html.escape(top_vote_cls)} ({top_vote_cnt}/{total_models} mô hình)</span>'
    )

    body_trs = []
    for r in rows:
        is_sel = "is-selected-row" if r["id"] == selected_model_id else ""

        if gt_cls:
            if r["pred_class"] == gt_cls:
                verdict = '<span class="es-badge es-badge-ok">✓ Đúng</span>'
            else:
                verdict = '<span class="es-badge es-badge-err">✗ Sai</span>'
        else:
            verdict = '<span style="color:var(--text-muted); font-size:12px;">—</span>'

        body_trs.append(
            f'<tr class="{is_sel}">'
            f'  <td><strong>{html.escape(r["short_label"])}</strong></td>'
            f'  <td><span style="display:inline-flex; align-items:center; gap:7px; font-weight:600;">'
            f'      <span class="es-dot-sm" style="background:{r["color"]};"></span>'
            f'      {html.escape(r["pred_class"])}'
            f"  </span></td>"
            f"  <td>{verdict}</td>"
            f'  <td class="mono-num" style="font-weight:600;">{r["confidence"]*100:.1f}%</td>'
            f'  <td class="mono-num">{r["test_acc"]*100:.2f}% / {r["test_macro_f1"]:.4f}</td>'
            f'  <td class="mono-num">{r["total_ms"]:.2f} ms</td>'
            f"</tr>"
        )

    return f"""
    <div class="es-white-card" style="margin-top:16px;">
      <div class="es-card-head">
        <div>
          <h3 class="es-card-title">Bảng đối chiếu {total_models} mô hình trên cùng ảnh đầu vào</h3>
          <p class="es-card-sub">So sánh trực tiếp kết quả dự đoán, độ tin cậy và thời gian suy luận giữa KNN - HSV + LBP, RF - HSV + LBP và SVM - HSV + LBP + HOG.</p>
        </div>
        {summary_right}
      </div>
      <div class="es-comp-table-wrap">
        <table class="es-comp-table">
          <thead>
            <tr>
              <th>Mô hình</th>
              <th>Kết quả dự đoán</th>
              <th>Đối chiếu</th>
              <th>Độ tin cậy</th>
              <th>Test Acc / Macro-F1</th>
              <th>Thời gian suy luận</th>
            </tr>
          </thead>
          <tbody>
            {''.join(body_trs)}
          </tbody>
        </table>
      </div>
    </div>
    """
