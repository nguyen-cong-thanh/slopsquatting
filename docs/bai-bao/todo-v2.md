# Việc cần làm v2 cho bài ICISN 2027 (hạn nộp 25/12/2026)

Nguồn: bản góp ý lần hai của thầy Thọ, `ICISN2027_ThoRevised.docx` (21/12). Danh sách cũ ở [todo.md](todo.md) (đã xong hết phần góp ý 16/12).
Sửa ở `main.tex` thì sửa luôn `main-vi.tex`. Bài đang đúng 10 trang: mỗi bảng mới phải đổi bằng bớt chữ hoặc đưa xuống phụ lục.

Ghi chú: `data/` không có ở máy cục bộ (DB nằm trên server), mọi việc chạy số liệu làm trên server hoặc Colab. Các mục đánh dấu "người" cần người làm, code không thay được.

## Tiến độ 21/12

Bản sửa nằm ở thư mục mới `paper/icisn2027-v20261221/` (main.tex, main-vi.tex, refs.bib). Thư mục gốc `paper/icisn2027/` giữ nguyên bản trước góp ý lần hai.

Đã làm trong bản mới: A1, A2, A3, A5, A6, A8, A10, A11, A12, A13. A14 chưa áp dụng vì bài chưa có bảng Wilson 11 dòng.
Số name-only (n-gram ký tự + LR: 0,778 / 21,0%; thêm LM: 0,865 / 27,9%) lấy từ notebook Colab 18/12 (`notebooks/colab-bo-phat-hien-20261218.ipynb`) làm gốc. Đã đối chiếu: Bảng 3 các dòng có dấu p, Hình 2, 42% (33–53), 3,2% (2,4–4,1), FP Mistral 4,3%, Wilson CI, F1.

Còn phải làm:
- [ ] A4 (tác giả chọn tiêu đề), A7 (bảng Related Work, tốn chỗ).
- [ ] A9: chạy `src/slopcollect/review/paper5f.py` (khoá `reconcile`, `vs_v3`) trên server để sửa 1.355 / 1.366 / 96.
- [ ] Đối chiếu với `data/exports/detector-5f-val/base/results.md` trên server: 3 dòng Bảng 3 không có dấu p (metadata only, name + metadata, no age) và hai câu "99,7% gói thật mới", "64,3% khi bỏ tuổi gói". Notebook 18/12 không phủ các số này.
- [ ] A8: kiểm tay tiêu đề, số trang ConfuGuard trên dl.acm.org (DOI có đăng ký, chưa đọc được trang ACM).
- [ ] B1, B2, B4 chạy trên server hoặc Colab; B5 cần người; B3 và nhóm C nếu còn thời gian.
- [ ] Biên dịch Overleaf bản `icisn2027-v20261221`, kiểm 10 trang (bản mới thêm khoảng 10 dòng chưa cắt bù), đối chiếu hai bản en/vi.

## Tiến độ 22/12 (Claude, trên máy chủ)

Đã làm trong `paper/icisn2027-v20261221/` (en + vi), chưa biên dịch, chưa cắt trang (12 bảng):
- A4: đổi tiêu đề theo gợi ý của thầy; keywords theo §1.1.
- A7: bảng so sánh Related Work + đoạn "Research gap" (không nhận là lớn nhất, nêu Spracklen 576.000 mẫu).
- A9: viết lại đoạn Review + bảng giai đoạn rà soát. 1.366 = toàn bộ 1.355 + 11 tên có nhãn cuối hallucinated_absent; 96 = hợp của 31 bất đồng hai lượt, 41 tên lượt ba mô tả nội dung khác, 37 tên chưa chắc chắn.
- A10: bảng độ nhạy theo khoảng dự phòng. A14: cột KTC Wilson trong Bảng 3 (4/28: 5,7–31,5).
- B1: đoạn + bảng theo nhóm tuổi, phép khớp tuổi (`slopcollect.detect.extra_eval`, kết quả `data/exports/extra-eval-20261222`). Tái lập đúng 8/28, 7/28, 2/28, 25/28.
- B2: bảng TP/FP/FN/TN theo đơn vị; bảng 380 cảnh báo tái lập đúng (25 / 313 / 31 / 11) trong `extra_eval`.
- B3: đoạn Principle theo cặp T(p,m), T(p) = max; Bảng 2 tính theo cặp (`rates --pair-level`, 74 lượt gợi ý đổi, tỷ lệ lệch ≤ 0,01 điểm); file cặp `pairs.csv.gz` (`slopcollect.review.query_time`), thêm vào gói dữ liệu cấp theo yêu cầu.
- B4: đoạn + bảng trạng thái lúc truy vấn: 0 tên trong ảnh chụp 12/11 tải lên sau lần gợi ý đầu; 470 chưa xác định; 11 tên mới giữa hai ảnh chụp (4 tải lên sau khi được gợi ý).
- B5: 232 gói, κ 0,895 trước hòa giải, 14 hòa giải; bảng kiểm chứng nhãn, bảng P/R/F1 4 bộ phát hiện, câu trong tóm tắt, Giới hạn, Kết luận.
- C: bảng tái lập; repo công khai: ANNOTATION.md, SCHEMA (trường theo cặp), cặp của 32 tên, results/extra_eval, results/query_time, content_validation.json.

