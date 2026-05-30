# TICKET-07 — cv_parser.py (PDF/DOCX → cv_json)

**Slice:** VS-2  
**Layer:** Backend / ML  
**Blocks:** TICKET-08, TICKET-10  
**Blocked by:** TICKET-01 (cần môi trường chạy)

## Mô tả

Parser chuyển file CV thành `cv_json` theo schema Section 5.4 của PRD. Có thể bắt đầu song song với TICKET-05/06.

## Việc cần làm

- [ ] `backend/app/ml/cv_parser.py` — `parse_cv_to_json(file_bytes, content_type) -> cv_json`
- [ ] Hỗ trợ PDF (dùng `pdfplumber` hoặc `pymupdf`) và DOCX (dùng `python-docx`)
- [ ] Extract: contact, summary, skills (raw list), experience, projects, education, certifications
- [ ] `raw_text` fallback nếu structured parse thất bại
- [ ] Raise `ParseError` với message rõ ràng cho: CV scan (no text layer), file mã hóa
- [ ] Output phải conform `cv_json` schema (Section 5.4 PRD)
- [ ] Test file: `tests/test_cv_parser.py` với 5+ CV mẫu thực tế (PDF + DOCX)

## Acceptance Criteria

- [ ] Parse CV PDF thông thường → `cv_json` có đủ fields
- [ ] Parse CV DOCX → `cv_json` có đủ fields
- [ ] CV scan → raise `ParseError` với message "Không thể trích xuất text từ CV scan"
- [ ] Unit test pass cho tất cả edge cases trong PRD Section 9
