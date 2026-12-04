"""
Engine Thị giác máy tính & Suy luận cho EuroSAT Land-Use / Land-Cover Classification.
Đảm bảo khớp tuyệt đối toán học 100% với cs231-all-zscore.ipynb:
- Ảnh đầu vào chuẩn gốc 64×64×3 uint8 (không nội suy / không resize làm sai lệch HOG).
- Trích xuất đặc trưng:
    * HSV: 3 kênh × 32 bins = 96 chiều (chuẩn hóa L1 từng kênh)
    * LBP: Grayscale, P=8, R=1, method='default' = 256 chiều (chuẩn hóa L1)
    * HOG: Grayscale, 9 hướng, cell 8×8, block 2×2, L2-Hys = 1.764 chiều
- Chuẩn hóa toàn cục: StandardScaler (Z-score: μ=0, σ=1) nằm trong Pipeline.
"""

from __future__ import annotations

import base64
import html
import json
import time
from pathlib import Path
from typing import Any

import cv2
import joblib
import numpy as np
import pandas as pd
from scipy.special import softmax
from skimage.feature import hog, local_binary_pattern

DEMO_DIR = Path(__file__).resolve().parent
ROOT_DIR = DEMO_DIR.parent
ARTIFACTS_DIR = DEMO_DIR / "artifacts"
DATA_DIR = ROOT_DIR / "Dataset" / "EuroSAT"

BINS = 32
HOG_PARAMS = dict(
    orientations=9,
    pixels_per_cell=(8, 8),
    cells_per_block=(2, 2),
    block_norm="L2-Hys",
)
LBP_P, LBP_R = 8, 1

