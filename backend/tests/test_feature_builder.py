import numpy as np

from app.ml.feature_builder import build_feature_vector


def test_build_feature_vector_returns_stable_80_dim_shape_for_sparse_cv() -> None:
    vector = build_feature_vector({})

    assert isinstance(vector, np.ndarray)
    assert vector.shape == (80,)
