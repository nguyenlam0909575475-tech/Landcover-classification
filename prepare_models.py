"""
Chuẩn bị & huấn luyện 9 Pipeline chuẩn Z-score (StandardScaler) đúng 100% theo cs231-all-zscore.ipynb.
- 3 mô hình: KNN, Random Forest, SVM (LinearSVC)
- 3 cấp độ đặc trưng tăng dần cho mỗi mô hình:
    1) HSV (96 chiều)
    2) HSV + LBP (352 chiều)
    3) HSV + LBP + HOG (2.116 chiều — ghép cột chuẩn [HSV, HOG, LBP] khớp tuyệt đối với notebook)
- Kèm hiệu chuẩn nhiệt độ (Temperature Scaling T > 0 trên Validation) cho decision_function của LinearSVC
  để quy đổi khoảng cách siêu phẳng sang độ tin cậy [0, 1] mà bảo toàn 100% thứ tự xếp hạng & nhãn dự đoán.
"""

from __future__ import annotations

import gc
import json
import os
import sys
import time
import warnings
from pathlib import Path

import cv2
import joblib
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.special import softmax
from skimage.feature import hog, local_binary_pattern
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent
DEMO_DIR = Path(__file__).resolve().parent
ARTIFACTS_DIR = DEMO_DIR / "artifacts"
CACHE_DIR = ARTIFACTS_DIR / "feature_cache"
MODELS_DIR = ARTIFACTS_DIR / "models"

ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42
BINS = 32
HOG_PARAMS = dict(
    orientations=9,
    pixels_per_cell=(8, 8),
    cells_per_block=(2, 2),
    block_norm="L2-Hys",
)
LBP_P, LBP_R = 8, 1
SVM_MAX_ITER = 20000
SVM_TOL = 1e-3


def extract_hsv(rgb_img: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2HSV)
    out = np.empty(3 * BINS, dtype=np.float32)
    for c, upper in enumerate((180, 256, 256)):
        h = cv2.calcHist([hsv], [c], None, [BINS], [0, upper]).ravel()
        out[c * BINS : (c + 1) * BINS] = h / (h.sum() + 1e-7)
    return out


def extract_lbp(rgb_img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2GRAY)
    lbp_map = local_binary_pattern(gray, P=LBP_P, R=LBP_R, method="default")
    h = np.bincount(lbp_map.astype(np.uint8).ravel(), minlength=256).astype(np.float32)
    return h / (h.sum() + 1e-7)


def extract_hog(rgb_img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2GRAY)
    return hog(gray, feature_vector=True, **HOG_PARAMS).astype(np.float32)


