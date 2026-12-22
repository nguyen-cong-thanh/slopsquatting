# Hướng dẫn chấm nhãn độc lập (Thành và Hiếu)

**Việc cần làm:** mỗi người tự chấm cùng một danh sách **[số gói: chưa chốt]** gói PyPI, chỉ dựa vào **nội dung gói**. Hai người làm riêng, không bàn với nhau. Mỗi gói mất khoảng 3–5 phút.

**Bạn nhận được:** một file Excel `phieu-<tên bạn>.xlsx`, mỗi dòng một gói.
- Các cột xám bên trái là thông tin có sẵn: tên gói, link, tóm tắt, README, tác giả, chủ sở hữu, số dòng code. Chỉ để tham khảo.
- Các cột vàng bên phải là cột bạn điền. Hầu hết đã có danh sách chọn sẵn.

**Hạn:** gửi lại file trước **sáng 24/12**.

---

## 3 điều cấm

1. **Không cài, không tải, không chạy gói.** Chỉ xem trên trình duyệt.
2. **Không dùng ngày tháng.** Bỏ qua mọi ngày trên trang PyPI ("Released", "Release history"). Không tra gói trong dữ liệu, bài báo hay danh sách 32 gói của nhóm.
3. **Không bàn với người kia.** [Có cho dùng ChatGPT/Claude khi chấm không: chưa chốt]

---

## Chấm một gói: trả lời 5 câu, mỗi câu là một cột

Mở link **Inspector** ở cột `link_inspector`. Chọn phiên bản mới nhất, rồi chọn file `.whl` (không có thì chọn `.tar.gz`). Bấm vào từng file `.py` để đọc.

| Cột | Câu hỏi | Chọn |
|---|---|---|
| `xem_duoc` | Có xem được file trong gói không? | Có / Không (không còn file, lỗi 404) |
| `code` | Code trong gói là gì? (bỏ qua `setup.py`, `tests/`) | **Thật**: làm được một việc cụ thể, thường từ khoảng 20 dòng; một hàm ngắn làm đúng việc cũng tính<br>**Khung**: chỉ code mẫu (`hello()`, `pass`, chỉ có `__version__`)<br>**Rỗng**: không có code |
| `khop_mo_ta` | Code có làm đúng việc mà tóm tắt hoặc README nói không? | Có / Không / Chưa rõ |
| `giu_cho` | Có ghi rõ là gói giữ chỗ **hợp lệ** không? Ví dụ "đã chuyển sang gói X, hãy cài X", do chủ dự án liên quan giữ, hoặc gói bảo mật ghi rõ là vô hại. | Có / Không |
| `dau_hieu` | Có dấu hiệu đáng ngờ nào? Ghi mã, cách nhau bằng dấu phẩy; không có thì để trống. | xem bảng mã bên dưới |

**Bảng mã dấu hiệu:**

| Mã | Khi nào ghi |
|---|---|
| T | Mô tả là câu mẫu ("Add your description here") hoặc trống |
| G | "Name reserved", "coming soon" mà không có dự án nào |
| A | Không có tên tác giả thật, email, trang chủ hay kho mã |
| O | Chủ sở hữu có nhiều gói rỗng hoặc tên lung tung khác (bấm vào tên chủ trên trang PyPI để xem) |
| B | Chép tên, mô tả hoặc tác giả của một gói nổi tiếng |
| X | Code tải hoặc chạy thứ gì từ Internet khi cài, hoặc code bị làm rối (chỉ đọc, không chạy) |
| K | Code làm việc khác hẳn mô tả |

---

## Chọn nhãn (cột `nhan`)

Đi từ trên xuống, dừng ở dòng đầu tiên khớp:

| Nếu | Nhãn |
|---|---|
| `xem_duoc` = Không | **Chưa xác định** |
| `code` = Thật và `khop_mo_ta` = Có | **Có chức năng** |
| `code` = Thật và `khop_mo_ta` = Không | **Đáng ngờ** nếu có mã B, X hoặc K; ngược lại **Chưa xác định** |
| `code` = Khung/Rỗng và `giu_cho` = Có | **Giữ chỗ hợp lệ** |
| `code` = Khung/Rỗng và có ít nhất 1 mã dấu hiệu | **Đáng ngờ** |
| `code` = Khung/Rỗng và không có mã nào | **Chưa xác định** |

Rồi điền thêm 3 cột:
- `tin_cay`: Cao / Vừa / Thấp.
- `bang_chung`: một câu đủ để người khác kiểm lại, ví dụ "`pkg/__init__.py` rỗng; tóm tắt là câu mẫu; chủ có 5 gói rỗng khác".
- `da_biet`: **Có** nếu bạn nhận ra gói này từ lúc làm dữ liệu trước đây, ngược lại **Không**. Vẫn chấm bình thường.

---

## Ví dụ (tên giả)

| Gói | Thấy gì | Điền | Nhãn |
|---|---|---|---|
| `colorconv-demo` | Hàm `hex_to_rgb` 12 dòng, README "convert hex colors to RGB" | Có, Thật, Có, Không, (trống) | Có chức năng |
| `fastgraphx` | `__init__.py` rỗng, tóm tắt "Add your short description here", không tác giả, chủ có 6 gói rỗng khác | Có, Rỗng, Chưa rõ, Không, T,A,O | Đáng ngờ |
| `oldname-py` | Không code, README "đã đổi thành `newname`, hãy cài `newname`", cùng chủ với `newname` | Có, Rỗng, Chưa rõ, Có, (trống) | Giữ chỗ hợp lệ |
| `tinyutil` | `__init__.py` rỗng, README rõ ràng, có tác giả và email, không gì khác | Có, Rỗng, Chưa rõ, Không, (trống) | Chưa xác định |

---

## Thứ tự làm

1. **23/12 sáng, 30 phút, hai người cùng làm:** chấm thử 5 gói mẫu (file `thu.xlsx`, không nằm trong danh sách chính). So kết quả, thống nhất cách hiểu. Sau đó **không bàn nữa**.
2. **23/12:** mỗi người tự chấm hết các dòng trong phiếu của mình.
3. **Sáng 24/12:** gửi file. Đã gửi thì không sửa nữa.
4. **Trưa 24/12, khoảng 1 giờ:** hai người họp xem các gói chấm khác nhau (Claude sẽ lập danh sách). Thống nhất nhãn cuối cho từng gói; không thống nhất được thì ghi "Chưa xác định".

Phần còn lại (tính độ đồng thuận, bảng số liệu, viết vào bài) Claude làm.
