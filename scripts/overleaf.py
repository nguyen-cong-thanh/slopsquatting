#!/usr/bin/env python3
"""Đồng bộ một thư mục LaTeX với một dự án Overleaf (tài khoản miễn phí), dịch và tải PDF về.

Chỉ dùng thư viện chuẩn. Đăng nhập bằng cookie phiên `overleaf_session2` lưu ở ~/.config/overleaf/session (chmod 600).
Không bao giờ in, ghi log hay ghi cookie vào repo.

Các lệnh gọi giống trình duyệt, đối chiếu với mã nguồn mở của Overleaf (services/web: router.mjs,
Uploads/ProjectUploadController.mjs, ProjectLocator.mjs; 12/2026):
  GET  /project                              lấy CSRF token (meta ol-csrfToken)
  GET  /socket.io/1/?projectId=..            + xhr-polling: nhận joinProjectResponse (cây thư mục, rootFolder id, rootDoc)
  GET  /project/<id>/download/zip            tải toàn bộ dự án
  POST /project/<id>/upload?folder_id=<root> tải một file lên (ghi đè file cùng tên); relativePath tạo thư mục con
  POST /project/<id>/compile                 dịch; trả danh sách file đầu ra (output.pdf, output.log)

Chống ghi đè: .olsync.json trong thư mục cục bộ lưu SHA-256 của từng file ở lần đồng bộ trước. `push` tải bản trên
Overleaf về trước; file nào trên Overleaf đã đổi so với lần đồng bộ trước thì dừng (trừ khi --force) để gộp tay.

  python scripts/overleaf.py pull    <project_id> <dir>
  python scripts/overleaf.py push    <project_id> <dir> [--force]
  python scripts/overleaf.py compile <project_id> <out.pdf> [--root main-vi.tex]
"""

from __future__ import annotations

import argparse
import hashlib
import http.cookiejar
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import uuid
import zipfile
import zlib
from pathlib import Path

BASE = "https://www.overleaf.com"
COOKIE_FILE = Path.home() / ".config/overleaf/session"
STATE = ".olsync.json"
SKIP = {STATE, ".DS_Store"}
SKIP_DIRS = {".git", "__pycache__", "template", "build"}
UA = "Mozilla/5.0 (X11; Linux x86_64) research-paper-sync"


