"""Lọc Email – giao diện. Chạy: py app.py (hoặc bấm đúp chay.bat)."""

import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import cap_nhat
import loc


def tach_danh_sach(s):
    return list(dict.fromkeys(x.strip().lower() for x in s.replace(",", "\n").replace(";", "\n").split() if x.strip()))


class App:
    def __init__(self, goc):
        self.goc = goc
        goc.title(f"Lọc Email {loc.PHIEN_BAN} – Gmail + AI local")
        goc.geometry("1180x760")
        goc.minsize(900, 600)
        try:
            self.ch = loc.nap_cau_hinh()
        except (OSError, ValueError) as e:
            messagebox.showerror("Lọc Email", f"File cài đặt bị hỏng:\n{e}\n\nSửa hoặc đổi tên file cau_hinh.json "
                                 f"trong {loc.thu_muc_du_lieu()} rồi mở lại.")
            raise SystemExit(1)
        self.q = queue.Queue()
        self.dung = threading.Event()
        self.ban = False
        self.thu = []
        self.dong_bat_dau = ""
        self.da_keo = False
        self.hieu_luc = ""
        self.tai_khoan_quet = ""

        ttk.Style().configure("Treeview", rowheight=28)
        day = ttk.Frame(goc)
        day.pack(side="bottom", fill="x", padx=10, pady=(0, 6))
        self.nut_cap_nhat = ttk.Button(day, text="Cập nhật", command=self.kiem_tra_cap_nhat)
        self.nut_cap_nhat.pack(side="right")
        ttk.Button(day, text="Cập nhật từ file zip...", command=self.cap_nhat_tu_file).pack(side="right", padx=6)
        ttk.Label(day, text=f"Phiên bản {loc.PHIEN_BAN}").pack(side="right", padx=6)
        self.trang_thai = tk.StringVar(value="Sẵn sàng.")
        ttk.Label(day, textvariable=self.trang_thai, anchor="w").pack(side="left", fill="x", expand=True)

        so = ttk.Notebook(goc)
        so.pack(fill="both", expand=True, padx=8, pady=8)
        self.so = so
        self._trang_tai_khoan(so)
        self._trang_thu_can_giu(so)
        self._trang_quet(so)
        goc.protocol("WM_DELETE_WINDOW", self.dong)
        goc.after(100, self._nhan)

    # ----- các trang -----
    def _trang_tai_khoan(self, so):
        f = ttk.Frame(so, padding=16)
        so.add(f, text="1. Tài khoản")
        self.v_email = tk.StringVar(value=self.ch["email"])
        mk = loc.giai_ma(self.ch["mat_khau_ma_hoa"])
        self.v_mk = tk.StringVar(value=mk)
        self.v_nho = tk.BooleanVar(value=bool(mk))
        self.v_mo_hinh = tk.StringVar(value=self.ch["mo_hinh"])
        for hang, (nhan, bien, an) in enumerate([("Địa chỉ Gmail", self.v_email, ""),
                                                  ("Mật khẩu ứng dụng (16 chữ)", self.v_mk, "•"),
                                                  ("Mô hình AI trong Ollama", self.v_mo_hinh, "")]):
            ttk.Label(f, text=nhan).grid(row=hang, column=0, sticky="w", pady=5)
            ttk.Entry(f, textvariable=bien, width=44, show=an).grid(row=hang, column=1, sticky="w", padx=8)
        ttk.Checkbutton(f, text="Nhớ mật khẩu trên máy này (mã hóa bằng Windows)",
                        variable=self.v_nho).grid(row=3, column=1, sticky="w", padx=8, pady=5)
        ttk.Label(f, justify="left", wraplength=800, text=(
            "Mật khẩu ứng dụng KHÔNG phải mật khẩu Gmail. Cách tạo: bật Xác minh 2 bước cho tài khoản Google, "
            "mở myaccount.google.com/apppasswords, đặt tên (vd: Loc Email), bấm Tạo, chép 16 chữ vào ô trên.\n"
            "Không muốn dùng nữa thì vào trang đó xóa mật khẩu ứng dụng. Không gửi mật khẩu này cho ai."
        )).grid(row=4, column=0, columnspan=2, sticky="w", pady=12)
        self.nut_thu_dn = ttk.Button(f, text="Lưu và thử đăng nhập", command=self.thu_dang_nhap)
        self.nut_thu_dn.grid(row=5, column=1, sticky="w", padx=8)

    def _trang_thu_can_giu(self, so):
        f = ttk.Frame(so, padding=16)
        so.add(f, text="2. Thư cần giữ")
        f.columnconfigure(0, weight=1)
        f.columnconfigure(1, weight=1)
        f.rowconfigure(1, weight=1)
        trai = ttk.LabelFrame(f, text="Đánh dấu = GIỮ. Bỏ đánh dấu = đề nghị xóa", padding=10)
        trai.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.v_giu = {}
        for ma, ten, _, _ in loc.LOAI:
            if ma == "khac":
                continue
            self.v_giu[ma] = tk.BooleanVar(value=self.ch["giu"][ma])
            ttk.Checkbutton(trai, text=ten, variable=self.v_giu[ma]).pack(anchor="w", pady=2)
        ttk.Label(trai, text="Thư AI không chắc thì luôn được giữ.").pack(anchor="w", pady=(6, 0))
        phai = ttk.LabelFrame(f, text="Luôn giữ thêm", padding=10)
        phai.grid(row=0, column=1, sticky="nsew")
        self.v_da_gui = tk.BooleanVar(value=self.ch["giu_da_gui"])
        self.v_qt = tk.BooleanVar(value=self.ch["giu_quan_trong"])
        ttk.Checkbutton(phai, text="Thư từ người bạn từng gửi mail", variable=self.v_da_gui).pack(anchor="w", pady=2)
        ttk.Checkbutton(phai, text="Thư Gmail đánh dấu Quan trọng", variable=self.v_qt).pack(anchor="w", pady=2)
        ttk.Label(phai, text="Thư gắn sao luôn được giữ.").pack(anchor="w", pady=(6, 0))

        self.o_ds = {}
        for cot, (khoa, tieu_de, chu) in enumerate([
            ("ngan_hang", "Ngân hàng của tôi",
             "Mỗi dòng một tên miền hoặc địa chỉ. Với người gửi này, app CHỈ đề nghị xóa thư mà AI chắc là quảng cáo."),
            ("luon_giu", "Luôn giữ tất cả",
             "Mỗi dòng một tên miền hoặc địa chỉ. Mọi thư từ đây đều được giữ, kể cả quảng cáo.")]):
            k = ttk.LabelFrame(f, text=tieu_de, padding=10)
            k.grid(row=1, column=cot, sticky="nsew", pady=(10, 0), padx=(0, 8) if cot == 0 else 0)
            ttk.Label(k, text=chu, wraplength=480, justify="left").pack(anchor="w")
            o = tk.Text(k, height=7, width=30, undo=True)
            o.pack(fill="both", expand=True, pady=(6, 0))
            o.insert("1.0", "\n".join(self.ch[khoa]))
            self.o_ds[khoa] = o
        ttk.Button(f, text="Lưu lựa chọn", command=self.luu_co_bao).grid(row=2, column=0, sticky="w", pady=(10, 0))

    def _trang_quet(self, so):
        f = ttk.Frame(so, padding=10)
        so.add(f, text="3. Quét và xóa")
        h = ttk.Frame(f)
        h.pack(fill="x")
        ttk.Label(h, text="Số thư mới nhất cần quét:").pack(side="left")
        self.v_so = tk.StringVar(value=str(self.ch["so_thu"]))
        ttk.Spinbox(h, from_=10, to=2000, increment=50, textvariable=self.v_so, width=7).pack(side="left", padx=6)
        self.nut_quet = ttk.Button(h, text="Quét Hộp thư đến", command=self.quet)
        self.nut_quet.pack(side="left", padx=6)
        self.nut_dung = ttk.Button(h, text="Dừng", command=self.dung.set, state="disabled")
        self.nut_dung.pack(side="left")
        self.v_chi_xoa = tk.BooleanVar(value=False)
        ttk.Checkbutton(h, text="Chỉ hiện thư đang chọn xóa", variable=self.v_chi_xoa,
                        command=self.ve_bang).pack(side="left", padx=16)

        d = ttk.Frame(f)
        d.pack(side="bottom", fill="x", pady=(6, 0))
        hang_tick = ttk.Frame(f)
        hang_tick.pack(side="bottom", fill="x", pady=(8, 0))
        self.o_xem = tk.Text(f, height=6, wrap="word", state="disabled")
        self.o_xem.pack(side="bottom", fill="x")
        for chu, lenh in (("☑ Tick tất cả", self.tick_het), ("☐ Bỏ tick tất cả", self.bo_chon_het),
                          ("Tick thư đang bôi chọn", lambda: self.tick_boi_chon(True)),
                          ("Bỏ tick thư đang bôi chọn", lambda: self.tick_boi_chon(False))):
            ttk.Button(hang_tick, text=chu, command=lenh).pack(side="left", padx=(0, 6))
        ttk.Label(hang_tick, text="Bôi nhiều thư: giữ Ctrl hoặc Shift, hoặc kéo chuột.").pack(side="left", padx=6)
        ttk.Button(d, text="Giữ người gửi này", command=lambda: self.them_nguoi_gui("luon_giu")).pack(side="left")
        ttk.Button(d, text="Đây là ngân hàng của tôi",
                   command=lambda: self.them_nguoi_gui("ngan_hang")).pack(side="left", padx=6)
        self.nut_xoa = ttk.Button(d, text="Chuyển vào Thùng rác", command=self.xoa, state="disabled")
        self.nut_xoa.pack(side="right")

        khung = ttk.Frame(f)
        khung.pack(fill="both", expand=True, pady=8)
        cot = [("chon", "Xóa?", 55), ("tu", "Người gửi", 230), ("td", "Tiêu đề", 380),
               ("loai", "Loại", 220), ("ly_do", "Lý do", 240)]
        self.bang = ttk.Treeview(khung, columns=[c[0] for c in cot], show="headings", selectmode="extended")
        for ma, ten, rong in cot:
            self.bang.heading(ma, text=ten, command=self.doi_tat_ca if ma == "chon" else "")
            self.bang.column(ma, width=rong, minwidth=40, stretch=ma != "chon",
                             anchor="center" if ma == "chon" else "w")
        cuon = ttk.Scrollbar(khung, command=self.bang.yview)
        self.bang.configure(yscrollcommand=cuon.set)
        cuon.pack(side="right", fill="y")
        self.bang.pack(fill="both", expand=True)
        self.bang.bind("<ButtonPress-1>", self.nhan_chuot)
        self.bang.bind("<B1-Motion>", self.keo_chuot)
        self.bang.bind("<ButtonRelease-1>", self.bam_o)
        self.bang.bind("<space>", self.phim_cach)
        self.bang.bind("<Control-a>", self.boi_het)
        self.bang.bind("<<TreeviewSelect>>", self.xem_thu)

    # ----- việc chung -----
    def lay_cai_dat(self):
        ch = self.ch
        ch["email"] = self.v_email.get().strip()
        ch["mo_hinh"] = self.v_mo_hinh.get().strip() or "qwen3:14b"
        try:
            ch["so_thu"] = max(1, min(2000, int(self.v_so.get())))
        except ValueError:
            ch["so_thu"] = 200
        ch["giu"] = {**ch["giu"], **{m: v.get() for m, v in self.v_giu.items()}}
        ch["giu_da_gui"] = self.v_da_gui.get()
        ch["giu_quan_trong"] = self.v_qt.get()
        for khoa, o in self.o_ds.items():
            ch[khoa] = tach_danh_sach(o.get("1.0", "end"))

    def luu(self):
        self.lay_cai_dat()
        try:
            self.ch["mat_khau_ma_hoa"] = loc.ma_hoa("".join(self.v_mk.get().split())) if self.v_nho.get() else ""
            loc.luu_cau_hinh(self.ch)
            return True
        except OSError as e:
            messagebox.showerror("Lọc Email", f"Không lưu được cài đặt: {e}")
            return False

    def luu_co_bao(self):
        if self.luu():
            self.trang_thai.set("Đã lưu. Thay đổi áp dụng cho lần quét sau.")

    def _khoa_nut(self, ban):
        self.ban = ban
        for n in (self.nut_quet, self.nut_thu_dn, self.nut_cap_nhat):
            n.configure(state="disabled" if ban else "normal")
        self.nut_dung.configure(state="normal" if ban else "disabled")
        self.cap_nhat_nut_xoa()

    def chay_nen(self, viec, xong):
        if self.ban:
            return
        self.dung.clear()
        self._khoa_nut(True)

        def lam():
            try:
                kq = viec()
                self.q.put(("xong", lambda: xong(kq)))
            except loc.DaDung:
                self.q.put(("xong", lambda: self.trang_thai.set("Đã dừng.")))
            except Exception as e:  # lỗi mạng / Gmail / Ollama: hiện cho người dùng
                loi = str(e) or type(e).__name__
                self.q.put(("xong", lambda: self.bao_loi(loi)))

        threading.Thread(target=lam, daemon=True).start()

    def bao(self, chu):
        self.q.put(("chu", chu))

    def _nhan(self):
        try:
            while True:
                loai, gia_tri = self.q.get_nowait()
                if loai == "chu":
                    self.trang_thai.set(gia_tri)
                elif loai == "goi":
                    gia_tri()
                else:
                    self._khoa_nut(False)
                    gia_tri()
        except queue.Empty:
            pass
        self.goc.after(100, self._nhan)

    def bao_loi(self, loi):
        self.trang_thai.set("Có lỗi.")
        messagebox.showerror("Lọc Email", loi)

    def tai_khoan(self):
        e, mk = self.v_email.get().strip(), self.v_mk.get().strip()
        if not e or not mk:
            self.so.select(0)
            messagebox.showinfo("Lọc Email", "Nhập địa chỉ Gmail và mật khẩu ứng dụng ở trang 1. Tài khoản.")
            return None
        return e, mk

    def thu_dang_nhap(self):
        tk_ = self.tai_khoan()
        if not tk_ or not self.luu():
            return

        def viec():
            self.bao("Đang đăng nhập Gmail...")
            with loc.Gmail(*tk_):
                pass

        def xong(_):
            self.trang_thai.set("Đăng nhập được.")
            messagebox.showinfo("Lọc Email", "Đăng nhập Gmail thành công.")

        self.chay_nen(viec, xong)

    # ----- quét -----
    def quet(self):
        tk_ = self.tai_khoan()
        if not tk_ or not self.luu():
            return
        ch = dict(self.ch)
        self.thu = []
        self.ve_bang()
        self.so.select(2)

        def viec():
            self.bao("Đang đăng nhập Gmail...")
            with loc.Gmail(*tk_) as g:
                da_gui = set()
                if ch["giu_da_gui"]:
                    self.bao("Đang xem bạn từng gửi thư cho ai...")
                    da_gui = g.nguoi_da_gui()
                hieu_luc, ds = g.tai_hop_den(ch["so_thu"], self.bao, self.dung.is_set)
            # đã ngắt Gmail: AI đọc lâu cũng không bị rớt kết nối
            loc.phan_loai(ds, ch, da_gui, lambda t: loc.goi_ai(t, ch["mo_hinh"]), self.bao, self.dung.is_set)
            return tk_[0], hieu_luc, ds

        def xong(kq):
            self.tai_khoan_quet, self.hieu_luc, self.thu = kq
            self.thu.sort(key=lambda t: not t["xoa"])
            self.ve_bang()
            n = sum(t["xoa"] for t in self.thu)
            self.trang_thai.set(f"Đã quét {len(self.thu)} thư, đề nghị xóa {n}. Chưa xóa gì – hãy xem lại.")

        self.chay_nen(viec, xong)

    def ve_bang(self):
        self.bang.delete(*self.bang.get_children())
        for i, t in enumerate(self.thu):
            if self.v_chi_xoa.get() and not t["xoa"]:
                continue
            self.bang.insert("", "end", iid=str(i), values=self.dong_bang(t))
        self.xem_thu()
        self.cap_nhat_nut_xoa()

    def dong_bang(self, t):
        nguoi = f'{t["tu_ten"]} <{t["tu"]}>' if t["tu_ten"] else t["tu"]
        return ("☑" if t["xoa"] else "☐", nguoi, t["tieu_de"], loc.TEN_LOAI.get(t["loai"], "—"), t["ly_do"])

    def cap_nhat_nut_xoa(self):
        n = sum(t["xoa"] for t in self.thu)
        self.nut_xoa.configure(text=f"Chuyển {n} thư vào Thùng rác" if n else "Chuyển vào Thùng rác",
                               state="normal" if n and not self.ban else "disabled")

    def nhan_chuot(self, e):
        self.dong_bat_dau = self.bang.identify_row(e.y)
        self.da_keo = False

    def keo_chuot(self, e):
        """Giữ chuột kéo lên / xuống để bôi một dãy thư."""
        dau, cuoi = self.dong_bat_dau, self.bang.identify_row(e.y)
        if not dau or not cuoi or (cuoi == dau and not self.da_keo):
            return
        self.da_keo = True
        ds = list(self.bang.get_children())
        i, j = sorted((ds.index(dau), ds.index(cuoi)))
        self.bang.selection_set(ds[i:j + 1])
        self.bang.see(cuoi)

    def bam_o(self, e):
        # kéo chuột hoặc giữ Shift (0x1) / Ctrl (0x4) là đang bôi chọn, không đổi dấu tick
        if self.da_keo or e.state & 0x5:
            return
        if self.bang.identify_region(e.x, e.y) == "cell" and self.bang.identify_column(e.x) == "#1":
            dong = self.bang.identify_row(e.y)
            if dong and dong == self.dong_bat_dau:
                self.doi_chon(dong)

    def doi_chon(self, iid):
        if not iid or self.ban:
            return
        self.dat_tick([iid], not self.thu[int(iid)]["xoa"])

    def dat_tick(self, ds_iid, gia_tri):
        if self.ban:
            return
        for iid in ds_iid:
            t = self.thu[int(iid)]
            t["xoa"] = gia_tri
            self.bang.item(iid, values=self.dong_bang(t))
        self.cap_nhat_nut_xoa()

    def tick_boi_chon(self, gia_tri):
        chon = self.bang.selection()
        if not chon:
            self.trang_thai.set("Chưa bôi chọn thư nào.")
            return
        self.dat_tick(chon, gia_tri)

    def phim_cach(self, _e=None):
        chon = self.bang.selection()
        if chon:  # còn thư chưa tick thì tick hết, ngược lại bỏ tick hết
            self.dat_tick(chon, not all(self.thu[int(i)]["xoa"] for i in chon))
        return "break"

    def boi_het(self, _e=None):
        self.bang.selection_set(self.bang.get_children())
        return "break"

    def tick_het(self):
        """Tick mọi thư đang hiện. Có thư app đề nghị giữ thì hỏi lại."""
        if self.ban:
            return
        hien = list(self.bang.get_children())
        nen_giu = sum(1 for i in hien if not self.thu[int(i)]["de_nghi"])
        if nen_giu and not messagebox.askyesno(
                "Tick tất cả", f"Trong {len(hien)} thư có {nen_giu} thư app đề nghị GIỮ (gắn sao, ngân hàng, "
                "mã OTP, thư AI chưa chắc...).\n\nVẫn tick TẤT CẢ?", default="no"):
            return
        self.dat_tick(hien, True)

    def doi_tat_ca(self):
        """Bấm tiêu đề cột “Xóa?”."""
        hien = self.bang.get_children()
        if hien and all(self.thu[int(i)]["xoa"] for i in hien):
            self.bo_chon_het()
        else:
            self.tick_het()

    def bo_chon_het(self):
        if not self.ban:
            for t in self.thu:
                t["xoa"] = False
            self.ve_bang()

    def xem_thu(self, _e=None):
        chon = self.bang.selection()
        chu = "Bấm một thư để xem. Bấm ô ở cột “Xóa?” để chọn hoặc bỏ chọn."
        if chon:
            t = self.thu[int(chon[0])]
            dau = f"(Đang bôi chọn {len(chon)} thư – đang xem thư đầu tiên)\n" if len(chon) > 1 else ""
            chu = dau + f'{t["tu_ten"]} <{t["tu"]}>   {t["ngay"]}\n{t["tieu_de"]}\nLý do: {t["ly_do"]}\n\n{t["noi_dung"]}'
        self.o_xem.configure(state="normal")
        self.o_xem.delete("1.0", "end")
        self.o_xem.insert("1.0", chu)
        self.o_xem.configure(state="disabled")

    def them_nguoi_gui(self, khoa):
        chon = self.bang.selection()
        if self.ban or not chon:
            self.trang_thai.set("Hãy bấm chọn thư trong bảng trước.")
            return
        moi = list(dict.fromkeys(self.thu[int(i)]["tu"] for i in chon if "@" in self.thu[int(i)]["tu"]))
        if not moi:
            self.trang_thai.set("Không có địa chỉ người gửi rõ ràng.")
            return
        if len(moi) > 1 and not messagebox.askyesno("Lọc Email", f"Thêm {len(moi)} người gửi vào danh sách?\n\n"
                                                    + "\n".join(moi[:15]) + ("\n..." if len(moi) > 15 else "")):
            return
        o = self.o_ds[khoa]
        ds = list(dict.fromkeys(tach_danh_sach(o.get("1.0", "end")) + moi))
        o.delete("1.0", "end")
        o.insert("1.0", "\n".join(ds))
        if not self.luu():
            return
        # giữ ngay các thư của những người gửi này trong danh sách đang xem
        for t in self.thu:
            if t["tu"] in moi and (khoa == "luon_giu" or t["loai"] != "ngan_hang_quang_cao"):
                t["xoa"] = t["de_nghi"] = False
        self.ve_bang()
        self.trang_thai.set(f"Đã thêm {len(moi)} người gửi vào danh sách và lưu.")

    # ----- xóa -----
    def xoa(self):
        tk_ = self.tai_khoan()
        chon = [t for t in self.thu if t["xoa"]]
        if not tk_ or not chon or self.ban:
            return
        if tk_[0] != self.tai_khoan_quet:
            messagebox.showwarning("Lọc Email", "Bạn đã đổi tài khoản. Hãy quét lại.")
            return
        nen_giu = sum(1 for t in chon if not t["de_nghi"])
        canh_bao = f"CHÚ Ý: có {nen_giu} thư app đề nghị GIỮ mà bạn đã tick thêm.\n\n" if nen_giu else ""
        if not messagebox.askyesno("Xác nhận", f"Chuyển {len(chon)} thư đang đánh dấu vào Thùng rác của Gmail?\n\n" + canh_bao +
                                   "Gồm cả thư đang bị ẩn bởi bộ lọc (nếu có). Gmail tự xóa hẳn thư trong "
                                   "Thùng rác sau khoảng 30 ngày.", default="no"):
            return
        theo_uid = {t["uid"]: t for t in chon}
        hieu_luc = self.hieu_luc
        da_chuyen = set()

        def xong_lo(lo):
            da_chuyen.update(lo)
            try:
                loc.ghi_nhat_ky([theo_uid[u] for u in lo])
            except OSError:  # file nhật ký đang mở trong Excel
                self.bao("Không ghi được nhật ký (đang mở file?) – vẫn tiếp tục.")

        def bo_khoi_bang():
            self.thu = [t for t in self.thu if t["uid"] not in da_chuyen]
            self.ve_bang()

        def viec():
            try:
                with loc.Gmail(*tk_) as g:
                    g.vao_thung_rac(hieu_luc, list(theo_uid), self.bao, xong_lo)
            except Exception as e:
                self.q.put(("goi", bo_khoi_bang))
                raise RuntimeError(f"{e}\n\nĐã chuyển được {len(da_chuyen)} thư trước khi lỗi.") from None

        def xong(_):
            bo_khoi_bang()
            self.trang_thai.set(f"Đã chuyển {len(da_chuyen)} thư vào Thùng rác. Nhật ký: "
                                + os.path.join(loc.thu_muc_du_lieu(), "nhat_ky_xoa.csv"))

        self.chay_nen(viec, xong)
        self.nut_dung.configure(state="disabled")  # đang chuyển thì không dừng giữa chừng

    # ----- cập nhật -----
    def kiem_tra_cap_nhat(self):
        def viec():
            self.bao("Đang kiểm tra bản mới...")
            try:
                ban, link = cap_nhat.hoi_ban_moi()
            except cap_nhat.ChuaCoNoiPhatHanh:
                return None
            return ban, link

        def xong(kq):
            if kq is None:
                self.trang_thai.set("Chưa có nơi phát hành trên mạng.")
                messagebox.showinfo("Cập nhật", "Chưa có bản phát hành trên GitHub.\n\nKhi có file LocEmail.zip mới, "
                                    "bấm “Cập nhật từ file zip...”.")
                return
            ban, link = kq
            if cap_nhat.so_phien_ban(ban) <= cap_nhat.so_phien_ban(loc.PHIEN_BAN):
                self.trang_thai.set("Bạn đang dùng bản mới nhất.")
                messagebox.showinfo("Cập nhật", f"Bạn đang dùng bản mới nhất ({loc.PHIEN_BAN}).")
                return
            if messagebox.askyesno("Cập nhật", f"Có bản mới {ban}. Cập nhật ngay?"):
                self.chay_nen(lambda: cap_nhat.doc_goi(cap_nhat._tai(link)), self.cai_goi)

        self.chay_nen(viec, xong)

    def cap_nhat_tu_file(self):
        if self.ban:
            return
        duong = filedialog.askopenfilename(title="Chọn file LocEmail.zip mới", filetypes=[("File zip", "*.zip")])
        if not duong:
            return
        try:
            if os.path.getsize(duong) > cap_nhat.TOI_DA:
                raise ValueError("file lớn bất thường")
            with open(duong, "rb") as f:
                goi = cap_nhat.doc_goi(f.read())
        except (OSError, ValueError) as e:
            self.bao_loi(f"Không cập nhật được: {e}")
            return
        if messagebox.askyesno("Cập nhật", f"Cài bản {goi[0]} (đang dùng {loc.PHIEN_BAN})?\n\n"
                               "File zip chứa chương trình sẽ chạy trên máy: chỉ chọn file bạn tin tưởng.", default="no"):
            self.cai_goi(goi)

    def cai_goi(self, goi):
        ban, file = goi
        try:
            cap_nhat.cai(file, os.path.dirname(os.path.abspath(__file__)))
        except OSError as e:
            self.bao_loi(f"Không ghi được bản mới (giữ bản cũ): {e}")
            return
        messagebox.showinfo("Cập nhật", f"Đã cập nhật lên bản {ban}.\n\nApp sẽ đóng. Bấm đúp chay.bat để mở lại.")
        self.dong()

    def dong(self):
        self.dung.set()
        self.goc.destroy()


def main():
    goc = tk.Tk()
    App(goc)
    goc.mainloop()


if __name__ == "__main__":
    main()