# Bảng thông tin 10 lớp EuroSAT theo chuẩn viễn thám Sentinel-2 & CORINE Land Cover
CLASS_INFO: dict[str, dict[str, Any]] = {
    "AnnualCrop": {
        "index": 0,
        "vi": "Đất canh tác hàng năm",
        "short_vi": "Cây hàng năm",
        "color": "#D99B26",
        "tint": "#FCF5E6",
        "samples_total": 3000,
        "desc": "Ruộng lúa mì, ngô, lúa mạch theo mùa vụ; bề mặt phẳng chia ô thửa rõ rệt, phổ màu chuyển từ xanh non sang vàng đất.",
        "cues": "HSV: vàng đất / xanh sáng · HOG: biên thửa ruộng thẳng song song",
    },
    "Forest": {
        "index": 1,
        "vi": "Rừng tự nhiên",
        "short_vi": "Rừng tự nhiên",
        "color": "#1E5E3A",
        "tint": "#E6F2EC",
        "samples_total": 3000,
        "desc": "Thảm rừng rậm tán khép kín; độ sáng (Value) thấp, sắc lục đậm đồng nhất và kết cấu vi mô hạt nhỏ dày đặc từ vòm lá.",
        "cues": "HSV: lục sẫm hẹp · LBP: kết cấu tán lá đồng đều mật độ cao",
    },
    "HerbaceousVegetation": {
        "index": 2,
        "vi": "Thảm thực vật thân cỏ",
        "short_vi": "Thảm cỏ",
        "color": "#65A34E",
        "tint": "#EEF6EB",
        "samples_total": 3000,
        "desc": "Trảng cỏ tự nhiên, cây bụi thấp xen đất trống; kết cấu lốm đốm tự nhiên, không có ranh giới hình học nhân tạo.",
        "cues": "HSV: lục pha nâu nhạt · LBP: nhám vừa, ít biên thẳng trên HOG",
    },
    "Highway": {
        "index": 3,
        "vi": "Đường cao tốc",
        "short_vi": "Cao tốc",
        "color": "#52606D",
        "tint": "#EDF0F3",
        "samples_total": 2500,
        "desc": "Tuyến đường bộ lớn cắt ngang cảnh quan; nổi bật bởi dải tuyến tính hẹp có cường độ biên định hướng rất mạnh.",
        "cues": "HOG: hai biên thẳng chạy xuyên ảnh · Dễ nhầm với River nếu chỉ xét hình học",
    },
    "Industrial": {
        "index": 4,
        "vi": "Khu công nghiệp",
        "short_vi": "Công nghiệp",
        "color": "#7B618D",
        "tint": "#F2EEF5",
        "samples_total": 2500,
        "desc": "Nhà máy, kho bãi, mái tôn lớn phản xạ sáng mạnh (Value cao, Saturation thấp) kèm các khối chữ nhật kích thước lớn.",
        "cues": "HSV: xám trắng độ chói cao · HOG: góc vuông khối nhà xưởng rõ nét",
    },
    "Pasture": {
        "index": 5,
        "vi": "Đồng cỏ chăn nuôi",
        "short_vi": "Đồng cỏ",
        "color": "#8CC054",
        "tint": "#F2F8EA",
        "samples_total": 2000,
        "desc": "Bãi chăn thả gia súc được quy hoạch; sắc xanh dịu mịn, bề mặt mượt hơn rừng và đồng nhất hơn cây trồng lâu năm.",
        "cues": "HSV: lục tươi bão hòa vừa · LBP: bề mặt mịn, ít nhiễu hạt",
    },
    "PermanentCrop": {
        "index": 6,
        "vi": "Cây trồng lâu năm",
        "short_vi": "Cây lâu năm",
        "color": "#C87A3E",
        "tint": "#FAF0E8",
        "samples_total": 2500,
        "desc": "Vườn cây ăn quả, nho, ô-liu trồng thành hàng lối cố định; xuất hiện kết cấu chấm hạt lặp lại theo chu kỳ không gian.",
        "cues": "LBP: chu kỳ hạt tán cây xen nền đất · HSV: lục pha nâu đất",
    },
    "Residential": {
        "index": 7,
        "vi": "Khu dân cư",
        "short_vi": "Khu dân cư",
        "color": "#C94A38",
        "tint": "#FBECE9",
        "samples_total": 3000,
        "desc": "Mạng lưới mái nhà nhỏ, đường nội bộ và sân vườn đan xen dày đặc; tần suất biến thiên biên và kết cấu cục bộ cao nhất.",
        "cues": "LBP & HOG: mật độ cạnh đa hướng dày đặc · HSV: đa sắc mái ngói",
    },
    "River": {
        "index": 8,
        "vi": "Sông ngòi",
        "short_vi": "Sông ngòi",
        "color": "#2B8CBE",
        "tint": "#E8F4FA",
        "samples_total": 2500,
        "desc": "Dòng chảy uốn lượn cắt qua đất liền; dải nước có phổ màu xanh lam/lục trầm kèm hai bờ phân cách rõ với thảm thực vật.",
        "cues": "HSV: dải màu nước đặc trưng · HOG: biên uốn lượn dọc thân sông",
    },
    "SeaLake": {
        "index": 9,
        "vi": "Biển & Hồ",
        "short_vi": "Biển & Hồ",
        "color": "#164B7A",
        "tint": "#E6EEF5",
        "samples_total": 3000,
        "desc": "Mặt nước rộng đồng nhất gần như toàn khung 640×640m; phương sai gradient cực thấp và phổ màu tập trung ở lam-lục tối.",
        "cues": "HSV: đỉnh nhọn lam-lục sẫm · HOG: biên gần bằng 0 trên toàn ảnh",
    },
}


def encode_png_data_uri(arr: np.ndarray, scale_nearest: int = 1) -> str:
    """Mã hóa mảng RGB hoặc Grayscale uint8 sang Data URI PNG sắc nét không suy hao."""
    if arr.ndim == 2:
        vis = arr
    else:
        vis = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
    if scale_nearest > 1:
        h, w = vis.shape[:2]
        vis = cv2.resize(vis, (w * scale_nearest, h * scale_nearest), interpolation=cv2.INTER_NEAREST)
    ok, buf = cv2.imencode(".png", vis)
    if not ok:
        return ""
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def extract_hsv(rgb_img: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2HSV)
    out = np.empty(3 * BINS, dtype=np.float32)
    for c, upper in enumerate((180, 256, 256)):
        h = cv2.calcHist([hsv], [c], None, [BINS], [0, upper]).ravel()
        out[c * BINS : (c + 1) * BINS] = h / (h.sum() + 1e-7)
    return out


