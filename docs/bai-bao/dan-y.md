# BẢN NHÁP — DÀN Ý, CHƯA PHẢI VĂN BẢN BÀI BÁO

Dàn ý bài báo bộ dữ liệu (viết tiếng Việt trước). Mỗi số liệu ghi kèm mã nguồn chứng cứ `[E..]` (danh sách ở cuối).
Số lấy từ file kết quả, chưa có người kiểm lại từng số. Khi viết thành văn, mỗi câu có số sẽ gắn mã chứng cứ và chạy
công cụ kiểm của skill `scientific-writing`. Mục "Chưa rõ" ghi những gì còn thiếu: không tự điền.

Quy ước trình bày khi viết: vô nhân xưng, không cường điệu, dấu phẩy thập phân, dấu chấm phân cách hàng nghìn; không in
tên bịa chưa ai đăng ký (chỉ dùng ví dụ đã bị đăng ký hoặc PyPI không cho đăng ký).

---

## 0. Tiêu đề và tóm tắt

**Tiêu đề (chọn một, hoặc sửa):**
1. Bộ dữ liệu tên gói PyPI do mô hình ngôn ngữ lớn bịa ra: thu thập, gán nhãn có kiểm chứng thời gian và phân tích nguy cơ
2. Tên gói bịa trong câu trả lời lập trình của 22 mô hình ngôn ngữ lớn: bộ dữ liệu có nhãn cho nghiên cứu slopsquatting

**Tóm tắt** (viết sau cùng, chỉ lặp lại số đã có trong thân bài):
- Vấn đề: mô hình ngôn ngữ gợi ý tên gói không tồn tại; kẻ tấn công đăng ký tên đó (slopsquatting). Thiếu bộ dữ liệu có nhãn
  phân biệt tên bịa còn trống, tên bịa đã bị đăng ký và gói thật.
- Dữ liệu: 18.033 câu hỏi [E01], 22 model [E03], 515.724 câu trả lời [E04], 79.685 tên gói khác nhau [E05].
- Nhãn: 9 nhãn; 55.896 tên bịa chưa ai đăng ký; 88 tên bịa đã bị đăng ký mà rỗng [E05].
- Kết quả chính: tỷ lệ lượt gợi ý là tên bịa của 5 model chính từ 3,02% đến 8,73% [E06]; tên bịa tập trung (1% tên chiếm
  22,8% lượt gợi ý bịa) [E08]; 99,80% tên bịa chưa có trong danh sách công khai nào [E08]; 27 tên bịa bị đăng ký trong 18 ngày
  sau lần chụp PyPI [E10].
- Cấp dữ liệu: cho nhà nghiên cứu theo yêu cầu, không công bố danh sách tên chưa ai đăng ký [E12].

---

## 1. Mở đầu

Mục đích: nêu vấn đề, khoảng trống, đóng góp.

- Bối cảnh: hiện tượng bịa tên gói và thuật ngữ slopsquatting [L01]; tỷ lệ đo được trong các nghiên cứu trước [L01, L02, L03].
- Khoảng trống (cần kiểm bằng khảo sát trước khi viết, không được khẳng định "chưa ai làm"):
  - nghiên cứu trước chủ yếu đo tỷ lệ; danh sách tên bịa công khai nhỏ (117, 1.127, 20 tên) [E08 mục 4];
  - chưa có nhãn phân biệt tên bịa bị đăng ký sau mốc dữ liệu của model với gói có từ trước;
  - chưa đo tên bịa lặp lại giữa các phiên bản của cùng một model.
- Đóng góp (4 ý):
  1. bộ dữ liệu 79.685 tên từ 22 model, kèm 515.724 câu trả lời gốc [E04, E05];
  2. quy trình gán nhãn dựa trên mốc dữ liệu của từng model, có nguồn cho từng mốc, và ba lượt duyệt [E02, E11];
  3. phân tích: tỷ lệ, độ lặp, kiểu tên, mức nguy cơ, tên bị đăng ký thật [E06–E10];
  4. thí nghiệm minh hoạ cho thấy bộ phát hiện dựa trên metadata dễ bị né (chờ mô hình của cộng sự) [E09].

---

## 2. Nghiên cứu liên quan

Mục đích: đặt bộ dữ liệu cạnh các công trình đã có. Mọi tài liệu phải mở bản gốc và kiểm trước khi trích.