Còn lại: biên dịch Overleaf và cắt về 10 trang; kiểm tay ConfuGuard trên dl.acm.org; ORCID của Hiếu; báo PyPI.

## Ngân sách trang (bản tiếng Anh hiện 10 trang, trang 10 gần đầy, dư khoảng 1–3 dòng)

Chưa có LaTeX ở máy này; chỉ Overleaf mới xác nhận được số trang. Ước lượng của file Thọ nếu đưa hết vào thân bài: khoảng 130 dòng, tức +2,5 đến 3 trang. Quy tắc: thêm bao nhiêu dòng thì cắt bấy nhiêu dòng.

- Vào thân bài (khoảng +30 dòng): A1, A2, A3, A5, A6, A8, A9, A12, A13, một đoạn về nhóm tuổi (B1) và một đoạn về kiểm nội dung (B5), một câu về snapshot (A11), một câu về nhãn theo cặp (B3).
- Bảng thành câu hoặc cột thêm: bảng Wilson CI nhập vào cột "Reg. hall." của Bảng 3 hoặc chỉ nêu CI cho dòng chính trong văn bản; bảng so sánh Related Work thành 3 câu; bảng độ nhạy cutoff thành một câu (đã có "31, 26, 20, 5").
- Xuống repo công khai hoặc phụ lục nếu nhà tổ chức cho phép: bảng nhóm tuổi, confusion matrix, bảng kiểm tay, bảng tái lập, bảng đăng ký mới giữa hai snapshot.
- Nguồn cắt (khoảng 25–30 dòng): Hình 2 (evasion) thành 2 câu (khoảng 14 dòng), đoạn "What hallucinated names look like" rút (khoảng 4–5 dòng), đoạn persistence và watch list rút (khoảng 5 dòng), bỏ đoạn Package confusion ở Related Work nếu bảng so sánh vào.
- Chưa xác minh: giới hạn 10 trang có tính tài liệu tham khảo và có cho phụ lục không. Đọc lại call for papers trước khi quyết định xuống phụ lục. `main-vi.tex` hiện 9 trang nên còn dư, nhưng bản nộp là bản tiếng Anh.

## Thứ tự làm

1. Nhóm A (sửa bài, không cần dữ liệu mới) và nhóm B1, B2 (chạy từ dữ liệu có sẵn).
2. B4 (một truy vấn SQL), rồi B5 chạy song song với viết bài.
3. B3 nếu còn thời gian (không đổi kết luận).
4. Chốt số, đối chiếu hai bản, biên dịch Overleaf, kiểm 10 trang.

## A. Chỉ sửa bài

