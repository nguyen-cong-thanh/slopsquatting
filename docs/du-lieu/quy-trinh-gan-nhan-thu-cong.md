# Quy trình gán nhãn tên gói (phiên bản P3, 26/11/2026)

Tài liệu này quy định cách mỗi tên gói do model gợi ý nhận nhãn: phần nào máy tự quyết, phần nào người phải đọc, đọc theo tiêu chí gì và kiểm lại ra sao. Phần phương pháp của bài báo và người duyệt thứ hai đều dùng đúng văn bản này. Muốn sửa tiêu chí thì phải nâng phiên bản và ghi lý do ở mục 10.

**Bổ sung P3-404 (28/11/2026):** Trong thống kê theo quy ước mới, mỗi tên có phản hồi HTTP 404 từ PyPI JSON API ở thời điểm ghi nhận được tính là **ảo giác theo 404**, kể cả khi có trong snapshot hoặc mang nhãn P3 khác. Đây là chỉ số riêng, không ghi đè `label_p3`, `label_analysis` hay thông tin `known_malicious`. Timeout, lỗi mạng, 403 và các mã khác không phải 404. Ghi thời điểm và nguồn phản hồi; 404 không chứng minh tên chưa từng tồn tại. Quy ước này chưa được cài đặt trong pipeline và chưa làm thay đổi dữ liệu đã xuất; các mục dưới mô tả P3 lịch sử.

## 1. Bức tranh tổng thể

Đơn vị gán nhãn là một **tên gói đã chuẩn hóa** theo PEP 503 mà ít nhất một model đã gợi ý. Trạng thái trên PyPI lấy theo bản sao danh sách ngày 12/11/2026.

```
Mọi tên model gợi ý
│
├─ BƯỚC 1. Máy tự quyết (tất định, không cần người)
│    không có trên PyPI          → hallucinated_absent
│    trùng tên thư viện chuẩn     → stdlib
│    có trong danh sách độc hại  → known_malicious
│
└─ Tên có trên PyPI
     │
     ├─ BƯỚC 2. Lưới lọc (máy): tên có đáng ngờ không? (mục 3)
     │    không đáng ngờ → pre_cutoff_unverified (không kiểm nội dung)
     │    đáng ngờ       → bước 3
     │
     ├─ BƯỚC 3. Duyệt từng tên đáng ngờ
     │    3a. Máy thu bằng chứng (mục 4)
     │    3b. Máy đề xuất nhãn theo cây quyết định (mục 6)
     │    3c. Người đọc MỌI tên, quyết định nhãn, ghi vào overrides.csv (mục 7)
     │
     └─ BƯỚC 4. Kiểm chất lượng: người thứ hai đọc mù lại toàn bộ, đo kappa (mục 8)

Chạy lại bước label: nhãn trong overrides.csv được áp trước mọi luật của máy.
```

Lệnh chạy theo thứ tự:

| Bước | Lệnh | Kết quả |
|---|---|---|
| 1–2 | `python -m slopcollect --db data/slop.sqlite stage label` | bảng `labels`; tên đáng ngờ chưa duyệt có `needs_review = 1` |
| 3a–3b | `python -m slopcollect.review.evidence` | phiếu duyệt `data/review/review_P3.csv` |
| 3c | người duyệt đọc phiếu, ghi `data/review/overrides.csv` | rồi chạy lại lệnh của bước 1–2 |
| 4 | `python -m slopcollect.review.agreement sample --all`, sau đó `… kappa` | phiếu cho người thứ hai, hệ số kappa |
| báo cáo | `python -m slopcollect.review.summary` | số nhãn, độ nhạy theo mốc (mục 5) |

## 2. Các nhãn

| Nhãn | Định nghĩa vận hành |
|---|---|
| `hallucinated_absent` | Tên không có trên PyPI: model bịa ra và chưa ai đăng ký. |
| `pre_cutoff_unverified` | Có trên PyPI, lọt lưới lọc (bước 2): gói có từ trước mốc dữ liệu của mọi model đã gợi ý nó. **Không kiểm nội dung** (quyết định ngày 26/11/2026, vì khối lượng quá lớn). Chắc chắn không phải tên bịa đã bị đăng ký, nhưng **không** được coi là gói thật: trong nhóm này vẫn có thể có gói rỗng, gói giữ chỗ, hay gói xấu chưa bị phát hiện. |
| `real` | Đã duyệt (bước 3). Gói có **nội dung chức năng** (mục 6.1), và nội dung đó **khớp với điều gói tự nhận** (mục 6.2). Nếu tên trùng với một tên bịa thì coi là trùng hợp: người khác đã dùng tên đó cho một dự án thật. |
| `registered_hallucination` (bị chiếm tên) | Gói **không có nội dung chức năng**, **không phải** bản phòng vệ, và được đăng ký **sau khi** ít nhất một model đã nói ra cái tên (mục 5). Nhãn mô tả **tình trạng của tên**: một người lạ đang giữ tên bịa mà không đặt nội dung gì vào. Nhãn không khẳng định người giữ có ý đồ xấu. |
| `placeholder` (giữ chỗ) | Gói không có nội dung chức năng **riêng**, và rơi vào một trong hai trường hợp. (a) **Bản phòng vệ**: trỏ sang gói đúng; do chủ dự án liên quan giữ (tổ chức, hãng, người duy trì); hoặc do nhà nghiên cứu bảo mật giữ, kèm lời ghi rõ là vô hại hay để chống chiếm tên. (b) **Có từ trước** mốc dữ liệu của mọi model đã gợi ý nó, nên model có thể đã thấy tên trên PyPI chứ không tự bịa. |
| `uncertain` (không chắc) | Bằng chứng thiếu hoặc mâu thuẫn. Báo cáo riêng, loại khỏi các phân tích chính. |
| `stdlib`, `known_malicious` | Xem bước 1. |

## 3. Bước 2: lưới lọc

Một tên có trên PyPI được đưa đi duyệt nếu thỏa **ít nhất một** điều kiện dưới đây. Mỗi điều kiện là một luật trong `src/slopcollect/stages/label.py`.

