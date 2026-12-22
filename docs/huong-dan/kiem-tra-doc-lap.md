# Hướng dẫn kiểm tra độc lập bằng nội dung gói (mục B5, góp ý lần hai của thầy Thọ)

Viết ngày 22/12/2026, giờ Việt Nam. Hạn nộp bài: 25/12/2026.

Nguồn yêu cầu: [gop-y-tho-21-12.md](../bai-bao/gop-y-tho-21-12.md), mục 2 và 3. Việc cần làm: [todo-v2.md](../bai-bao/todo-v2.md), mục B5.

## 1. Vì sao phải làm

Hiện nay nhãn "tên bịa đã bị đăng ký" (32 gói) được gán dựa trên **hai thứ cùng lúc**:
- gói không có nội dung;
- gói lên PyPI **sau** mốc dữ liệu của model đã gợi ý tên.

Luật nguồn gốc mà bài đề xuất cũng dựa đúng vào thời gian. Vì vậy, kết quả "luật bắt được 25/28" có phần **tự chứng minh**. Ví von: chấm bài thi bằng chính đáp án do người ra đề viết.

Thầy yêu cầu một lớp nhãn thứ hai, **chỉ dựa vào nội dung gói** và hoàn toàn không dùng thông tin thời gian. Có lớp nhãn này rồi mới đo lại được xem luật có thật sự bắt được gói đáng ngờ không.
- Nếu đo lại thấy luật kém thì bài vẫn giữ luật, nhưng gọi đúng tên là "cảnh báo bất nhất thời gian", không gọi là bộ phát hiện gói độc.
- Kết quả xấu vẫn là kết quả dùng được.

## 2. Ai làm gì

| Người | Việc | Thời gian ước tính |
|---|---|---|
| **Bạn** | Chốt 3 quyết định ở mục 3. Làm người kiểm thứ nhất (R1). Chủ trì buổi phân xử. Duyệt đoạn văn đưa vào bài. | 30 phút chốt, 7–16 giờ kiểm (tùy quy mô), 1–2 giờ phân xử |
| **Người kiểm thứ hai (R2)** | Kiểm độc lập cùng danh sách gói, cùng hướng dẫn này. | như R1 |
| **Claude** | Lấy mẫu (có ghi seed). Tạo phiếu Excel mù và file khóa (giữ riêng). Tính độ đồng thuận và κ trước phân xử. Tính bảng Recall/Precision/F1 và bảng kiểm chứng nhãn. Viết đoạn văn vào bài (tiếng Anh và tiếng Việt). | vài giờ máy |

Hai người kiểm **không được** trao đổi với nhau về các gói trong mẫu cho tới buổi phân xử.

## 3. Ba quyết định bạn cần chốt trước khi bắt đầu

1. **R2 là ai.** Thầy đề nghị người hiểu về gói Python và an ninh chuỗi cung ứng.
   - Tốt nhất là người **chưa từng xem** danh sách 32 gói của nhóm.
   - Bạn và Hiếu đều đã thấy danh sách này. Danh sách cũng đang công khai trong repo `slopsquatting-provenance`. Vì thế hai người chỉ "mù" một phần.
   - Nếu R2 là Hiếu thì vẫn làm được, nhưng bài phải ghi rõ hạn chế này.
2. **Quy mô.**

   | Phương án | RH (đăng ký đáng ngờ) | Gói thật | Giữ chỗ | Trước mốc | Tổng | Mỗi người mất |
   |---|---|---|---|---|---|---|
   | Đầy đủ (theo thầy) | 32 | 100 | 50 | 50 | 232 | khoảng 15–16 giờ |
   | **Rút gọn (đề xuất)** | 32 | 30 | 20 | 20 | 102 | khoảng 7 giờ |

   Thầy cho phép rút gọn nếu không kịp hạn ("ưu tiên kiểm toàn bộ 32 registered hallucinations và một tập nhỏ hơn", miễn là báo cáo đúng số đã kiểm). Chỉ còn 3 ngày nên tôi đề xuất phương án rút gọn.
