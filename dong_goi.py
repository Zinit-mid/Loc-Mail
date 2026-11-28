"""Tạo LocEmail.zip để phát hành."""
import zipfile

from cap_nhat import DUOC_PHEP

with zipfile.ZipFile("LocEmail.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for ten in DUOC_PHEP:
        z.write(ten, "LocEmail/" + ten)
