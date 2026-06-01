import numpy as np

from app.ml.feature_builder import build_feature_vector


def test_build_feature_vector_returns_stable_80_dim_shape_for_sparse_cv() -> None:
    vector = build_feature_vector({})

    assert isinstance(vector, np.ndarray)
    assert vector.shape == (80,)


def test_build_feature_vector_normalizes_all_values_to_unit_range() -> None:
    oversized_cv = {
        "skills": {
            "languages": [f"UnknownLang{i}" for i in range(100)],
            "frameworks": [f"UnknownFramework{i}" for i in range(100)],
        },
        "experience": [
            {
                "title": "Senior Software Engineer",
                "company": f"Company {index}",
                "duration_months": 240,
                "tech_stack": [f"UnknownStack{index}"],
                "bullet_points": ["Built backend services"],
            }
            for index in range(25)
        ],
        "projects": [
            {
                "name": f"Project {index}",
                "description": "Project description",
                "tech_stack": [f"UnknownProjectTech{index}"],
                "github_url": None,
                "live_url": None,
            }
            for index in range(25)
        ],
    }

    vector = build_feature_vector(oversized_cv)

    assert np.all(vector >= 0)
    assert np.all(vector <= 1)
    assert vector[76] == 1.0
    assert vector[77] == 1.0
    assert vector[79] == 1.0


def test_build_feature_vector_normalizes_react_aliases_to_same_vector() -> None:
    reactjs_cv = {"skills": {"frameworks": ["ReactJS"]}}
    react_cv = {"skills": {"frameworks": ["React"]}}
    reactjs_vector = build_feature_vector(reactjs_cv)
    react_slot_index = 15

    assert reactjs_vector[:75].sum() > 0
    assert reactjs_vector[react_slot_index] > 0
    assert np.array_equal(reactjs_vector, build_feature_vector(react_cv))


def test_build_feature_vector_handles_missing_skills_section() -> None:
    cv_without_skills = {
        "projects": [
            {
                "name": "Portfolio",
                "description": "Frontend project",
                "tech_stack": ["Python", "React"],
                "github_url": None,
                "live_url": None,
            }
        ],
    }

    vector = build_feature_vector(cv_without_skills)
    python_slot_index = 2

    assert vector.shape == (80,)
    assert np.all(vector >= 0)
    assert np.all(vector <= 1)
    assert vector[:75].sum() > 0
    assert vector[python_slot_index] == 0.2
    assert vector[75] == 2 / 30
    assert vector[76] == 0.0


def test_build_feature_vector_internship_flag_uses_whole_word_match() -> None:
    vector = build_feature_vector(
        {
            "experience": [
                {
                    "title": "International Platform Engineer",
                    "company": "Internal Tools",
                    "duration_months": 12,
                    "bullet_points": ["Built interpreter tooling"],
                }
            ]
        }
    )

    assert vector[78] == 0.0
