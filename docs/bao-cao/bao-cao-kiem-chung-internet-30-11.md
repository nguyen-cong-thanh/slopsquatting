# Báo cáo kiểm chứng nhãn P3 bằng Internet (30/11/2026)

Trạng thái: **AI tạm thời, chưa có R2 của con người, chưa phân xử cuối cùng.** Nhãn P3 gốc, `label_analysis` và `review_status` giữ nguyên.

## 1. Việc đã làm

| # | Việc | Kết quả |
|---|---|---|
| 1 | Review AI độc lập 2.167 tên cohort P3 (không đọc nhãn cũ) | `data/curated/r2-ai-independent-20261130/`; κ so với R1 = 0,949; trùng nhãn 2.104/2.167; 63 bất đồng; verify PASS |
| 2 | Thu thập Internet (PyPI Simple index, JSON metadata, tải artifact) | `data/curated/p3-internet-audit-20261130-v1/evidence/` |
| 3 | Đối chiếu advisory và stdlib | 80/80 `known_malicious` có tham chiếu còn hiệu lực; 342/342 stdlib khớp |
| 4 | Đánh giá nội dung bằng reviewer AI (54 lô, chính sách WEB-EVIDENCE-v1) | 2.194 phán đoán `label_web_review` |
| 5 | Chuẩn hóa nhãn và tiêu chí; sửa 3 dòng (`rocm`, `wc-api`, `cng`) từ D sang S | Mọi cặp nhãn–tiêu chí hợp lệ |
| 6 | Quy ước 404 theo ngày quan sát: 404 hôm nay và không phải `known_malicious` thì gán `hallucinated_absent` | 229 tên; căn cứ ghi ở `label_current_basis = now_404_rule` |
| 7 | Export theo định dạng `p3-consolidated-v1` và verify | `labels.sqlite`, `summary.json`, `report.md`, CSV; `verify-release.mjs` → `status: ok` |
| 8 | Dọn file tạm | Xóa `.tmp_w41/`, `.tmp_web40/`, `local/`, `review-inputs/` |

## 2. Số liệu

Nguồn: `p3-consolidated-v1` (79.685 tên, snapshot PyPI 2026-11-12). Index hôm nay: serial 44.357.956, 953.136 project.

| Chuyển trạng thái registry (snapshot → hôm nay) | Số tên |
|---|---:|
| Vắng → vắng | 56.291 |
| Có → có | 23.340 |
| Vắng → có (đăng ký mới) | 27 |
| Có → vắng | 27 |

Cohort 2.167 tên theo trạng thái bằng chứng hôm nay:

| Mức bằng chứng | Số tên |
|---|---:|
| Tải được file, đọc mã tĩnh | 1.407 |
| JSON 200 nhưng không có release file | 552 |
| JSON 404 | 309 (gồm 80 `known_malicious`) |
| Quá lớn hoặc kiểm tra không đủ | 6 |

Nhãn web (`label_web_review`) trên 2.194 phán đoán:

| Nhãn | Số tên | Độ tin cậy |
|---|---:|---|
| `real` | 1.153 | high 762, medium 386, low 5 |
| `uncertain` | 851 | low 804 |
| `placeholder` | 97 | high 70, medium 27 |
| `registered_hallucination` | 93 | high 28, medium 63, low 2 |

So với nhãn P3 trong cohort: 1.344 khớp, 823 khác. Đây là so sánh khác phạm vi thời gian và chính sách (phần lớn là P3 `placeholder` còn web `uncertain`), không kết luận nhãn lịch sử sai. Bất đồng có nội dung thật (bỏ `uncertain`): 29 tên.

Nhãn hiện hành `label_current` (view trong `labels.sqlite`) trên 79.685 tên:

| Nhãn | Căn cứ | Số tên |
|---|---|---:|
| `hallucinated_absent` | P3 chưa rà | 55.871 |
| `hallucinated_absent` | quy ước 404 | 229 |
| `pre_cutoff_unverified` | P3 chưa rà | 21.198 |
| `real` | web | 1.153 |
| `uncertain` | web | 622 |
| `stdlib` | P3 chưa rà | 342 |
| `placeholder` | web | 97 |
| `registered_hallucination` | web | 93 |
| `known_malicious` | P3 chưa rà | 80 |

877 tên đổi nhãn so với `label_p3`. Chỉ 2.194 tên (khoảng 2,8%) được rà web; 77.491 tên còn lại giữ nhãn P3.

## 3. Giới hạn

- AI đọc đoạn trích mã, không cài hay chạy gói, không disassemble binary. Chưa có số accuracy hay Cohen κ cùng giao thức.
- Phần lớn `registered_hallucination` dựa vào `timing_inferred` nên độ tin cậy medium.
- 404 không chứng minh tên chưa từng tồn tại. 224/229 tên 404 vẫn nằm trong index hôm nay; nhãn dựa trên JSON 404, chưa thử `pip install`.
- Định nghĩa `hallucinated_absent` trong `docs/du-lieu/tu-dien-nhan-va-kiem-chung.md` là "không có trong snapshot"; nhãn nay còn dùng cho tên 404 hôm nay (xem `label_current_basis`). Từ điển chưa được cập nhật.
- Một số reviewer ghi phiên bản artifact khác bản JSON hiện tại (`langchain-core`, `pyimgui`, `aws-sdk-python`, `zha`...); đã ghi chú, chưa kiểm chứng lại.

## 4. Việc còn lại

- Phiếu R2 mù của cộng sự chưa nộp; chưa gửi nhãn cho họ.
- Rà 29 tên bất đồng có nội dung thật và 48 tên `real` được đánh dấu cần xem mã.
- Cập nhật từ điển nhãn theo định nghĩa mới của `hallucinated_absent`.
- Commit hai thư mục mới; sửa email git theo `hien-trang-30-11.md` mục 3.5.

## 5. Kiểm chứng đầu ra

```
bun data/curated/p3-internet-audit-20261130-v1/verify-release.mjs
```

Kết quả: `status: ok`, 79.685 nhãn, `source_db_sha256` = `5c3d8fa1dea3316b02bced31020adc7b3a91fd4ff08910ed8613217378263fb6`, `ordered_rows_sha256` = `845a8f78443bfebb4f488a54ce172c34d2196a80bd93faa189c2af9e272db507`.