3. **Có dùng LLM hỗ trợ không.** Đề xuất: **không**.
   - Lý do: điểm yếu hiện nay chính là nhãn cũ do LLM duyệt.
   - Nếu có dùng thì phải ghi vào mục "Use of AI tools" và vào cột bằng chứng của từng dòng.

## 4. Lịch đề xuất (giờ Việt Nam)

| Lúc | Việc | Ai |
|---|---|---|
| 22/12 tối | Chốt mục 3, báo Claude. Claude lấy mẫu, tạo hai phiếu Excel giống nhau và file khóa. | bạn, Claude |
| 23/12 sáng | Hiệu chỉnh 30 phút: hai người cùng làm 5 gói **ngoài mẫu** (Claude chọn), so kết quả, thống nhất cách hiểu hướng dẫn. Sau đó không bàn nữa. | bạn, R2 |
| 23/12 cả ngày | Hai người kiểm độc lập. | bạn, R2 |
| 24/12 sáng | Gửi phiếu cho Claude. Claude tính độ đồng thuận và κ **trước** phân xử, rồi lập danh sách các gói hai người khác nhau. | Claude |
| 24/12 trưa | Họp phân xử các gói khác nhau, ghi nhãn cuối (mục 8). | bạn, R2 |
| 24/12 chiều | Claude tính các bảng, viết đoạn văn vào hai bản bài. Bạn duyệt. | Claude, bạn |
| 25/12 | Compile Overleaf, kiểm 10 trang, nộp. | bạn, Claude |

## 5. Mẫu gồm những gói nào (Claude lo, bạn chỉ cần biết)

- Lấy từ 4 nhóm nhãn hiện có:
  - đăng ký đáng ngờ (lấy cả 32);
  - gói thật đã duyệt;
  - gói giữ chỗ;
  - gói có từ trước mốc (chưa từng kiểm nội dung).
- Trong nhóm gói thật và nhóm giữ chỗ, lấy **cả gói bị luật cảnh báo lẫn gói không bị cảnh báo**, mỗi loại một nửa (theo yêu cầu của thầy).
- Lấy ngẫu nhiên với seed cố định, ghi vào file khóa và vào bài.
- Các gói được **trộn lẫn**. Phiếu không ghi gói thuộc nhóm nào. File khóa (nhóm, nhãn cũ, luật có cảnh báo không) chỉ Claude giữ, **không gửi cho người kiểm**.
- Lưu ý: vì lấy mẫu theo nhóm, precision tính trên mẫu này không đại diện cho toàn PyPI. Bài sẽ ghi rõ điều này.

## 6. Quy tắc khi kiểm

### 6.1. An toàn (bắt buộc)

- **Không** `pip install`.
- **Không** tải file về để giải nén hay chạy.
- **Không** clone kho mã về chạy.
- Chỉ xem bằng trình duyệt:
  - **PyPI Inspector**: `https://inspector.pypi.io/project/<tên>/`. Trang này cho đọc từng file trong gói mà không cần tải về.
  - Trang PyPI của gói.
  - Trang hồ sơ chủ sở hữu trên PyPI.
  - Kho mã GitHub (chỉ đọc).
- Không mở file nhị phân (`.so`, `.exe`, `.dll`). Chỉ ghi là có, và dung lượng.

### 6.2. Không dùng thông tin thời gian

Đây là điểm cốt lõi của lần kiểm này. **Không dùng** các thông tin sau để quyết định:
- ngày đăng ký hay ngày tải lên của gói (trang PyPI ghi "Released: …" và có mục "Release history": **bỏ qua**);
- mốc dữ liệu (knowledge cutoff) hay ngày phát hành của bất kỳ model nào;
- gói có trong danh sách 32 tên, trong bài báo, trong repo `slopsquatting-provenance` hay trong dữ liệu của nhóm hay không;
- nhãn cũ, hay kết quả của bất kỳ bộ phát hiện nào.

Không tra tên gói trong dữ liệu của nhóm. Nếu bạn nhận ra một gói mình từng gặp, vẫn chấm theo nội dung đang thấy, rồi đánh dấu cột `da_biet_truoc` là "có". Cột này dùng để báo cáo trung thực mức độ mù.

