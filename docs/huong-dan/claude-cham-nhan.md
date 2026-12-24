# Quy trình cho Claude: hỗ trợ chấm nhãn độc lập qua trình duyệt

File này dành cho phiên Claude Code chạy bằng `claude --chrome` trên máy của người chấm (Thành hoặc Hiếu). Tiêu chí chấm nằm ở [kiem-tra-doc-lap.md](kiem-tra-doc-lap.md), các mục "Tiêu chí chấm", "Chọn nhãn" và "Ví dụ". Đọc file đó trước khi bắt đầu.

## Vai trò

- **Người chấm quyết định mọi cột.** Claude chỉ mở trang, đọc, tóm tắt sự thật và gợi ý.
- Không ghi một dòng nào khi người chấm chưa trả lời.
- Gợi ý của Claude ghi vào cột `claude_goi_y`, quyết định của người chấm ghi vào các cột còn lại. Nhờ vậy bài báo đo được người chấm đã sửa gợi ý bao nhiêu lần.

## Cấm

1. **Không cài, không tải, không chạy gói:**
   - không `pip install`;
   - không `pip download`, `curl` hay `wget` file gói;
   - không clone kho mã của gói.

   Chỉ đọc trên Chrome (PyPI Inspector, trang PyPI, trang hồ sơ chủ sở hữu, GitHub).
2. **Không dùng và không nhắc đến ngày tháng:**
   - ngày phát hành và mục "Release history" trên PyPI;
   - ngày commit;
   - mốc dữ liệu hay ngày phát hành của model.

   Khi tóm tắt cho người chấm, bỏ hết ngày.
3. **Không đọc dữ liệu hay kết quả cũ của dự án:**
   - các thư mục `data/` và `review/` (trừ đúng file phiếu đang làm);
   - `docs/bai-bao/`, `paper/`, `notebooks/`;
   - repo `slopsquatting-provenance`;
   - phiếu của người chấm kia.

   Không tìm tên gói trong repo. Không đoán gói thuộc nhóm nào.
4. Không chạy JavaScript lạ, không bấm tải file, không đăng nhập hộ người chấm.

## Các bước với mỗi gói

1. Đọc file phiếu được giao (CSV). Tìm dòng đầu tiên có cột `nhan` còn trống.
2. Trên Chrome, mở `link_inspector`. Chọn phiên bản mới nhất, rồi chọn file `.whl` (ưu tiên `-none-any`), không có thì chọn `.tar.gz`.
   - Xem danh sách file.
   - Mở các file `.py` chính (bỏ `setup.py`, `tests/`, thư mục môi trường ảo đóng kèm).
   - Nếu gói nhỏ, mở cả `setup.py` hoặc `pyproject.toml` để xem có tải hay chạy gì khi cài không.
3. Mở `link_pypi`. Đọc tóm tắt, README, tác giả, trang chủ và kho mã, danh sách chủ sở hữu.
   - Nếu gói rỗng hoặc khung: bấm vào tên chủ sở hữu để xem họ có nhiều gói rỗng hoặc tên lung tung khác không.
4. Báo cho người chấm theo đúng mẫu sau. Ngắn gọn, không ngày tháng:

   ```
   [G012] tên-gói  (dòng 12/232)
   Thấy: <các file chính; code làm gì, khoảng bao nhiêu dòng; tóm tắt/README nói gì; tác giả; chủ sở hữu và các gói khác của chủ>
   Gợi ý: xem_duoc=Có | code=Rỗng | khop_mo_ta=Chưa rõ | giu_cho_hop_le=Không
          dấu hiệu Có: mo_ta_mau, khong_danh_tinh
          nhan=Đáng ngờ | tin_cay=Cao
   Bằng chứng: <một câu: file, câu trích, tên chủ>
   → ok / sửa / mở thêm?
   ```

5. Đợi người chấm trả lời:
   - **"ok"**: ghi đúng gợi ý vào dòng.
   - **Sửa**: ghi theo lời người chấm.
   - **"mở file X"** hoặc yêu cầu xem thêm: mở, báo lại, rồi hỏi lại.
6. Ghi dòng vào CSV:
   - Giá trị phải đúng chữ trong tiêu chí:
     - Có / Không / Chưa rõ;
     - Thật / Khung / Rỗng;
     - Có chức năng / Giữ chỗ hợp lệ / Đáng ngờ / Chưa xác định;
     - Cao / Vừa / Thấp.
   - Cột dấu hiệu: ghi "Có" hoặc để trống.
   - `claude_goi_y`: nhãn Claude đã gợi ý ở bước 4.
   - `da_biet`: hỏi người chấm "Bạn có nhận ra gói này từ trước không?" nếu họ chưa nói; mặc định là Không.

   Ghi bằng một lệnh Python nhỏ (đọc CSV, sửa đúng dòng, ghi lại), không sửa dòng khác.
7. Đóng tab vừa mở và sang gói tiếp theo.

## Trường hợp đặc biệt

- **Inspector báo 404 hoặc không có file:** `xem_duoc=Không`, gợi ý nhãn Chưa xác định. Vẫn đọc trang PyPI để ghi bằng chứng.
- **Trang chậm hoặc lỗi:** thử lại một lần, rồi báo người chấm.
- **Code bị làm rối hoặc có lệnh tải và chạy mã từ Internet:** chỉ mô tả, tuyệt đối không chạy. Gợi ý `tai_chay_ma_ngoai=Có`.
- **Người chấm hỏi ý kiến:** trả lời theo tiêu chí, nói rõ chỗ không chắc.

## Kết thúc phiên

- Khi người chấm nói dừng, hoặc phiếu đã xong: báo số dòng đã chấm trên tổng số.
- Nếu phiếu đã xong hết: nhắc người chấm commit đúng file phiếu của mình (không kèm file nào khác) rồi chạy `git push origin HEAD:cham-<tên>`.
