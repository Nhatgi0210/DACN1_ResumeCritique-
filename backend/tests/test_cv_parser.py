from io import BytesIO
from pathlib import Path

import fitz
import pytest
from docx import Document

from app.ml.cv_parser import ParseError
from app.ml.cv_parser import parse_cv_to_json


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "cv_parser"
PDF_CONTENT_TYPE = "application/pdf"
DOCX_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


def _make_docx_bytes(lines: list[str]) -> bytes:
    document = Document()
    for line in lines:
        document.add_paragraph(line)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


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


def test_parse_unsupported_content_type_raises_parse_error() -> None:
    with pytest.raises(ParseError, match="Định dạng CV không được hỗ trợ"):
        parse_cv_to_json(b"plain text resume", "text/plain")


def test_parse_empty_pdf_raises_invalid_pdf_parse_error() -> None:
    with pytest.raises(ParseError, match="file PDF không hợp lệ hoặc bị hỏng"):
        parse_cv_to_json(b"", PDF_CONTENT_TYPE)


def test_parse_corrupt_pdf_raises_invalid_pdf_parse_error() -> None:
    corrupt_pdf_bytes = b"%PDF-1.7\nnot a valid pdf body\n%%EOF"

    with pytest.raises(ParseError, match="file PDF không hợp lệ hoặc bị hỏng"):
        parse_cv_to_json(corrupt_pdf_bytes, PDF_CONTENT_TYPE)


def test_parse_multi_column_pdf_resume_extracts_projects_and_skills() -> None:
    cv_json = parse_cv_to_json(
        _read_fixture("sebvc_Resume.pdf"),
        PDF_CONTENT_TYPE,
    )

    _assert_cv_json_shape(cv_json)
    assert cv_json["raw_text"]
    assert cv_json["projects"]
    assert "C++" in cv_json["skills"]["languages"]
    assert "Git" in cv_json["skills"]["tools"]


def test_parse_vietnamese_headings_extracts_sections() -> None:
    cv_json = parse_cv_to_json(
        _make_docx_bytes(
            [
                "Nguyen Van A",
                "nguyen@example.com",
                "Giới thiệu",
                "Kỹ sư phần mềm backend tập trung vào API và hệ thống dữ liệu.",
                "Kỹ năng",
                "Python, FastAPI, PostgreSQL, Docker",
                "Kinh nghiệm",
                "Backend Developer",
                "Example Corp",
                "- Xây dựng API FastAPI và triển khai Docker.",
                "Dự án",
                "Resume Analyzer",
                "Ứng dụng phân tích CV bằng Python.",
                "Học vấn",
                "Example University",
                "Bachelor of Science in Computer Science",
                "Chứng chỉ",
                "AWS Certified Cloud Practitioner",
            ],
        ),
        DOCX_CONTENT_TYPE,
    )

    _assert_cv_json_shape(cv_json)
    assert cv_json["summary"] == (
        "Kỹ sư phần mềm backend tập trung vào API và hệ thống dữ liệu."
    )
    assert cv_json["experience"][0]["title"] == "Backend Developer"
    assert cv_json["projects"][0]["name"] == "Resume Analyzer"
    assert cv_json["education"]["institution"] == "Example University"
    assert cv_json["certifications"] == ["AWS Certified Cloud Practitioner"]


def test_parse_vietnamese_unaccented_headings_extracts_sections() -> None:
    cv_json = parse_cv_to_json(
        _make_docx_bytes(
            [
                "Tran Thi B",
                "tran@example.com",
                "Gioi thieu",
                "Lập trình viên quan tâm đến robotics và mô phỏng.",
                "Ky nang",
                "Python, ROS, Julia, Simulink",
                "Kinh nghiem",
                "Robotics Intern",
                "Automation Lab",
                "- Xây dựng mô phỏng điều khiển robot.",
                "Du an",
                "Robot Control Toolkit",
                "Hoc van",
                "Example University",
            ],
        ),
        DOCX_CONTENT_TYPE,
    )

    _assert_cv_json_shape(cv_json)
    assert cv_json["summary"] == "Lập trình viên quan tâm đến robotics và mô phỏng."
    assert cv_json["experience"][0]["title"] == "Robotics Intern"
    assert cv_json["projects"][0]["name"] == "Robot Control Toolkit"


def test_unrecognized_skills_are_populated_in_other_bucket() -> None:
    cv_json = parse_cv_to_json(
        _make_docx_bytes(
            [
                "Tran Thi B",
                "tran@example.com",
                "Skills",
                "Python, ROS, Julia, Simulink",
                "Education",
                "Example University",
            ],
        ),
        DOCX_CONTENT_TYPE,
    )

    _assert_cv_json_shape(cv_json)
    assert "Python" in cv_json["skills"]["languages"]
    assert {"ROS", "Julia", "Simulink"}.issubset(cv_json["skills"]["other"])


def test_resume_without_skills_section_keeps_valid_empty_skill_buckets() -> None:
    document = fitz.open()
    page = document.new_page()
    page.insert_text(
        (72, 72),
        "\n".join(
            [
                "Ada Lovelace",
                "ada@example.com",
                "Education",
                "Example University",
                "Bachelor of Science in Computer Science",
                "Experience",
                "Software Intern",
                "Built internal reporting workflows for operations.",
            ]
        ),
    )
    pdf_bytes = document.tobytes()
    document.close()

    cv_json = parse_cv_to_json(pdf_bytes, PDF_CONTENT_TYPE)

    _assert_cv_json_shape(cv_json)
    assert cv_json["contact"]["email"] == "ada@example.com"
    assert cv_json["skills"] == {
        "languages": [],
        "frameworks": [],
        "databases": [],
        "cloud_devops": [],
        "tools": [],
        "other": [],
    }


def test_encrypted_pdf_raises_clear_parse_error() -> None:
    source = fitz.open(
        stream=_read_fixture("sourabh_bajaj_resume.pdf"),
        filetype="pdf",
    )
    encrypted_bytes = source.tobytes(
        encryption=fitz.PDF_ENCRYPT_AES_256,
        owner_pw="owner-secret",
        user_pw="user-secret",
    )
    source.close()

    with pytest.raises(ParseError, match="mã hóa|bảo vệ"):
        parse_cv_to_json(encrypted_bytes, PDF_CONTENT_TYPE)
