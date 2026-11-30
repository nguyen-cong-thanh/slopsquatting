# Mô tả bộ dữ liệu và chính sách công bố (bản nhãn v3, 30/11/2026)

Tài liệu gồm hai phần:
- **Phần A:** mô tả bộ dữ liệu theo khung *Datasheets for Datasets* (Gebru và cộng sự, 2021). Phần này để đưa vào bài báo và vào thư mục phát hành.
- **Phần B:** chính sách công bố. Có một quyết định đối ngoại cần chủ nhiệm đề tài chốt (mục B.3).

Bản nhãn được khóa là `labels-v3-20261130`, tạo bằng `python -m slopcollect.review.freeze`. Bản này thay cho v1 và v2 (cùng ngày, chưa từng phát hành), sau khi kiểm lại mốc dữ liệu của model và đối chiếu phiếu kiểm thủ công (quy trình, mục 9c và 9d). Mã SHA-256 của từng tệp nằm trong `MANIFEST.json` của bản phát hành.

---

## Phần A. Mô tả bộ dữ liệu

### A.1. Mục đích

- **Đo mức LLM bịa tên gói Python** (package hallucination) trên các model mở đời mới, năm 2026.
- **Ghi lại số phận của tên bịa trên PyPI:** chưa ai đăng ký, đã có người đăng ký nhưng rỗng, hay trùng với dự án thật.
- **Cung cấp dữ liệu có nhãn** cho bộ phát hiện tên gói đáng ngờ (slopsquatting), gồm cả các biến thể khi hỏi lại.

Bộ dữ liệu do nhóm đề tài tự xây, không có bên tài trợ đặt hàng.

### A.2. Thành phần

| Thành phần | Quy mô |
|---|---|
| Câu hỏi lập trình Python | 18.033 câu không trùng, lấy từ bộ của Spracklen và cộng sự (2025) |
| Tác vụ | 3 tác vụ cho mỗi câu hỏi: sinh code; liệt kê gói cho câu hỏi; liệt kê gói cho đoạn code vừa sinh |
| Model hỏi đủ bộ câu hỏi | 5 họ model chính: Mistral Small 3.2 24B, Qwen3.6 35B-A3B, Nemotron 3.5 Super 120B, DeepSeek V4.1 Flash, MiMo-V2.6-Pro. Thêm GLM 5.3 (máy nội bộ) và Llama 3.1 8B từ đợt thu đầu |
| Model bản cũ (đo độ lặp lại) | 14 model, mỗi model hỏi khoảng 230 câu được chọn vì bản mới đã bịa tên ở đó; thêm Qwen3.5 4B chạy thử 418 câu |
| Hỏi lại | Mỗi câu hỏi đã chọn được hỏi 10 lần, để thu biến thể tên bịa |
| Tên gói khác nhau đã trích | 79.685 |
| Bản chụp PyPI dùng để gán nhãn | `pypi-20261112T031153-43535604` (12/11/2026, 937.845 project) |
| Bản chụp lại | 30/11/2026, 953.062 project (mục A.5) |

Mỗi tên có một nhãn (`labels_registered.csv` và `labels_unregistered.csv`):

| Nhãn | Ý nghĩa | Số tên |
|---|---|---:|
| `hallucinated_absent` | tên bịa, không có trên PyPI ở bản chụp | 55.896 |
| `pre_cutoff_unverified` | có trên PyPI, có từ trước mốc dữ liệu của mọi model đã gợi ý; **chưa kiểm nội dung** (cộng 4 tên mã B đã duyệt) | 20.897 |
| `real` | có trên PyPI, đã đọc nội dung: có chức năng và khớp mô tả (ở ít nhất một phiên bản) | 1.472 |
| `placeholder` | giữ chỗ phòng vệ / trỏ sang gói đúng (90), hoặc không có nội dung trên PyPI và có từ trước mốc (706) | 796 |
| `stdlib` | trùng tên module thư viện chuẩn | 342 |
| `registered_hallucination` | tên bịa đã có người đăng ký, gói không có chức năng (**không** khẳng định là chiếm tên có ý đồ) | 124 |
| `known_malicious` | có trong danh sách gói độc hại công khai | 80 |
| `uncertain` | đã duyệt nhưng không đủ bằng chứng | 76 |
| `extraction_error` | không phải tên gói: công cụ lấy nhầm chữ trong câu trả lời | 2 |