class Overleaf:
    def __init__(self, project_id: str):
        if not re.fullmatch(r"[0-9a-f]{24}", project_id):
            sys.exit("project_id phải là 24 ký tự hex (phần cuối của link overleaf.com/project/...)")
        self.pid = project_id
        if not COOKIE_FILE.exists():
            sys.exit(f"Chưa có cookie: {COOKIE_FILE}")
        value = COOKIE_FILE.read_text().strip()
        if value.startswith("overleaf_session2="):
            value = value.split("=", 1)[1]
        self.jar = http.cookiejar.CookieJar()
        self.jar.set_cookie(http.cookiejar.Cookie(
            0, "overleaf_session2", value, None, False, ".overleaf.com", True, True, "/", True, True, None, False,
            None, None, {}))
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self._csrf: str | None = None

    # -------------------------------------------------------------- HTTP
    def req(self, method: str, path: str, data: bytes | None = None, headers: dict | None = None,
            timeout: int = 120) -> tuple[int, bytes, str]:
        url = path if path.startswith("http") else BASE + path
        h = {"User-Agent": UA, **(headers or {})}
        r = urllib.request.Request(url, data=data, method=method, headers=h)
        try:
            with self.op.open(r, timeout=timeout) as resp:
                return resp.status, resp.read(), resp.geturl()
        except urllib.error.HTTPError as e:
            return e.code, e.read(), url

    def csrf(self) -> str:
        if self._csrf is None:
            st, body, url = self.req("GET", "/project")
            m = re.search(rb'name="ol-csrfToken" content="([^"]+)"', body)
            if st != 200 or not m or "/login" in url:
                sys.exit("Cookie hết hạn hoặc sai (không vào được trang dự án). Lấy lại overleaf_session2.")
            self._csrf = m.group(1).decode()
        return self._csrf

    # -------------------------------------------------------------- cấu trúc dự án qua socket.io (xhr-polling)
    def project_tree(self) -> dict:
        t = int(time.time() * 1000)
        st, body, _ = self.req("GET", f"/socket.io/1/?projectId={self.pid}&esh=1&ssp=1&t={t}")
        if st != 200:
            sys.exit(f"Không mở được kết nối realtime ({st}).")
        sid = body.decode().split(":")[0]
        try:
            for _ in range(10):
                st, body, _ = self.req("GET", f"/socket.io/1/xhr-polling/{sid}?t={int(time.time() * 1000)}")
                for frame in parse_frames(body.decode("utf-8", "replace")):
                    if frame.startswith("5:"):
                        msg = json.loads(frame.split(":", 3)[3])
                        if msg.get("name") == "joinProjectResponse":
                            return msg["args"][0]["project"]
                        if msg.get("name") in ("connectionRejected", "forceDisconnect"):
                            sys.exit(f"Overleaf từ chối kết nối: {msg.get('args')}")
        finally:
            self.req("GET", f"/socket.io/1/xhr-polling/{sid}?t={int(time.time() * 1000)}&disconnect=1")
        sys.exit("Không nhận được cấu trúc dự án.")

    # -------------------------------------------------------------- thao tác
    def download_zip(self) -> dict[str, bytes]:
        st, body, url = self.req("GET", f"/project/{self.pid}/download/zip")
        if st != 200 or not body.startswith(b"PK"):
            sys.exit(f"Tải zip thất bại ({st}).")
        out = {}
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            for info in z.infolist():
                if info.is_dir():
                    continue
                name = info.filename
                if name.startswith("/") or ".." in Path(name).parts:
                    continue  # bỏ đường dẫn bất thường
                out[name] = z.read(info)
        return out

    def upload(self, root_id: str, rel: str, data: bytes) -> None:
        p = Path(rel)
        fields = {"name": p.name, "type": "application/octet-stream",
                  "relativePath": rel if len(p.parts) > 1 else "null"}
        body, ctype = multipart(fields, "qqfile", p.name, data)
        st, resp, _ = self.req("POST", f"/project/{self.pid}/upload?folder_id={root_id}", body,
                               {"Content-Type": ctype, "X-Csrf-Token": self.csrf(), "Accept": "application/json"})
        ok = st == 200 and json.loads(resp or b"{}").get("success")
        if not ok:
            sys.exit(f"Tải lên {rel} thất bại ({st}): {resp[:300]!r}")

    def compile(self, root_doc: str | None) -> dict:
        payload = {"rootDoc_id": root_doc, "draft": False, "check": "silent", "incrementalCompilesEnabled": True,
                   "stopOnFirstError": False}
        st, body, _ = self.req("POST", f"/project/{self.pid}/compile?auto_compile=false",
                               json.dumps(payload).encode(),
                               {"Content-Type": "application/json", "X-Csrf-Token": self.csrf(),
                                "Accept": "application/json"}, timeout=300)
        if st != 200:
            sys.exit(f"Dịch thất bại ({st}): {body[:300]!r}")
        return json.loads(body)

    def set_root_doc(self, doc_id: str) -> None:
        """Đổi file chính của dự án (bản miễn phí bỏ qua rootDoc_id gửi kèm lệnh dịch)."""
        st, body, _ = self.req("POST", f"/project/{self.pid}/settings", json.dumps({"rootDocId": doc_id}).encode(),
                               {"Content-Type": "application/json", "X-Csrf-Token": self.csrf(),
                                "Accept": "application/json"})
        if st not in (200, 204):
            sys.exit(f"Không đổi được file chính ({st}): {body[:200]!r}")

    def fetch_output(self, res: dict, name: str) -> bytes | None:
        for f in res.get("outputFiles", []):
            if f.get("path") == name:
                dom = res.get("pdfDownloadDomain") or BASE
                q = {k: v for k, v in (("compileGroup", res.get("compileGroup")),
                                       ("clsiserverid", res.get("clsiServerId"))) if v}
                url = dom + f["url"] + ("?" + urllib.parse.urlencode(q) if q else "")
                st, body, _ = self.req("GET", url)
                return body if st == 200 else None
        return None


# ------------------------------------------------------------------ tiện ích

def parse_frames(text: str) -> list[str]:
    """socket.io 0.9: nhiều khung được gói dạng \\ufffd<độ dài>\\ufffd<khung>..."""
    if not text.startswith("�"):
        return [text] if text else []
    out, i = [], 0
    while i < len(text) and text[i] == "�":
        j = text.index("�", i + 1)
        n = int(text[i + 1:j])
        out.append(text[j + 1:j + 1 + n])
        i = j + 1 + n
    return out


def multipart(fields: dict[str, str], file_field: str, filename: str, data: bytes) -> tuple[bytes, str]:
    b = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
                 f"Content-Type: application/octet-stream\r\n\r\n".encode() + data + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={b}"