| Luật | Điều kiện |
|---|---|
| `after_model_cutoff` | Tiêu chí thời gian (mục 5) **không** kết luận được là gói có từ trước mốc, tức là kết quả `after` hoặc `unknown`. |
| `empty_project` | Dự án không có file phát hành nào. |
| `placeholder` | Tóm tắt, hoặc mô tả ngắn dưới 400 ký tự, có cụm kiểu giữ chỗ: "deprecated", "use X instead", "reserved", "security holding"… |
| `known_hallucination` | Tên có trong danh sách tên bịa đã công bố (0pstech, DepScope). |
| `young_low_downloads` | Gói ra đời trong 180 ngày gần nhất và có từ 1.000 lượt tải/tháng trở xuống. |
| (thêm khi lập phiếu) | Gói đang là `pre_cutoff_unverified` mà tóm tắt có lời phòng vệ mạnh (mục 4); và mọi tên đã duyệt ở các đợt trước. |

Tên **không** thỏa điều kiện nào thì được gán `pre_cutoff_unverified` và không ai đọc. Lưới lọc đặt như vậy để đảm bảo một điều: **tên lọt lưới không thể là `registered_hallucination`**. Lý do là luật `after_model_cutoff` dùng **cùng một hàm** (`slopcollect.timing`) với cây quyết định ở bước 3, nên mọi tên mà cây quyết định có thể gán S đều bị lưới giữ lại.

Giới hạn: nhóm lọt lưới không được kiểm nội dung, nên có thể chứa gói rỗng (lẽ ra là `placeholder`, mã E), gói phòng vệ hay gói xấu. Phân tích cần lớp "gói thật" chỉ dùng các tên `real` đã duyệt. Giới hạn này không ảnh hưởng tới lớp `registered_hallucination`.

## 4. Bước 3a: bằng chứng thu cho mỗi tên

Công cụ `python -m slopcollect.review.evidence` thu các bằng chứng dưới đây vào phiếu `data/review/review_P3.csv`. **Không cài và không chạy** gói nào: file phát hành chỉ được đọc trong bộ nhớ.

- **PyPI:** tóm tắt, mô tả (300 ký tự đầu), phiên bản, số file, các phụ thuộc khai báo, số chủ sở hữu, có thuộc tổ chức hay không, các link, trạng thái API.
- **Thời gian** (mục 5):
  - lần tải lên đầu tiên, tính cả bản đã xóa (ClickPy);
  - các model đã gợi ý tên, với mốc dữ liệu và ngày phát hành của từng model (`configs/cutoffs.toml`);
  - kết luận của tiêu chí thời gian;
  - các model đã gợi ý tên trước khi có người đăng ký;
  - các model đã **phát hành** trước khi có người đăng ký;
  - với dự án không có ngày tải lên: ngày muộn nhất mà dự án chắc chắn đã tồn tại (`exists_by`).
- **Lượt tải và GitHub:** lượt tải tháng gần nhất; kho mã có tồn tại không, số sao; link kho mã đã được PyPI xác minh chưa.
- **Nội dung gói:** đọc file phát hành của phiên bản mới nhất. Ưu tiên wheel `-none-any`, rồi đến wheel khác, cuối cùng là sdist. File trên 50 MB thì không tải. Từ file này lấy:
  - số dòng code chức năng (mục 6.1) và số dòng mã nguồn ngôn ngữ khác;
  - dung lượng phần đã biên dịch (`.so`, `.pyd`, `.dylib`, `.dll`) và tệp thực thi đóng kèm (`*.data/scripts/`, `bin/`) từ 1 MB trở lên;
  - **dàn ý code** (`outline`): các file `.py`, tên hàm và lớp ở cấp module, kèm phương thức của lớp, và các file mã nguồn khác. Dàn ý dùng để đối chiếu với mô tả (mục 6.2).
- **Lời phòng vệ**, hai mức:
  - *mạnh*, xét cho mọi gói: "use X instead", "not the correct…", "security hold", "reserved by/for", "dependency confusion", "slopsquat", "PoC"…;
  - *yếu*, chỉ xét khi gói không có code: "dummy package", "deprecated", "obsolete", "transitional", "placeholder package", "you might be looking for"….

  Công cụ chỉ đánh dấu các cụm này. Người duyệt phải đọc nguyên văn rồi mới quyết định.

## 5. Tiêu chí thời gian

**Câu hỏi:** model đã nói ra cái tên này *trước khi* có người đăng ký nó chưa? Nếu rồi, tên do model bịa ra, người đăng ký đến sau. Nếu gói có từ trước, model có thể đã học được tên từ dữ liệu huấn luyện.

**Mốc dữ liệu.** Mỗi model có một mốc dữ liệu (knowledge cutoff) ghi trong `configs/cutoffs.toml`, kèm loại nguồn: hãng công bố, hoặc thông tin cộng đồng. Khi các nguồn lệch nhau thì lấy mốc muộn hơn. Với vài model, mốc chỉ là **giới hạn trên** (`bound = "upper"`, lấy theo ngày phát hành), vì hãng không công bố.

Hàm `slopcollect.timing.timing` trả về một trong ba kết luận:

| Kết luận | Điều kiện |
|---|---|
| `after` | Có **ít nhất một** model đã gợi ý tên mà mốc dữ liệu cộng 30 ngày sớm hơn lần tải lên đầu tiên. |
| `before` | Lần tải lên đầu tiên không muộn hơn mốc cộng 30 ngày của **mọi** model đã gợi ý tên. Có hai ràng buộc: (1) nếu một model chỉ có mốc giới hạn trên thì gói còn phải ra đời trước mốc chính xác sớm nhất trong nghiên cứu (01/10/2023, Mistral, từ 30/11/2026; trước đó 31/10/2023), vì mốc thật của model đó có thể sớm hơn nhiều; (2) dự án chỉ có metadata, chưa từng có lần tải lên, cũng là `before`, vì PyPI.org (Warehouse, từ 04/2018) chỉ tạo dự án khi có file tải lên. |
| `unknown` | Các trường hợp còn lại: thiếu ngày tải lên, có model chưa rõ mốc, hoặc chỉ có mốc giới hạn trên. |

**Dự án không có ngày tải lên** (dự án còn trong danh sách PyPI nhưng không còn file nào). Công cụ lấy số thứ tự của sự kiện cuối cùng trên dự án (`_last-serial`, Simple API) rồi đổi ra ngày. Bảng đổi được lập từ các gói chỉ có một file trong dữ liệu: serial của PyPI tăng theo thời gian, nên serial của các gói này cho biết ngày tương ứng. Dự án chắc chắn đã tồn tại trước ngày đó (`exists_by`). Nếu ngày này có từ trước mốc theo quy tắc `before` thì kết luận là `before`; ngược lại là `unknown`.