Các cột bổ sung:
- **`releases_removed`:** tên vẫn có trên PyPI nhưng đã bị gỡ hết bản phát hành. Có 320 tên. Đây chỉ là cờ, không đổi nhãn.
- **`evidence_tier`:** mức bằng chứng về thứ tự "model nói trước, người khác đăng ký sau", gồm `observed`, `release`, `cutoff`.
- **`content_basis`:** cách xác định nội dung, gồm `inspected` (đã đọc file) và `files_removed` (file đã bị gỡ).
- **`intent_signals`:** các dấu hiệu chủ đích của người đăng ký (mục A.4).

**Thông tin nhạy cảm:**
- Bộ dữ liệu không có dữ liệu cá nhân của người dùng.
- Trường "chủ sở hữu PyPI" là tên tài khoản công khai trên PyPI. Trường này chỉ có trong tệp nội bộ `intent_P3.csv`, không nằm trong tệp phát hành.

### A.3. Cách thu thập

- Các model được gọi qua API DeepInfra, riêng GLM 5.3 chạy trên máy nội bộ. Tham số ghi trong `generations.params_json`.
- Tên gói được trích từ câu trả lời, không trích từ phần suy luận:
  - lệnh `pip install` trong code;
  - danh sách gói model liệt kê.
  - Tên `import` được đổi sang tên gói theo bảng ánh xạ của pipreqs.
- Tên được chuẩn hóa theo PEP 503 và đối chiếu với bản chụp danh sách PyPI qua Simple API.
- Luật "đăng ký được hay không" chép từ mã nguồn PyPI (warehouse).
- Metadata lấy từ PyPI JSON API, pypistats và GitHub.
- Không gói nào được cài hay chạy. Nội dung gói chỉ được đọc tĩnh trong bộ nhớ.
- Câu trả lời được thu từ 11/11/2026 đến 26/11/2026.

**Phạm vi:** chỉ xét những gì có trên PyPI. Mã chỉ có ở trang tác giả mà không phát hành trên PyPI không được xét.

**Kiểm việc trích tên:** kiểm tra lại 280 tên chọn ngẫu nhiên trong nhóm tên bịa cho thấy công cụ lấy đúng tên gói ở 278 trường hợp. Chỉ 2 trường hợp lấy nhầm chữ trong câu văn (dưới 1%); 2 tên này mang nhãn `extraction_error` và bị loại khỏi thống kê.

### A.4. Gán nhãn

**Bước tự động:**
- Tên vắng trên PyPI được gán `hallucinated_absent`.
- Tên trùng thư viện chuẩn được gán `stdlib`.
- Tên có trong danh sách độc hại được gán `known_malicious`.
- Một lưới lọc thời gian dùng chung với cây quyết định giữ lại mọi tên **không** chắc chắn có từ trước mốc dữ liệu của mọi model đã gợi ý nó (quy trình P3, [quy-trinh-gan-nhan-thu-cong.md](quy-trinh-gan-nhan-thu-cong.md)).

**Duyệt từng tên:** 2.472 tên bị lưới giữ lại (2.167 tên ban đầu cộng 305 tên sau khi kiểm lại mốc dữ liệu) được duyệt theo cây quyết định P3, xét lần lượt:
1. có phải bản phòng vệ không;
2. có nội dung chức năng không;
3. nội dung có khớp mô tả không;
4. thời gian đăng ký so với mốc dữ liệu và ngày phát hành của model.

**Hai lượt duyệt độc lập, cả hai đều do AI:**
- **Lượt 1:** Claude, làm theo quy trình P3.
- **Lượt 2:** 12 phiên AI mới, chạy model của OpenAI. Mỗi phiên chỉ được xem phiếu bằng chứng và quy trình, không thấy nhãn của lượt 1. Kết quả được khóa bằng mã băm trước khi đem so.
- **Không có người duyệt.** Đây là giới hạn chính của bộ nhãn.

| Phạm vi | Số tên | Khớp nhãn | Cohen's κ |
|---|---:|---:|---:|
| Toàn bộ | 2.167 | 2.104 (97,1%) | 0,949 |
| Chỉ tên đọc được nội dung | 1.386 | 1.327 (95,7%) | 0,863 |

Con số trên toàn bộ cao một phần vì hai lượt áp cùng quy tắc thời gian lên cùng bằng chứng ở các tên không còn file. Bài báo nên báo cả hai dòng.