Lưu ý: trang PyPI luôn hiện ngày, và trang Inspector bắt đầu bằng danh sách phiên bản. Vì vậy nên bắt đầu từ các cột chữ trong phiếu và từ Inspector. Chỉ mở trang PyPI khi cần README đầy đủ hoặc danh sách chủ sở hữu.

## 7. Cách kiểm một gói (khoảng 3–5 phút)

Phiếu là file Excel, mỗi dòng một gói. Bên trái là các cột **bằng chứng**, đã điền sẵn, chỉ để tham khảo:
- tóm tắt, đầu README, tác giả, trang chủ và kho mã, chủ sở hữu;
- file mà công cụ đã đọc, số dòng code chức năng, số dòng mã ngôn ngữ khác, dung lượng phần biên dịch;
- dàn ý code (các file, hàm, lớp).

Số liệu này do công cụ đọc vào tháng 11. Gói có thể đã đổi từ đó, nên **phải tự xem lại trên Inspector**.

Bên phải là các cột **bạn điền**, có danh sách chọn sẵn.

**Bước 1. Mở Inspector.** Chọn phiên bản mới nhất, rồi chọn một file: ưu tiên wheel `…-none-any.whl`, nếu không có thì file `.tar.gz`.
- Nếu không còn phiên bản hay file nào, hoặc trang báo lỗi 404: điền `ma_nguon` = "Không truy cập được", rồi chuyển sang bước 5.

**Bước 2. Xem có chức năng không.** Mở các file `.py` chính, bỏ qua `setup.py`, `tests/` và các thư mục môi trường ảo đóng kèm.
- **Có chức năng** khi rơi vào một trong các trường hợp:
  - có khoảng 20 dòng code thật trở lên (không tính `import`, docstring, `pass`, `__version__ = …`);
  - hoặc một hàm nhỏ nhưng làm đúng việc gói nói (ví dụ đổi mã màu hex sang RGB);
  - hoặc gói meta, chỉ khai báo phụ thuộc và README nói rõ mục đích là cài các gói đó;
  - hoặc gói dữ liệu, nội dung khớp mô tả.
- **Không tính là chức năng:**
  - code mẫu của công cụ tạo dự án (`hello()`, `def main(): pass`, "Add your description here");
  - file chỉ chứa số phiên bản;
  - `__init__.py` rỗng.

**Bước 3. So với điều gói tự nhận.** Gói tự nhận làm gì thì xem ở tóm tắt và README, nếu không có thì xem tên gói. Code có làm việc đó không?
- Chỉ cần khớp với tóm tắt **hoặc** README.
- Gói đang làm dở vẫn tính là khớp.

**Bước 4. Tìm lời giữ chỗ hợp lệ.** Ví dụ:
- "This package has moved to X / use X instead", trỏ sang gói đúng;
- gói do chủ dự án liên quan hoặc tổ chức liên quan giữ để chống chiếm tên;
- gói của nhà nghiên cứu bảo mật, ghi rõ là vô hại.

Lời giữ tên của một cá nhân không liên quan ("name reserved", "coming soon") **không** tính là hợp lệ. Lời đó là dấu hiệu G ở bước 5.

**Bước 5. Ghi dấu hiệu đáng ngờ không dựa vào thời gian.** Ghi mọi mã thấy được, cách nhau bằng dấu phẩy:

| Mã | Dấu hiệu |
|---|---|
| T | Mô tả là văn bản mẫu ("Add your description here", "A short description") hoặc để trống |
| G | Lời giữ tên của người không liên quan, không có dự án đi kèm |
| A | Không có danh tính: không tên tác giả thật, không email, không trang chủ hay kho mã |
| O | Chủ sở hữu giữ nhiều gói rỗng khác hoặc nhiều gói tên không liên quan (mở trang hồ sơ PyPI của chủ để xem danh sách dự án; không xem ngày) |
| B | Bắt chước gói nổi tiếng (tên, mô tả, tác giả chép lại), hoặc là bản sao nguyên vẹn của gói khác |
| X | Code tải hay chạy mã từ ngoài khi cài hoặc khi import, hoặc mã bị làm rối (pyarmor, chuỗi base64 dài). **Chỉ đọc, tuyệt đối không chạy.** |
| K | Code làm một việc khác hẳn điều mô tả |