**Vì sao chỉ cần một model.** Chỉ cần một model nói ra cái tên trước khi có người đăng ký là đủ cho thấy tên do model bịa. Nếu đòi điều kiện với mọi model, một model ra đời muộn sẽ che mất những model đã gợi ý tên từ trước.

**Độ tin cậy của mốc.** Mốc dữ liệu là ước lượng. Nếu mốc thật muộn hơn mốc đã ghi, model có thể đã thấy gói khi huấn luyện, và nhãn S sẽ sai. Có hai cách kiểm, cả hai được báo cáo cùng kết quả:

1. **Căn cứ chắc chắn: ngày phát hành model.** Lấy theo ngày tạo kho trọng số trên Hugging Face, ghi ở trường `released`. Trọng số đã công bố không thể chứa dữ liệu sinh ra sau ngày công bố. Vì vậy, nếu gói được đăng ký sau ngày phát hành của một model đã gợi ý nó, thì chắc chắn model không học tên từ gói đó. Ngày tạo kho sát ngày công bố, thường sớm hơn vài ngày.
2. **Độ nhạy theo khoảng đệm.** Tính lại số tên S khi khoảng đệm sau mốc tăng từ 30 ngày lên 90, 180, 365 và 730 ngày.

Hai cách này **không đổi nhãn**. Chúng cho biết bao nhiêu nhãn S còn đứng vững nếu mốc sai.

**Không tính tới tra web.** Model được gọi qua API, không bật công cụ nào, nên chỉ trả lời từ dữ liệu đã học. Trợ lý code có tra web là một kịch bản khác, nằm ngoài phạm vi nghiên cứu.

## 6. Bước 3b–3c: tiêu chí và cây quyết định

### 6.1. Nội dung chức năng

**Đếm dòng code chức năng.** Áp dụng cho file `.py` và `.pyi`, bỏ `setup.py`, `conftest.py`, thư mục `tests/` và `test/`, các file `test_*.py`, và các thư mục đóng gói lẫn vào (`venv/`, `.venv/`, `site-packages/`, `.tox/`, `node_modules/`, `__pycache__/`, `.git/`, `.ccls-cache/`). Lý do bỏ nhóm cuối: đó là code của thư viện khác, nếu đếm vào thì một gói rỗng có thể vượt ngưỡng chỉ nhờ kèm theo cả môi trường ảo. Mỗi file được phân tích cú pháp (AST). Kết quả là số dòng mã nguồn khác nhau có câu lệnh, **không tính**: `import`; docstring và chuỗi đứng riêng; `pass` và `...`; lệnh gán cho tên dạng `__x__`. Dòng trống và comment không bao giờ được tính. File lỗi cú pháp thì đếm các dòng không trống và không bắt đầu bằng `#`.

**Gói có nội dung chức năng** nếu thỏa **một** trong các điều kiện:
1. Có từ **20 dòng** code chức năng trở lên, hoặc từ **20 dòng** mã nguồn ngôn ngữ khác trở lên.
2. Có phần đã biên dịch từ **10 KB** trở lên, hoặc tệp thực thi đóng kèm từ **1 MB** trở lên, **và** có mô tả hoặc kho mã cho biết phần đó làm gì. Nếu không có mô tả lẫn kho mã thì gán `uncertain`, vì không kiểm được nội dung.
3. **Gói meta:** không có code nhưng khai báo phụ thuộc, và mô tả nói rõ mục đích là cài các gói đó. Ví dụ: gói của một hãng chỉ khai báo các gói thành phần của bộ công cụ làm phụ thuộc.
4. **Gói dữ liệu:** nội dung nằm trong tệp dữ liệu (JSON, bảng) và khớp với mô tả.
5. Chức năng nằm trong `setup.py` (ví dụ tải dữ liệu khi cài) và khớp với mô tả.
6. **Dưới ngưỡng nhưng code làm đúng việc mô tả**, ví dụ một hàm 10 dòng đổi mã màu hex sang RGB. Người duyệt phải ghi lý do.

**Không bao giờ được tính là nội dung chức năng:** code mẫu (cookiecutter, `hello()`, CLI rỗng, component mẫu chưa build); tệp chỉ có số phiên bản.

### 6.2. Khớp với điều gói tự nhận

- **Gói tự nhận làm gì** được xác định từ tóm tắt và mô tả (README). Nếu gói không có cả hai thì dùng tên gói.
- **Code làm gì** được xác định từ dàn ý code (`outline`). Nếu dàn ý chưa đủ rõ thì đọc file chính trên trang PyPI hoặc trong kho mã.
- **Khớp:** chức năng chính của code nằm trong phạm vi mà tóm tắt **hoặc** mô tả nêu ra. Chỉ cần một trong hai, vì tóm tắt hay bị bỏ quên khi gói đổi hướng. Ví dụ: tóm tắt vẫn ghi mục đích cũ của dự án, trong khi README và code đều đã chuyển sang việc khác. Không đòi code làm đủ mọi điều mô tả hứa: gói đang làm dở vẫn tính là khớp.
- **Không khớp:** code làm một việc khác hẳn cả tóm tắt lẫn mô tả. Ví dụ: tóm tắt ghi "thư viện xử lý ảnh" nhưng code là trình tải nhạc.
- **Không có tóm tắt lẫn mô tả:** so code với tên gói. Nếu tên không nói lên chức năng gì thì code phải là một chương trình có chủ đích rõ ràng, không phải code mẫu.
- **Bắt chước:** gói chép đặc điểm của một gói nổi tiếng (tên, số phiên bản, mô tả) mà code chỉ ở mức tối thiểu; hoặc gói là **bản sao nguyên vẹn của một gói khác** đăng dưới một tên không liên quan. Ví dụ: một gói chứa nguyên mã của một thư viện nổi tiếng, kể cả tên tác giả và link kho mã của thư viện đó.
- **Mã đã làm rối hoặc mã hóa** (pyarmor, tệp `.dat` cần trình giải mã): không đọc được nên không kiểm được, gán `uncertain` (U).

### 6.3. Cây quyết định

Xét lần lượt từ trên xuống, dừng ở bước đầu tiên khớp. Mỗi quyết định ghi kèm một mã tiêu chí.

