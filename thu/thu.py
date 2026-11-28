import sys, os, re, json, threading, socketserver, imaplib, tempfile, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from email.message import EmailMessage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["APPDATA"] = tempfile.mkdtemp()
import loc

def thu(frm, subj, body, html=False, extra=None):
    m = EmailMessage(); m["From"] = frm; m["Subject"] = subj; m["Date"] = "Sat, 28 Nov 2026 10:00:00 +0700"
    for k, v in (extra or {}).items(): m[k] = v
    m.set_content(body, subtype="html" if html else "plain")
    return m.as_bytes()

HOP = {
 1: (thu("VCB <info@vcb.example>", "Biến động số dư tài khoản", "Số dư thay đổi -100.000"), "", ""),
 2: (thu("VCB <promo@mail.vcb.example>", "Ưu đãi hoàn tiền 20% cho mọi giao dịch", "<style>a{}</style><p>Mở thẻ ngay https://x.example/a</p>", True, {"List-Unsubscribe": "<mailto:a@b>"}), "\\Seen", '"\\\\Important"'),
 3: (thu("Shop <sale@shop.example>", "SALE cuối tuần", "Giảm giá"), "\\Flagged", ""),
 4: (thu("Bạn <ban@friend.example>", "đi cà phê", "Mai rảnh không"), "", ""),
}
GUI = b"To: Ban <ban@friend.example>\r\nCc: x@y.example\r\n\r\n"
NHAT_KY = []

class IMAP(socketserver.StreamRequestHandler):
    def w(self, b): self.wfile.write(b + b"\r\n")
    def handle(self):
        self.w(b"* OK fake"); box = None
        for line in self.rfile:
            line = line.strip().decode(); NHAT_KY.append(line)
            tag, cmd, *rest = line.split(" ", 2); rest = rest[0] if rest else ""; cmd = cmd.upper()
            if cmd == "CAPABILITY": self.w(b"* CAPABILITY IMAP4rev1 MOVE X-GM-EXT-1")
            elif cmd == "LOGIN":
                if "saimk" in rest: self.w(f"{tag} NO bad".encode()); continue
            elif cmd == "LIST":
                self.w(b'* LIST (\\HasNoChildren) "/" "INBOX"')
                self.w(b'* LIST (\\HasNoChildren \\Sent) "/" "[Gmail]/Th&AbA- &AREA4w- g&Hu0-i"')
                self.w(b'* LIST (\\HasNoChildren \\Trash) "/" "[Gmail]/Th&APk-ng r&AOE-c"')
            elif cmd in ("SELECT", "EXAMINE"):
                box = rest; self.w(b"* 4 EXISTS"); self.w(b"* OK [UIDVALIDITY 77] ok")
            elif cmd == "UID":
                sub, args = rest.split(" ", 1); sub = sub.upper()
                if sub == "SEARCH":
                    self.w(b"* SEARCH " + (b"9" if "Th&AbA" in box else b"1 2 3 4"))
                elif sub == "FETCH":
                    ids = [int(x) for x in re.split("[,]", args.split()[0])]
                    for n, u in enumerate(ids, 1):
                        if u == 9:
                            self.wfile.write(f"* {n} FETCH (UID 9 BODY[HEADER.FIELDS (TO CC BCC)] {{{len(GUI)}}}\r\n".encode() + GUI + b")\r\n"); continue
                        raw, flags, labels = HOP[u]
                        if u % 2:   # thuộc tính đứng trước nội dung
                            self.wfile.write(f"* {n} FETCH (X-GM-LABELS ({labels}) UID {u} FLAGS ({flags}) BODY[]<0> {{{len(raw)}}}\r\n".encode() + raw + b")\r\n")
                        else:       # thuộc tính đứng sau nội dung
                            self.wfile.write(f"* {n} FETCH (BODY[]<0> {{{len(raw)}}}\r\n".encode() + raw + f" X-GM-LABELS ({labels}) UID {u} FLAGS ({flags}))\r\n".encode())
                elif sub == "MOVE": pass
                else: self.w(f"{tag} BAD no".encode()); continue
            elif cmd == "LOGOUT":
                self.w(b"* BYE"); self.w(f"{tag} OK".encode()); return
            self.w(f"{tag} OK done".encode())