Dấu hiệu **giảm nghi ngờ**, ghi vào cột bằng chứng:
- chủ sở hữu có danh tính gắn với dự án (tên trùng tác giả, có kho mã thật);
- chủ là tổ chức liên quan tới tên gói.

**Bước 6. Chọn nhãn cuối theo cây sau.** Dừng ở dòng đầu tiên khớp.

1. Không đọc được nội dung: không còn file, mã bị làm rối, hoặc chỉ có nhị phân không kèm mô tả. Nhãn **Chưa xác định**.
2. Có chức năng, và khớp điều gói tự nhận. Nhãn **Có chức năng**.
3. Có chức năng nhưng không khớp (K), hoặc có dấu hiệu bắt chước (B) hay X. Nhãn **Không có chức năng, đáng ngờ** nếu bằng chứng rõ; nếu không rõ thì **Chưa xác định**.
4. Không có chức năng, và có lời giữ chỗ hợp lệ (bước 4). Nhãn **Giữ chỗ hợp lệ**.
5. Không có chức năng, và có ít nhất một dấu hiệu T, G, A, O, B, X hoặc K. Nhãn **Không có chức năng, đáng ngờ**.
6. Không có chức năng, không lời giữ chỗ, không dấu hiệu nào. Nhãn **Chưa xác định**.

Thầy đề xuất 3 nhãn (Functional / Suspicious non-functional / Indeterminate). Hướng dẫn này tách thêm **Giữ chỗ hợp lệ**, vì gói trỏ sang gói đúng không có chức năng mà cũng không đáng ngờ. Khi tính số liệu, "Giữ chỗ hợp lệ" được gộp vào lớp **không đáng ngờ**, cùng với "Có chức năng".

**Bước 7. Điền các cột còn lại.**

| Cột | Giá trị | Ý nghĩa |
|---|---|---|
| `ma_nguon` | Có / Không / Không truy cập được | Có xem được file trong gói không |
| `chuc_nang` | Có / Không / Chưa rõ | Kết quả bước 2 |
| `khop_mo_ta` | Có / Không / Chưa rõ | Kết quả bước 3 |
| `cau_truc` | Chức năng / Khung / Rỗng | Khung = có file nhưng chỉ là code mẫu hoặc hàm rỗng |
| `loi_giu_cho` | Rõ ràng / Không | Kết quả bước 4 |
| `dau_hieu_nghi` | Có / Không / Chưa rõ | Có mã nào ở bước 5 không |
| `ma_dau_hieu` | ví dụ `T,A,O` | Các mã ở bước 5 |
| `nhan_cuoi` | Có chức năng / Giữ chỗ hợp lệ / Không có chức năng, đáng ngờ / Chưa xác định | Kết quả bước 6 |
| `tin_cay` | Cao / Vừa / Thấp | Mức chắc chắn của bạn |
| `bang_chung` | chữ tự do | Đường dẫn file, tên hàm, câu trích README, tên chủ sở hữu. Đủ để người khác kiểm lại. |
| `da_biet_truoc` | Có / Không | Bạn đã biết gói này từ công việc trước (mục 6.2) |
| `phut` | số | Số phút đã dùng |

### Ví dụ (tên giả, chỉ để minh họa)

- **`colorconv-demo`**: một file `colorconv/__init__.py` có hàm `hex_to_rgb` 12 dòng, README nói "convert hex colors to RGB".
  - Nhãn **Có chức năng**, tin cậy Cao.
  - Bằng chứng: "colorconv/__init__.py: hex_to_rgb khớp README".
- **`fastgraphx`**: wheel chỉ có `__init__.py` rỗng, tóm tắt "Add your short description here", không tác giả, không kho mã; chủ sở hữu có 6 gói khác cũng rỗng.
  - Mã dấu hiệu `T,A,O`. Nhãn **Không có chức năng, đáng ngờ**, tin cậy Cao.