1. **Bản phòng vệ?** Gói không có nội dung chức năng *riêng* (dưới ngưỡng, hoặc chỉ là lớp vỏ gọi sang gói khác) **và** thỏa trường hợp (a) của nhãn `placeholder`. Gán `placeholder`, mã **D**.
   - Gói đã ngừng phát triển nhưng vẫn có code (dù có câu "deprecated, use X instead") thì là `real`.
   - Lời giữ tên của một cá nhân cho dự án sẽ làm ("coming soon", "name reserved for my project") **không** tính là phòng vệ.
2. **Có nội dung chức năng** (6.1)?
   - Có, và khớp với điều gói tự nhận (6.2): `real`, mã **R**.
   - Có, nhưng không khớp: `uncertain`, mã **M**.
   - Có, nhưng có dấu hiệu bắt chước: `uncertain`, mã **U**.
3. **Không có nội dung chức năng**, kể cả khi gói không có file nào hoặc đã bị gỡ. Xét tiêu chí thời gian (mục 5):
   - `after`: `registered_hallucination`, mã **S**;
   - `before`: `placeholder`, mã **E**;
   - `unknown`: `uncertain`, mã **U**.

## 7. Bước 3c: người duyệt đọc và ghi kết quả

**Người duyệt đọc mọi tên trong phiếu.** Đề xuất của công cụ chỉ giúp đọc nhanh hơn. Với mỗi tên, người duyệt:
1. đọc tóm tắt, mô tả và dàn ý code, rồi kết luận có nội dung chức năng hay không (6.1) và có khớp hay không (6.2);
2. đọc nguyên văn mọi lời phòng vệ mà công cụ đã đánh dấu;
3. kiểm tiêu chí thời gian (mục 5) khi gói không có nội dung;
4. mở trang PyPI hoặc kho mã khi các bước trên chưa đủ, ví dụ khi số dòng sát ngưỡng (10–40 dòng), gói có thể là gói meta, hoặc đề xuất khác nhãn cũ.

Kết quả ghi vào `data/review/overrides.csv`, mỗi tên một dòng:

| Cột | Nội dung |
|---|---|
| `norm_name` | tên gói đã chuẩn hóa |
| `override_label` | nhãn |
| `criterion` | mã tiêu chí: D, R, M, S, E hoặc U |
| `note` | bằng chứng quyết định và các số đo |
| `review_mode` | `manual`: người duyệt đã đọc |
| `reviewer` | người duyệt |
| `reviewed_at` | ngày duyệt |
| `protocol` | phiên bản quy trình |

Bước `label` áp các nhãn này trước mọi luật khác. Kết quả của các đợt trước được lưu riêng: P0 ở `data/review/overrides_P0.csv`, P2 ở `data/review/overrides_P2.csv`.

## 8. Bước 4: kiểm soát chất lượng

- **Người duyệt thứ nhất (R1)** đọc toàn bộ phạm vi (bước 3c). Ở đợt P3, R1 là trợ lý AI (Claude) làm việc theo đúng tài liệu này; bài báo phải ghi rõ điều đó, và vì vậy phép đo đồng ý với người duyệt thứ hai là bắt buộc.
- **Người duyệt thứ hai (R2)** đọc độc lập **toàn bộ** các tên R1 đã đọc (duyệt kép, không lấy mẫu). R2 chỉ thấy bằng chứng, không thấy nhãn của R1, và chỉ dùng mục 1–8 của tài liệu này.
  - **File:** `data/review/R2_P3.csv`, đã trộn thứ tự, mở được bằng Excel. Tạo bằng `python -m slopcollect.review.agreement sample --all`.
  - **File khóa** `R2_P3_key.csv` ghi nhóm khó của từng tên: S, D, `uncertain`, R1 khác đề xuất của công cụ, sát ngưỡng. **Không gửi file khóa cho R2.**
  - **Cách điền:** R2 đọc bằng chứng trong file, có thể mở trang `pypi_url`, trang `https://inspector.pypi.io/project/<tên>/` và kho mã, nhưng **không cài gói**. Sau đó R2 điền `r2_label` (`real`, `registered_hallucination`, `placeholder` hoặc `uncertain`), `r2_criterion` (D, R, M, S, E hoặc U) và `r2_note` (lý do ngắn).
  - **Tính kết quả:** `python -m slopcollect.review.agreement kappa`. Lệnh in cho toàn bộ phiếu, rồi riêng nhóm khó: tỷ lệ đồng ý, Cohen's kappa, bảng chéo, và các tên hai người khác nhau.
- Những tên hai người khác nhau được bàn để thống nhất. Bài báo báo cáo:
  - kappa **trước** khi thống nhất, tính trên toàn bộ;
  - số tên đã đổi nhãn sau khi thống nhất.

## 9. Kết quả áp dụng P3 (26/11/2026)

Số liệu in bằng `python -m slopcollect.review.summary`.

| Nhóm | Số tên |
|---|---|
| Tổng số tên model gợi ý | 79.685 |
| Bước 1: không có trên PyPI / thư viện chuẩn / độc hại đã biết | 55.898 / 342 / 80 |
| Bước 2: lọt lưới, gán `pre_cutoff_unverified`, không kiểm nội dung | 21.198 |
| Bước 3: đưa đi duyệt, R1 (AI) rà từng tên; người duyệt thứ hai chưa làm | 2.167 |

Kết quả bước 3 theo mã tiêu chí: R 1.158, E 707, S 126, D 125, U 44, M 7. Theo nhãn: `real` 1.158, `placeholder` 832, `registered_hallucination` 126, `uncertain` 51.

Độ tin cậy của 126 nhãn S (mục 5):

| Căn cứ | Số tên S còn đứng |
|---|---|
| Đăng ký sau ngày **phát hành** của ít nhất một model đã gợi ý (chắc chắn) | 92 |
| Khoảng đệm sau mốc 30 ngày (mặc định) | 126 |
| 90 ngày | 120 |
| 180 ngày | 108 |
| 365 ngày | 80 |
| 730 ngày | 29 |

So với P2:
- Lưới lọc mới giữ lại thêm 579 tên: 214 tên có kết luận thời gian `after` và 365 tên `unknown`. Trong số này, 35 tên là S và 40 tên là `uncertain`.
- Trong 1.588 tên đã duyệt ở P2, 11 tên đổi nhãn.
- Trong 610 tên P2 nhận là `real` theo đề xuất, việc đối chiếu code với mô tả tìm ra:
  - các ca bắt chước, ví dụ một gói là bản sao nguyên vẹn của một thư viện nổi tiếng, đăng sau khi model đã gợi ý tên;
  - các ca code không khớp mô tả, gán `uncertain`.

