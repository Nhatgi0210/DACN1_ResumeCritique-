from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from io import BytesIO

import fitz
from docx import Document


PDF_CONTENT_TYPE = "application/pdf"
DOCX_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")
URL_RE = re.compile(r"https?://[^\s)>,]+|(?:github|linkedin)\.com/[^\s)>,]+", re.I)
GPA_RE = re.compile(r"\bGPA[:\s]*(\d(?:\.\d{1,2})?)\b", re.I)
YEAR_RE = re.compile(r"\b(20\d{2}|19\d{2})\b")

SKILL_KEYWORDS: dict[str, tuple[str, ...]] = {
    "languages": (
        "Python",
        "Java",
        "JavaScript",
        "TypeScript",
        "C++",
        "C#",
        "C",
        "Go",
        "Ruby",
        "PHP",
        "SQL",
        "MATLAB",
    ),
    "frameworks": (
        "React",
        "Angular",
        "Vue",
        "Node.js",
        "Express",
        "Django",
        "Flask",
        "FastAPI",
        "Spring",
        "Ruby on Rails",
    ),
    "databases": (
        "PostgreSQL",
        "MySQL",
        "MongoDB",
        "Redis",
        "SQLite",
        "DynamoDB",
        "Oracle",
    ),
    "cloud_devops": (
        "AWS",
        "Azure",
        "GCP",
        "Docker",
        "Kubernetes",
        "Terraform",
        "Jenkins",
        "CI/CD",
    ),
    "tools": (
        "Git",
        "Linux",
        "Jira",
        "VS Code",
        "Visual Studio",
        "SolidWorks",
        "Tableau",
        "Excel",
    ),
}

SECTION_HEADINGS = {
    "summary": (
        "summary",
        "objective",
        "profile",
        "about",
        "giới thiệu",
        "gioi thieu",
    ),
    "skills": (
        "skills",
        "technical skills",
        "technologies",
        "programming skills",
        "kỹ năng",
        "ky nang",
    ),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "kinh nghiệm",
        "kinh nghiem",
    ),
    "projects": (
        "projects",
        "project experience",
        "selected projects",
        "relevant experience",
        "dự án",
        "du an",
    ),
    "education": (
        "education",
        "academic background",
        "học vấn",
        "hoc van",
    ),
    "certifications": (
        "certifications",
        "certificates",
        "licenses",
        "chứng chỉ",
        "chung chi",
    ),
}

SKILL_SECTION_LABELS = {
    "cloud",
    "cloud devops",
    "database",
    "databases",
    "devops",
    "framework",
    "frameworks",
    "language",
    "languages",
    "programming",
    "technical",
    "tool",
    "tools",
}


class ParseError(Exception):
    """Raised when CV bytes cannot be parsed into text or cv_json."""


def parse_cv_to_json(file_bytes: bytes, content_type: str) -> dict[str, object]:
    """Parse PDF/DOCX CV bytes into the PRD Section 5.4 cv_json shape."""
    if content_type == PDF_CONTENT_TYPE:
        raw_text = _extract_pdf_text(file_bytes)
    elif content_type == DOCX_CONTENT_TYPE:
        raw_text = _extract_docx_text(file_bytes)
    else:
        raise ParseError("Định dạng CV không được hỗ trợ")

    normalized_text = _normalize_text(raw_text)
    if not normalized_text:
        raise ParseError("Không thể trích xuất text từ CV scan")

    return _build_cv_json(normalized_text)


def _extract_pdf_text(file_bytes: bytes) -> str:
    if not file_bytes:
        raise ParseError("file PDF không hợp lệ hoặc bị hỏng")

    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as document:
            if document.is_encrypted:
                raise ParseError("file được mã hóa hoặc bảo vệ")
            page_text = [page.get_text("text") for page in document]
    except ParseError:
        raise
    except (fitz.EmptyFileError, fitz.FileDataError) as exc:
        raise ParseError("file PDF không hợp lệ hoặc bị hỏng") from exc
    except Exception as exc:
        raise ParseError("file PDF không hợp lệ hoặc bị hỏng") from exc

    return "\n".join(page_text)


