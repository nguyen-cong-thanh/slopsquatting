# Việc cần làm cho bài báo ICISN 2027 (hạn nộp 25/12/2026)

Chi tiết từng mục (bài đang viết gì, nguồn nói gì, câu đề xuất) nằm trong [phan-bien-20261202.md](phan-bien-20261202.md).
Sửa ở `main.tex` thì sửa luôn đoạn tương ứng ở `main-vi.tex`.

## Chờ tác giả quyết định

- [x] Khai báo dùng AI (C1), 12/12: tác giả chọn khai rà soát nhãn, soạn và dịch bài (mục "Use of AI tools" trong credits). Chưa khai việc AI viết mã và chạy thí nghiệm mô hình; nếu phản biện hỏi thì cân nhắc bổ sung.
- [x] Mã nguồn (C2), 12/12: mã và dữ liệu chỉ cấp khi có người xin. Gói sẵn ở `data/release/icisn2027-20261212/` (tạo lại bằng `scripts/make_release_bundle.py`); bài đã sửa câu Đạo đức: "the dataset and code are available to researchers on request".
- [x] Tên thầy: giữ "Duc Tho Mai" (12/12).
- [ ] ORCID của Van Hieu Nguyen, để khai khi nộp bài.
- [ ] Báo PyPI (12/12 tác giả đồng ý): thư và tệp đính kèm đã soạn ở [bao-pypi.md](bao-pypi.md); tác giả tự gửi. Gửi xong thì thêm vào mục Đạo đức câu "We shared the high-risk unregistered names with the PyPI security team before submission."

## Góp ý của thầy Thọ (16/12) và PR #2 của Hiếu

Bản góp ý: `Hieu_RevisedByTho.pdf`. Đối chiếu với bài ngày 16/12:

- [ ] P0. Mô tả luật nguồn gốc là phát hiện **bất nhất về thời gian**, không chứng minh ý đồ xấu (dùng câu thầy đề xuất ở tóm tắt, đóng góp, kết luận).
- [ ] P0. Phân biệt ba loại: tên ảo giác; đăng ký đáng ngờ (gói rỗng sau mốc, 32 tên); gói độc hại đã xác nhận (39 tên trong danh sách OSV/Datadog). Bỏ cách gọi "real squats" trong bài.
- [ ] P0. Bỏ "100%" khỏi tóm tắt; ở Bảng 3 ghi rõ là đúng theo cách dựng, không phải bằng chứng.
- [ ] P1. Recall kèm khoảng tin cậy: 25/28 = 89,3% (Wilson 95%: 72,8–96,3); chỉ ngày phát hành 8/28 (15,3–47,1); LR 2/28 (2,0–22,6). Thêm precision của luật trên các gói đã đăng ký (cần tính).
- [ ] P1. Chọn ngưỡng trên validation: PR #2 của Hiếu làm đúng việc này (108 test đạt). Gộp PR thì phải chạy lại các bộ phát hiện học máy (Bảng 3, Hình 1, các số tỷ lệ lọt); luật nguồn gốc không đổi. Đặc trưng LM cần GPU (Colab).
- [ ] P1. Độ nhạy theo loại mốc: trong 32 tên, 15 tên chắc chắn theo ngày phát hành, 17 tên dựa vào mốc **chính thức** (Mistral, Nemotron); không tên nào dựa vào mốc ước lượng hay mốc giới hạn trên.
- [ ] P2. Sơ đồ pipeline: bài đang đủ 10 trang, muốn thêm phải cắt chỗ khác.
- [ ] Khả năng tái lập (nhược điểm 6): có công khai mã nguồn và schema (không có tên) hay giữ cấp theo yêu cầu.
- Đã có sẵn trong bài: "partly circular" (nhược điểm 1, 5); cần biết mô hình gợi ý, mốc và ngày phát hành (nhược điểm 4, ở Kết luận); 28 gói là ít (Hạn chế).