def extract_lbp_with_map(rgb_img: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    gray = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2GRAY)
    lbp_map = local_binary_pattern(gray, P=LBP_P, R=LBP_R, method="default").astype(np.uint8)
    h = np.bincount(lbp_map.ravel(), minlength=256).astype(np.float32)
    vec = h / (h.sum() + 1e-7)
    return vec, gray, lbp_map


def extract_hog_with_vis(rgb_img: np.ndarray, gray: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    if gray is None:
        gray = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2GRAY)
    vec, hog_vis = hog(gray, visualize=True, feature_vector=True, **HOG_PARAMS)
    # Chuẩn hóa ảnh hiển thị HOG sang uint8 rõ nét để quan sát cấu trúc cạnh
    vmax = float(np.percentile(hog_vis, 99.2)) if hog_vis.max() > 0 else 1.0
    hog_u8 = np.clip(hog_vis / max(vmax, 1e-6) * 255.0, 0, 255).astype(np.uint8)
    return vec.astype(np.float32), hog_u8


def extract_hog_fast(rgb_img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2GRAY)
    return hog(gray, visualize=False, feature_vector=True, **HOG_PARAMS).astype(np.float32)


class EuroSATInferenceHub:
    """Quản lý 9 mô hình Z-score, dữ liệu mẫu Test và suy luận trực tiếp."""

    CHAMPION_MODELS: list[tuple[str, str]] = [
        ("KNN - HSV + LBP", "knn_2"),
        ("RF - HSV + LBP", "rf_2"),
        ("SVM - HSV + LBP + HOG", "svm_3"),
    ]

    def __init__(self) -> None:
        reg_path = ARTIFACTS_DIR / "registry.json"
        if not reg_path.is_file():
            raise FileNotFoundError(
                f"Chưa tìm thấy {reg_path}. Hãy chạy 'python web_demo/prepare_models.py' trước."
            )
        self.registry: dict[str, Any] = json.loads(reg_path.read_text(encoding="utf-8"))
        self.class_names: list[str] = self.registry["class_names"]
        self.models_meta: dict[str, dict[str, Any]] = {m["id"]: m for m in self.registry["models"]}
        self.by_dropdown: dict[str, str] = {label: mid for label, mid in self.CHAMPION_MODELS}
        for m in self.registry["models"]:
            self.by_dropdown.setdefault(m["dropdown_label"], m["id"])
        self.loaded_bundles: dict[str, dict[str, Any]] = {}

        # Ánh xạ tên file ảnh -> nhãn chuẩn & tập chia để đối chiếu tự động
        self.manifest_lookup: dict[str, dict[str, Any]] = {}
        self.trval_records: list[dict[str, Any]] = []
        self._load_manifests_if_available()

        # Nạp sẵn 3 mô hình tối ưu & làm nóng threadpool để thời gian đo suy luận phản ánh đúng tốc độ thực tế
        dummy_patch = np.zeros((64, 64, 3), dtype=np.uint8)
        for _, mid in self.CHAMPION_MODELS:
            if mid in self.models_meta:
                self._get_bundle(mid)
                self.predict_single(dummy_patch, mid)

    def _load_manifests_if_available(self) -> None:
        if not DATA_DIR.is_dir():
            return
        trval_list: list[dict[str, Any]] = []
        for split in ("train", "validation", "test"):
            csv_p = DATA_DIR / f"{split}.csv"
            if not csv_p.is_file():
                continue
            df = pd.read_csv(csv_p)[["Filename", "Label", "ClassName"]]
            for row in df.itertuples(index=False):
                fn = str(row.Filename).strip()
                base = Path(fn).name
                rec = {
                    "filename": fn,
                    "basename": base,
                    "label": int(row.Label),
                    "class_name": str(row.ClassName).strip(),
                    "split": split,
                    "abs_path": str(DATA_DIR / fn),
                }
                self.manifest_lookup[base] = rec
                if split in ("train", "validation"):
                    trval_list.append(rec)
        self.trval_records = trval_list

    def _get_bundle(self, model_id: str) -> dict[str, Any]:
        if model_id not in self.loaded_bundles:
            mfile = ARTIFACTS_DIR / self.models_meta[model_id]["model_file"]
            self.loaded_bundles[model_id] = joblib.load(mfile)
        return self.loaded_bundles[model_id]

    def get_family_choices(self, family: str) -> tuple[list[str], str]:
        items = [m for m in self.registry["models"] if m["family"] == family]
        labels = [m["dropdown_label"] for m in items]
        champ = next((m["dropdown_label"] for m in items if m["is_champion"]), labels[0])
        return labels, champ

    def lookup_ground_truth(self, filename_hint: str | None) -> dict[str, Any] | None:
        if not filename_hint:
            return None
        base = Path(filename_hint).name
        if base in self.manifest_lookup:
            return self.manifest_lookup[base]
        # Thử suy luận từ tiền tố chuẩn EuroSAT (ví dụ Forest_123.jpg)
        stem = Path(base).stem
        prefix = stem.split("_")[0]
        if prefix in CLASS_INFO:
            return {
                "filename": base,
                "basename": base,
                "label": CLASS_INFO[prefix]["index"],
                "class_name": prefix,
                "split": "external",
                "abs_path": "",
            }
        return None

    def get_legend_samples(self) -> dict[str, str]:
        """Lấy 1 ảnh mẫu thật 64×64 (PNG Data URI) cho mỗi lớp trong 10 lớp để hiển thị ở Bảng chú giải."""
        out: dict[str, str] = {}
        fallback_dir = DEMO_DIR / "assets" / "legend_samples"
        for s in self.registry.get("test_samples", []):
            cname = s["class_name"]
            if cname in out:
                continue
            p = ROOT_DIR / s["rel_path"]
            if not p.is_file():
                p = fallback_dir / f"{cname}.jpg"
            if p.is_file():
                raw = np.fromfile(str(p), dtype=np.uint8)
                bgr = cv2.imdecode(raw, cv2.IMREAD_COLOR)
                if bgr is not None:
                    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                    out[cname] = encode_png_data_uri(rgb, scale_nearest=2)
        return out

    def get_quick_samples_by_class(self) -> list[dict[str, Any]]:
        """Trả về 10 mẫu đại diện đầu tiên (mỗi lớp 1 ảnh từ tập Test độc lập)."""
        seen = set()
        picked = []
        for s in self.registry.get("test_samples", []):
            cname = s["class_name"]
            if cname not in seen:
                p = ROOT_DIR / s["rel_path"]
                if p.is_file():
                    seen.add(cname)
                    picked.append({**s, "abs_path": str(p)})
        picked.sort(key=lambda x: x["label"])
        return picked

    def get_random_test_sample(self, rng: np.random.Generator | None = None) -> dict[str, Any] | None:
        samples = [
            {**s, "abs_path": str(ROOT_DIR / s["rel_path"])}
            for s in self.registry.get("test_samples", [])
            if (ROOT_DIR / s["rel_path"]).is_file()
        ]
        if not samples:
            return None
        gen = rng or np.random.default_rng()
        return samples[int(gen.integers(0, len(samples)))]

    def validate_and_prepare_patch(
        self, rgb_img: np.ndarray, crop_mode: str = "strict"
    ) -> tuple[np.ndarray | None, dict[str, Any]]:
        """
        Kiểm tra nghiêm ngặt kích thước gốc 64×64×3 uint8 (không resize!).
        crop_mode:
          - 'strict': Chỉ chấp nhận ảnh đúng 64×64; nếu khác thì báo lỗi hướng dẫn rõ ràng.
          - 'center_crop': Nếu ảnh lớn hơn 64×64, cắt vùng tâm 64×64 tỉ lệ gốc 1:1 (tuyệt đối không cv2.resize).
        """
        if rgb_img is None:
            return None, {"ok": False, "reason": "empty"}

        if rgb_img.ndim == 2:
            rgb_img = cv2.cvtColor(rgb_img, cv2.COLOR_GRAY2RGB)
        elif rgb_img.shape[2] == 4:
            rgb_img = cv2.cvtColor(rgb_img, cv2.COLOR_RGBA2RGB)

        rgb_u8 = np.asarray(rgb_img, dtype=np.uint8)
        h, w = rgb_u8.shape[:2]

        if (h, w) == (64, 64):
            return rgb_u8, {
                "ok": True,
                "orig_shape": (h, w),
                "cropped": False,
                "note": "Chuẩn gốc EuroSAT 64×64 px (giữ nguyên 100%, không resize)",
            }

        if crop_mode == "center_crop" and h >= 64 and w >= 64:
            y0 = (h - 64) // 2
            x0 = (w - 64) // 2
            patch = rgb_u8[y0 : y0 + 64, x0 : x0 + 64].copy()
            return patch, {
                "ok": True,
                "orig_shape": (h, w),
                "cropped": True,
                "crop_box": (x0, y0, x0 + 64, y0 + 64),
                "note": f"Đã cắt tâm 1:1 vùng 64×64 từ ảnh {w}×{h} px (không nội suy / không resize)",
            }

        return None, {
            "ok": False,
            "reason": "size_mismatch",
            "orig_shape": (h, w),
        }

    def predict_single(self, patch_64: np.ndarray, model_id: str) -> dict[str, Any]:
        """Chạy trích xuất đặc trưng đúng của model_id + suy luận + giải thích nội tại + đo thời gian thực."""
        meta = self.models_meta[model_id]
        bundle = self._get_bundle(model_id)
        pipe = bundle["pipeline"]
        scaler = pipe.named_steps["scaler"]
        clf = pipe.named_steps["clf"]
        cols: list[str] = meta["feature_cols"]

        # 1) Đo thời gian trích xuất đúng những nhóm đặc trưng mà mô hình này sử dụng
        t0 = time.perf_counter()
        feat_parts: dict[str, np.ndarray] = {}
        for c in cols:
            if c == "HSV":
                feat_parts["HSV"] = extract_hsv(patch_64)
            elif c == "LBP":
                v_lbp, _, _ = extract_lbp_with_map(patch_64)
                feat_parts["LBP"] = v_lbp
            elif c == "HOG":
                feat_parts["HOG"] = extract_hog_fast(patch_64)
        x_raw = np.hstack([feat_parts[c] for c in cols]).astype(np.float32).reshape(1, -1)
        extract_ms = (time.perf_counter() - t0) * 1000.0

        # 2) Đo thời gian chuẩn hóa Z-score + dự đoán của bộ phân lớp
        t1 = time.perf_counter()
        x_z = scaler.transform(x_raw)
        pred_idx = int(clf.predict(x_z)[0])

        if meta["family"] in ("KNN", "Random Forest"):
            probs = clf.predict_proba(x_z)[0].astype(np.float64)
            score_kind = "Xác suất dự đoán (predict_proba)"
            raw_margins = None
        else:
            margins = clf.decision_function(x_z)[0].astype(np.float64)
            temp = float(bundle.get("temperature") or 0.25)
            probs = softmax(margins / temp)
            score_kind = f"Điểm tin cậy chuẩn hóa Softmax từ decision_function (T={temp:.3f})"
            raw_margins = margins

        predict_ms = (time.perf_counter() - t1) * 1000.0
        total_ms = extract_ms + predict_ms

        order = np.argsort(probs)[::-1]
        ranked_classes = []
        for rank, idx in enumerate(order, 1):
            cname = self.class_names[int(idx)]
            ranked_classes.append(
                {
                    "rank": rank,
                    "class_idx": int(idx),
                    "class_name": cname,
                    "vi_name": CLASS_INFO[cname]["vi"],
                    "color": CLASS_INFO[cname]["color"],
                    "prob": float(probs[int(idx)]),
                    "margin": float(raw_margins[int(idx)]) if raw_margins is not None else None,
                }
            )
        top5 = ranked_classes[:5]

        # 3) Giải thích nội tại theo bản chất toán học của từng họ mô hình (ngoài khung đo thời gian suy luận!)
        explanation = self._compute_model_explanation(meta, clf, x_z, pred_idx, cols)

        return {
            "model_id": model_id,
            "meta": meta,
            "pred_idx": pred_idx,
            "pred_class": self.class_names[pred_idx],
            "pred_vi": CLASS_INFO[self.class_names[pred_idx]]["vi"],
            "confidence": float(probs[pred_idx]),
            "score_kind": score_kind,
            "top5": top5,
            "ranked_classes": ranked_classes,
            "all_probs": {self.class_names[i]: float(probs[i]) for i in range(len(self.class_names))},
            "extract_ms": extract_ms,
            "predict_ms": predict_ms,
            "total_ms": total_ms,
            "z_stats": {
                "dim": int(x_z.shape[1]),
                "raw_l2": float(np.linalg.norm(x_raw)),
                "z_min": float(x_z.min()),
                "z_max": float(x_z.max()),
                "z_l2": float(np.linalg.norm(x_z)),
            },
            "explanation": explanation,
        }

    def _compute_model_explanation(
        self, meta: dict[str, Any], clf: Any, x_z: np.ndarray, pred_idx: int, cols: list[str]
    ) -> dict[str, Any]:
        dims_map = {"HSV": 96, "HOG": 1764, "LBP": 256}
        family = meta["family"]

        if family == "KNN":
            k_show = int(clf.n_neighbors)
            dists, idxs = clf.kneighbors(x_z, n_neighbors=k_show, return_distance=True)
            neighbors = []
            for d_val, tr_idx in zip(dists[0], idxs[0]):
                idx_int = int(tr_idx)
                if idx_int < len(self.trval_records):
                    rec = self.trval_records[idx_int]
                    thumb = ""
                    if os.path.isfile(rec["abs_path"]):
                        raw = np.fromfile(rec["abs_path"], dtype=np.uint8)
                        bgr = cv2.imdecode(raw, cv2.IMREAD_COLOR)
                        if bgr is not None:
                            thumb = encode_png_data_uri(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), scale_nearest=2)
                    neighbors.append(
                        {
                            "class_name": rec["class_name"],
                            "vi_name": CLASS_INFO[rec["class_name"]]["vi"],
                            "color": CLASS_INFO[rec["class_name"]]["color"],
                            "dist": float(d_val),
                            "thumb": thumb,
                            "basename": rec["basename"],
                        }
                    )
                elif hasattr(clf, "_y") and idx_int < len(clf._y):
                    lbl_idx = int(clf.classes_[int(clf._y[idx_int])])
                    cname = self.class_names[lbl_idx]
                    fb_img = DEMO_DIR / "assets" / "legend_samples" / f"{cname}.jpg"
                    thumb = ""
                    if fb_img.is_file():
                        raw = np.fromfile(str(fb_img), dtype=np.uint8)
                        bgr = cv2.imdecode(raw, cv2.IMREAD_COLOR)
                        if bgr is not None:
                            thumb = encode_png_data_uri(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), scale_nearest=2)
                    neighbors.append(
                        {
                            "class_name": cname,
                            "vi_name": CLASS_INFO[cname]["vi"],
                            "color": CLASS_INFO[cname]["color"],
                            "dist": float(d_val),
                            "thumb": thumb,
                            "basename": f"train_{idx_int}",
                        }
                    )
            return {
                "type": "knn_neighbors",
                "k_model": int(clf.n_neighbors),
                "metric": str(clf.metric),
                "weights": str(clf.weights),
                "neighbors": neighbors,
            }

        if family == "Random Forest":
            imp = clf.feature_importances_
            group_shares = {}
            offset = 0
            for c in cols:
                d = dims_map[c]
                group_shares[c] = float(imp[offset : offset + d].sum())
                offset += d

            # Đếm số cây quyết định riêng lẻ bầu chọn cho từng lớp trên tổng số 300 cây
            tree_preds = [int(clf.classes_[int(np.argmax(tree.predict_proba(x_z)[0]))]) for tree in clf.estimators_]
            vote_counts = np.bincount(tree_preds, minlength=len(self.class_names))
            tree_votes = []
            for cls_idx in np.argsort(vote_counts)[::-1]:
                cnt = int(vote_counts[int(cls_idx)])
                if cnt <= 0:
                    continue
                cname = self.class_names[int(cls_idx)]
                tree_votes.append(
                    {
                        "class_name": cname,
                        "color": CLASS_INFO[cname]["color"],
                        "votes": cnt,
                        "pct": cnt / max(len(clf.estimators_), 1) * 100.0,
                    }
                )

            return {
                "type": "rf_importance",
                "n_trees": int(clf.n_estimators),
                "max_depth": clf.max_depth,
                "min_samples_split": int(clf.min_samples_split),
                "group_shares": group_shares,
                "tree_votes": tree_votes,
            }

        if family == "SVM":
            w_c = clf.coef_[pred_idx]
            b_c = float(clf.intercept_[pred_idx])
            group_contrib = {}
            offset = 0
            for c in cols:
                d = dims_map[c]
                group_contrib[c] = float(np.dot(w_c[offset : offset + d], x_z[0, offset : offset + d]))
                offset += d

            margins_all = clf.decision_function(x_z)[0].astype(np.float64)
            class_margins = []
            for cls_idx in np.argsort(margins_all)[::-1]:
                cname = self.class_names[int(cls_idx)]
                class_margins.append(
                    {
                        "class_name": cname,
                        "color": CLASS_INFO[cname]["color"],
                        "margin": float(margins_all[int(cls_idx)]),
                    }
                )

            return {
                "type": "svm_margin_decomp",
                "C": float(clf.C),
                "pred_class": self.class_names[pred_idx],
                "intercept": b_c,
                "total_margin": float(sum(group_contrib.values()) + b_c),
                "group_contrib": group_contrib,
                "class_margins": class_margins,
            }

        return {"type": "none"}

    def extract_visual_diagnostics(self, patch_64: np.ndarray, active_cols: list[str]) -> dict[str, Any]:
        """Chỉ trích xuất và dựng minh họa trực quan cho đúng những khối đặc trưng đang được chọn."""
        active_set = set(active_cols)
        out: dict[str, Any] = {
            "active_cols": active_cols,
            "rgb_uri": encode_png_data_uri(patch_64, scale_nearest=1),
            "rgb_native_uri": encode_png_data_uri(patch_64, scale_nearest=1),
        }

        if "HSV" in active_set:
            hsv_img = cv2.cvtColor(patch_64, cv2.COLOR_RGB2HSV)
            v_hsv = extract_hsv(patch_64)
            h_vis = cv2.applyColorMap(
                (hsv_img[:, :, 0].astype(np.float32) * (255.0 / 180.0)).astype(np.uint8),
                cv2.COLORMAP_HSV,
            )
            h_vis_rgb = cv2.cvtColor(h_vis, cv2.COLOR_BGR2RGB)
            out.update(
                {
                    "hue_uri": encode_png_data_uri(h_vis_rgb, scale_nearest=1),
                    "sat_uri": encode_png_data_uri(hsv_img[:, :, 1], scale_nearest=1),
                    "val_uri": encode_png_data_uri(hsv_img[:, :, 2], scale_nearest=1),
                    "v_hsv": v_hsv.tolist(),
                    "hsv_means": {
                        "H": float(hsv_img[:, :, 0].mean()),
                        "S": float(hsv_img[:, :, 1].mean()),
                        "V": float(hsv_img[:, :, 2].mean()),
                    },
                }
            )

        gray = None
        if "LBP" in active_set:
            v_lbp, gray, lbp_map = extract_lbp_with_map(patch_64)
            out.update(
                {
                    "gray_uri": encode_png_data_uri(gray, scale_nearest=1),
                    "lbp_uri": encode_png_data_uri(lbp_map, scale_nearest=1),
                    "v_lbp": v_lbp.tolist(),
                    "lbp_entropy": float(-np.sum(v_lbp * np.log2(np.clip(v_lbp, 1e-9, 1.0)))),
                }
            )

        if "HOG" in active_set:
            if gray is None:
                gray = cv2.cvtColor(patch_64, cv2.COLOR_RGB2GRAY)
            if "gray_uri" not in out:
                out["gray_uri"] = encode_png_data_uri(gray, scale_nearest=1)
            v_hog, hog_u8 = extract_hog_with_vis(patch_64, gray=gray)
            hog_reshaped = v_hog.reshape(-1, 9)
            hog_orient_energy = hog_reshaped.mean(axis=0)
            hog_orient_energy = (hog_orient_energy / (hog_orient_energy.sum() + 1e-7)).tolist()
            out.update(
                {
                    "hog_uri": encode_png_data_uri(hog_u8, scale_nearest=1),
                    "hog_orient_energy": hog_orient_energy,
                    "hog_l2": float(np.linalg.norm(v_hog)),
                }
            )

        return out

    def compare_all_models(self, patch_64: np.ndarray) -> list[dict[str, Any]]:
        """Chạy đối chiếu đồng thời cả 3 mô hình tối ưu (KNN - HSV + LBP, RF - HSV + LBP, SVM - HSV + LBP + HOG)."""
        t0 = time.perf_counter()
        f_hsv = extract_hsv(patch_64)
        t_hsv = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        f_lbp, _, _ = extract_lbp_with_map(patch_64)
        t_lbp = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        f_hog = extract_hog_fast(patch_64)
        t_hog = (time.perf_counter() - t0) * 1000.0

        feat_bank = {"HSV": (f_hsv, t_hsv), "LBP": (f_lbp, t_lbp), "HOG": (f_hog, t_hog)}
        rows = []
        for ui_label, mid in self.CHAMPION_MODELS:
            m = self.models_meta[mid]
            bundle = self._get_bundle(mid)
            pipe = bundle["pipeline"]
            scaler = pipe.named_steps["scaler"]
            clf = pipe.named_steps["clf"]
            cols = m["feature_cols"]

            ext_ms = sum(feat_bank[c][1] for c in cols)
            x_raw = np.hstack([feat_bank[c][0] for c in cols]).astype(np.float32).reshape(1, -1)

            tp = time.perf_counter()
            x_z = scaler.transform(x_raw)
            pred_idx = int(clf.predict(x_z)[0])
            if m["family"] in ("KNN", "Random Forest"):
                probs = clf.predict_proba(x_z)[0]
            else:
                margins = clf.decision_function(x_z)[0]
                temp = float(bundle.get("temperature") or 0.25)
                probs = softmax(margins / temp)
            pred_ms = (time.perf_counter() - tp) * 1000.0

            pred_cls = self.class_names[pred_idx]
            rows.append(
                {
                    "id": mid,
                    "family": m["family"],
                    "short_label": ui_label,
                    "feature_ui_name": m["feature_ui_name"],
                    "dim": m["dim"],
                    "is_champion": True,
                    "pred_class": pred_cls,
                    "pred_vi": CLASS_INFO[pred_cls]["vi"],
                    "color": CLASS_INFO[pred_cls]["color"],
                    "confidence": float(probs[pred_idx]),
                    "test_acc": float(m["test_acc"]),
                    "test_macro_f1": float(m["test_macro_f1"]),
                    "total_ms": ext_ms + pred_ms,
                    "extract_ms": ext_ms,
                    "predict_ms": pred_ms,
                }
            )
        return rows


import os  # noqa: E402