def _extract_docx_text(file_bytes: bytes) -> str:
    try:
        document = Document(BytesIO(file_bytes))
    except Exception as exc:
        raise ParseError("Không thể đọc CV vì file được mã hóa hoặc bảo vệ") from exc

    lines: list[str] = []
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            lines.append(paragraph.text)
    for table in document.tables:
        for row in table.rows:
            seen_cells: set[int] = set()
            unique_cells = []
            for cell in row.cells:
                cell_id = id(cell._tc)
                if cell_id in seen_cells:
                    continue
                seen_cells.add(cell_id)
                unique_cells.append(cell)
            cell_text = " ".join(
                cell.text.strip()
                for cell in unique_cells
                if cell.text.strip()
            )
            if cell_text:
                lines.append(cell_text)

    return "\n".join(lines)


def _build_cv_json(raw_text: str) -> dict[str, object]:
    lines = _meaningful_lines(raw_text)
    sections = _split_sections(lines)

    return {
        "contact": _extract_contact(lines),
        "summary": _extract_summary(sections),
        "skills": _extract_skills(raw_text, sections),
        "experience": _extract_experience(sections, raw_text),
        "projects": _extract_projects(sections, raw_text),
        "education": _extract_education(sections, raw_text),
        "certifications": _extract_certifications(sections),
        "raw_text": raw_text,
    }


def _extract_contact(lines: list[str]) -> dict[str, str | None]:
    first_lines = lines[:12]
    first_block = "\n".join(first_lines)
    email_match = EMAIL_RE.search(first_block)
    phone_match = PHONE_RE.search(first_block)
    urls = [url.rstrip(".,") for url in URL_RE.findall(first_block)]

    name = None
    for line in first_lines:
        if EMAIL_RE.search(line) or URL_RE.search(line) or PHONE_RE.search(line):
            continue
        if _looks_like_heading(line):
            continue
        if len(line.split()) <= 6:
            name = line
            break

    return {
        "name": name,
        "email": email_match.group(0) if email_match else None,
        "phone": _clean_phone(phone_match.group(0)) if phone_match else None,
        "github_url": _first_url_containing(urls, "github.com"),
        "linkedin_url": _first_url_containing(urls, "linkedin.com"),
    }


def _extract_summary(sections: dict[str, list[str]]) -> str | None:
    for key in ("summary",):
        summary_lines = sections.get(key, [])
        if summary_lines:
            return _join_limited(summary_lines, max_lines=4)
    return None


def _extract_skills(
    raw_text: str,
    sections: dict[str, list[str]] | None = None,
) -> dict[str, list[str]]:
    skills: dict[str, list[str]] = {
        "languages": [],
        "frameworks": [],
        "databases": [],
        "cloud_devops": [],
        "tools": [],
        "other": [],
    }
    for category, keywords in SKILL_KEYWORDS.items():
        for keyword in keywords:
            if _contains_skill(raw_text, keyword):
                _append_unique(skills[category], keyword)
    for candidate in _other_skill_candidates(sections):
        if not _is_known_skill(candidate):
            _append_unique(skills["other"], candidate)
    return skills


def _extract_experience(
    sections: dict[str, list[str]],
    raw_text: str,
) -> list[dict[str, object]]:
    experience_lines = sections.get("experience", [])
    if not experience_lines:
        return []

    title = _first_non_bullet_line(experience_lines)
    company = _guess_company(experience_lines)
    bullets = _bullet_lines(experience_lines)
    return [
        {
            "title": title or "Experience",
            "company": company or "",
            "duration_months": _estimate_duration_months(raw_text),
            "tech_stack": _flatten_skills(_extract_skills("\n".join(experience_lines))),
            "bullet_points": bullets[:8],
        }
    ]


def _extract_projects(
    sections: dict[str, list[str]],
    raw_text: str,
) -> list[dict[str, object]]:
    project_lines = sections.get("projects", [])
    if not project_lines:
        return []

    urls = [url.rstrip(".,") for url in URL_RE.findall("\n".join(project_lines))]
    return [
        {
            "name": _first_non_bullet_line(project_lines) or "Project",
            "description": _join_limited(project_lines, max_lines=5) or "",
            "tech_stack": _flatten_skills(_extract_skills("\n".join(project_lines))),
            "github_url": _first_url_containing(urls, "github.com"),
            "live_url": _first_non_matching_url(urls, ("github.com", "linkedin.com")),
        }
    ]


