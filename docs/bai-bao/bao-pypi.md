# Báo đội bảo mật PyPI (responsible disclosure), soạn 12/12/2026

**Trạng thái:** CHƯA GỬI. Tác giả tự gửi từ hộp thư của nhóm. Gửi xong thì báo lại để thêm một câu vào mục Đạo đức của bài.

- **Người nhận:** security@pypi.org. Trước khi gửi, kiểm lại địa chỉ ở https://pypi.org/security/.
- **Tệp đính kèm:** để ngoài git, trong `data/release/icisn2027-20261212/pypi-disclosure/`.
  - `high_risk_unregistered_names.csv`: 1.470 tên ảo giác chưa ai đăng ký, còn đăng ký được, do ít nhất 3 phiên bản model hoặc ít nhất 10 câu hỏi gợi ý. Sắp theo số lần nhắc.
  - `empty_registrations_after_cutoff.csv`: 32 tên đã bị đăng ký thành gói rỗng sau mốc dữ liệu. Tên đã công khai trên PyPI.
- **Không gửi kèm** toàn bộ 22.881 tên. Nếu PyPI xin thì cấp sau.
- **Thời gian:** nên gửi trước hạn nộp bài (25/12/2026), và đề nghị PyPI giữ kín danh sách. Bài không công bố tên chưa đăng ký nên không cần đặt hạn công bố.

---

**Subject:** Responsible disclosure: LLM-hallucinated PyPI package names (slopsquatting)

Dear PyPI security team,

We are researchers studying package hallucination ("slopsquatting") in code-generating LLMs. We queried five current open-weight model families (Mistral Small, Qwen, Nemotron, DeepSeek, MiMo; 16 model versions in total) with 18,033 Python questions in November 2026. We then checked the suggested names against a PyPI snapshot taken on 12 November 2026.

We are sharing two lists privately (attached as CSV) so that PyPI can consider monitoring or reserving these names before our paper is published:

1. **1,470 unregistered names that are still registrable.** At least three model versions, or at least ten different questions, suggested each one. Together they account for about 43% of all hallucinated-name mentions in our data. Columns: name, number of current models and model versions that suggested it, number of questions, number of mentions, and number of responses that contained a `pip install` command for it.
2. **32 names registered as empty packages.** Each was first uploaded more than 30 days after the training cutoff of a model that suggested it, and its content was inspected and contains no functional code. We do not claim malicious intent; two of them describe themselves as placeholders. We list them in case they are relevant to your name-squatting policy.

We did not register any name and did not install or run any package. We do not publish the list of unregistered names, and we share our dataset only with researchers on request. The paper is under submission to ICISN 2027. We will send you the final version and can provide the full list of unregistered hallucinated names, or our labeling code, if that would help.

Please let us know if you would prefer a different format, or if we should hold any information back from the paper.

Best regards,
Van Hieu Nguyen, Cong Thanh Nguyen, Duc Tho Mai
