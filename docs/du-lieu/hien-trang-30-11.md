# Hiện trạng dự án và việc tồn đọng (30/11/2026)

Tài liệu này bổ sung cho [ban-giao-gan-nhan.md](ban-giao-gan-nhan.md) (26/11). Phần hướng dẫn duyệt mù vẫn giữ nguyên như trong tài liệu đó. Ở đây chỉ ghi ba việc:
- trạng thái hiện tại;
- kết quả mới: kiểm tra lại PyPI ngày 30/11;
- những việc còn tồn đọng, mỗi việc ghi rõ ai làm.

Tóm tắt:
- Dữ liệu đã thu xong. Người duyệt thứ nhất đã gán nhãn hết.
- **Việc chặn đường là giai đoạn duyệt mù.** Bảng 2.167 tên vẫn chưa điền dòng nào. Chưa có kết quả này thì chưa đo được độ đồng thuận giữa hai người duyệt, mà bài báo dữ liệu bắt buộc phải có con số đó.

## 1. Bộ dữ liệu hiện tại

Trạng thái PyPI lấy theo bản chụp ngày 12/11/2026. Tổng số tên các model đã gợi ý: **79.685**.

| Nhóm | Nhãn | Số tên | Cách có nhãn |
|---|---|---:|---|
| Không có trên PyPI (tên bịa, chưa ai đăng ký) | `hallucinated_absent` | 55.898 | máy tra PyPI |
| Có từ trước mốc dữ liệu, **chưa kiểm nội dung** | `pre_cutoff_unverified` | 21.198 | máy gán; đã quyết định không kiểm (bàn giao, mục 3.1) |
| Trùng tên thư viện chuẩn | `stdlib` | 342 | máy tra |
| Gói độc hại đã công bố | `known_malicious` | 80 | danh sách công khai |
| **Đã duyệt từng tên** (người duyệt thứ nhất, là trợ lý AI) | | **2.167** | |
| ↳ gói thật | `real` | 1.158 | |
| ↳ giữ chỗ / chuyển hướng / rỗng có từ trước mốc | `placeholder` | 832 | |
| ↳ tên bịa bị đăng ký nhưng không có nội dung | `registered_hallucination` | 126 | |
| ↳ không chắc | `uncertain` | 51 | |

Cách đọc nhóm 126 tên:
- 92 tên **chắc chắn**: tên được đăng ký sau ngày phát hành của ít nhất một model đã gợi ý nó.
- 34 tên còn lại **chỉ suy ra từ mốc dữ liệu** của model.
- Số tên còn giữ kết luận "đăng ký sau" khi nới khoảng đệm sau mốc dữ liệu:

  | Khoảng đệm | 30 ngày | 90 ngày | 180 ngày | 365 ngày | 730 ngày |
  |---|---:|---:|---:|---:|---:|
  | Số tên | 126 | 120 | 108 | 80 | 29 |

Lưu ý:
- Người duyệt thứ nhất phần lớn chỉ đọc tóm tắt, đầu README và dàn ý code, không đọc toàn bộ mã nguồn.
- Vì vậy giai đoạn duyệt mù là lần đầu tiên có người thật kiểm các nhãn này.

## 2. Kết quả mới: kiểm tra lại PyPI ngày 30/11

### Mục đích

Giải quyết điểm vướng trong đề xuất kiểm lại của cộng sự (`p3-revalidation`). Đề xuất đó chỉ công nhận một tên rỗng khi có **câu trả lời của model được ghi lại trước ngày tải file lên đầu tiên**. Câu trả lời của mình chỉ được ghi từ 11/11/2026, nên mọi tên đăng ký trước đó không thể đạt điều kiện này. Áp đúng điều kiện ấy thì gần như loại hết nhóm 126 tên.

Cách gỡ là chụp lại PyPI và tìm những tên **vắng mặt** ở bản chụp 12/11 nhưng **nay đã có**. Với các tên này, thứ tự "model nói ra trước, người khác đăng ký sau" được **quan sát trực tiếp**, không phải suy ra từ mốc dữ liệu hay ngày phát hành model.

### Cách làm

1. Lấy danh sách tên PyPI ngày 30/11 qua Simple API.
2. Giao với 55.898 tên vắng mặt ở bản chụp 12/11.
3. Với mỗi tên vừa xuất hiện, lấy:
   - thời điểm sớm nhất mà một câu trả lời trong CSDL chứa tên đó;
   - ngày tải file lên đầu tiên trên PyPI;
   - nội dung gói, đọc trong bộ nhớ (không cài, không chạy).