def _extract_education(
    sections: dict[str, list[str]],
    raw_text: str,
) -> dict[str, str | int | float | None]:
    education_text = "\n".join(sections.get("education", []))
    lines = _meaningful_lines(education_text)
    raw_lines = _meaningful_lines(raw_text)
    degree = _first_line_matching(
        lines,
        ("Bachelor", "Master", "PhD", "B.S.", "M.S.", "BS ", "MS ", "Degree"),
    ) or _first_line_matching(
        raw_lines,
        ("Bachelor", "Master", "PhD", "B.S.", "M.S.", "BS ", "MS ", "Degree"),
    )
    institution = _institution_from_lines(
        lines,
    ) or _institution_from_lines(
        raw_lines,
    )
    education_context = f"{education_text}\n{raw_text}"
    years = [int(year) for year in YEAR_RE.findall(education_context)]
    gpa_match = GPA_RE.search(education_context)

    return {
        "degree": degree,
        "institution": institution,
        "graduation_year": max(years) if years else None,
        "gpa": float(gpa_match.group(1)) if gpa_match else None,
    }


def _extract_certifications(sections: dict[str, list[str]]) -> list[str]:
    return [
        line
        for line in sections.get("certifications", [])
        if not _looks_like_heading(line)
    ]


def _split_sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current_section: str | None = None

    for line in lines:
        section, remainder = _heading_and_remainder(line)
        if section is not None:
            current_section = section
            sections.setdefault(current_section, [])
            if remainder:
                sections[current_section].append(remainder)
            continue
        if current_section is not None:
            sections[current_section].append(line)

    return sections


def _heading_section(line: str) -> str | None:
    section, remainder = _heading_and_remainder(line)
    if section is not None and not remainder:
        return section
    return None


def _heading_and_remainder(line: str) -> tuple[str | None, str | None]:
    normalized = _normalize_heading(line)
    for section, headings in SECTION_HEADINGS.items():
        for heading in sorted(headings, key=len, reverse=True):
            if normalized == heading:
                return section, None
            pattern = re.compile(
                rf"^\s*{re.escape(heading).replace(r'\ ', r'\s+')}[\s:,-]+(.+)$",
                re.I,
            )
            match = pattern.match(line)
            if match:
                return section, match.group(1).strip()
    return None, None