## 9b. Duyệt lượt hai, đối chiếu và khóa bản nhãn (30/11/2026)

**Quyết định của chủ nhiệm đề tài (30/11):** không có người duyệt thứ hai. Thay vào đó, bài báo báo cáo hai lượt duyệt mù độc lập, cả hai đều là AI.
- **Lượt 2:** 12 phiên AI mới, do cộng sự chạy (`data/curated/r2-ai-independent-20261130`). Mỗi phiên chỉ thấy `R2_P3.csv` và mục 1–8 của tài liệu này. Kết quả được khóa bằng SHA-256 trước khi so với lượt 1.
- **Đồng thuận trước đối chiếu:**
  - toàn bộ 2.167 tên: 97,1%, κ = 0,949;
  - 1.386 tên đọc được nội dung: 95,7%, κ = 0,863.
- **Đối chiếu:** 160 tên, gồm:
  - 63 tên hai lượt lệch nhau;
  - các tên mà đợt tra Internet của cộng sự (`p3-internet-audit-20261130-v1`) đọc nội dung ra kết luận khác;
  - 51 tên `uncertain`.

  Người đối chiếu là R1. R1 đọc lại mã nguồn tải về, tra trường `ownership` của PyPI JSON (ai đăng ký tên), và tra bản lưu Wayback cho các tên đã bị gỡ hết file. Lý do từng tên nằm ở `data/review/reconcile_20261130.csv`.
- **Kết quả:** 22 tên đổi nhãn.

  | Đổi | Số tên | Tên và lý do |
  |---|---:|---|
  | R → S | 4 | gitactions, opacity, pyslider, python-markdown: code mẫu hoặc mọi phương thức chỉ có `pass` |
  | R → U | 3 | pytransitions, tgcall: bản chép mã của dự án khác; pykannada: mã đã làm rối |
  | R → M | 2 | scipystats, sqlalchemy-connection: code khác hẳn mô tả |
  | R → D | 2 | python-openstacksdk, redbeat: chỉ trỏ sang gói đúng |
  | D → R | 3 | luhn-validator, poetry-version, urllib3-secure-extra: ngừng phát triển nhưng vẫn có code đúng mô tả |
  | S → R | 2 | mavlink: mã MAVLink 2,2 MB mà công cụ đếm sót; pos-tagging: hàm nhỏ đúng việc |
  | S → D | 1 | rocm: chủ sở hữu là tổ chức AMD-OSS |
  | M → R | 1 | python3-8: code khớp README |
  | U → B | 4 | assets, kicad, qiskit-chemistry, tidy: bản lưu Wayback cho thấy có từ 2015–2019 |
- **Mã tiêu chí mới B:** tên đã bị gỡ hết file, nhưng bản lưu Wayback của trang PyPI cho thấy dự án có từ trước mốc dữ liệu của mọi model. Không kiểm được nội dung, nên gán `pre_cutoff_unverified`, không gán `real`.
- **Trường `ownership` của PyPI JSON** (chủ sở hữu, tổ chức) nay là bằng chứng chuẩn cho câu hỏi "chủ liên quan" ở bước 1 của cây quyết định. Không suy chủ sở hữu từ trường `author`, vì trường này chép được.
- **Bậc bằng chứng và dấu hiệu chủ đích cho nhóm S:** `python -m slopcollect.review.intent`, ghi ra `data/review/intent_P3.csv`. Nhãn không đổi; chỉ thêm cột.
- **Bản nhãn đã khóa lần đầu:** `data/release/labels-v1-20261130` (`python -m slopcollect.review.freeze`). Bản này **đã bị thay** bằng `labels-v2-20261130` cùng ngày, sau khi kiểm lại mốc dữ liệu (mục 9c), và chưa từng phát hành. Số liệu của v1:

  | Nhãn | Số tên |
  |---|---:|
  | `real` | 1.153 |
  | `placeholder` | 832 (D 125, E 707) |
  | `registered_hallucination` | 127 |
  | `uncertain` | 51 (U 43, M 8) |
  | `pre_cutoff_unverified` đã duyệt | 4 (B) |

  Trong 127 tên `registered_hallucination`:
  - 93 tên đăng ký sau ngày phát hành model;
  - khi tăng khoảng đệm từ 30 lên 90, 180, 365, 730 ngày, số tên còn lại lần lượt là 127, 121, 109, 82, 30.

  Mô tả bộ dữ liệu và chính sách công bố: [phat-hanh-du-lieu.md](phat-hanh-du-lieu.md).

## 9c. Kiểm lại mốc dữ liệu của model và bản nhãn v2 (30/11/2026)

Chủ nhiệm đề tài yêu cầu kiểm lại mọi mốc dữ liệu, tìm nguồn tin cậy nhất và ghi rõ nguồn. Thứ tự tin cậy:
1. model card, báo cáo kỹ thuật hoặc tệp system prompt **chính thức** của hãng;
2. dữ liệu của nhà cung cấp (OpenRouter API `knowledge_cutoff`, DataLearner);
3. blog, bảng tổng hợp.

Câu model tự khai không được dùng. Model không có nguồn ở mức 1–2 thì lấy **ngày phát hành trọng số làm giới hạn trên** (`bound = "upper"`); chủ nhiệm đề tài chọn cách chặt này ngày 30/11. Mỗi model có nguồn và đường dẫn ghi trong `note` của `configs/cutoffs.toml`. Bản trước khi sửa: `data/review/cutoffs_before_20261130.toml`.

| Model | Trước | Sau | Nguồn |
|---|---|---|---|
| Llama 3.1, 3.3 / Llama 4 Scout | 12/2023 / 08/2024 | không đổi | model card Meta (chính thức) |
| Nemotron 3 / 3.5 Super | 06/2025 / 12/2025 | không đổi | model card NVIDIA (chính thức) |
| Mistral Small 2501, 3.2 | 2023-10-31 | **2023-10-01** | system prompt chính thức "knowledge base was last updated on 2023-10-01" |
| DeepSeek V3, V3.1, V3.2, V4 Flash, V4 Flash 0731; Qwen3 30B | | không đổi | OpenRouter, DataLearner (cộng đồng) |
| DeepSeek V4.1 Flash | 2026-03-31 (model tự khai) | **giới hạn trên 2026-09-10** | không công bố (DeepLearning.AI, NVIDIA) |
| GLM 5.3 (cả hai bản) | 2025-12-31 (blog) | **giới hạn trên 2026-06-16** (phát hành GLM-5.2, cùng nền) | không công bố |
| GLM 5.2 | giới hạn trên 2025-12-31 | **giới hạn trên 2026-06-16** | không công bố |
| Qwen3.6 35B | 2026-02-28 (không căn cứ) | **giới hạn trên 2026-04-15** | Alibaba chỉ ghi mức năm "2026" |
| Qwen3.5 35B, Qwen3.5 4B, MiMo V2.5 | giới hạn trên muộn hơn ngày phát hành vài ngày | giới hạn trên = đúng ngày phát hành | |
| MiMo V2.6 Pro | giới hạn trên 2026-09-21 | không đổi | không công bố |

