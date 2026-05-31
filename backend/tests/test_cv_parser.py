from pathlib import Path

import fitz
import pytest

from app.ml.cv_parser import ParseError
from app.ml.cv_parser import parse_cv_to_json


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "cv_parser"
PDF_CONTENT_TYPE = "application/pdf"
DOCX_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


def _read_fixture(filename: str) -> bytes:
    return (FIXTURE_DIR / filename).read_bytes()


def _assert_cv_json_shape(cv_json: dict[str, object]) -> None:
    assert set(cv_json) == {
        "contact",
        "summary",
        "skills",
        "experience",
        "projects",
        "education",
        "certifications",
        "raw_text",
    }
    assert set(cv_json["contact"]) == {
        "name",
        "email",
        "phone",
        "github_url",
        "linkedin_url",
    }
    assert set(cv_json["skills"]) == {
        "languages",
        "frameworks",
        "databases",
        "cloud_devops",
        "tools",
        "other",
    }
    assert set(cv_json["education"]) == {
        "degree",
        "institution",
        "graduation_year",
        "gpa",
    }
    assert isinstance(cv_json["experience"], list)
    assert isinstance(cv_json["projects"], list)
    assert isinstance(cv_json["certifications"], list)


def test_parse_pdf_resume_returns_complete_cv_json() -> None:
    cv_json = parse_cv_to_json(
        _read_fixture("sourabh_bajaj_resume.pdf"),
        PDF_CONTENT_TYPE,
    )

    _assert_cv_json_shape(cv_json)
    assert cv_json["raw_text"]
    contact = cv_json["contact"]
    assert contact["name"] or contact["email"]
    assert any(cv_json["skills"][category] for category in cv_json["skills"])
    assert cv_json["education"]["degree"] or cv_json["education"]["institution"]


def test_parse_docx_resume_returns_complete_cv_json() -> None:
    cv_json = parse_cv_to_json(
        _read_fixture("sebvc_Resume.docx"),
        DOCX_CONTENT_TYPE,
    )

    _assert_cv_json_shape(cv_json)
    assert cv_json["raw_text"]
    contact = cv_json["contact"]
    assert contact["email"] == "sebastian.villacuellar@gmail.com"
    assert contact["name"] == "Sebastian Villa Cuellar"
    assert "Texas A&M University" in cv_json["education"]["institution"]
    assert cv_json["experience"]


def test_parse_scan_pdf_raises_parse_error() -> None:
    document = fitz.open()
    document.new_page()
    scan_pdf_bytes = document.tobytes()
    document.close()

    with pytest.raises(ParseError, match="Không thể trích xuất text từ CV scan"):
        parse_cv_to_json(scan_pdf_bytes, PDF_CONTENT_TYPE)