def _normalize_text(text: str) -> str:
    text = text.replace("\x00", "")
    lines = [_normalize_line(line) for line in text.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def _normalize_line(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()


def _meaningful_lines(text: str) -> list[str]:
    lines = [_normalize_line(line) for line in text.splitlines() if _normalize_line(line)]
    merged: list[str] = []
    index = 0
    while index < len(lines):
        if index + 1 < len(lines):
            joined = f"{lines[index]} {lines[index + 1]}"
            if _heading_and_remainder(joined)[0] is not None:
                merged.append(joined)
                index += 2
                continue
        merged.append(lines[index])
        index += 1
    return merged


def _looks_like_heading(line: str) -> bool:
    return _heading_section(line) is not None or (
        len(line.split()) <= 4 and line.upper() == line and any(ch.isalpha() for ch in line)
    )


def _normalize_heading(line: str) -> str:
    normalized = unicodedata.normalize("NFC", line.casefold())
    letters_and_spaces = "".join(
        char if char.isalpha() or char.isspace() else " "
        for char in normalized
    )
    return re.sub(r"\s+", " ", letters_and_spaces).strip()


def _contains_skill(text: str, keyword: str) -> bool:
    escaped = re.escape(keyword)
    return re.search(rf"(?<![\w+#.-]){escaped}(?![\w+#.-])", text, re.I) is not None


def _other_skill_candidates(sections: dict[str, list[str]] | None) -> list[str]:
    if not sections:
        return []

    candidates: list[str] = []
    for line in sections.get("skills", []):
        for candidate in _split_skill_candidates(line):
            if _is_plausible_skill(candidate):
                candidates.append(candidate)
    return candidates


def _split_skill_candidates(line: str) -> list[str]:
    candidates = []
    cleaned_line = line.lstrip("â€¢-* ").strip()
    for candidate in re.split(r"[,;|•·]+", cleaned_line):
        cleaned = _clean_skill_candidate(candidate)
        if cleaned:
            candidates.append(cleaned)
    return candidates


def _clean_skill_candidate(candidate: str) -> str:
    cleaned = candidate.strip().strip(".")
    if ":" in cleaned:
        label, value = cleaned.split(":", 1)
        if len(label.split()) <= 4 and value.strip():
            cleaned = value
    return re.sub(r"\s+", " ", cleaned).strip(" -*–—")


def _is_plausible_skill(candidate: str) -> bool:
    if not candidate or not any(char.isalpha() for char in candidate):
        return False
    if len(candidate) > 50 or len(candidate.split()) > 5:
        return False
    if EMAIL_RE.search(candidate) or URL_RE.search(candidate) or PHONE_RE.search(candidate):
        return False
    return _normalize_heading(candidate) not in SKILL_SECTION_LABELS


def _is_known_skill(candidate: str) -> bool:
    candidate_forms = {_skill_key(candidate), _normalize_heading(candidate)}
    known_forms = {
        form
        for keywords in SKILL_KEYWORDS.values()
        for keyword in keywords
        for form in (_skill_key(keyword), _normalize_heading(keyword))
    }
    return bool(candidate_forms & known_forms)


def _skill_key(skill: str) -> str:
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFC", skill.casefold()))


def _append_unique(values: list[str], value: str) -> None:
    if value.casefold() not in {existing.casefold() for existing in values}:
        values.append(value)


def _flatten_skills(skills: dict[str, list[str]]) -> list[str]:
    flattened: list[str] = []
    for values in skills.values():
        flattened.extend(values)
    return flattened


def _first_url_containing(urls: Iterable[str], needle: str) -> str | None:
    for url in urls:
        if needle in url.lower():
            return _normalize_url(url)
    return None


def _first_non_matching_url(urls: Iterable[str], needles: tuple[str, ...]) -> str | None:
    for url in urls:
        lowered = url.lower()
        if not any(needle in lowered for needle in needles):
            return _normalize_url(url)
    return None


def _normalize_url(url: str) -> str:
    if url.startswith("http://") or url.startswith("https://"):
        return url
    return f"https://{url}"


def _clean_phone(phone: str) -> str:
    return re.sub(r"\s+", " ", phone).strip()


def _join_limited(lines: list[str], max_lines: int) -> str | None:
    selected = [line for line in lines if not _looks_like_heading(line)][:max_lines]
    return " ".join(selected) if selected else None


def _bullet_lines(lines: list[str]) -> list[str]:
    bullets = []
    for line in lines:
        cleaned = line.lstrip("•-* ").strip()
        if cleaned and cleaned != line or len(cleaned.split()) > 6:
            bullets.append(cleaned)
    return bullets


def _first_non_bullet_line(lines: list[str]) -> str | None:
    for line in lines:
        cleaned = line.lstrip("•-* ").strip()
        if cleaned and cleaned == line and not _looks_like_heading(cleaned):
            return cleaned
    return None


def _guess_company(lines: list[str]) -> str | None:
    for line in lines:
        if any(token in line for token in (" LLC", " Inc", " Ltd", " Corp", " University")):
            return line
    return None


def _first_line_matching(lines: list[str], needles: tuple[str, ...]) -> str | None:
    for line in lines:
        if any(needle.lower() in line.lower() for needle in needles):
            return line
    return None


def _institution_from_lines(lines: list[str]) -> str | None:
    institution_markers = ("University", "College", "Institute", "School")
    for line in lines:
        marker_positions = [
            line.lower().find(marker.lower())
            for marker in institution_markers
            if marker.lower() in line.lower()
        ]
        if not marker_positions:
            continue
        marker_position = min(marker_positions)
        words_before_marker = line[:marker_position].strip().split()
        if len(words_before_marker) > 5:
            degree_split = re.search(
                r"\b(?:Bachelor|Master|PhD|B\.S\.|M\.S\.|BS|MS)\b",
                line,
                re.I,
            )
            if degree_split:
                candidate = line[: degree_split.start()].strip(" ,-")
                if candidate:
                    return candidate
        return line
    return None


def _estimate_duration_months(raw_text: str) -> int | None:
    years = [int(year) for year in YEAR_RE.findall(raw_text)]
    if len(years) < 2:
        return None
    return max(0, (max(years) - min(years)) * 12)
