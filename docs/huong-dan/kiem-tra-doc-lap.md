# Hướng dẫn chấm nhãn độc lập (Thành và Hiếu)

**Việc cần làm:** mỗi người tự chấm cùng một danh sách **232 gói** PyPI, chỉ dựa vào **nội dung gói**. Hai người làm riêng, không bàn với nhau. Mỗi gói mất khoảng 3–5 phút, tổng cộng khoảng 15–16 giờ mỗi người.

**Bạn nhận được:** một file Excel `phieu-<tên bạn>.xlsx`, mỗi dòng một gói.
- Các cột xám bên trái là thông tin có sẵn: tên gói, link, tóm tắt, README, tác giả, chủ sở hữu, số dòng code. Chỉ để tham khảo.
- Các cột vàng bên phải là cột bạn điền. Hầu hết đã có danh sách chọn sẵn.

**Hạn:** gửi lại file trước **sáng 24/12**.

---

## 3 điều cấm

1. **Không cài, không tải, không chạy gói.** Chỉ xem trên trình duyệt.
2. **Không dùng ngày tháng.** Bỏ qua mọi ngày trên trang PyPI ("Released", "Release history"). Không tra gói trong dữ liệu, bài báo hay danh sách 32 gói của nhóm.
3. **Không bàn với người kia.**

---

## Chấm một gói: điền các cột vàng theo thứ tự

Mở link **Inspector** ở cột `link_inspector`. Chọn phiên bản mới nhất, rồi chọn file `.whl` (không có thì chọn `.tar.gz`). Bấm vào từng file `.py` để đọc.

**Phần 1. Nội dung gói**

| Cột | Câu hỏi | Chọn |
|---|---|---|
| `xem_duoc` | Có xem được file trong gói không? | Có / Không (không còn file, lỗi 404) |
| `code` | Code trong gói là gì? (bỏ qua `setup.py`, `tests/`) | **Thật**: làm được một việc cụ thể, thường từ khoảng 20 dòng; một hàm ngắn làm đúng việc cũng tính<br>**Khung**: chỉ code mẫu (`hello()`, `pass`, chỉ có `__version__`)<br>**Rỗng**: không có code |
| `khop_mo_ta` | Code có làm đúng việc mà tóm tắt hoặc README nói không? | Có / Không / Chưa rõ |
| `giu_cho_hop_le` | Có ghi rõ là gói giữ chỗ **hợp lệ** không? Ví dụ "đã chuyển sang gói X, hãy cài X", do chủ dự án liên quan giữ, hoặc gói bảo mật ghi rõ là vô hại. | Có / Không |

**Phần 2. Dấu hiệu đáng ngờ:** mỗi dấu hiệu một cột, chọn **Có** nếu thấy, không thấy thì để trống.

| Cột | Chọn Có khi |
|---|---|
| `mo_ta_mau` | Mô tả là câu mẫu ("Add your description here") hoặc trống |
| `chi_giu_ten` | Ghi "name reserved", "coming soon" mà không có dự án nào |
| `khong_danh_tinh` | Không có tên tác giả thật, email, trang chủ hay kho mã |
| `chu_nhieu_goi_rong` | Chủ sở hữu có nhiều gói rỗng hoặc tên lung tung khác (bấm vào tên chủ trên trang PyPI để xem) |
| `chep_goi_khac` | Chép tên, mô tả hoặc tác giả của một gói nổi tiếng |
| `tai_chay_ma_ngoai` | Code tải hoặc chạy thứ gì từ Internet khi cài, hoặc code bị làm rối (chỉ đọc, không chạy) |
| `khac_mo_ta` | Code làm việc khác hẳn mô tả |

---

## Chọn nhãn (cột `nhan`)

Đi từ trên xuống, dừng ở dòng đầu tiên khớp:

| Nếu | Nhãn |
|---|---|
| `xem_duoc` = Không | **Chưa xác định** |
| `code` = Thật và `khop_mo_ta` = Có | **Có chức năng** |
| `code` = Thật và `khop_mo_ta` = Không | **Đáng ngờ** nếu `chep_goi_khac`, `tai_chay_ma_ngoai` hoặc `khac_mo_ta` = Có; ngược lại **Chưa xác định** |
| `code` = Khung/Rỗng và `giu_cho_hop_le` = Có | **Giữ chỗ hợp lệ** |
| `code` = Khung/Rỗng và có ít nhất 1 cột dấu hiệu = Có | **Đáng ngờ** |
| `code` = Khung/Rỗng và không có cột dấu hiệu nào = Có | **Chưa xác định** |

Rồi điền thêm 3 cột:
- `tin_cay`: Cao / Vừa / Thấp.
- `bang_chung`: một câu đủ để người khác kiểm lại, ví dụ "`pkg/__init__.py` rỗng; tóm tắt là câu mẫu; chủ có 5 gói rỗng khác".
- `da_biet`: **Có** nếu bạn nhận ra gói này từ lúc làm dữ liệu trước đây, ngược lại **Không**. Vẫn chấm bình thường.

---

## Ví dụ (tên giả)

| Gói | Thấy gì | Dấu hiệu chọn Có | Nhãn |
|---|---|---|---|
| `colorconv-demo` | Hàm `hex_to_rgb` 12 dòng, README "convert hex colors to RGB" | (không có) | Có chức năng |
| `fastgraphx` | `__init__.py` rỗng, tóm tắt "Add your short description here", không tác giả, chủ có 6 gói rỗng khác | `mo_ta_mau`, `khong_danh_tinh`, `chu_nhieu_goi_rong` | Đáng ngờ |
| `oldname-py` | Không code, README "đã đổi thành `newname`, hãy cài `newname`", cùng chủ với `newname` (`giu_cho_hop_le` = Có) | (không có) | Giữ chỗ hợp lệ |
| `tinyutil` | `__init__.py` rỗng, README rõ ràng, có tác giả và email, không gì khác | (không có) | Chưa xác định |

---

## Thứ tự làm

1. **23/12 sáng, 30 phút, hai người cùng làm:** chấm thử 5 gói mẫu (file `thu.xlsx`, không nằm trong danh sách chính). So kết quả, thống nhất cách hiểu. Sau đó **không bàn nữa**.
2. **23/12:** mỗi người tự chấm hết các dòng trong phiếu của mình.
3. **Sáng 24/12:** gửi file. Đã gửi thì không sửa nữa.
4. **Trưa 24/12, khoảng 1 giờ:** hai người họp xem các gói chấm khác nhau (Claude sẽ lập danh sách). Thống nhất nhãn cuối cho từng gói; không thống nhất được thì ghi "Chưa xác định".

Phần còn lại (tính độ đồng thuận, bảng số liệu, viết vào bài) Claude làm.