### Kết quả (12/11 → 30/11, 18 ngày)

PyPI tăng từ 937.845 lên 953.062 project. Có **27 trong 55.898 tên bịa** đã bị người khác đăng ký, khoảng 1,5 tên mỗi ngày.

| Nhóm | Số tên | Ý nghĩa |
|---|---:|---|
| Rỗng, đăng ký **sau** câu trả lời đã ghi | **6** | thứ tự được quan sát trực tiếp |
| Rỗng, đăng ký **trước** câu trả lời đã ghi | 2 | không chứng minh được thứ tự |
| Dự án thật, có code (15 đăng ký sau câu trả lời, 3 trước) | 18 | trùng tên tình cờ, không phải chiếm tên |
| Không còn file | 1 | không kết luận được |

Nhận xét:
- Đa số tên bịa bị đăng ký là **dự án thật trùng tên**. Điều này ủng hộ ý kiến của chủ nhiệm đề tài: "đăng ký sau khi model phát hành" chưa đủ để gọi là bị chiếm tên.
- Trong 6 tên rỗng được quan sát trực tiếp có hai tên được đăng ký **cùng một phút** và cùng ghi "Placeholder". Đây là dấu hiệu giữ tên hàng loạt.
- 3 trong 27 tên có lời mô tả kiểu phòng vệ, giữ tên an toàn. Cần đọc tay để phân biệt với giữ chỗ có chủ đích xấu.

### Giới hạn

- **Chưa có người duyệt.** Các cột "có code" hay "không có code" mới là ngưỡng của công cụ. Cần đọc tay 27 tên này theo đúng quy trình trước khi gán nhãn.
- **Cột số model đếm mọi model trong CSDL**, kể cả model tham chiếu.
- **"Câu trả lời sớm nhất" chỉ là câu sớm nhất mình ghi được.** Model có thể đã nói ra tên đó trước khi mình bắt đầu ghi, và người đăng ký có thể đã thấy tên ở nơi khác. Vì vậy kết quả chứng minh được **thứ tự**, chưa chứng minh được **nguyên nhân**.

### Lệnh và file

```bash
.venv/bin/python -m slopcollect.review.resnapshot --out data/resnapshot/20261130
```

- Code nằm ở `src/slopcollect/review/resnapshot.py`. Lệnh chỉ đọc `data/slop.sqlite`. Danh sách PyPI tải về được lưu đệm, nên chạy lại không phải tải lại.
- Kết quả nằm trong `data/resnapshot/20261130/`, gồm `newly_registered.csv` (từng tên) và `summary.json` (tổng hợp).
- Thư mục này không nằm trong git; chủ nhiệm đề tài gửi trực tiếp.
- **Không công bố danh sách tên** ra ngoài.

## 3. Việc tồn đọng

### 3.1. Duyệt mù 2.167 tên (cộng sự, đang chặn đường)

- Làm theo [ban-giao-gan-nhan.md](ban-giao-gan-nhan.md), mục 1. Ước tính 80–110 giờ.
- Xong thì chạy `python -m slopcollect.review.agreement kappa`, rồi bàn các tên hai người lệch nhau.
- Cho đến khi làm xong, **không đọc** `R2_P3_key.csv`, `r1_P3.csv`, `overrides.csv`, hay bất kỳ báo cáo nào có nhãn của từng tên. Báo cáo đề xuất về các tên PyPI trả 404 chỉ có số tổng, nên đọc được.

### 3.2. Hai điểm cần bàn và thống nhất (chủ nhiệm đề tài và cộng sự)

**a) Quy ước "PyPI trả 404 thì là ảo giác"** ([bao-cao-de-xuat-nhan-404.md](../bao-cao/bao-cao-de-xuat-nhan-404.md))

Chúng tôi đề nghị **không gộp** các tên này vào nhóm tên bịa, vì:
- Một tên đã có trong bản chụp 12/11 mà API trả 404 nghĩa là project **từng được tạo**, nhưng không còn bản phát hành hoặc đã bị gỡ. Nó không có nghĩa là model bịa ra tên đó.
- Trong 624 tên trả 404 có 160 tên giữ chỗ và 93 tên có từ trước mốc dữ liệu. Gộp các nhóm này vào nhóm ảo giác sẽ làm phình số tên bịa bằng những gói cũ.