- [x] A1. Câu AUC ở mục 6.2 mâu thuẫn Bảng 3 (bài viết "best baseline 0,779 / 21,8%", Bảng 3 có dòng 0,865 / 27,9%): thay bằng câu đề xuất §9.1 của Thọ (0,779 → 0,865; 21,8% → 27,9% ở FPR 1,0%).
- [x] A2. Tóm tắt (§1.1): đưa dataset và cách gán nhãn lên đầu; thêm precision 6,6%; thêm "partly dependent on temporal evidence"; không đánh đồng 32 đăng ký đáng ngờ với 32 gói độc hại.
- [x] A3. Đóng góp cuối mục 1 (§1.2): viết lại thành 3 đóng góp (dataset; khảo sát thực nghiệm; cảnh báo nguồn gốc giải thích được).
- [ ] A4. Tiêu đề (§1.3): cân nhắc "Time-Aware Characterization and Provenance-Based Detection of LLM Package Hallucinations in PyPI". Hiện là "...A Time-Aware Labeled PyPI Dataset and a Provenance-Based Detector". Hỏi tác giả chọn.
- [x] A5. Mục 6.4 (§5.4): thay đoạn phân tích bằng bản có Wilson CI và precision 6,6% trên 380 cảnh báo; ghi precision 7,16% khi bỏ 31 gói chưa xác định; không tính lại FPR từ 380 cảnh báo.
- [x] A6. Giới hạn và Kết luận (§10): thay bằng hai đoạn đề xuất; thêm "independent validation" vào hướng tiếp theo.
- [ ] A7. Related Work (§8): thêm bảng so sánh với Spracklen, Churilov, Raj & Sahu, ConfuGuard; thêm đoạn "khoảng trống nghiên cứu"; không nhận là lớn nhất (Spracklen đã 576.000 mẫu).
- [x] A8. (đã ghi vào refs.bib; DOI có đăng ký nhưng chưa đối chiếu được tiêu đề và số trang, cần kiểm tay trên dl.acm.org) `refs.bib`, mục `jiang2025` (ConfuGuard): đổi từ arXiv:2502.20528 (2025) sang ICSE 2026, pp. 1980–1992, DOI 10.1145/3744916.3773229. Bỏ `?utm_source=chatgpt.com` trong URL Thọ đưa. Tự kiểm DOI và số trang trước khi ghi.
- [ ] A9. Số khớp §9.3: bài viết 1.355 tên duyệt, lượt thứ ba 1.366; "96 contested" không khớp 2,5% bất đồng trên 1.263 (khoảng 32). Đối chiếu bằng `review/paper5f.py` (khoá `reconcile`, `vs_v3`), rồi viết rõ: giai đoạn nào, bao nhiêu tên, các lượt nào bất đồng. Chưa kết luận 11 tên chênh là 11 tên mới giữa hai snapshot.
- [x] A10. Bảng độ nhạy cutoff (§6.5): 32 / 31 / 26 / 20 / 5 ứng với biên 30 / 90 / 180 / 365 / 730 ngày (100% / 96,9% / 81,3% / 62,5% / 15,6%); thêm câu giải thích mốc công bố có thể không phản ánh hết tri thức sau fine-tuning, và ngày lên PyPI không phải ngày mã xuất hiện lần đầu trên Internet.
- [x] A11. Mục 3, PyPI snapshots (§7): thêm đoạn phân biệt "có trong snapshot" với "có tại thời điểm truy vấn" (11–26/11 so với snapshot 12/11); bảng 11 tên mới giữa hai snapshot (8 / 2 / 1) đã có số trong bài, chỉ cần dạng bảng nếu còn chỗ.
- [x] A12. Mục 6.4, nêu rõ đơn vị đánh giá ở chú thích Bảng 3 (tên hay cặp tên–model) và đoạn "package-level and pair-level are reported separately" (§9.2). Không gộp FPR 1,35% (cặp) với precision 6,6% (tên) thành một confusion matrix.
- [x] A13. Mục 6.4, ghi rõ nhãn nội dung độc lập chỉ độc lập về thời gian: 32 gói đăng ký rỗng đã được gắn nhãn bằng chính việc kiểm nội dung. Phần độc lập thật là 20 gói có dấu hiệu cố ý đăng ký không phụ thuộc thời gian (18/20, đã có trong bài).
- [x] A14. (bài chưa có bảng Wilson nên chưa dùng số này) Lỗi trong file Thọ, §5.3: Wilson CI của adversarial 4/28 là 5,7–31,5, không phải 32,6 (đã tính lại 11 dòng, các dòng còn lại khớp). Dùng 31,5 khi đưa bảng vào bài.