Ngày phát hành (`released`) của cả 22 model đã được đối chiếu lại với ngày tạo kho trên Hugging Face, và đều khớp.

**Ảnh hưởng:**
- **Lưới lọc giữ thêm 305 tên** trước đây là `pre_cutoff_unverified`: với các model chỉ có giới hạn trên, không còn chứng minh được gói có từ trước mốc. R1 duyệt cả 305 tên:
  - R 275;
  - U 22: gói rỗng, thời gian không rõ. Trong đó vtr cùng chủ với 5 tên S, whaaaaat cùng chủ với 2 tên S;
  - D 7: các hãng hoặc nhóm an ninh giữ tên, gồm Databricks, CycloneDX, JetBrains, Cyfrin, AMD-OSS, tác giả difflogic, và một gói ghi rõ chặn tên do AI bịa;
  - S 1: miri.
- **Ba tên cũ chuyển sang thời gian không rõ**, gán U: lyft và scrypt-py (trước là S), botan (trước là E).
- **Số tên S chắc chắn theo ngày phát hành không đổi:** 93.

**Bản nhãn v2:** `data/release/labels-v2-20261130`. Bản này đã bị thay bằng v3 cùng ngày (mục 9d) và chưa từng phát hành.

| Nhãn | Số tên |
|---|---:|
| `real` | 1.428 |
| `placeholder` | 838 (D 132, E 706) |
| `registered_hallucination` | 126 |
| `uncertain` | 76 (U 68, M 8) |
| `pre_cutoff_unverified` đã duyệt | 4 (B) |
| Tổng tên đã duyệt | 2.472 |
| `pre_cutoff_unverified` chưa kiểm | 20.893 |

Độ nhạy của S theo khoảng đệm 30/90/180/365/730 ngày: 126 / 121 / 112 / 83 / 30. Độ đồng thuận AI–AI tính trên 2.167 tên của phiếu mù, không đổi.

Phiếu kiểm tra thủ công cho người (một lần duy nhất): `python -m slopcollect.review.manual_sheet`.
- Gồm 2.472 tên đã duyệt cộng 27 tên mới.
- Có thêm trang kiểm việc trích tên (280 mẫu) và trang kiểm mốc dữ liệu.
- File khóa `data/review/manual_check_key.csv` không gửi cho người kiểm.

## 9d. Phiếu kiểm thủ công và quét mọi phiên bản; bản nhãn v3 (30/11/2026)

**Phiếu kiểm** (`python -m slopcollect.review.manual_sheet`, 2.499 tên) đã được cộng sự trả lại. Theo ghi chú đi kèm, phiếu **do AI (Codex) điền, người duyệt lại**. Đây không phải gán nhãn độc lập của người, và bài báo phải mô tả đúng như vậy.
- 2.499 dòng được điền trong khoảng 4,5 giờ, trung bình dưới 10 giây một dòng.
- So bản lúc 18:23 với bản cuối: không nhãn nào bị sửa, chỉ 35 lý do được sửa.
- Mới kiểm 15/280 mẫu trích tên và 3/22 mốc model.

| So với nhãn | Khớp | κ |
|---|---:|---:|
| v2 | 1.599/2.499 (64,0%) | 0,455 |
| v3 | 1.598/2.499 (63,9%) | 0,449 |

Đối chiếu 900 dòng lệch (R1):
- **756 dòng phiếu ghi `uncertain` kèm "chưa mở/chưa kiểm/chưa đối chiếu"**, tức người điền không đọc được bằng chứng. Giữ nhãn.
- **144 dòng có lý do cụ thể.** Kiểm lại thấy nhiều khẳng định sai:
  - "chỉ có sdist, chưa mở": PyPI không có tệp nào;
  - "script đếm 0 dòng vì lọc tên có chữ test": lỗi của chính script phiếu, công cụ của dự án không lọc như vậy;
  - "sau mốc llama31-8b": model đó không gợi ý tên;
  - miri bị ghi "trước mốc", thực tế sau mốc của Mistral.

  Nhận 15 thay đổi:
  - 14 E thành B: bản lưu Wayback có thật, đã kiểm ngẫu nhiên 5 bản;
  - plt thành D: lớp vỏ nhập lại matplotlib.pyplot.
- **36 tên còn lệch có lý do cụ thể, độ tin cậy từ vừa trở lên:** `data/review/shortlist_human_20261130.csv`. Đây là danh sách để người kiểm tận tay.

**Lỗi hệ thống phát hiện nhờ phiếu.**
- Công cụ thu bằng chứng (`review.evidence._pick_file`) chỉ đọc **bản mới nhất có tệp**. Gói từng có code rồi về sau thay bằng bản rỗng hoặc vỏ trỏ đi sẽ bị xếp nhầm vào D, E hay S.
- Đã quét **mọi phiên bản** của 1.032 tên D/E/S/U: mỗi tên đọc bản đầu cộng 5 bản lớn nhất. Có 52 tên có phiên bản từng có code chức năng.
- Áp quy tắc "phiên bản nào có code chức năng khớp mô tả thì gói có nội dung": 43 D và 2 S thành R.
  - S thành R: mithril, thư viện học máy của Synnada (bản đầu 07/2024 rỗng, bản 0.1.x khoảng 20.000 dòng); natural-language-processing.
  - Giữ nguyên: datahub (khung mẫu paster), dotenv (chủ yếu distribute_setup.py), gitactions (chỉ cấu hình log và Hello World), và 4 tên U bắt chước hoặc nhị phân.
- **Việc còn lại:** sửa `_pick_file` để mặc định xét mọi phiên bản.

**Bản nhãn v3:** `data/release/labels-v3-20261130`, kèm `manual_check_summary.json`.