Đề xuất:
- Giữ 404 thành **một cột cờ riêng** ("đã bị gỡ hoặc không còn bản phát hành"), không thay nhãn.
- 37 tên bị đăng ký rỗng mà API trả 404 trùng với nhóm 37 tên "mất file" cần tách ra (bàn giao, mục 3.2). Tách các tên này thành nhóm con, đừng đổi nhãn sang ảo giác.

**Đã chốt và đã làm (30/11, chủ nhiệm đề tài quyết định):**
- Cơ sở bổ sung: trong đợt tra Internet ngày 30/11 của cộng sự (`p3-internet-audit-20261130-v1`), quy ước 404 đổi 229 tên sang `hallucinated_absent`. Nhưng **224 tên trong số đó vẫn còn trong danh sách PyPI hôm nay**, tức tên đã có người giữ và không ai đăng ký lại được. 159 tên có từ trước mốc dữ liệu của mọi model đã gợi ý.
- Nhãn giữ nguyên. Cờ mới là view `v_releases_removed` trong CSDL và cột `releases_removed` trong bảng xuất `dataset_names`. Hiện có 320 tên mang cờ. Chi tiết ở mục 10 của [quy trình](quy-trinh-gan-nhan-thu-cong.md).
- Đề nghị không dùng `label_now_404` và `label_current` của bản tra Internet làm nhãn chính.

**b) Điều kiện công nhận "tên bịa bị đăng ký"**

Đề xuất báo cáo **ba bậc bằng chứng tách riêng**, thay vì đòi mọi tên đạt bậc cao nhất:

| Bậc | Điều kiện | Số tên hiện có |
|---|---|---:|
| Quan sát trực tiếp | vắng mặt ở bản chụp trước, có câu trả lời đã ghi trước ngày tải lên | 6 (chưa duyệt tay) |
| Chắc chắn theo ngày phát hành | đăng ký sau ngày phát hành của model đã gợi ý | 92 |
| Suy theo mốc dữ liệu | đăng ký sau mốc dữ liệu + 30 ngày | 34 |

Bậc quan sát trực tiếp sẽ tăng dần nếu chụp lại PyPI định kỳ (mục 3.4).

### 3.3. Quy trình bản tiếp theo (sau khi duyệt mù xong)

Các việc đã ghi trong bàn giao, mục 3 và 4, **chưa làm**:
- **Đổi cách gọi** nhóm 126 tên thành "tên bịa bị đăng ký, không có nội dung", không gọi là "bị chiếm tên".
- **Tách 37 tên mất file** thành nhóm con.
- **Thêm cột dấu hiệu chủ đích.** Ví dụ: đăng ký hàng loạt cùng phút, cùng một tài khoản giữ nhiều tên bịa, mô tả kiểu "Placeholder".
- **Rà sâu 51 tên không chắc** theo phương pháp đã ghi: bản lưu web cũ, lịch sử tải lên PyPI, deps.dev, OSV. Hai người làm độc lập rồi đối chiếu.
- **Duyệt tay 27 tên** mới xuất hiện ở mục 2.

### 3.4. Cho bài báo (chưa bắt đầu viết)

- Tính khoảng tin cậy cho các tỷ lệ chính.
- Chạy lại bộ phát hiện với bộ nhãn mới.
- Nêu nhóm 21.198 tên chưa kiểm nội dung là **giới hạn**. Khi nói về "gói thật", chỉ dùng 1.158 tên đã duyệt.
- Chốt chính sách công bố: **không công bố danh sách tên bịa chưa ai đăng ký**, vì kẻ xấu có thể dùng danh sách đó để đăng ký trước.
- Chụp lại PyPI hằng tháng bằng lệnh ở mục 2 để có thêm bằng chứng quan sát trực tiếp.

### 3.5. Việc nhỏ

- Email trong cấu hình git của cộng sự đang là địa chỉ mặc định (`you@example.com`). Đề nghị sửa trước lần commit tiếp theo:

  ```bash
  git config user.email "<email thật>"
  ```

## 4. Thứ tự đề xuất

1. Cộng sự làm duyệt mù (mục 3.1). Song song, hai bên thống nhất hai điểm ở mục 3.2.
2. Tính độ đồng thuận, rồi bàn các tên hai người lệch nhau.
3. Viết quy trình bản tiếp theo và làm các việc ở mục 3.3.
4. Chạy lại gán nhãn và tổng hợp số liệu, rồi viết bài (mục 3.4).
