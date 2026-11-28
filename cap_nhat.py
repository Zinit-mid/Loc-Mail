"""Cập nhật Lọc Email: tải bản mới từ GitHub, hoặc lấy từ file LocEmail.zip. Cài đặt nằm ở %APPDATA% nên không mất."""

import io
import json
import os
import re
import urllib.error
import urllib.request
import zipfile

REPO = "Zinit-mid/Loc-Mail"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
BAT_BUOC = ("app.py", "loc.py", "cap_nhat.py")
DUOC_PHEP = BAT_BUOC + ("chay.bat", "HUONG_DAN.txt")
TOI_DA = 5_000_000


class ChuaCoNoiPhatHanh(Exception):
    pass


def so_phien_ban(s):
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", s.strip())
    if not m:
        raise ValueError(f"số phiên bản lạ: {s}")
    return tuple(int(x) for x in m.groups())


def _tai(url):
    if not url.startswith("https://"):
        raise ValueError("chỉ tải qua https")
    yc = urllib.request.Request(url, headers={"User-Agent": "LocEmail"})
    with urllib.request.urlopen(yc, timeout=30) as r:
        b = r.read(TOI_DA + 1)
    if len(b) > TOI_DA:
        raise ValueError("file tải về lớn bất thường")
    return b


def hoi_ban_moi(tai=_tai):
    """→ (phiên bản, link LocEmail.zip) của bản phát hành mới nhất."""
    try:
        j = json.loads(tai(API))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ChuaCoNoiPhatHanh() from None
        raise
    link = next((a["browser_download_url"] for a in j.get("assets", []) if a.get("name") == "LocEmail.zip"), None)
    if not link or not link.startswith(f"https://github.com/{REPO}/releases/download/"):
        raise ValueError("bản phát hành không có LocEmail.zip")
    return j["tag_name"].lstrip("v"), link


def doc_goi(du_lieu):
    """Đọc và kiểm tra gói zip → (phiên bản, {tên file: nội dung}). Chưa ghi gì ra đĩa."""
    try:
        z = zipfile.ZipFile(io.BytesIO(du_lieu))
    except zipfile.BadZipFile:
        raise ValueError("không phải file zip hợp lệ") from None
    file = {}
    with z:
        for i in z.infolist():
            ten = i.filename.removeprefix("LocEmail/")
            if ten in DUOC_PHEP:  # chỉ nhận đúng các tên này, không có đường dẫn lạ
                if i.file_size > TOI_DA:
                    raise ValueError(f"{ten} lớn bất thường")
                file[ten] = z.read(i)
    thieu = [t for t in BAT_BUOC if t not in file]
    if thieu:
        raise ValueError("đây không phải gói LocEmail đủ file (thiếu " + ", ".join(thieu) + ")")
    for ten, b in file.items():
        if ten.endswith(".py"):
            try:
                compile(b, ten, "exec")
            except (SyntaxError, ValueError) as e:
                raise ValueError(f"{ten} bị lỗi, không cài: {e}") from None
    m = re.search(rb'^PHIEN_BAN = "([\d.]+)"', file["loc.py"], re.M)
    if not m:
        raise ValueError("gói không ghi số phiên bản")
    return m.group(1).decode(), file


def cai(file, thu_muc):
    """Ghi bản mới; lỗi giữa chừng thì trả lại bản cũ. Bản cũ giữ thành *.cu"""
    cu = {}
    for ten in file:
        duong = os.path.join(thu_muc, ten)
        if os.path.exists(duong):
            with open(duong, "rb") as f:
                cu[ten] = f.read()
            with open(duong + ".cu", "wb") as f:
                f.write(cu[ten])
    try:
        for ten, b in file.items():
            duong = os.path.join(thu_muc, ten)
            with open(duong + ".moi", "wb") as f:
                f.write(b)
        for ten in file:
            duong = os.path.join(thu_muc, ten)
            os.replace(duong + ".moi", duong)
    except OSError:
        for ten, b in cu.items():
            with open(os.path.join(thu_muc, ten), "wb") as f:
                f.write(b)
        raise