## B. Cần sửa hệ thống (code và dữ liệu)

### B1. Detector theo nhóm tuổi gói (§4)

- [ ] `src/slopcollect/detect/timeaware.py`: thêm bảng recall/FPR theo nhóm tuổi 0–30, 31–90, 91–365, >365 ngày cho detector metadata và luật nguồn gốc. Giữ nguyên mô hình và ngưỡng, không chỉnh trên test.
- [ ] Dương: 28 gói đăng ký rỗng (`obs_df`, tuổi trung vị 597 ngày) và mẫu mô phỏng; âm: negatives của tập test và `new_pkgs` (tuổi trung vị 56 ngày). Nhóm không có mẫu dương ghi N/A, không ghi 0%.
- [ ] Thêm phép age-matched (lấy âm có phân bố tuổi như dương) ở nhóm đủ mẫu.
- [ ] Ghi vào `results.json` và chép số vào bài (mục 6.2, một đoạn ngắn; bảng đầy đủ xuống phụ lục nếu hết chỗ).
- [ ] Chạy trên server hoặc Colab: `--dataset` và `--pypi` như docstring đầu `timeaware.py`.

### B2. Confusion matrix và đơn vị đánh giá (§5.2, §9.2)

- [ ] `timeaware.py`: xuất TP/FP/FN/TN cho từng detector, kèm đơn vị (tên hoặc cặp), số dương và số âm của tập test. Hiện chỉ có AUC, `tpr`, `fpr_llm_real` và chuỗi `observed_flagged`.
- [ ] Viết script tái lập bảng 380 cảnh báo (25 đăng ký rỗng, 313 gói thật, 31 chưa chắc chắn, 11 giữ chỗ). Hiện không file `.py` nào có số 380, nên bảng này không tái lập được. Tên đề xuất: thêm vào `review/paper5f.py`.
- [ ] Thêm bảng Wilson CI cho 28 mẫu và 11 cấu hình (dùng `wilson()` của `review/rates.py`) vào `paper5f.py`. Kết quả đã tính tay khớp bản thảo trừ dòng 4/28 (A14).
- [ ] Ghi rõ cách xử lý 31 gói chưa xác định (precision 6,58% tính cả, 7,16% khi loại).

### B3. Nhãn theo cặp (gói, model) (§6)

- [ ] Nhãn gói hiện là "có ít nhất một model đã gợi ý mà gói lên PyPI sau mốc + 30 ngày" (`timing.py`, biến `pre`), tức đã khớp `T_package = max` của Thọ. Chỉ cần ghi đúng chữ này trong bài (A3 mục "Principle") và bỏ chữ "earliest cutoff" nếu gây hiểu nhầm.
- [ ] `src/slopcollect/stages/export.py`: thêm tệp cặp (tên, model) với `model_id`, `query_timestamp`, `first_upload_timestamp`, `cutoff_timestamp`, `cutoff_source`, `release_timestamp`, `delta_cutoff_days`, `delta_release_days`, `temporal_flag`, `content_label`, `registry_status` (bảng §6.4).
- [ ] `src/slopcollect/review/rates.py`: tính lại tỷ lệ bịa theo cặp (gói đăng ký rỗng chỉ tính là bịa với model mà Δcut > 30 ngày hoặc Δrel > 0). Ảnh hưởng nhỏ (32 tên), nhưng phải kiểm lại Bảng 2.
- [ ] Cập nhật `docs/SCHEMA.md` của repo công khai và `scripts/make_release_bundle.py` nếu đổi schema; sau đó đẩy lại repo công khai.

### B4. Thời điểm truy vấn so với snapshot (§7)

- [ ] SQL trên server: tên có `package_features.first_release_at` muộn hơn `MIN(generations.created_at)` của lần gợi ý sớm nhất (`v_mentions` JOIN `generations`). Đếm số tên theo nhãn, đặc biệt nhóm lên PyPI trong 11–12/11 (sau lúc truy vấn, trước snapshot 1).
- [ ] Gắn `registered_after_query` hoặc `indeterminate` (gói đã bị xoá, thiếu lịch sử). `review/resnapshot.py` đã có mẫu cho các tên mới sau 12/11.
- [ ] Nếu có tên bị ảnh hưởng thì kiểm lại ảnh hưởng đến 32 và 28; nếu không thì ghi một câu trong bài.