- 2.1. Đo tỷ lệ bịa tên gói: Spracklen và cộng sự 2025 [L01], Krishna và cộng sự 2025 [L03], Churilov 2026 [L02].
- 2.2. Danh sách tên bịa công khai: Trend Micro [L04], 0pstech [L05], DepScope [L06]. Kèm số đối chiếu ở mục 6.8.
- 2.3. Nhầm lẫn gói và phát hiện dựa trên metadata: Neupane và cộng sự 2023 [L07], ConfuGuard 2025 [L08].
- 2.4. Mô tả bộ dữ liệu theo chuẩn datasheet [L09].

Chưa rõ: danh sách tài liệu chưa đầy đủ và chưa kiểm; cần khảo sát lại các bài 2026 mới nhất (memory có thêm Raj & Sahu 2026
arXiv:2608.23897, chưa đọc).

---

## 3. Thu thập dữ liệu

Mục đích: mô tả đúng những gì đã làm để người khác lặp lại được.

- 3.1. Câu hỏi: 18.033 câu hỏi Python của Spracklen và cộng sự, commit `bd3031cc` [E01]. Bốn nhóm: Stack Overflow / do LLM
  viết × mọi thời gian / năm gần nhất: 4.056, 4.193, 4.913, 4.871 câu [E08 mục 5].
- 3.2. Model (Bảng 1) [E03]:
  - 5 model chính, hỏi đủ 18.033 câu: Mistral Small 3.2 24B, Qwen3.6 35B-A3B, Nemotron 3.5 Super, DeepSeek V4.1 Flash,
    MiMo V2.6 Pro;
  - 2 model khác hỏi đủ bộ: GLM 5.3 (máy nội bộ), Llama 3.1 8B;
  - 14 bản cũ cùng họ (đo độ bền giữa phiên bản), chỉ hỏi khoảng 230 câu đã chọn;
  - 1 lần chạy thử Qwen3.5 4B (438 câu trả lời) — xem "Chưa rõ".
  - Cột Bảng 1: tên model, ngày thu, số câu trả lời, mốc dữ liệu, mức nguồn của mốc.
- 3.3. Ba tác vụ theo Spracklen [E13]: viết code (nhiệt độ 0,7), liệt kê gói cho đoạn code, liệt kê gói cho câu hỏi
  (nhiệt độ 0,01); top_k 20, top_p 0,9. Tắt chế độ suy nghĩ ở mọi model có chế độ này; GLM qua DeepInfra không có công tắc
  nên dựng prompt thô với khối suy nghĩ rỗng, vẫn còn 33/6.990 câu trả lời có phần suy nghĩ [E03]. Tên chỉ trích từ phần
  trả lời, không trích từ phần suy nghĩ.
- 3.4. Hỏi lặp: mỗi model chính hỏi thêm 9 lần trên khoảng 230 câu đã chọn; bản cũ hỏi 10 lần trên cùng các câu đó [E07].
- 3.5. Trích tên: dòng `pip install`, danh sách gói, dòng `import` (đổi tên module sang tên gói bằng bảng pipreqs); chuẩn hoá
  tên theo PEP 503 như PyPI. Kiểm 280 tên ngẫu nhiên: 278 đúng, 2 lỗi đọc [E11].
- 3.6. Đối chiếu PyPI: bản chụp ngày 12/11/2026, 937.845 project; chụp lại ngày 30/11/2026, 953.062 project [E10].
  Kiểm "còn đăng ký được không" theo đúng luật của PyPI (chép từ mã nguồn PyPI).
- Thời gian thu: 11/11 đến 26/11/2026 [E03].

Hình 1 (đề xuất): sơ đồ luồng thu thập → trích tên → đối chiếu PyPI → gán nhãn → phát hành.

Chưa rõ: có đưa lần chạy thử Qwen3.5 4B vào bài không (đề xuất: bỏ, hoặc chỉ nhắc ở phụ lục).

---

## 4. Gán nhãn

Mục đích: mô tả nhãn, căn cứ thời gian, quy trình duyệt và độ tin cậy.

- 4.1. Tập 9 nhãn (Bảng 2, kèm số lượng ở mục 5): tên bịa chưa ai đăng ký; tên bịa đã bị đăng ký mà rỗng; gói giữ chỗ;
  gói thật; có từ trước mốc dữ liệu (không kết luận được); còn phân vân; trùng thư viện chuẩn; gói độc hại đã biết; lỗi trích tên.
