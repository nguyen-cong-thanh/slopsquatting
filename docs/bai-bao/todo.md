# Việc cần làm cho bài báo ICISN 2027 (hạn nộp 25/12/2026)

Chi tiết từng mục (bài đang viết gì, nguồn nói gì, câu đề xuất) nằm trong [phan-bien-20261202.md](phan-bien-20261202.md).
Sửa ở `main.tex` thì sửa luôn đoạn tương ứng ở `main-vi.tex`.

## Chờ tác giả quyết định (trả lời một lần rồi sửa một lượt)

- [ ] Có sửa toàn bộ nhóm A và B theo câu đề xuất trong phản biện không?
- [ ] Khai báo dùng AI (C1): AI đã dùng cho những việc gì (gán nhãn, viết mã, soạn bài, dịch...). Câu khai báo do tác giả duyệt. Xem thêm ICISN có quy định riêng không.
- [ ] Mã nguồn (C2): có công bố không, ở đâu (GitHub công khai, hay cấp theo yêu cầu).
- [ ] Tên thầy viết "Duc Tho Mai" hay "Duc-Tho Mai" (hồ sơ ORCID của thầy có gạch nối).
- [ ] ORCID của Van Hieu Nguyen, để khai khi nộp bài.

## A. Viết sai hoặc thiếu so với dữ liệu

- [ ] A1. "280 tên kiểm tay": thực tế AI kiểm, chủ nhiệm duyệt, mẫu lấy từ nhóm tên bịa chưa đăng ký (40 tên mỗi model).
- [ ] A2. "Mốc dữ liệu đã được kiểm": thực tế AI lập kèm nguồn, chủ nhiệm duyệt.
- [ ] A3. 2.167 tên: thực tế duyệt 2.472 tên, trong đó 2.167 tên được duyệt mù lượt hai.
- [ ] A4. Lượt kiểm thứ ba: dùng số so với nhãn v3 (63,9%, κ 0,449) thay cho v2.
- [ ] A5. 36 tên tranh cãi: giữ 34, đổi 2 (không phải giữ cả 36); có 15 sửa đổi được nhận.
- [ ] A6. Ghi ở mục Hạn chế: phiếu kiểm thứ ba chủ yếu do AI điền, người xem lại không sửa nhãn nào.
- [ ] A7. Chú thích Bảng 2: độ rộng khoảng tin cậy "below 0.6" thành "below 0.8" (Llama 0,77).
- [ ] A8. 74 gói chiếm tên thật nằm ở cả hai tập và không dùng để huấn luyện, không phải "trong tập kiểm thử".
- [ ] A9. Bảng bộ phát hiện:
  - thêm dòng LR (bắt 5/74);
  - thêm cột báo nhầm trên gói mới (97–99%);
  - sửa "3 of 74" thành "3 to 5 of 74";
  - thêm một câu: với bộ LR, mua khoảng 1 USD sao hoặc lượt tải là tỷ lệ lọt lên 81%.
- [ ] A10. 27 tên mới đăng ký: 15 trong 21 tên là dự án thật; 6 gói rỗng do AI đọc, không phải người.

## B. Kết luận mạnh hơn dữ liệu

- [ ] B1. Thảo luận: "tên nhiều model bịa chính là tên bị đăng ký" thành "bị đăng ký thường hơn khoảng 3 lần" (76/104 tên bị đăng ký chỉ do một model bịa).
- [ ] B2. "Vài nghìn tên chiếm phần lớn số lần nhắc" thành "chiếm một nửa".
- [ ] B3. Trend Micro: nêu rõ 21 tên tự ghi là gói nghiên cứu vô hại, và Churilov thấy tỷ lệ bị đăng ký như nhau giữa tên đã và chưa công bố. Viết dè dặt câu "công bố dẫn tới bị chiếm tên".
- [ ] B4. Độ bền qua phiên bản: đơn vị là cặp (tên, câu hỏi), 250 cặp mỗi model, không phải "tên".
- [ ] B5. Thêm "To our knowledge" vào câu khẳng định tính mới ở mục Nghiên cứu liên quan.
- [ ] B6. "Đã tắt chế độ suy luận" thành "tắt ở mọi nơi API cho phép" (GLM qua API không có công tắc).

## C. Khai báo và hạn chế

- [ ] C1. Khai báo dùng AI (xem phần chờ quyết định).
- [ ] C2. Mã nguồn (xem phần chờ quyết định).
- [ ] C3. Thêm vào mục Hạn chế:
  - bộ phát hiện chỉ thử trên 3 model nguồn, metadata là mô phỏng;
  - độ bền qua phiên bản đo trên các cặp đã chọn;
  - dữ liệu thu đến 26/11 nhưng đối chiếu với ảnh chụp PyPI ngày 12/11.

## E. Còn phải tự kiểm

- [ ] Tham số ba tác vụ có đúng như nghiên cứu gốc Spracklen không.
- [ ] Các câu tóm tắt về Krishna, Ohm, Ladisa, Neupane, ConfuGuard: mở lại bản gốc.
- [ ] Số 33/6.990 câu trả lời GLM còn phần suy luận.

## Khác