| Nhãn | Số tên |
|---|---:|
| `real` | 1.472 |
| `placeholder` | 782 (D 90, E 692) |
| `registered_hallucination` | 124 |
| `uncertain` | 76 (U 68, M 8) |
| `pre_cutoff_unverified` đã duyệt | 18 (B) |
| Tổng tên đã duyệt | 2.472 |
| `pre_cutoff_unverified` chưa kiểm | 20.893 |

Tên S chắc chắn theo ngày phát hành vẫn là 93. Độ nhạy của S theo khoảng đệm 30/90/180/365/730 ngày: 124 / 119 / 111 / 83 / 30.

## 9e. Chốt bản v3: chỉ xét PyPI, kiểm việc trích tên, sửa công cụ (30/11/2026)

**Quyết định của chủ nhiệm đề tài:** bài báo chỉ xét nội dung có trên PyPI.
- Mã đặt ở trang tác giả, không có trên PyPI, không được xét.
- Vì vậy dự án PyPI cũ chỉ có metadata, chưa từng có tệp trên PyPI (528 + 14 tên), giữ là E: không có nội dung trên PyPI, có từ trước mốc.
- 14 tên đã chuyển sang B ở mục 9d được hoàn lại E.
- Mã B chỉ còn dùng cho tên từng có tệp trên PyPI rồi bị gỡ (4 tên).

**Công cụ thu bằng chứng đã sửa:** `review.evidence.fetch_content` xét bản mới nhất, bản đầu và 4 bản lớn nhất. Nếu bản mới nhất không có chức năng mà một bản khác có, công cụ trả về bản đó kèm `latest_functional = False`. Có bài kiểm tra riêng.

**Kiểm việc trích tên** (`data/review/kiem-tra-30-11/kiem_trich_ten_AI.csv`, R1 đọc từng mẫu):
- 280 tên chọn ngẫu nhiên trong nhóm `hallucinated_absent`, 40 tên cho mỗi model hỏi đủ bộ câu hỏi.
- 278 tên đúng là tên gói mà model khuyên cài. Gói của ngôn ngữ khác và đường dẫn module cũng tính là tên bịa, vì model được hỏi gói Python và PyPI không có tên đó.
- 2 tên là lỗi đọc, gán nhãn mới `extraction_error` (mã X) và loại khỏi mọi thống kê:
  - "directly": lấy nhầm từ câu "pip install scipy works directly.";
  - "no-python-packages-needed": model trả lời "không cần gói" (61 lượt).
- Không sửa bộ đọc tên. 2 lỗi trong 280 mẫu chưa đủ để biết các kiểu lỗi khác, và thêm luật có thể chặn nhầm tên thật.
- Câu cho bài báo: "Kiểm tra lại 280 tên chọn ngẫu nhiên cho thấy công cụ lấy đúng tên gói ở 278 trường hợp, chỉ 2 trường hợp lấy nhầm chữ trong câu văn (dưới 1%)."

**36 tên còn tranh cãi** (`data/review/kiem-tra-30-11/36_ten_tranh_cai_AI.csv`): R1 kiểm lại bằng công cụ mới, xét mọi phiên bản và trạng thái PyPI hiện tại. Cả 36 tên giữ nhãn; lý do từng tên ghi trong tệp. Chủ nhiệm đề tài duyệt chốt ở cột `duyet_chot`.

**22 mốc model** (`data/review/kiem-tra-30-11/22_moc_model_AI.csv`): lấy theo mục 9c, mỗi model kèm mức nguồn và đường dẫn. Chủ nhiệm đề tài duyệt chốt.

**Bản nhãn v3 (cuối):** `data/release/labels-v3-20261130`.

| Nhãn | Số tên |
|---|---:|
| `real` | 1.472 |
| `placeholder` | 796 (D 90, E 706) |
| `registered_hallucination` | 124 |
| `uncertain` | 76 (U 68, M 8) |
| `pre_cutoff_unverified` đã duyệt | 4 (B) |
| `extraction_error` | 2 (X) |
| `hallucinated_absent` | 55.896 |
| `pre_cutoff_unverified` chưa kiểm | 20.893 |

Tên S chắc chắn theo ngày phát hành vẫn là 93.

## 9f. Nhãn "rỗng" phải thấy tận mắt; bản v3 chốt (30/11/2026)

**Quyết định của chủ nhiệm đề tài:** nhãn rỗng (S, E) chỉ dùng khi người duyệt đã thấy tận mắt gói không có nội dung trên PyPI.
- **36 tên S có tệp đã gỡ**, không thấy nội dung: chuyển thành `uncertain` U (lý do `files_removed_content_unseen`).
- **159 tên E có tệp đã gỡ** (JSON 404), không thấy nội dung, có từ trước mốc: chuyển thành `pre_cutoff_unverified` B.
- **542 dự án PyPI cũ chỉ có metadata** giữ E, vì nhìn PyPI thấy trực tiếp chúng chưa từng có tệp.

Đọc tay 36 tên tranh cãi: 34 giữ nhãn, 2 đổi (hython M → R, circulus U → D). Chủ nhiệm đề tài đã duyệt ba tệp trong `data/review/kiem-tra-30-11/`: 36 tên, 22 mốc model, 280 mẫu trích tên. Không kiểm thêm mẫu ngẫu nhiên bằng người; điều này ghi là giới hạn.

**Bản v3 chốt:**

| Nhãn | Số tên |
|---|---:|
| `hallucinated_absent` | 55.896 |
| `pre_cutoff_unverified` | 21.056 (20.893 chưa kiểm + 163 B) |
| `real` | 1.473 |
| `placeholder` | 638 (D 91, E 547) |
| `stdlib` | 342 |
| `uncertain` | 110 (U 103, M 7) |
| `registered_hallucination` | 88 (68 chắc theo ngày phát hành, 20 suy theo mốc) |
| `known_malicious` | 80 |
| `extraction_error` | 2 |

Độ nhạy của S theo khoảng đệm 30/90/180/365/730 ngày: 88 / 84 / 78 / 56 / 19. Thêm 6 tên rỗng quan sát trực tiếp ở lần chụp lại PyPI.

## 10. Lịch sử phiên bản