### B5. Nhãn nội dung độc lập và kiểm tay (§2, §3) (người)

- [ ] `src/slopcollect/review/manual_sheet.py`, `evidence.py`: thêm chế độ `--no-temporal`. Phiếu mù không có cột `moc_som_nhat`, `moc_muon_nhat`, `tai_len_dau`, `ton_tai_truoc`, `thoi_gian_cong_cu`, `sau_ngay_phat_hanh_cua`, `cau_tra_loi_som_nhat`, không có kết quả detector. Nhãn đích: Functional / Suspicious non-functional / Indeterminate, kèm mức tin cậy và bằng chứng (đường dẫn tệp, mô tả).
- [ ] Script lấy mẫu phân tầng 232 gói: 32 đăng ký rỗng, 100 gói thật, 50 giữ chỗ, 50 trước mốc. Lấy từ cả nhóm bị luật cảnh báo và không bị cảnh báo; ghi phương pháp lấy mẫu và seed. Đây là mẫu phân tầng, precision tính trên đó không đại diện toàn PyPI.
- [ ] Hai người đánh giá độc lập, chỉ phân tích tĩnh (không cài, không chạy gói chưa kiểm). Tính κ và tỷ lệ đồng thuận **trước** phân xử; sau đó ghi số bất đồng, số nhãn sửa, số chưa đủ bằng chứng. `review/agreement.py` có `cohen_kappa` để dùng lại.
- [ ] Tính bảng Recall/Precision/F1 cho Name-only, Metadata, Name + Metadata, Provenance trên nhãn nội dung độc lập (§2.3). Nếu luật kém: giữ vai trò "provenance inconsistency warning", không viết thành detector độc lập.
- [ ] Phương án rút gọn nếu không kịp trước 25/12: kiểm đủ 32 đăng ký rỗng và tập nhỏ hơn cho ba nhóm còn lại; báo cáo đúng số gói thực tế đã kiểm, viết rõ "limited to N packages". Thêm ngay vào mục Hạn chế nếu chưa có người thứ hai (hiện bài ghi "no independent second human annotator").
- [ ] Cập nhật mục "Use of AI tools" nếu bộ kiểm có hỗ trợ LLM.

## C. Tái lập và hoàn thiện

- [ ] Bảng tái lập (§9.4): thêm seed ngẫu nhiên, siêu tham số gradient boosting (`max_iter=400`, `learning_rate=0.06`, `max_leaf_nodes=31`, `l2_regularization=1.0`, `random_state=0` trong `timeaware.py`), ngưỡng gom cụm tên, số cụm train/test, hướng dẫn gán nhãn thủ công. Đưa vào phụ lục hoặc repo công khai nếu hết chỗ.
- [ ] Chạy lại `scripts/make_release_bundle.py` sau B3; cập nhật repo công khai `nguyen-cong-thanh/slopsquatting-provenance` (kèm `results/` mới của B1, B2).
- [ ] Biên dịch hai bản trên Overleaf, kiểm đúng 10 trang tính cả tài liệu tham khảo, không tràn lề (`scripts/overleaf.py`).
- [ ] Đối chiếu mọi số mới giữa `main.tex` và `main-vi.tex`; cập nhật `docs/bai-bao/todo.md` và `docs/bai-bao/dan-y.md` khi xong.
- [ ] Còn mở từ todo cũ: ORCID của Van Hieu Nguyen; gửi báo PyPI rồi thêm câu vào mục Đạo đức.

## D. Cần tác giả quyết định

- [ ] Có đổi tiêu đề (A4) hay giữ.
- [ ] Bảng nào vào thân bài, bảng nào xuống phụ lục hoặc cắt (A7, A10, A11, B1, B2 đều thêm bảng).
- [ ] Ai là người đánh giá thứ hai cho B5, và quy mô kiểm cuối cùng (232 hay bản rút gọn).