def _extract_single_path(path_str: str, kind: str) -> np.ndarray:
    bgr = cv2.imread(path_str, cv2.IMREAD_COLOR)
    if bgr is None or bgr.shape != (64, 64, 3):
        raise ValueError(f"Ảnh không hợp lệ hoặc khác 64x64x3: {path_str}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    if kind == "HSV":
        return extract_hsv(rgb)
    if kind == "LBP":
        return extract_lbp(rgb)
    if kind == "HOG":
        return extract_hog(rgb)
    raise ValueError(kind)


def load_dataset_manifests():
    data_dir = ROOT_DIR / "Dataset" / "EuroSAT"
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Không tìm thấy thư mục dữ liệu: {data_dir}")

    dfs = []
    for split in ("train", "validation", "test"):
        csv_path = data_dir / f"{split}.csv"
        df = pd.read_csv(csv_path)[["Filename", "Label", "ClassName"]].copy()
        df["Filename"] = df["Filename"].astype(str).str.strip()
        df["Label"] = pd.to_numeric(df["Label"], errors="raise").astype(np.int64)
        df["ClassName"] = df["ClassName"].astype(str).str.strip()
        df["split"] = split
        df["path"] = df["Filename"].apply(lambda fn: str(data_dir / fn))
        dfs.append(df)

    all_df = pd.concat(dfs, ignore_index=True)
    assert len(all_df) == 27000, f"Tổng số ảnh khác 27000: {len(all_df)}"
    return data_dir, all_df


def load_or_extract_features(all_df: pd.DataFrame) -> dict[str, np.ndarray]:
    expected_dims = {"HSV": 96, "LBP": 256, "HOG": 1764}
    work_cache = ROOT_DIR / "work_cs231" / "cache_features_hsv96_lbp256_hog1764"
    feats: dict[str, np.ndarray] = {}
    paths = all_df["path"].tolist()
    check_indices = [0, 123, 4567, 18905, 26999]

    for kind, dim in expected_dims.items():
        local_npy = CACHE_DIR / f"feat_{kind}.npy"
        work_npy = work_cache / f"feat_{kind}.npy"

        loaded = None
        for cand in (local_npy, work_npy):
            if cand.is_file():
                arr = np.load(cand)
                if arr.shape == (len(all_df), dim) and arr.dtype == np.float32:
                    ok = all(
                        np.allclose(arr[idx], _extract_single_path(paths[idx], kind), atol=1e-5)
                        for idx in check_indices
                    )
                    if ok:
                        loaded = arr
                        if cand != local_npy:
                            np.save(local_npy, arr)
                        print(f"[Cache OK] {kind}: {arr.shape} từ {cand}")
                        break

        if loaded is None:
            print(f"[Extracting] Đang trích xuất đặc trưng {kind} cho {len(paths):,} ảnh 64x64...")
            t0 = time.perf_counter()
            rows = joblib.Parallel(n_jobs=-1, prefer="threads", batch_size=256)(
                joblib.delayed(_extract_single_path)(p, kind) for p in paths
            )
            loaded = np.stack(rows).astype(np.float32)
            np.save(local_npy, loaded)
            print(f"[Done] {kind}: {loaded.shape} trong {time.perf_counter() - t0:.1f}s")

        feats[kind] = loaded

    return feats


def fit_temperature_for_svm(X_train, y_train, X_val, y_val, c_val: float) -> float:
    """Học hệ số nhiệt độ T > 0 trên tập Validation để chuẩn hóa Softmax của decision_function."""
    pipe_tr = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "clf",
                LinearSVC(
                    penalty="l2",
                    loss="squared_hinge",
                    dual="auto",
                    C=c_val,
                    max_iter=SVM_MAX_ITER,
                    tol=SVM_TOL,
                    random_state=SEED,
                ),
            ),
        ]
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        pipe_tr.fit(X_train, y_train)

    margins = pipe_tr.decision_function(X_val).astype(np.float64)

    def nll(temp: float) -> float:
        probs = softmax(margins / temp, axis=1)
        picked = np.clip(probs[np.arange(len(y_val)), y_val], 1e-12, 1.0)
        return float(-np.mean(np.log(picked)))

    res = minimize_scalar(nll, bounds=(0.03, 2.0), method="bounded")
    return float(round(res.x, 5))