def pdf_pages(pdf: bytes) -> int | None:
    """Đếm trang: tìm /Type /Page trong PDF và trong các stream nén (pdflatex dùng object stream)."""
    blobs = [pdf]
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", pdf, re.S):
        try:
            blobs.append(zlib.decompress(m.group(1)))
        except zlib.error:
            pass
    n = sum(len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", x)) for x in blobs)
    return n or None


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def local_files(d: Path) -> dict[str, bytes]:
    out = {}
    for p in sorted(d.rglob("*")):
        rel = p.relative_to(d)
        if p.is_file() and p.name not in SKIP and not (set(rel.parts[:-1]) & SKIP_DIRS) and not p.name.startswith("."):
            out[rel.as_posix()] = p.read_bytes()
    return out


def load_state(d: Path) -> dict:
    f = d / STATE
    return json.loads(f.read_text()) if f.exists() else {"files": {}}


def save_state(d: Path, files: dict[str, bytes]) -> None:
    (d / STATE).write_text(json.dumps({"synced_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                       "files": {k: sha(v) for k, v in sorted(files.items())}}, indent=1))


# ------------------------------------------------------------------ lệnh

def cmd_pull(ol: Overleaf, d: Path) -> None:
    """Lấy thay đổi từ Overleaf. File chỉ sửa ở máy này thì giữ; file hai bên cùng sửa thì dừng để gộp tay."""
    remote = ol.download_zip()
    d.mkdir(parents=True, exist_ok=True)
    loc = local_files(d)
    state = load_state(d)["files"]
    conflict, wrote = [], []
    for k, v in remote.items():
        r_changed = sha(v) != state.get(k)
        l_changed = k in loc and (k not in state or sha(loc[k]) != state[k])
        if k in loc and sha(loc[k]) == sha(v):
            continue
        if r_changed and l_changed:
            conflict.append(k)
        elif r_changed:
            p = d / k
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(v)
            wrote.append(k)
    if conflict:
        sys.exit("Cả máy này và Overleaf đều sửa: " + ", ".join(conflict) + ". Gộp tay trước ("
                 f"đã ghi {len(wrote)}).")
    save_state(d, {**{k: v for k, v in local_files(d).items()}, **remote})
    print(f"Đã lấy {len(wrote)} file mới/đã sửa từ Overleaf vào {d}: " + ", ".join(wrote))


def cmd_push(ol: Overleaf, d: Path, force: bool) -> None:
    remote = ol.download_zip()
    state = load_state(d)["files"]
    loc = local_files(d)
    edited = [k for k, v in remote.items() if sha(v) != state.get(k, sha(v)) and (k not in loc or sha(loc[k]) != sha(v))]
    if edited and not force:
        sys.exit("Trên Overleaf có thay đổi chưa gộp: " + ", ".join(edited)
                 + ". Chạy pull/gộp tay trước, hoặc --force để ghi đè.")
    todo = [k for k, v in loc.items() if k not in remote or sha(remote[k]) != sha(v)]
    if todo:
        root = ol.project_tree()["rootFolder"][0]["_id"]
        for k in todo:
            ol.upload(root, k, loc[k])
            print("  lên:", k)
    gone = [k for k in remote if k not in loc]
    if gone:
        print("Lưu ý: các file chỉ có trên Overleaf (không xoá tự động):", ", ".join(gone))
    merged = {**remote, **loc}
    save_state(d, merged)
    print(f"Đã đẩy {len(todo)} file.")


def find_doc(folder: dict, rel: str) -> str | None:
    """Tìm id của file .tex theo đường dẫn tương đối trong cây thư mục Overleaf."""
    head, _, rest = rel.partition("/")
    if not rest:
        return next((d["_id"] for d in folder.get("docs", []) if d.get("name") == head), None)
    sub = next((f for f in folder.get("folders", []) if f.get("name") == head), None)
    return find_doc(sub, rest) if sub else None


def cmd_compile(ol: Overleaf, out: Path, root: str | None = None) -> None:
    tree = ol.project_tree()
    main_doc = doc = tree.get("rootDoc_id")
    if root:
        doc = find_doc(tree["rootFolder"][0], root)
        if not doc:
            sys.exit(f"Không thấy {root} trên Overleaf (đã push chưa?).")
    if doc != main_doc:  # tạm đổi file chính rồi trả lại ngay
        ol.set_root_doc(doc)
        try:
            res = ol.compile(doc)
        finally:
            ol.set_root_doc(main_doc)
    else:
        res = ol.compile(doc)
    log = ol.fetch_output(res, "output.log") or b""
    if root and not re.search(rb"\(\./" + re.escape(Path(root).name.encode()), log):
        sys.exit(f"Overleaf không dịch {root} (log không nhắc tới file này).")
    status = res.get("status")
    pdf = ol.fetch_output(res, "output.pdf")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".log").write_bytes(log)
    errors = re.findall(rb"^! .*$", log, re.M)
    warns = len(re.findall(rb"(?:LaTeX|Package \w+) Warning", log))
    over = len(re.findall(rb"Overfull \\hbox", log))
    print(f"Trạng thái: {status}; lỗi: {len(errors)}; cảnh báo: {warns}; tràn lề: {over}")
    for e in errors[:10]:
        print("  ", e.decode("utf-8", "replace"))
    if pdf:
        out.write_bytes(pdf)
        print(f"PDF: {out} ({len(pdf) // 1024} KB), số trang: {pdf_pages(pdf)}")
    else:
        print("Không có PDF.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("pull", "push"):
        s = sub.add_parser(c)
        s.add_argument("project_id")
        s.add_argument("dir", type=Path)
        if c == "push":
            s.add_argument("--force", action="store_true")
    s = sub.add_parser("compile")
    s.add_argument("project_id")
    s.add_argument("out", type=Path)
    s.add_argument("--root", help="file .tex cần dịch thay cho file chính, ví dụ main-vi.tex")
    a = ap.parse_args()
    ol = Overleaf(a.project_id)
    if a.cmd == "pull":
        cmd_pull(ol, a.dir)
    elif a.cmd == "push":
        cmd_push(ol, a.dir, a.force)
    else:
        cmd_compile(ol, a.out, a.root)


if __name__ == "__main__":
    main()
