# Hướng dẫn chấm nhãn độc lập (Thành và Hiếu)

**Việc cần làm:** mỗi người tự chấm cùng một danh sách **232 gói** PyPI, chỉ dựa vào **nội dung gói**. Hai người làm riêng, không bàn với nhau.
- Claude mở trang gói trên Chrome, đọc file và gợi ý. **Bạn xem trực tiếp trên màn hình và quyết định.**
- Mỗi gói mất khoảng 2–3 phút.

**File của bạn** (trong repo):
- `review/doc-lap/thu-<tên>.csv`: 5 gói chấm thử.
- `review/doc-lap/phieu-<tên>.csv`: 232 gói chính.

Tên là `thanh` hoặc `hieu`. Mỗi dòng là một gói; Claude điền các cột trống theo quyết định của bạn.

**Hạn:** xong và đẩy file lên trước **sáng 24/12**.

---

## Cài đặt (một lần, trên máy có màn hình; Linux thường được, WSL thì không)

1. **Cài Google Chrome** (Chromium, Edge, Brave cũng được). Trên Kali:
   ```
   wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
   sudo apt install ./google-chrome-stable_current_amd64.deb
   ```
2. **Cài tiện ích "Claude in Chrome"** từ Chrome Web Store, rồi đăng nhập bằng **cùng tài khoản claude.ai** với Claude Code. Cần gói Pro hoặc Max; API key không dùng được.
3. **Cài Claude Code** (bỏ qua nếu đã có), rồi đăng nhập:
   ```
   curl -fsSL https://claude.ai/install.sh | bash
   claude        # gõ /login, đăng nhập, rồi /exit
   ```
4. **Lấy repo về** (bản có phiếu nằm trên máy chủ, chưa lên GitHub):
   ```
   git clone <user>@<máy chủ>:/home/thanhnc/developments/master-road/slopsquatting
   ```

## Mỗi lần làm

1. Mở Chrome.
2. Trong thư mục repo, chạy:
   ```
   claude --chrome
   ```
   Gõ `/chrome` để kiểm tra; dòng Status phải là **Enabled**. Nếu Claude hỏi quyền vào `inspector.pypi.io` và `pypi.org`, chọn cho phép cả phiên.
3. Dán câu lệnh sau, thay `thanh` bằng tên bạn:
   ```
   Đọc docs/huong-dan/claude-cham-nhan.md rồi làm đúng theo đó. Người chấm: thanh. Bắt đầu với file thử review/doc-lap/thu-thanh.csv.
   ```
4. Với mỗi gói, Claude mở trang trên Chrome, tóm tắt điều thấy được và gợi ý từng cột. Bạn trả lời:
   - **"ok"** để đồng ý;
   - hoặc nói cột nào sửa thành gì (ví dụ "code là Khung, nhãn Chưa xác định");
   - hoặc **"mở file X"** để xem thêm.

   Claude chỉ ghi vào phiếu sau khi bạn trả lời.
5. Nghỉ giữa chừng thì gõ `/exit`. Lần sau làm lại bước 1–3, nhưng đổi tên file thành `phieu-<tên>.csv`. Claude sẽ tiếp tục từ dòng còn trống đầu tiên.
6. **Xong cả 232 dòng thì commit file của mình và đẩy lên nhánh riêng:** `git push origin HEAD:cham-<tên>`. Không mở phiếu của người kia trước khi cả hai cùng xong.

---

## 3 điều cấm

1. **Không cài, không tải, không chạy gói.** Chỉ xem trên trình duyệt.
2. **Không dùng ngày tháng.** Bỏ qua mọi ngày trên trang PyPI ("Released", "Release history"). Không tra gói trong dữ liệu, bài báo hay danh sách 32 gói của nhóm.
3. **Không bàn với người kia.**

---

## Tiêu chí chấm (Claude dùng để gợi ý, bạn dùng để quyết định)

### Chấm một gói

Mở link **Inspector** ở cột `link_inspector`. Chọn phiên bản mới nhất, rồi chọn file `.whl` (không có thì chọn `.tar.gz`). Đọc từng file `.py`. Xem tóm tắt, README và chủ sở hữu trên link PyPI ở cột `link_pypi`.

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

1. **23/12 sáng, 30 phút:** mỗi người chấm 5 gói trong file `thu-<tên>.csv` (không nằm trong 232 gói chính). Sau đó hai người so kết quả, thống nhất cách hiểu tiêu chí. Từ đây **không bàn nữa**.
2. **23/12:** mỗi người tự chấm hết các dòng trong phiếu của mình.
3. **Sáng 24/12:** đẩy file lên nhánh `cham-<tên>` (bước 6 ở trên). Đã đẩy thì không sửa nữa.
4. **Trưa 24/12, khoảng 1 giờ:** hai người họp xem các gói chấm khác nhau (Claude sẽ lập danh sách). Thống nhất nhãn cuối cho từng gói; không thống nhất được thì ghi "Chưa xác định".

Phần còn lại (tính độ đồng thuận, bảng số liệu, viết vào bài) Claude làm.
