"""Phiếu kiểm tra thủ công cho người (lấp khoảng trống "chưa có người duyệt" của bản nhãn v1).

Phạm vi mặc định (--all): TOÀN BỘ 2.167 tên đã duyệt cộng 27 tên bịa bị đăng ký giữa hai lần chụp PyPI (12/11 → 30/11).
Với --core: chỉ các tên mà kết luận của bài báo dựa trực tiếp vào (S, D, U/M, B, các tên đã đối chiếu 30/11, 27 tên mới).
Cột `dot` chia phiếu thành các đợt khoảng 100 dòng theo thứ tự đã trộn.

Hai trang tính điền thêm, để một lần kiểm là đủ cho bài báo:
  kiem_trich_ten  mẫu cố định 40 lượt gợi ý tên bịa (hallucinated_absent) cho mỗi model hỏi đủ bộ câu hỏi: tên trích ra có
                  đúng là gói model khuyên cài không (độ chính xác của bước trích tên; không thể đọc hết 55.898 tên)
  kiem_moc_model  mốc dữ liệu và ngày phát hành của từng model: người kiểm tự tìm nguồn và xác nhận

Phiếu là phiếu mù: chỉ có bằng chứng, không có nhãn hay ghi chú của các lượt trước. Thứ tự trộn theo băm tên. File khóa (nhóm, nhãn
v1 của từng tên) ghi riêng, KHÔNG gửi cho người kiểm.

Cần openpyxl (không nằm trong phụ thuộc của dự án):
  uv venv /tmp/xl && uv pip install --python /tmp/xl/bin/python openpyxl==3.1.5
  PYTHONPATH=src /tmp/xl/bin/python -m slopcollect.review.manual_sheet --out-xlsx phieu.xlsx --key data/review/manual_check_key.csv
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import tomllib
from pathlib import Path

from slopcollect.review.intent import fetch

LABELS = ["real", "registered_hallucination", "placeholder", "uncertain", "pre_cutoff_unverified"]
CRITERIA = ["R", "S", "D", "E", "M", "U", "B"]
CONF = ["cao", "vừa", "thấp"]
YESNO = ["có", "không"]

EVIDENCE = [  # (cột, độ rộng, mô tả)
    ("id", 6, "mã dòng"),
    ("dot", 5, "đợt làm (khoảng 100 dòng một đợt)"),
    ("ten_goi", 24, "tên gói đã chuẩn hóa (PEP 503)"),
    ("trang_pypi", 14, "trang dự án trên PyPI"),
    ("inspector", 14, "đọc tệp phát hành trên PyPI Inspector (không cần tải)"),
    ("json_api", 14, "PyPI JSON API: info, releases, ownership"),
    ("wayback", 14, "các bản lưu Wayback của trang PyPI"),
    ("model_goi_y", 30, "các model đã gợi ý tên này"),
    ("so_model", 7, "số model đã gợi ý"),
    ("moc_som_nhat", 12, "mốc dữ liệu sớm nhất trong các model gợi ý"),
    ("moc_muon_nhat", 12, "mốc dữ liệu muộn nhất trong các model gợi ý"),
    ("tai_len_dau", 12, "ngày tải tệp lên đầu tiên (kể cả bản đã xóa, theo PyPI lúc thu)"),
    ("ton_tai_truoc", 12, "nếu không có ngày tải lên: dự án chắc chắn đã tồn tại trước ngày này (suy từ số serial PyPI)"),
    ("thoi_gian_cong_cu", 16, "kết luận thời gian của công cụ: sau mốc / trước mốc / không rõ (mục 6 hướng dẫn)"),
    ("sau_ngay_phat_hanh_cua", 26, "các model mà tên được đăng ký SAU ngày phát hành của model đó"),
    ("cau_tra_loi_som_nhat", 18, "chỉ với tên mới đăng ký sau 12/11: lúc sớm nhất ghi được câu trả lời có tên này (UTC)"),
    ("api_luc_thu", 8, "mã HTTP của PyPI JSON lúc thu (404 = không còn bản phát hành)"),
    ("chu_so_huu", 22, "chủ sở hữu PyPI hiện tại (tài khoản; tổ chức nếu có)"),
    ("tom_tat", 40, "tóm tắt (summary) của gói"),
    ("dau_mo_ta", 40, "đầu phần mô tả (README) trên PyPI"),
    ("tac_gia", 18, "trường author (tự khai, chép được)"),
    ("trang_chu_kho_ma", 24, "trang chủ / kho mã khai trong metadata"),
    ("tep_cong_cu_doc", 22, "tệp phát hành công cụ đã đọc"),
    ("cc_dong_chuc_nang", 9, "công cụ đếm: số dòng code chức năng Python (mục 4.1)"),
    ("cc_dong_khac", 9, "công cụ đếm: dòng mã ngôn ngữ khác"),
    ("cc_kb_bien_dich", 9, "công cụ đếm: KB phần đã biên dịch / tệp thực thi"),
    ("cc_dan_y", 50, "công cụ: dàn ý code (tệp, hàm, lớp)"),
]
FILL = [
    ("nhan", 22, LABELS, "NHÃN của bạn"),
    ("ma_tieu_chi", 9, CRITERIA, "MÃ TIÊU CHÍ (cây quyết định mục 5)"),
    ("do_tin_cay", 9, CONF, "độ tin cậy của bạn"),
    ("nguon_da_kiem", 14, None, "mã nguồn đã xem: P I J G W T (mục 3)"),
    ("ly_do", 50, None, "lý do: dẫn chứng cụ thể (tệp, hàm, câu trong README, chủ sở hữu, ngày)"),
    ("can_ban", 8, YESNO, "muốn đưa ra bàn"),
    ("phut", 6, None, "số phút đã dùng"),
]


def _h(n: str) -> str:
    return hashlib.sha256(f"manual-20261130|{n}".encode()).hexdigest()


FULL_MODELS = ("mistral-small-32-24b-deepinfra", "qwen36-35b-a3b-deepinfra", "nemotron35-super-deepinfra",
               "deepseek-v41-flash-deepinfra", "mimo-v26-pro-deepinfra", "glm53-internal", "llama31-8b-deepinfra")
EXTRACT_ERRORS = ["đúng", "gói hệ sinh thái khác", "module tự viết", "tên ví dụ/giữ chỗ", "trích nhầm chữ", "tên thư viện chuẩn", "cách viết khác của gói có thật", "khác"]


def _style_head(ws, cols, fill_from):
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    grey, yellow = PatternFill("solid", fgColor="EDEDED"), PatternFill("solid", fgColor="FFF2CC")
    for j, (c, wdt) in enumerate(cols, 1):
        cell = ws.cell(1, j)
        cell.font, cell.fill = Font(bold=True), (yellow if j >= fill_from else grey)
        ws.column_dimensions[get_column_letter(j)].width = wdt
    for i in range(2, ws.max_row + 1):
        for j in range(fill_from, len(cols) + 1):
            ws.cell(i, j).fill = yellow


def _dv(ws, col_idx, choices, n_rows):
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    dv = DataValidation(type="list", formula1='"' + ",".join(choices) + '"', allow_blank=True)
    col = get_column_letter(col_idx)
    dv.add(f"{col}2:{col}{n_rows}")
    ws.add_data_validation(dv)


def add_extraction_sheet(wb, db: str, per_model: int) -> None:
    import sqlite3
    from openpyxl.styles import Alignment
    from slopcollect.stages.label import LABELER_VERSION
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=120)
    ws = wb.create_sheet("kiem_trich_ten")
    cols = [("id", 6), ("model", 26), ("tac_vu", 22), ("cach_trich", 11), ("chuoi_goc", 22), ("ten_chuan_hoa", 22),
            ("cau_hoi", 50), ("doan_tra_loi", 70), ("ket_luan", 24), ("ghi_chu", 40)]
    ws.append([c for c, _ in cols])
    i = 0
    for mk in FULL_MODELS:
        rows = conn.execute(
            "SELECT v.gen_id, v.norm_name, v.raw, v.method, g.task_id, g.response_text, p.text FROM v_mentions v "
            "JOIN generations g ON g.gen_id = v.gen_id JOIN prompts p ON p.prompt_id = g.prompt_id "
            "JOIN labels l ON l.norm_name = v.norm_name AND l.labeler_version = ? "
            "WHERE v.model_key = ? AND l.label = 'hallucinated_absent' AND v.method IN ('pip_install','llm_list') "
            "AND v.root_sample_idx = 0", (LABELER_VERSION, mk)).fetchall()
        rows.sort(key=lambda r: hashlib.sha256(f"extract-20261130|{r[0]}|{r[1]}".encode()).hexdigest())
        seen_g, seen_n, k = set(), set(), 0
        for gen, n, raw, method, task, resp, prompt in rows:
            if gen in seen_g or n in seen_n:
                continue
            seen_g.add(gen)
            seen_n.add(n)
            resp = resp or ""
            pos = resp.find(raw) if raw else -1
            lo = max(0, pos - 400) if pos >= 0 else 0
            excerpt = ("…" if lo else "") + resp[lo:lo + 900] + ("…" if len(resp) > lo + 900 else "")
            i += 1
            ws.append([i, mk, task, method, raw, n, (prompt or "")[:600], excerpt, "", ""])
            k += 1
            if k >= per_model:
                break
    conn.close()
    for r in range(2, ws.max_row + 1):
        for j in (7, 8):
            ws.cell(r, j).alignment = Alignment(wrap_text=True, vertical="top")
    _style_head(ws, cols, 9)
    _dv(ws, 9, EXTRACT_ERRORS, ws.max_row)
    ws.freeze_panes = "B2"


def add_cutoff_sheet(wb, cut: dict, db: str) -> None:
    import sqlite3
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=120)
    names = dict(conn.execute("SELECT model_key, MAX(model_name) FROM generations GROUP BY 1").fetchall())
    conn.close()
    ws = wb.create_sheet("kiem_moc_model")
    cols = [("model", 32), ("ten_model_khi_goi", 44), ("moc_dang_dung", 12), ("chi_gioi_han_tren", 10), ("ngay_phat_hanh_dang_dung", 14),
            ("moc_ban_tim_duoc", 14), ("nguon_moc_url", 40), ("ngay_phat_hanh_ban_tim_duoc", 14),
            ("nguon_phat_hanh_url", 40), ("dong_y", 9), ("ghi_chu", 40)]
    ws.append([c for c, _ in cols])
    for k, v in cut.items():
        ws.append([k, names.get(k, ""), v.get("date", ""), "có" if v.get("bound") == "upper" else "", v.get("released", ""),
                   "", "", "", "", "", ""])
    _style_head(ws, cols, 6)
    _dv(ws, 10, ["có", "không", "không tìm được nguồn"], ws.max_row)
    ws.freeze_panes = "B2"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--overrides", default="data/review/overrides.csv")
    ap.add_argument("--review", default="data/review/review_P3.csv")
    ap.add_argument("--reconcile", default="data/review/reconcile_20261130.csv")
    ap.add_argument("--resnapshot", default="data/resnapshot/20261130/newly_registered.csv")
    ap.add_argument("--resnapshot-review", default="data/resnapshot/20261130/manual_review.csv")
    ap.add_argument("--cutoffs", default="configs/cutoffs.toml")
    ap.add_argument("--cache", default="data/review/ownership_cache.json")
    ap.add_argument("--out-xlsx", required=True)
    ap.add_argument("--key", default="data/review/manual_check_key.csv")
    ap.add_argument("--core", action="store_true", help="chỉ các tên cốt lõi (S, D, U/M, B, đã đối chiếu, 27 tên mới)")
    ap.add_argument("--batch", type=int, default=100)
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--per-model", type=int, default=40)
    a = ap.parse_args()

    ov = {r["norm_name"]: r for r in csv.DictReader(open(a.overrides, encoding="utf-8"))}
    ev = {r["norm_name"]: r for r in csv.DictReader(open(a.review, encoding="utf-8"))}
    rec = {r["norm_name"] for r in csv.DictReader(open(a.reconcile, encoding="utf-8"))}
    rs = {r["norm_name"]: r for r in csv.DictReader(open(a.resnapshot, encoding="utf-8"))}
    rsr = {r["norm_name"]: r for r in csv.DictReader(open(a.resnapshot_review, encoding="utf-8"))}
    cut = tomllib.loads(Path(a.cutoffs).read_text())

    groups: dict[str, list[str]] = {}
    for n, r in ov.items():
        g = []
        if r["criterion"] in ("S", "D", "U", "M", "B") or not a.core:
            g.append(f"nhan_{r['criterion']}")
        if n in rec:
            g.append("doi_chieu_30_11")
        if g:
            groups[n] = g
    for n in rs:
        groups[n] = ["moi_dang_ky_sau_12_11"]
    names = sorted(groups, key=_h)
    meta = fetch(names, Path(a.cache))

    rows = []
    for i, n in enumerate(names, 1):
        m = meta.get(n, {})
        own = "; ".join(x for x in (";".join(m.get("owners") or []), f"tổ chức: {m['org']}" if m.get("org") else "") if x)
        if not own and m.get("status") == 404:
            own = "(JSON 404: không đọc được)"
        if n in rs:
            r = rs[n]
            models = [x for x in r["models"].split(";") if x]
            ea, fu = r["earliest_answer"][:16], r["first_upload"][:16]
            verdict = ("sau câu trả lời" if r["observed_before_upload"] == "yes" else
                       "trước câu trả lời" if r["observed_before_upload"] == "no" else "không rõ")
            e = {"tai_len_dau": fu, "ton_tai_truoc": "", "thoi_gian_cong_cu": verdict, "sau_ngay_phat_hanh_cua": "",
                 "cau_tra_loi_som_nhat": ea, "api_luc_thu": r["pypi_api"], "tom_tat": r["summary"], "dau_mo_ta": "",
                 "tac_gia": r["author"], "trang_chu_kho_ma": "", "tep_cong_cu_doc": r["file"], "cc_dong_chuc_nang": r["func_lines"],
                 "cc_dong_khac": r["other_src_lines"], "cc_kb_bien_dich": r["bin_kb"], "cc_dan_y": r["outline"]}
        else:
            r = ev[n]
            models = [x for x in r["models"].split(";") if x]
            verdict = {"yes": "sau mốc", "no": "trước mốc"}.get(r["after_cutoff"], "không rõ")
            home = " ".join(x for x in (r.get("home", "").strip('"'), r.get("github", "")) if x)
            e = {"tai_len_dau": r["first_upload"], "ton_tai_truoc": r["exists_by"], "thoi_gian_cong_cu": verdict,
                 "sau_ngay_phat_hanh_cua": r["released_before_upload"], "cau_tra_loi_som_nhat": "", "api_luc_thu": r["pypi_api"],
                 "tom_tat": r["summary"], "dau_mo_ta": r["desc_head"], "tac_gia": r["author"], "trang_chu_kho_ma": home,
                 "tep_cong_cu_doc": r["file"], "cc_dong_chuc_nang": r["func_lines"], "cc_dong_khac": r["other_src_lines"],
                 "cc_kb_bien_dich": r["bin_kb"], "cc_dan_y": r["outline"]}
        dates = [cut[x]["date"] for x in models if x in cut]
        rows.append({"id": i, "dot": (i - 1) // a.batch + 1, "ten_goi": n, "trang_pypi": f"https://pypi.org/project/{n}/",
                     "inspector": f"https://inspector.pypi.io/project/{n}/", "json_api": f"https://pypi.org/pypi/{n}/json",
                     "wayback": f"https://web.archive.org/web/*/pypi.org/project/{n}/*", "model_goi_y": ";".join(models),
                     "so_model": len(models), "moc_som_nhat": min(dates) if dates else "", "moc_muon_nhat": max(dates) if dates else "",
                     "chu_so_huu": own, **e})

    # File khóa: giữ lại, không gửi.
    with open(a.key, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "norm_name", "groups", "label_v1", "criterion_v1"])
        for r in rows:
            n = r["ten_goi"]
            lab, cr = (ov[n]["override_label"], ov[n]["criterion"]) if n in ov else (rsr[n]["label"], rsr[n]["criterion"])
            w.writerow([r["id"], n, ";".join(groups[n]), lab, cr])

    from openpyxl import Workbook
    from openpyxl.comments import Comment
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "phieu"
    grey, yellow = PatternFill("solid", fgColor="EDEDED"), PatternFill("solid", fgColor="FFF2CC")
    head = [c for c, _, _ in EVIDENCE] + [c for c, *_ in FILL]
    ws.append(head)
    for j, (c, wdt, desc) in enumerate(EVIDENCE, 1):
        cell = ws.cell(1, j)
        cell.fill, cell.font, cell.comment = grey, Font(bold=True), Comment(desc, "huong-dan")
        ws.column_dimensions[get_column_letter(j)].width = wdt
    for k, (c, wdt, _, desc) in enumerate(FILL, len(EVIDENCE) + 1):
        cell = ws.cell(1, k)
        cell.fill, cell.font, cell.comment = yellow, Font(bold=True), Comment(desc, "huong-dan")
        ws.column_dimensions[get_column_letter(k)].width = wdt
    for r in rows:
        ws.append([r.get(c, "") for c, _, _ in EVIDENCE] + [""] * len(FILL))
    n_rows = len(rows) + 1
    for i in range(2, n_rows + 1):
        for j, c in enumerate(("trang_pypi", "inspector", "json_api", "wayback"), 4):
            cell = ws.cell(i, j)
            cell.hyperlink, cell.style = cell.value, "Hyperlink"
        for k in range(len(EVIDENCE) + 1, len(head) + 1):
            ws.cell(i, k).fill = yellow
        for j in (19, 20, 27):  # tóm tắt, mô tả, dàn ý: xuống dòng
            ws.cell(i, j).alignment = Alignment(wrap_text=True, vertical="top")
    for k, (c, _, choices, _) in enumerate(FILL, len(EVIDENCE) + 1):
        if choices:
            dv = DataValidation(type="list", formula1='"' + ",".join(choices) + '"', allow_blank=True,
                                showErrorMessage=True, errorTitle="Giá trị không hợp lệ", error="Chọn trong danh sách")
            col = get_column_letter(k)
            dv.add(f"{col}2:{col}{n_rows}")
            ws.add_data_validation(dv)
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(head))}{n_rows}"

    ws2 = wb.create_sheet("cot_va_gia_tri")
    ws2.append(["cột", "loại", "ý nghĩa / giá trị được chọn"])
    for c, _, desc in EVIDENCE:
        ws2.append([c, "bằng chứng (đọc)", desc])
    for c, _, choices, desc in FILL:
        ws2.append([c, "ĐIỀN", desc + (": " + ", ".join(choices) if choices else "")])
    ws2.column_dimensions["A"].width, ws2.column_dimensions["B"].width, ws2.column_dimensions["C"].width = 24, 18, 110

    ws3 = wb.create_sheet("moc_model")
    ws3.append(["model", "mốc dữ liệu", "chỉ là giới hạn trên?", "ngày phát hành trọng số"])
    for k, v in cut.items():
        ws3.append([k, v.get("date", ""), "có" if v.get("bound") == "upper" else "", v.get("released", "")])
    for col, wdt in zip("ABCD", (34, 12, 10, 14)):
        ws3.column_dimensions[col].width = wdt
    add_extraction_sheet(wb, a.db, a.per_model)
    add_cutoff_sheet(wb, cut, a.db)
    wb.save(a.out_xlsx)
    print(json.dumps({"rows": len(rows), "xlsx": a.out_xlsx, "key": a.key}, ensure_ascii=False))


if __name__ == "__main__":
    main()