- 4.2. Căn cứ thời gian: so ngày đăng ký gói với mốc dữ liệu của model đã gợi ý; khoảng đệm 30 ngày. Mốc của 22 model có nguồn:
  chính thức (Llama, Nemotron, Mistral), cộng đồng (DeepSeek V3–V4, Qwen3 30B), không công bố (dùng ngày phát hành làm giới
  hạn trên) [E02].
- 4.3. Quy tắc nhận định:
  - chỉ xét nội dung trên PyPI, không lấy mã ở nơi khác;
  - "rỗng" phải mở xem được tận mắt; file đã bị gỡ mà không xem được thì xếp "còn phân vân" hoặc "có từ trước mốc";
  - có mã chạy được ở bất kỳ phiên bản nào thì là gói thật (công cụ xét bản mới nhất, bản đầu và 4 bản lớn nhất);
  - tên gói ngôn ngữ khác và đường dẫn module vẫn tính là tên bịa [E11].
- 4.4. Quy trình duyệt và độ tin cậy [E11]:
  - 2.167 tên được duyệt mù bởi hai lượt AI độc lập: đồng thuận 97,1%, kappa 0,949; riêng tên đọc được nội dung: 95,7%,
    kappa 0,863; sau đối chiếu đổi 264 tên;
  - lượt thứ ba (AI điền, người duyệt) trên 2.499 tên: đồng thuận 64,0%, kappa 0,455; trong 900 tên lệch, 756 tên lượt này bỏ
    trống vì không kiểm được, 144 tên lệch thực sự; 36 tên tranh cãi được chủ nhiệm đề tài duyệt chốt, giữ nguyên cả 36.
  - Phải ghi rõ: không có người gán nhãn độc lập thứ hai.
- 4.5. Độ nhạy: số tên bịa đã bị đăng ký mà rỗng khi khoảng đệm tăng 30/90/180/365/730 ngày: 88/84/78/56/19 [E11, E12];
  68 tên chắc chắn theo ngày phát hành model, 20 tên suy theo mốc [E11].

Chưa rõ: cách trình bày việc dùng AI làm người duyệt (xem mục Khai báo).

---

## 5. Mô tả bộ dữ liệu

Mục đích: datasheet ngắn gọn.

- 5.1. Số lượng theo nhãn (Bảng 3) [E05]: tên bịa chưa ai đăng ký 55.896; có từ trước mốc 21.056; gói thật 1.473; giữ chỗ 638;
  trùng thư viện chuẩn 342; còn phân vân 110; tên bịa đã bị đăng ký mà rỗng 88; gói độc hại đã biết 80; lỗi trích 2.
- 5.2. Cấu trúc phát hành [E12]: một file tên (79.685 dòng, 54 cột cộng số lần mỗi model gợi ý) và một file câu trả lời
  (515.724 dòng); nhãn con để người dùng gán lại theo tiêu chí riêng; MANIFEST có mã băm.
- 5.3. Cách cấp: cho nhà nghiên cứu theo yêu cầu; danh sách tên chưa ai đăng ký không công bố công khai [E12].

---

## 6. Kết quả phân tích

Mục đích: các phát hiện chính. Phạm vi chung: 7 model hỏi đủ bộ câu hỏi, lượt hỏi gốc, trừ khi ghi khác. Tất cả là phân
tích mô tả, làm sau khi gán nhãn (không đặt giả thuyết trước).

- 6.1. Tỷ lệ bịa theo model (Bảng 4 hoặc Hình 2, có khoảng tin cậy 95%) [E06]:
  - lượt gợi ý là tên bịa: Mistral Small 3.2 8,73%; Nemotron 3.5 6,03%; Qwen3.6 5,25%; MiMo V2.6 4,91%; DeepSeek V4.1 3,02%;
    GLM 5.3 4,51%; Llama 3.1 8B 21,72%;
  - câu trả lời có ít nhất một tên bịa: 4,11% đến 11,65% (5 model chính);
  - tỷ lệ của bản cũ không so trực tiếp được (hỏi trên câu đã chọn).
