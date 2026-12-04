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
- [ ] Phần mô hình của Van Hieu Nguyen (mục 6.3–6.5, một dòng trong Bảng 3, một đường trong Hình 1), khoảng 1,5–2 trang.
- [x] Commit code và thư mục bài báo: commit f9a3b00 trên main (04/12/2026), chưa push.