# 9 biến thể chuẩn xác từ cs231-all-zscore.ipynb
MODEL_SPECS = [
    # KNN
    {
        "id": "knn_1",
        "family": "KNN",
        "tier": 1,
        "short_label": "KNN1 - HSV",
        "dropdown_label": "KNN1 - HSV",
        "feature_ui_name": "HSV",
        "feature_cols": ["HSV"],
        "is_champion": False,
        "best_params": {"n_neighbors": 5, "metric": "manhattan", "weights": "distance"},
        "cv_f1": 0.7823,
        "val_f1": 0.7867,
    },
    {
        "id": "knn_2",
        "family": "KNN",
        "tier": 2,
        "short_label": "KNN2 - HSV + LBP",
        "dropdown_label": "KNN2 - HSV + LBP",
        "feature_ui_name": "HSV + LBP",
        "feature_cols": ["HSV", "LBP"],
        "is_champion": True,
        "best_params": {"n_neighbors": 11, "metric": "manhattan", "weights": "distance"},
        "cv_f1": 0.8368,
        "val_f1": 0.8476,
    },
    {
        "id": "knn_3",
        "family": "KNN",
        "tier": 3,
        "short_label": "KNN3 - HSV + LBP + HOG",
        "dropdown_label": "KNN3 - HSV + LBP + HOG",
        "feature_ui_name": "HSV + LBP + HOG",
        "feature_cols": ["HSV", "HOG", "LBP"],
        "is_champion": False,
        "best_params": {"n_neighbors": 3, "metric": "manhattan", "weights": "distance"},
        "cv_f1": 0.5542,
        "val_f1": 0.5725,
    },
    # Random Forest
    {
        "id": "rf_1",
        "family": "Random Forest",
        "tier": 1,
        "short_label": "RF1 - HSV",
        "dropdown_label": "RF1 - HSV",
        "feature_ui_name": "HSV",
        "feature_cols": ["HSV"],
        "is_champion": False,
        "best_params": {"max_depth": None, "min_samples_split": 2, "n_estimators": 300},
        "cv_f1": 0.8169,
        "val_f1": 0.8308,
    },
    {
        "id": "rf_2",
        "family": "Random Forest",
        "tier": 2,
        "short_label": "RF2 - HSV + LBP",
        "dropdown_label": "RF2 - HSV + LBP",
        "feature_ui_name": "HSV + LBP",
        "feature_cols": ["HSV", "LBP"],
        "is_champion": True,
        "best_params": {"max_depth": 35, "min_samples_split": 5, "n_estimators": 300},
        "cv_f1": 0.8584,
        "val_f1": 0.8650,
    },
    {
        "id": "rf_3",
        "family": "Random Forest",
        "tier": 3,
        "short_label": "RF3 - HSV + LBP + HOG",
        "dropdown_label": "RF3 - HSV + LBP + HOG",
        "feature_ui_name": "HSV + LBP + HOG",
        "feature_cols": ["HSV", "HOG", "LBP"],
        "is_champion": False,
        "best_params": {"max_depth": None, "min_samples_split": 5, "n_estimators": 300},
        "cv_f1": 0.8445,
        "val_f1": 0.8549,
    },
    # SVM (LinearSVC)
    {
        "id": "svm_1",
        "family": "SVM",
        "tier": 1,
        "short_label": "SVM1 - HSV",
        "dropdown_label": "SVM1 - HSV",
        "feature_ui_name": "HSV",
        "feature_cols": ["HSV"],
        "is_champion": False,
        "best_params": {"C": 10.0},
        "cv_f1": 0.5973,
        "val_f1": 0.5944,
    },
    {
        "id": "svm_2",
        "family": "SVM",
        "tier": 2,
        "short_label": "SVM2 - HSV + LBP",
        "dropdown_label": "SVM2 - HSV + LBP",
        "feature_ui_name": "HSV + LBP",
        "feature_cols": ["HSV", "LBP"],
        "is_champion": False,
        "best_params": {"C": 0.1},
        "cv_f1": 0.8296,
        "val_f1": 0.8389,
    },
    {
        "id": "svm_3",
        "family": "SVM",
        "tier": 3,
        "short_label": "SVM3 - HSV + LBP + HOG",
        "dropdown_label": "SVM3 - HSV + LBP + HOG",
        "feature_ui_name": "HSV + LBP + HOG",
        "feature_cols": ["HSV", "HOG", "LBP"],
        "is_champion": True,
        "best_params": {"C": 0.001},
        "cv_f1": 0.8353,
        "val_f1": 0.8484,
    },
]


def build_estimator(family: str, bp: dict):
    if family == "KNN":
        return KNeighborsClassifier(n_jobs=-1, **bp)
    if family == "Random Forest":
        return RandomForestClassifier(min_samples_leaf=1, random_state=SEED, n_jobs=-1, **bp)
    if family == "SVM":
        return LinearSVC(
            penalty="l2",
            loss="squared_hinge",
            dual="auto",
            max_iter=SVM_MAX_ITER,
            tol=SVM_TOL,
            random_state=SEED,
            **bp,
        )
    raise ValueError(family)