## Phản biện mù toàn bài, 12/12

Một agent mới, chỉ đọc `main.tex` và `refs.bib`, đánh giá BORDERLINE với 26 ý. Đã đối chiếu từng ý với dữ liệu và sửa cả hai bản (vẫn 10 trang, không tràn lề):

- Tóm tắt nói quá: bỏ so sánh 0,48% với 0,19% (khoảng tin cậy chồng nhau); ghi rõ bộ metadata huấn luyện trên gói mô phỏng, bắt nhiều nhất 2/28 gói thật vì dựa vào tuổi gói; luật nguồn gốc 0% "theo cách dựng".
- Sai số liệu: "160 nhãn thay đổi sau đối chiếu" sửa thành 96 tên được đối chiếu, đổi 9 nhãn (`paper5f.py` khoá `reconcile`); 94 tên chỉ qua một lượt được nêu rõ; R1 là Claude, R2 là 12 phiên GPT-6.1.
- Định nghĩa: mốc dữ liệu sớm nhất trong các mô hình gợi ý; mẫu âm của bộ phát hiện; "gói chiếm tên thật" = tên ảo giác đã bị đăng ký; tên ảo giác gồm những gì; 32 so với 28 (4 tên chỉ phiên bản cũ gợi ý); tuổi trung vị gói thật 597 ngày so với 56 ngày.
- Dương tính giả của luật: đều là gói thật ra đời sau mốc, tức lời gợi ý cũng là ảo giác; Mistral gợi ý 24/28 gói thật.
- Bảng 3: bỏ dòng đặc trưng thủ công, thêm dòng LR (2/28); chú thích AUC của luật.
- Bỏ mục Thảo luận, gộp vào Kết luận; bỏ tiêu đề mục con "Lệnh cài đặt…" và "Câu hỏi nào…".
- Hạn chế: một nhà cung cấp suy luận; mốc chính thức của Mistral có thể quá sớm; nhãn chỉ bắt gói rỗng; không có bộ phát hiện đã công bố làm mốc so sánh.
- refs.bib: Ohm (DIMVA 2020, LNCS 12223), Ladisa (IEEE), Churilov v4, ngày truy cập Trend Micro và 0pstech.
- Không làm vì hết chỗ: cột dương tính giả trên gói mới, bảng mốc dữ liệu 16 phiên bản, trích dẫn OSV/Datadog/PEP 503, URL mã nguồn (chờ C2).

## Đã xử lý ngày 12/12 (theo số trong phạm vi 5 model)