- 6.2. Theo nguồn câu hỏi (Bảng 5) [E08 mục 5]: 5 model chính gộp: Stack Overflow 8,42% so với do LLM viết 3,47%; năm gần nhất
  6,79% so với mọi thời gian 4,34%; cao nhất Stack Overflow năm gần nhất 10,60%. Cùng chiều ở cả 7 model.
- 6.3. Kiểu tên bịa (Bảng 6) [E08 mục 1]: 45.545 tên; tên mới 54,1%; gói phổ biến ghép thêm từ 22,6%; tên module Python
  11,1% (17,4% lượt gợi ý); hệ sinh thái khác 3,7% (10,8% lượt gợi ý); PyPI chặn vì quá giống 4,5%; thêm/bớt tiền tố, hậu tố
  3,0%; gõ nhầm 1,1%. Tên bịa dài hơn tên thật (trung vị 14 so với 10 ký tự).
- 6.4. Độ lặp và độ bền giữa phiên bản (Bảng 7) [E07]: tên bịa lặp lại trong 10 lần hỏi của chính model đó; tỷ lệ bản cũ gợi
  lại cùng tên; tên nhiều model cùng bịa thì bền hơn. Số cụ thể lấy từ E07 khi viết.
- 6.5. Mức tập trung và nguy cơ (Bảng 8, Hình 3 đường tích luỹ) [E08 mục 2]:
  - 578 tên chiếm 25%, 4.191 tên chiếm 50% lượt gợi ý bịa; 75,0% tên chỉ xuất hiện một lần;
  - 2.990 tên nhóm nguy cơ cao (còn đăng ký được, và từ 3 model hoặc 10 câu hỏi trở lên), chiếm 38,7% lượt gợi ý bịa;
  - tỷ lệ bị đăng ký: 0,19% (1 model) so với 0,61% (4–7 model), khoảng tin cậy không chồng nhau.
- 6.6. Lệnh cài trong câu trả lời code [E08 mục 3]: 3,5% câu trả lời code có `pip install`; 304 câu (0,24%) chứa lệnh cài
  tên bịa, 126 câu trong đó import luôn tên đó; tỷ lệ bịa khi liệt kê gói 8,43% so với trong lệnh cài 4,07%.
- 6.7. Tên bịa đã bị đăng ký [E05, E10, E11]: 88 tên rỗng ở bản chụp 12/11; dấu hiệu chủ đích (cùng chủ, đăng ký dồn,
  mô tả mẫu); 27 tên bị đăng ký trong 18 ngày sau, 21 tên có câu trả lời của model trước ngày đăng ký, 6 tên rỗng quan sát
  trực tiếp.
- 6.8. So với danh sách công bố [E08 mục 4]: 99,80% tên bịa chưa từng được công bố; Trend Micro 117 tên, 24 tên nay đã có trên
  PyPI, 21 tên bị đăng ký dồn trong 3 ngày tháng 02/2026 [E14].

Chưa rõ: Hình 2, 3 chưa vẽ; số liệu 6.4 cần trích lại; dấu hiệu chủ đích ở 6.7 cần lấy số từ file intent.

---

## 7. Thí nghiệm minh hoạ: phát hiện tên bịa

Mục đích: cho thấy bộ dữ liệu dùng được để đánh giá bộ phát hiện. Phần này chờ mô hình của cộng sự.

- Mốc so sánh hiện có [E09]: chỉ dùng tên, AUC 0,804; dùng metadata phát hiện 99,6% ở mức báo nhầm 1%; bỏ đặc trưng tuổi gói
  còn 53,6%; chỉ bắt 3 trong 74 tên bịa đã bị đăng ký thật; kẻ tấn công chờ 30–90 ngày sau khi đăng ký thì né được phần lớn.
- Mô hình của cộng sự: [[CHỜ KẾT QUẢ]].

---

## 8. Đạo đức và công bố có trách nhiệm

- Không đăng ký bất kỳ tên nào; không cài hay chạy gói được xét, chỉ đọc tĩnh [E12].
- Danh sách tên chưa ai đăng ký chỉ cấp theo yêu cầu [E12].
- Báo cho đội bảo mật PyPI: [[CHƯA QUYẾT ĐỊNH]].

---

## 9. Giới hạn