**Đối chiếu sau duyệt (30/11):** 160 tên được xem lại, gồm:
- 63 tên hai lượt lệch nhau;
- các tên mà đợt tra Internet của cộng sự đọc nội dung ra kết luận khác;
- 51 tên "không chắc".

Kết quả đối chiếu:
- **Người đối chiếu là lượt 1 (Claude).** Claude đọc lại mã nguồn tải về và tra trường chủ sở hữu (`ownership`) trong PyPI JSON. Với các tên đã bị gỡ hết bản phát hành, Claude tra thêm bản lưu Wayback.
- **22 tên đổi nhãn.** Chi tiết ở `reconcile.csv`, mỗi dòng có lý do.
- **Hai lỗi của lượt 1 được sửa nhờ tra chủ sở hữu:**
  - Một tên do tổ chức AMD giữ, trước bị ghi nhầm là cá nhân giữ tên.
  - Một tên là bản chép mã của dự án khác, trước bị ghi nhầm là do chính tác giả đăng.

**Lượt thứ ba, phiếu kiểm thủ công (30/11):** phiếu do AI có tra web điền, người duyệt lại, không phải người gán nhãn độc lập.
- Kết quả khớp với nhãn hiện tại ở 64,0% số tên (κ = 0,455).
- Phần lớn chỗ lệch là người điền ghi "không chắc" vì không đọc được bằng chứng (756/900).
- Phiếu giúp phát hiện một lỗi hệ thống: công cụ chỉ đọc bản mới nhất của gói. Sau khi quét mọi phiên bản, 45 tên đổi sang gói thật, trong đó 2 tên trước là tên bịa bị đăng ký.
- 36 tên còn tranh cãi được đưa vào danh sách để người kiểm tận tay.
- Chi tiết ở `manual_check_summary.json`.

**Mức bằng chứng cho nhóm `registered_hallucination`:**

| Bậc | Điều kiện | Số tên |
|---|---|---:|
| `observed` | Vắng ở bản chụp 12/11, có câu trả lời đã ghi trước lần tải lên đầu tiên. Nằm ở `resnapshot_review.csv`, ngoài 124 tên | 6 |
| `release` | Đăng ký sau ngày phát hành của ít nhất một model đã gợi ý | 93 |
| `cutoff` | Chỉ suy ra: đăng ký sau mốc dữ liệu cộng 30 ngày | 33 |

Trong 124 tên:
- 36 tên đã bị gỡ hết file. Với các tên này, nhãn dựa vào lần rà trước đó, nay không kiểm lại được.
- **Độ nhạy theo khoảng đệm sau mốc dữ liệu:** khi tăng khoảng đệm từ 30 lên 90, 180, 365, 730 ngày, số tên còn lại lần lượt là 124, 119, 111, 83, 30.

**Các dấu hiệu chủ đích.** Đây chỉ là dấu hiệu, không chứng minh ý đồ:
- Cùng một chủ giữ nhiều tên trong tập (20 tên). Có một chủ giữ 5 tên.
- Đăng ký liên tiếp trong vòng 60 phút (8 tên).
- Mô tả tự nhận giữ tên (20 tên).
- Văn bản mẫu (59 tên).
- Không có danh tính (59 tên).
- 16 tên không mang dấu hiệu nào.

### A.5. Theo dõi sau bản chụp

Ngày 30/11/2026 đã chụp lại PyPI (`python -m slopcollect.review.resnapshot`):
- Có 27 trong 55.898 tên bịa đã bị người khác đăng ký trong 18 ngày.
- Sau khi đọc tay:
  - 6 gói rỗng, được đăng ký sau câu trả lời model đã ghi. Thứ tự được quan sát trực tiếp.
  - 1 gói là Amazon tự giữ tên.
  - 19 là dự án thật trùng tên.
  - 1 tên không còn file.
- Có 27 tên đã biến mất khỏi PyPI kể từ 12/11.
- Nhãn chính vẫn giữ theo bản chụp 12/11. Kết quả chụp lại được báo cáo riêng.

### A.6. Mục đích sử dụng phù hợp và không phù hợp

**Phù hợp:**
- đo và so sánh mức bịa tên giữa các model;
- huấn luyện và đánh giá bộ phát hiện;
- nghiên cứu hành vi đăng ký tên bịa;
- xây danh sách tên cần chặn hoặc theo dõi.