- A1: mẫu kiểm trích tên ghi đúng là 200 tên bịa chưa đăng ký, bộ rà soát LLM kiểm, tác giả duyệt.
- A2: mốc dữ liệu "ghi kèm nguồn, tác giả duyệt", không còn "đã được kiểm".
- A3: đã đúng sau khi tính lại (1.357 tên cần phán đoán, 1.263 tên duyệt mù hai lượt).
- A4, A5: lượt kiểm thứ ba so với nhãn v3: 60,0%, κ 0,415; 463 trong 546 chỗ lệch là để trống; 83 khẳng định thực chất được đối chiếu; 19 tên tranh cãi trong phạm vi: giữ 18, đổi 1 (hython). Số tính lại bằng `review/paper5f.py` (khoá `vs_v3`).
- A6: mục Hạn chế ghi lượt kiểm thứ ba chủ yếu do agent LLM điền.
- A7: hết hiệu lực; độ rộng khoảng tin cậy của 5 model đều dưới 0,6 điểm.
- A8: hết hiệu lực (28 gói thật, không dùng để huấn luyện, bài đã viết đúng).
- A9: bảng cũ đã thay. Thêm vào văn bản: bộ metadata cũng báo nhầm 99% gói thật mới đăng ký; LR bắt được nhiều nhất 2/28 gói thật (trước đó bài viết sai là "không bắt được gói nào", "không quá một gói").
- A10: 11 tên đăng ký giữa hai lần chụp: 8 dự án thật, 2 gói rỗng, 1 gói giữ chỗ.
- B1: "bị đăng ký thường hơn một chút" thay cho "chính là những tên bị đăng ký".
- B2: đã sửa từ trước ("khoảng 1.500 tên chiếm một phần lớn").
- B3: Trend Micro: 21 tên tự ghi là gói nghiên cứu vô hại; Churilov thấy tỷ lệ bị đăng ký tương tự giữa tên đã và chưa công bố; chính sách cấp theo yêu cầu chỉ là thận trọng.
- B4: đơn vị là 250 cặp (tên, câu hỏi) mỗi model.
- B5: thêm "To our knowledge".
- B6: hết hiệu lực; kiểm CSDL: 0 câu trả lời của 5 model còn phần suy luận, nên "Reasoning modes were disabled" đúng.
- C3: đã có trong bài (tấn công mô phỏng, 28 gói thật, câu hỏi chọn cho độ bền, ảnh chụp thứ hai 30/11 phủ hết thời gian thu).
- E1: tham số ba tác vụ khớp từng chữ với `generate_code.py` và `generate_package_names.py` của Spracklen (commit bd3031cc).
- E2: đối chiếu trang tóm tắt arXiv: ConfuGuard dùng metadata, Krishna đo nhiều ngôn ngữ và nhiều mô hình; Ohm, Ladisa, Neupane khớp với tiêu đề bài. Chưa đọc toàn văn.
- E3: hết hiệu lực (GLM ra khỏi phạm vi).
- Notebook của Hiếu (04/12, 08/12): phần mô hình đã làm lại thay thế; không dùng kết quả notebook trong bài.
- Sau khi sửa, cả hai bản vẫn đúng 10 trang (đã gộp đoạn "dữ liệu công bố", rút đoạn mở đầu, bỏ chi tiết "80 câu có import").

## Cập nhật 11–12/12: bỏ hẳn Llama và GLM

- Bài chỉ còn 5 họ model (Mistral, Qwen, Nemotron, DeepSeek, MiMo) và các bản cũ của chúng; không nhắc Llama, GLM ở bất cứ đâu.
- Nhãn trong phạm vi bài: `rules-v3-5f` (`src/slopcollect/review/scope.py`), tính lại phép thử thời gian chỉ với model trong phạm vi: 32 tên bịa đã bị đăng ký, 28 gói chiếm tên thật trong bộ dữ liệu phát hiện.
- Mọi số trong `main.tex` và `main-vi.tex` đã tính lại (`src/slopcollect/review/paper5f.py`, `data/exports/*-5f-20261212`). Chi tiết nhóm A, B, C, E gốc ở phan-bien-20261202.md (số cũ, trước khi thu phạm vi).
- [x] Dịch hai bản qua Overleaf (12/12): cả hai đúng 10 trang tính cả tài liệu tham khảo, không lỗi, không tràn lề. Đã rút gọn mục 6 (gộp "Kết quả" với "Độ bền"), Thảo luận, Hạn chế, Kết luận và vài câu ở mục 5; bỏ câu về độ dài tên (trung vị 14 so với 10 ký tự). Bài đang sát 10 trang: thêm chữ nào thì phải bớt chữ khác.
- [x] Đổi tên bài (12/12): "...: A Time-Aware Labeled PyPI Dataset and a Provenance-Based Detector" (không dùng "Time-Aware Detector" để khỏi lặp "Time-Aware").
- [ ] Hạn chế cần nhớ khi trả lời phản biện: 25/28 gói thật có phần vòng lặp (nhãn dùng cùng bằng chứng thời gian); ước lượng danh sách theo dõi lạc quan (hai bên chung bộ câu hỏi); dương tính giả của Mistral 4,3% do mốc chính thức có vẻ cũ.
- [x] Commit code và thư mục bài báo: commit f9a3b00 trên main (04/12/2026), chưa push.