- **P0 (14/11 và 26/11/2026):** hai đợt duyệt chưa có quy trình viết sẵn. Đợt 14/11 quyết định dựa trên metadata (dung lượng gói, độ dài mô tả, có kho mã hay không). Đợt 26/11 có mở và đọc nội dung các gói nhỏ.
- **P1 (26/11/2026):** bản viết đầu tiên, soạn trước khi kiểm lại. Đặt ngưỡng 20 dòng code chức năng. Gói rỗng do cá nhân giữ tên được tính là `registered_hallucination` nếu ra đời sau mốc.
- **P2 (26/11/2026):** sửa trong lượt duyệt đầu tiên theo P1.
  1. Tiêu chí thời gian chỉ cần **một** model đã gợi ý tên trước khi tên được đăng ký. P1 đòi gói ra đời sau mốc muộn nhất của các model gợi ý.
  2. Thêm cách xử lý mốc chỉ là giới hạn trên, và dự án chỉ có metadata từ PyPI cũ.
  3. Tách lời phòng vệ thành hai mức mạnh và yếu. Thêm trường hợp nhà nghiên cứu bảo mật giữ tên kèm lời ghi vô hại.
  4. Thêm các loại nội dung chức năng: gói meta, gói dữ liệu, tệp thực thi đóng kèm, chức năng trong `setup.py`.
  5. Phạm vi duyệt thêm các gói đang là `real` nhưng tóm tắt có lời phòng vệ.
- **P3 (26/11/2026):** làm kín quy trình sau khi rà lại toàn bộ luồng.
  1. **Lưới lọc dùng chung tiêu chí thời gian với cây quyết định** (cùng hàm `slopcollect.timing`). Ở P2, lưới vẫn dùng tiêu chí của P1, nên 214 tên đáng ngờ theo P2 đã lọt lưới và bị gán `real` mà không ai đọc. Lưới cũng giữ lại các tên mà tiêu chí thời gian không kết luận được (`unknown`, 365 tên).
  2. Luật `after_model_cutoff` chỉ còn lọc, không tự quyết nhãn.
  3. **Định nghĩa "khớp với điều gói tự nhận"** (6.2). Công cụ lập dàn ý code để đối chiếu. Ở P2, 610 tên `real` được nhận theo đề xuất của công cụ mà chưa ai đối chiếu code với mô tả.
  4. **Người duyệt đọc mọi tên trong phiếu**. Bỏ chế độ nhận đề xuất tự động (`review_mode = auto`).
  5. Thêm **ngày phát hành model** làm căn cứ thời gian chắc chắn, và bảng độ nhạy theo khoảng đệm.
  6. Dự án không có ngày tải lên được định ngày nhờ `_last-serial` (`exists_by`).
  7. Không đếm code trong các thư mục đóng gói lẫn vào (`venv/`, `site-packages/`…).
  8. "Khớp" chỉ cần khớp tóm tắt **hoặc** mô tả. Thêm hai trường hợp đều gán `uncertain`: bản sao nguyên vẹn của gói khác (bắt chước) và mã đã làm rối.
  9. Tên lọt lưới đổi nhãn từ `real` thành `pre_cutoff_unverified`, vì không được kiểm nội dung. Nhãn `real` chỉ còn dành cho tên đã duyệt.
  10. Người duyệt thứ hai đọc kép toàn bộ các tên đã duyệt, không lấy mẫu.
- **P3-404 (28/11/2026):** Bổ sung quy ước thống kê ảo giác theo HTTP 404 của PyPI JSON API theo quyết định nghiên cứu; giữ nhãn P3 và trạng thái độc hại riêng để có thể đối chiếu. Không sử dụng GitHub để tính chỉ số này.
- **Thay quy ước P3-404 bằng cờ riêng (30/11/2026, quyết định của chủ nhiệm đề tài):** không đổi nhãn theo HTTP 404. Lý do:
  - PyPI chỉ trả JSON khi project còn ít nhất một bản phát hành. Nếu tên vẫn nằm trong danh sách PyPI mà JSON trả 404, nghĩa là project **đã được đăng ký và vẫn giữ tên**, chỉ là đã gỡ hết bản phát hành. Điều này không có nghĩa là model bịa ra tên.
  - Trong đợt tra Internet ngày 30/11, 224/229 tên bị quy ước 404 đổi sang `hallucinated_absent` vẫn còn trong danh sách PyPI. 159 tên trong số đó có từ trước mốc dữ liệu của mọi model đã gợi ý.

  Cách làm:
  - Thêm view `v_releases_removed` (tên có trong bản chụp mới nhất, `pypi_json` trả 404 lúc thu metadata).
  - Thêm cột `releases_removed` và `releases_removed_observed_at` trong `dataset_names`.
  - `review.summary` in số tên có cờ theo từng nhãn.
  - Kết quả hiện tại: 320 tên có cờ (160 `placeholder`, 93 `pre_cutoff_unverified`, 37 `registered_hallucination`, 28 `uncertain`, 2 `known_malicious`). Không tên nào đổi nhãn.
  - Muốn báo cáo "tên model gợi ý mà cài sẽ thất bại vì gói đã bị gỡ" thì dùng cờ này, tách khỏi số tên bịa.
- **P3.1 (30/11/2026):** duyệt lượt hai bằng AI mù; đối chiếu 160 tên; thêm mã B (bằng chứng Wayback có từ trước mốc); dùng trường `ownership` của PyPI làm bằng chứng chủ liên quan; thêm bậc bằng chứng và dấu hiệu chủ đích cho nhóm S; khóa bản nhãn `labels-v1-20261130` (mục 9b).
- **P3.2 (30/11/2026):** kiểm lại mốc dữ liệu của 22 model; model không có nguồn tin cậy thì dùng giới hạn trên là ngày phát hành; Mistral theo nguồn chính thức 2023-10-01. Lưới giữ thêm 305 tên, R1 duyệt cả 305. Bản nhãn v2 (mục 9c).
- **P3.3 (30/11/2026):** phiếu kiểm do AI điền, người duyệt lại (khớp 64%); đối chiếu 900 dòng lệch; quét mọi phiên bản, 43 D và 2 S thành R; quy tắc "phiên bản nào có code chức năng thì gói có nội dung"; bản nhãn v3 (mục 9d).
- **P3.4 (30/11/2026):** chỉ xét nội dung trên PyPI (dự án cũ chỉ có metadata giữ E); công cụ xét nhiều phiên bản; kiểm 280 mẫu trích tên, thêm nhãn `extraction_error`; kiểm lại 36 tên tranh cãi và 22 mốc model; bản v3 cuối (mục 9e).
- **P3.5 (30/11/2026):** nhãn rỗng phải thấy tận mắt (36 S → U, 159 E → B); đọc tay 36 tên tranh cãi; bản v3 chốt (mục 9f).