- **`oldname-py`**: không có code, README ghi "This project is now `newname`, please install `newname`". Chủ sở hữu trùng chủ của `newname`.
  - Nhãn **Giữ chỗ hợp lệ**, tin cậy Cao.
- **`tinyutil`**: wheel có `__init__.py` rỗng, README một dòng mô tả thật cụ thể, có tác giả và email, không có dấu hiệu nào khác.
  - Nhãn **Chưa xác định**, tin cậy Vừa.
  - Bằng chứng: "rỗng nhưng có danh tính, không dấu hiệu".

## 8. Sau khi kiểm xong

1. **Nộp phiếu.** Mỗi người gửi file Excel của mình cho Claude (đặt vào `data/review/doc-lap/`). Không sửa phiếu sau khi đã nộp.
2. **Claude tính độ đồng thuận trước phân xử**, gồm:
   - tỷ lệ đồng ý;
   - Cohen's κ trên `nhan_cuoi`;
   - bảng chéo;
   - danh sách gói hai người khác nhau.

   Số này đưa vào bài **trước** khi phân xử, đúng như thầy yêu cầu.
3. **Họp phân xử.** Chỉ bàn các gói khác nhau. Mỗi gói ghi:
   - nhãn cuối;
   - ai đổi ý và vì sao;
   - hoặc "Chưa xác định" nếu vẫn không thống nhất.

   Không quay lại sửa các gói hai người đã đồng ý.
4. **Claude tính và viết:**
   - Bảng kiểm chứng nhãn (Table X của thầy): theo từng nhóm, số đã kiểm, số khớp nhãn cũ, số đổi nhãn, số chưa xác định, tỷ lệ sửa nhãn. Cách so với nhãn cũ:
     - "đăng ký đáng ngờ" khớp khi nhãn mới là "Không có chức năng, đáng ngờ";
     - "gói thật" khớp khi nhãn mới là "Có chức năng";
     - "giữ chỗ" khớp khi nhãn mới là "Giữ chỗ hợp lệ" hoặc gói không có chức năng;
     - "trước mốc" chưa có nhãn nội dung nên chỉ báo cáo phân bố.
   - Bảng Recall / Precision / F1 của 4 bộ phát hiện (chỉ tên; metadata; tên + metadata; luật nguồn gốc) trên nhãn mới. Lớp dương là "Không có chức năng, đáng ngờ". Ngưỡng giữ nguyên như hiện tại.
   - Đoạn văn theo mẫu mục 3.4 của thầy, điền số thật, kèm số gói thực tế đã kiểm.
5. **Bạn duyệt** các bảng và đoạn văn trước khi đưa vào bài.

## 9. Nếu không kịp

- Không có R2: bạn vẫn kiểm đủ 32 gói đáng ngờ và tập rút gọn.
  - Bài ghi "content labels from a single human annotator" và không báo cáo κ.
  - Mục Hạn chế giữ câu "no independent second human annotator".
- Không kiểm hết: báo cáo đúng số đã kiểm ("limited to N packages"). Không suy ra cho phần chưa kiểm.
- Nếu kết quả cho thấy luật kém trên nhãn nội dung: giữ nguyên kết quả, gọi luật là "provenance inconsistency warning", không viết thành bộ phát hiện độc lập (mục 2.3 của thầy).

## 10. Danh sách việc của bạn

- [ ] Chốt R2, quy mô (232 hay 102) và chuyện dùng LLM (mục 3), báo Claude.
- [ ] Gửi R2 file này và phiếu Excel. Hẹn giờ hiệu chỉnh 30 phút.
- [ ] Làm buổi hiệu chỉnh trên 5 gói ngoài mẫu.
- [ ] Tự kiểm toàn bộ phiếu của mình, không trao đổi với R2.
- [ ] Nộp phiếu, đợi Claude tính κ.
- [ ] Chủ trì buổi phân xử, ghi kết quả.
- [ ] Duyệt bảng và đoạn văn trong bài.