- [ ] Notebook của Hiếu (`09-slop-features-cnn.ipynb`, đọc ngày 04/12), cần thống nhất trước khi viết mục 6.3–6.5:
  - Mô hình được chọn là XGBoost trên 38 đặc trưng tên + điểm TF-IDF, không phải CNN; CNN là mô hình yếu nhất (AUC 0,80).
  - Kết quả trên tập test: AUC 0,912; bắt 36,4% tên bịa ở mức 1% báo nhầm (mốc so sánh trong bài: 0,804 và 19,7%).
  - Chỉ dùng tên, chưa đụng metadata, tuổi gói hay kẻ tấn công biết chờ, trong khi các chỗ trống trong bài đang chờ những phần đó.
  - Với 88 tên bịa đã bị đăng ký: bắt 1/88 ở mức 1% báo nhầm, 4/88 ở mức 5%.
  - Cách chia tập và lớp âm khác Bảng 3: lớp âm có thêm 21 nghìn tên trước mốc chưa duyệt. Muốn thêm một dòng vào Bảng 3 thì phải chạy lại trên cùng cách chia.
  - Module `slop_features` chỉ có trên Drive, chưa có trong repo.
- [ ] Bản notebook 09 sửa ngày 08/12 (đọc 10/12): phần mô hình chạy lại cho kết quả như cũ, có thêm thử nghiệm 2 lớp (lớp 1: gói ra đời sau mốc của model đã gợi ý; lớp 2: điểm tên XGB).
  - Lớp 1 (sau mốc > 30 ngày) bắt 87/88 tên bịa đã bị đăng ký, nhưng số này vòng tròn vì nhãn được gán một phần bằng "sau mốc". Nó báo nhầm 898/1.473 gói thật (61%).
  - Con số báo nhầm khoảng 4% khi gộp thêm `pre_cutoff_unverified` cũng vòng tròn: nhóm này được định nghĩa là "đăng ký trước mốc", nên 0/21.056 là đương nhiên. Không đưa con số này vào bài.
  - Ghép lớp 1 với lớp 2 không thêm được gì: ở mức 5% thì bắt 4/88 và báo nhầm 15/294 gói thật; ở mức 30% thì bắt 21/88 (24%) và báo nhầm 64/294 (22%), ngang đoán mò. Điểm tên không phân biệt được tên bịa đã bị đăng ký với gói thật.
  - Bảng mốc model trong cell 21 là bản cũ, lệch với `configs/cutoffs.toml` v3: DeepSeek V4.1 Flash 31/03/2026 (v3: 10/09/2026), GLM 5.2/5.3 31/12/2025 (v3: 16/06/2026), Qwen3.6 28/02/2026 (v3: 15/04/2026), Mistral 31/10/2023 (v3: 01/10/2023), lệch nhỏ ở Qwen3.5 và MiMo V2.5. Phải chạy lại với mốc v3.
- [x] Phần mô hình (mục 6.3–6.5, Bảng 3, Hình 1): Claude tự làm trên Colab ngày 11–12/12, thay cho phần của Van Hieu Nguyen. Bộ phát hiện đề xuất là luật nguồn gốc theo thời gian (Δ phát hành > 0 hoặc Δ mốc > 30 ngày) cùng danh sách theo dõi; tầng chỉ tên thêm log-xác suất StarCoder2-3B (AUC 0,866). Kết quả ở `data/exports/detector-5f-20261212/colab/`.

## Cập nhật 11–12/12: bỏ hẳn Llama và GLM

- Bài chỉ còn 5 họ model (Mistral, Qwen, Nemotron, DeepSeek, MiMo) và các bản cũ của chúng; không nhắc Llama, GLM ở bất cứ đâu.
- Nhãn trong phạm vi bài: `rules-v3-5f` (`src/slopcollect/review/scope.py`), tính lại phép thử thời gian chỉ với model trong phạm vi: 32 tên bịa đã bị đăng ký, 28 gói chiếm tên thật trong bộ dữ liệu phát hiện.
- Mọi số trong `main.tex` và `main-vi.tex` đã tính lại (`src/slopcollect/review/paper5f.py`, `data/exports/*-5f-20261212`). Các mục A, B, C, E ở trên còn nhắc 74/88 gói, Llama 0,77, GLM, "3 model nguồn" là số cũ: đọc lại theo số mới, phần lớn đã tự hết hiệu lực.
- [x] Dịch hai bản qua Overleaf (12/12): cả hai đúng 10 trang tính cả tài liệu tham khảo, không lỗi, không tràn lề. Đã rút gọn mục 6 (gộp "Kết quả" với "Độ bền"), Thảo luận, Hạn chế, Kết luận và vài câu ở mục 5; bỏ câu về độ dài tên (trung vị 14 so với 10 ký tự). Bài đang sát 10 trang: thêm chữ nào thì phải bớt chữ khác.
- [x] Đổi tên bài (12/12): "...: A Time-Aware Labeled PyPI Dataset and a Provenance-Based Detector" (không dùng "Time-Aware Detector" để khỏi lặp "Time-Aware").
- [ ] Hạn chế cần nhớ khi trả lời phản biện: 25/28 gói thật có phần vòng lặp (nhãn dùng cùng bằng chứng thời gian); ước lượng danh sách theo dõi lạc quan (hai bên chung bộ câu hỏi); dương tính giả của Mistral 4,3% do mốc chính thức có vẻ cũ.
- [x] Commit code và thư mục bài báo: commit f9a3b00 trên main (04/12/2026), chưa push.