def main():
    data_dir, all_df = load_dataset_manifests()
    label_pairs = sorted(set(zip(all_df["Label"], all_df["ClassName"])))
    class_names = [name for _, name in label_pairs]

    y = all_df["Label"].to_numpy(dtype=np.int64)
    idx_train = np.where(all_df["split"] == "train")[0]
    idx_val = np.where(all_df["split"] == "validation")[0]
    idx_test = np.where(all_df["split"] == "test")[0]
    idx_trval = np.concatenate([idx_train, idx_val])

    feats = load_or_extract_features(all_df)

    registry = {
        "scaling": "StandardScaler (Z-score: μ=0, σ=1)",
        "dataset": "EuroSAT RGB (64×64×3 uint8, 27.000 ảnh)",
        "splits": {"train": int(len(idx_train)), "validation": int(len(idx_val)), "test": int(len(idx_test))},
        "class_names": class_names,
        "models": [],
        "test_samples": [],
    }

    for spec in MODEL_SPECS:
        X = np.hstack([feats[c] for c in spec["feature_cols"]]).astype(np.float32)
        model_path = MODELS_DIR / f"{spec['id']}.joblib"

        temperature = None
        if spec["family"] == "SVM":
            print(f"[Calibrating T] {spec['id']} ({spec['short_label']})...")
            temperature = fit_temperature_for_svm(
                X[idx_train], y[idx_train], X[idx_val], y[idx_val], spec["best_params"]["C"]
            )

        print(f"[Training] {spec['id']} ({spec['short_label']}, {X.shape[1]}D) trên Train+Val (24.300 mẫu)...")
        t0 = time.perf_counter()
        pipe = Pipeline([("scaler", StandardScaler()), ("clf", build_estimator(spec["family"], spec["best_params"]))])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            pipe.fit(X[idx_trval], y[idx_trval])
        fit_sec = round(time.perf_counter() - t0, 2)

        yp_test = pipe.predict(X[idx_test])
        test_acc = float(accuracy_score(y[idx_test], yp_test))
        bal_acc = float(balanced_accuracy_score(y[idx_test], yp_test))
        test_f1 = float(f1_score(y[idx_test], yp_test, average="macro", zero_division=0))

        joblib.dump(
            {
                "pipeline": pipe,
                "spec": spec,
                "temperature": temperature,
                "class_names": class_names,
            },
            model_path,
            compress=3,
        )

        entry = {
            **spec,
            "dim": int(X.shape[1]),
            "temperature": temperature,
            "fit_sec": fit_sec,
            "test_acc": round(test_acc, 4),
            "balanced_acc": round(bal_acc, 4),
            "test_macro_f1": round(test_f1, 4),
            "model_file": f"models/{spec['id']}.joblib",
        }
        registry["models"].append(entry)
        print(
            f"  -> OK {spec['id']:6s} | Test Acc={test_acc*100:.2f}% | Macro-F1={test_f1:.4f} | "
            f"T={temperature} | Saved {model_path.name} ({model_path.stat().st_size / 1e6:.2f} MB)"
        )
        del X, pipe
        gc.collect()

    # Lưu danh sách mẫu Test chuẩn 64x64 (mỗi lớp 5 ảnh đại diện từ test.csv, giữ nguyên đường dẫn gốc không resize)
    df_test = all_df.iloc[idx_test].reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    for label_id, cname in enumerate(class_names):
        sub = df_test[df_test["Label"] == label_id]
        chosen = sub.iloc[rng.choice(len(sub), size=min(5, len(sub)), replace=False)]
        for _, row in chosen.iterrows():
            registry["test_samples"].append(
                {
                    "filename": row["Filename"],
                    "rel_path": f"Dataset/EuroSAT/{row['Filename']}",
                    "label": int(row["Label"]),
                    "class_name": row["ClassName"],
                }
            )

    reg_path = ARTIFACTS_DIR / "registry.json"
    reg_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n✅ Hoàn tất xuất toàn bộ 9 mô hình chuẩn & metadata tại: {reg_path}")


if __name__ == "__main__":
    main()