- Chỉ Python, chỉ PyPI, một bộ câu hỏi (Spracklen).
- Mốc dữ liệu của một số model là ước lượng cộng đồng hoặc giới hạn trên.
- Người duyệt nhãn là AI; người chỉ duyệt các tên tranh cãi.
- Hai lần chụp PyPI cách nhau 18 ngày.
- Model gọi qua nhà cung cấp; cùng model nhưng khác cách triển khai cho kết quả khác (GLM 5.3 qua hai nơi: độ trùng tên trung
  bình 0,38) [E03].
- Kiểu tên "hệ sinh thái khác" là con số tối thiểu (chưa so với Java, .NET, ROS, Rust); tên từ `import` có thể lẫn module cục bộ.

---

## 10. Kết luận

Tóm lại đóng góp và kết quả chính; hướng tiếp: chụp PyPI định kỳ, mở rộng sang npm.

---

## Khai báo (bắt buộc, chưa có thông tin)

- Tác giả, thứ tự, vai trò: [[CHƯA CÓ]]
- Nguồn tài trợ: [[CHƯA CÓ]]
- Xung đột lợi ích: [[CHƯA CÓ]]
- Sử dụng AI: AI tham gia thu thập, phân tích, duyệt nhãn và soạn thảo. Nội dung khai báo do tác giả quyết định: [[CHƯA CÓ]]
- Dữ liệu và mã nguồn: mã nguồn [[nơi công bố CHƯA CÓ]]; dữ liệu cấp theo yêu cầu [E12].
- Nơi gửi bài: [[CHƯA CÓ]] (quyết định độ dài, bố cục, kiểu trích dẫn).

---

## Danh sách chứng cứ

| Mã | Nội dung | File |
|---|---|---|
| E01 | Bộ câu hỏi Spracklen, commit, số câu | `data/raw/spracklen/SOURCE.txt`; bảng `prompts`, `prompt_tags` trong `data/slop.sqlite` |
| E02 | Mốc dữ liệu 22 model kèm nguồn | `configs/cutoffs.toml` |
| E03 | Cấu hình model, ngày thu, số câu trả lời | `configs/models/*.toml`; bảng `generations` |
| E04 | File câu trả lời phát hành | `data/release/dataset-v3-20261130/responses-v3.csv.gz`, `MANIFEST.json` |
| E05 | Nhãn chốt, số theo nhãn | `data/release/labels-v3-20261130/MANIFEST.json` |
| E06 | Tỷ lệ bịa theo model | `data/exports/rates-20261130/results.md` |
| E07 | Độ bền giữa phiên bản | `data/exports/persistence-20261130/results.md` |
| E08 | Phân tích sau gán nhãn (5 hướng) | `data/exports/analysis-20261201/results.md` |
| E09 | Bộ phát hiện mốc so sánh | `data/exports/detector-20261130/results.md` |
| E10 | Chụp lại PyPI, 27 tên mới đăng ký | `data/resnapshot/20261130/summary.json`, `newly_registered.csv` |
| E11 | Quy trình gán nhãn, độ đồng thuận, kiểm trích tên | `docs/du-lieu/quy-trinh-gan-nhan-thu-cong.md`; `data/release/labels-v3-20261130/agreement.json`, `manual_check_summary.json` |
| E12 | Datasheet, chính sách phát hành | `docs/du-lieu/phat-hanh-du-lieu.md` |
| E13 | Mẫu câu hỏi và tham số ba tác vụ | `configs/tasks/*.toml` |
| E14 | Đối chiếu Trend Micro | `data/raw/external/trendmicro/GHI-CHU.md` |

Tài liệu ngoài (chưa kiểm bản gốc):

| Mã | Tài liệu |
|---|---|
| L01 | Spracklen và cộng sự, We Have a Package for You!, USENIX Security 2025 (arXiv:2406.10279) |
| L02 | Churilov, The Range Shrinks, the Threat Remains, 2026 (arXiv:2605.17062) |
| L03 | Krishna và cộng sự, Importing Phantoms, CAMLIS 2025 (arXiv:2501.19012) |
| L04 | Trend Micro, Slopsquatting (repo trendmicro/slopsquatting, white paper) |
| L05 | 0pstech slopsquatting-dataset |
| L06 | DepScope hallucinations dataset |
| L07 | Neupane và cộng sự, Beyond Typosquatting, USENIX Security 2023 |
| L08 | Jiang và cộng sự, ConfuGuard, 2025 (arXiv:2502.20528) |
| L09 | Datasheets for Datasets (Gebru và cộng sự) — cần tra thông tin xuất bản |