class S(socketserver.ThreadingTCPServer): daemon_threads = True; allow_reuse_address = True
imap = S(("127.0.0.1", 0), IMAP); threading.Thread(target=imap.serve_forever, daemon=True).start()

YC = []
class Ai(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        j = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); YC.append(j)
        u = json.loads(j["messages"][1]["content"])
        loai = "ngan_hang_quang_cao" if "Ưu đãi" in u["tieu_de"] else "ca_nhan"
        b = json.dumps({"message": {"content": json.dumps({"loai": loai, "chac": True, "ly_do": "thử"})}}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(b)
ai = HTTPServer(("127.0.0.1", 0), Ai); threading.Thread(target=ai.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{ai.server_port}/api/chat"

def gm(mk="abcd efgh ijkl mnop"):
    return loc.Gmail("toi@gmail.com", mk, lambda: imaplib.IMAP4("127.0.0.1", imap.server_address[1], timeout=5))

def t(**k):
    d = dict(uid="1", tu="a@x.example", tu_ten="", tieu_de="chào", ngay="", gan_sao=False, quan_trong=False, huy_dang_ky=False, noi_dung="")
    d.update(k); return d

class Thu(unittest.TestCase):
    def test_tron_luong(self):
        ch = loc.cau_hinh_mac_dinh(); ch["ngan_hang"] = ["vcb.example"]
        with gm() as g:
            da_gui = g.nguoi_da_gui()
            v, ds = g.tai_hop_den(200)
        self.assertEqual(da_gui, {"ban@friend.example", "x@y.example"})
        self.assertEqual([d["uid"] for d in ds], ["4", "3", "2", "1"])
        d = {x["uid"]: x for x in ds}
        self.assertEqual(d["2"]["tieu_de"], "Ưu đãi hoàn tiền 20% cho mọi giao dịch")
        self.assertTrue(d["2"]["quan_trong"] and d["2"]["huy_dang_ky"] and d["3"]["gan_sao"])
        self.assertIn("Mở thẻ ngay [link]", d["2"]["noi_dung"]); self.assertNotIn("a{}", d["2"]["noi_dung"])
        YC.clear()
        loc.phan_loai(ds, ch, da_gui, lambda x: loc.goi_ai(x, "qwen3:14b", URL))
        self.assertEqual([x["uid"] for x in ds if x["xoa"]], ["2"])
        self.assertEqual(len(YC), 1)  # 1 (OTP/số dư), 3 (sao), 4 (đã gửi) giữ bằng luật
        self.assertEqual(YC[0]["format"], loc.MAU); self.assertFalse(YC[0]["think"])
        NHAT_KY.clear(); lo_xong = []
        with gm() as g:
            g.vao_thung_rac(v, ["2"], xong_lo=lo_xong.extend)
        lenh = " | ".join(NHAT_KY)
        self.assertEqual(lo_xong, ["2"])
        self.assertIn('UID MOVE 2 "[Gmail]/Th&APk-ng r&AOE-c"', lenh)
        self.assertNotRegex(lenh, r"EXPUNGE|STORE|DELETE")
        loc.ghi_nhat_ky([d["2"]])

    def test_chi_doc_khi_quet(self):
        NHAT_KY.clear()
        with gm() as g: g.tai_hop_den(10)
        lenh = " | ".join(NHAT_KY)
        self.assertIn("EXAMINE INBOX", lenh); self.assertNotIn(" SELECT ", lenh); self.assertIn("BODY.PEEK[]", lenh)

    def test_doi_uidvalidity_khong_chuyen(self):
        NHAT_KY.clear()
        with gm() as g, self.assertRaises(RuntimeError): g.vao_thung_rac("1", ["2"])
        self.assertNotIn("MOVE 2", " ".join(NHAT_KY))

    def test_sai_mat_khau(self):
        with self.assertRaisesRegex(RuntimeError, "ỨNG DỤNG"):
            with gm("saimk"): pass

    def test_luat(self):
        ch = loc.cau_hinh_mac_dinh(); ch["ngan_hang"] = ["bank.example"]
        nh = t(tu="a@e.bank.example")
        self.assertTrue(loc.quyet_dinh(nh, ch, "ngan_hang_quang_cao", True, "")[1])
        self.assertTrue(loc.quyet_dinh(nh, ch, "quang_cao", True, "")[1])
        for l in ("rac", "thong_bao", "ngan_hang_giao_dich", "khac"):
            self.assertFalse(loc.quyet_dinh(nh, ch, l, True, "")[1], l)
        self.assertFalse(loc.quyet_dinh(nh, ch, "ngan_hang_quang_cao", False, "")[1])
        self.assertFalse(loc.quyet_dinh(t(), ch, "khac", True, "")[1])
        ch["giu"]["ngan_hang_quang_cao"] = True
        self.assertFalse(loc.quyet_dinh(nh, ch, "ngan_hang_quang_cao", True, "")[1])
        self.assertFalse(loc.khop_ds("a@evilbank.example", ["bank.example"]))
        self.assertFalse(loc.khop_ds("a@bank.example.evil.test", ["bank.example"]))
        self.assertFalse(loc.khop_ds("a@x.com", ["com"]))
        self.assertTrue(loc.khop_ds("a@x.com", ["@x.com"]))
        ch = loc.cau_hinh_mac_dinh()
        for td in ("Mã OTP của bạn", "Mã xác minh Google", "Sao kê tháng 11", "Cảnh báo đăng nhập"):
            self.assertIsNotNone(loc.luat_truoc_ai(t(tieu_de=td), ch, set()), td)
        self.assertIsNone(loc.luat_truoc_ai(t(tieu_de="Ưu đãi cho mọi giao dịch"), ch, set()))

    def test_ai_loi_thi_giu(self):
        self.assertEqual(loc.doc_tra_loi("xin chào")[0], "khac")
        self.assertEqual(loc.doc_tra_loi('{"loai":"xoa_het","chac":true}')[0], "khac")
        self.assertFalse(loc.doc_tra_loi('{"loai":"rac","chac":"false"}')[1])
        def hong(x): raise ConnectionError("tắt")
        ds = [t(), t()]
        loc.phan_loai(ds, loc.cau_hinh_mac_dinh(), set(), hong)
        self.assertFalse(any(x["xoa"] for x in ds))
        with self.assertRaises(ConnectionError):
            loc.phan_loai([t(), t(), t()], loc.cau_hinh_mac_dinh(), set(), hong)
        with self.assertRaises(ConnectionError):
            loc.goi_ai(t(), "x", "http://127.0.0.1:1/api/chat")

    def test_cau_hinh_va_csv(self):
        ch = loc.nap_cau_hinh(); ch["ngan_hang"] = ["a.example"]; loc.luu_cau_hinh(ch)
        self.assertEqual(loc.nap_cau_hinh()["ngan_hang"], ["a.example"])
        self.assertEqual(loc.o_an_toan("=HYPERLINK(1)"), "'=HYPERLINK(1)")
        with open(os.path.join(loc.thu_muc_du_lieu(), "cau_hinh.json"), "w") as f:
            f.write("{hong")
        with self.assertRaises(ValueError): loc.nap_cau_hinh()
        os.remove(os.path.join(loc.thu_muc_du_lieu(), "cau_hinh.json"))

unittest.main(argv=["x"])