**Không phù hợp:**
- Dùng nhãn `real` hay `pre_cutoff_unverified` như chứng nhận gói an toàn.
- Dùng `registered_hallucination` để quy kết cá nhân có ý đồ xấu.
- Dùng danh sách tên chưa đăng ký để đăng ký trước.

### A.7. Giới hạn

1. **Không có người gán nhãn độc lập.** Hai lượt duyệt mù đều là AI, dùng chung một phiếu bằng chứng, nên độ đồng thuận không phải độ chính xác. Lượt thứ ba do AI điền, người duyệt lại, mất dưới 10 giây một dòng. 36 tên còn tranh cãi cần người kiểm tận tay.
2. **20.893 tên `pre_cutoff_unverified` chưa kiểm nội dung.** Khi nói về "gói thật", chỉ dùng 1.472 tên đã duyệt.
3. **Mốc dữ liệu của model:** 7 model có nguồn chính thức, 6 model chỉ có nguồn cộng đồng, 9 model không công bố nên dùng ngày phát hành làm giới hạn trên. Nguồn ghi trong `configs/cutoffs.toml`, kiểm lại ngày 30/11/2026. Vì vậy bậc `cutoff` là suy luận, bậc `release` mới chắc chắn.
4. **Câu trả lời chỉ được ghi từ 11/11/2026.** Thứ tự "nói trước, đăng ký sau" chỉ quan sát trực tiếp được với các tên đăng ký sau ngày đó.
5. **Đọc tĩnh có giới hạn:** không giải mã mã đã làm rối, không dịch ngược tệp nhị phân. 4 gói quá lớn chỉ được xét qua chủ sở hữu.
6. **Không biết có thể đăng ký được hay không** với các tên trong danh sách cấm nội bộ của PyPI, vì danh sách này không công khai.

### A.8. Bảo trì

- Nhóm đề tài duy trì bộ dữ liệu.
- Mỗi lần sửa nhãn sẽ tạo bản phát hành mới (`labels-vN-YYYYMMDD`), có nhật ký trong `reconcile.csv` và mục lịch sử của quy trình. Không sửa bản đã khóa.
- Đề xuất chụp lại PyPI mỗi tháng để tăng số tên ở bậc `observed`.

---

## Phần B. Chính sách công bố

### B.1. Công bố công khai

- **`labels_registered.csv`:** tên đã có trên PyPI. Các tên này vốn đã công khai, việc công bố không tạo thêm rủi ro chiếm tên.
- **Các tệp quyết định duyệt:** `review_decisions.csv`, `reconcile.csv`, `resnapshot_review.csv`.
- **`agreement.json`.**
- Mã nguồn pipeline, quy trình gán nhãn và các bảng số liệu tổng hợp: tỷ lệ theo model, độ lặp lại, kết quả bộ phát hiện.
- Bộ câu hỏi (đã công khai từ Spracklen và cộng sự).

### B.2. Không công bố công khai

- **`labels_unregistered.csv`:** 55.898 tên bịa chưa ai đăng ký. Đây chính là danh sách mục tiêu cho kẻ muốn chiếm tên.
- **Câu trả lời thô của model và bảng `mentions`.** Hai bảng này chứa cùng các tên đó.
- **Mã băm của tên không đủ bảo vệ.** Tên ngắn và đoán được, nên kẻ xấu có thể băm thử từng tên ứng viên rồi so.

Các tệp này chỉ cấp cho nhà nghiên cứu khi có yêu cầu. Người nhận phải cam kết:
- không đăng ký các tên;
- không công bố lại;
- chỉ dùng cho nghiên cứu phòng vệ.

### B.3. Cần chủ nhiệm đề tài quyết định (chưa làm)

- **Có gửi danh sách tên bịa chưa đăng ký cho nhóm an ninh PyPI hay không,** để họ cân nhắc chặn đăng ký. Ưu tiên các tên nhiều model cùng bịa.
  - Đây là việc đối ngoại, nên chưa thực hiện.
  - Nếu gửi, đề xuất gửi trước khi bài báo công bố, kèm thời hạn chờ 90 ngày rồi chụp lại PyPI để xem có tên nào bị đăng ký thêm không.
- **Nhóm `registered_hallucination` và 6 tên quan sát trực tiếp:** công bố tên vì đã công khai trên PyPI. Bài báo không nêu tên tài khoản chủ sở hữu.
