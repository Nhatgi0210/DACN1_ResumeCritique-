from __future__ import annotations

import numpy as np


FEATURE_VECTOR_SIZE = 80


def build_feature_vector(cv_json: dict[str, object]) -> np.ndarray:
    """Build an 80-dimensional normalized feature vector from parsed cv_json."""
    return np.zeros(FEATURE_VECTOR_SIZE, dtype=float)
