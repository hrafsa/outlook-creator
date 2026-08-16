"""
Porting px-native cipher & sensor synthesizer from Rust to Python.
Implements PerimeterX (HUMAN Security) sensor encryption (vP cipher stack).
"""

import math
import uuid
import time
import json
import base64
import urllib.parse
from typing import List, Dict, Any

# Konstanta XOR keys standar PerimeterX
IS = 50
VJ = 10

ALPHABET = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

def jw(buf: bytes, key: int) -> bytes:
    """Single-byte XOR stream cipher."""
    return bytes([b ^ key for b in buf])

def h_p(data: bytes) -> str:
    """Standard base64 encoding matching JS/Rust reference."""
    if not data:
        return ""
    return base64.b64encode(data).decode("ascii")

def v_l(pf: bytes) -> bytes:
    """Secret-feed builder: jw(h_p(pf), VJ=10)."""
    if not pf:
        return b""
    b64_pf = h_p(pf).encode("ascii")
    return jw(b64_pf, VJ)

def v_m(t: int, n: int, e: int, r: int, g: int) -> int:
    """Linear remap from [n, e] to [r, g] with Math.floor."""
    denom = float(e - n)
    numer = float(t - n)
    scale = float(g - r)
    bias = float(r)
    return int(math.floor(numer / denom * scale + bias))

def max_product(a_f: bytes, target_len: int) -> int:
    a_h = -1
    f_len = len(a_f)
    for a_i in range(target_len):
        a_j = int(math.floor((float(a_i) / float(f_len)) + 1.0))
        a_k = a_i % f_len if a_i >= f_len else a_i
        a_l = int(a_f[a_k]) * int(a_f[a_j])
        if a_l > a_h:
            a_h = a_l
    return a_h

def v_n(target_len: int, len_bound: int, secret: bytes) -> List[int]:
    """Offsets PRNG for salt character interleaving."""
    a_f = jw(h_p(secret).encode("ascii"), VJ)
    if not a_f:
        return []
    
    a_h = max_product(a_f, target_len)
    a_g = []
    f_len = len(a_f)
    
    for a_m in range(target_len):
        a_n = (a_m // f_len) + 1
        a_o = a_m % f_len
        a_p = int(a_f[a_o]) * int(a_f[a_n])
        if a_p >= len_bound:
            a_p = v_m(a_p, 0, a_h, 0, len_bound - 1)
        while a_p in a_g:
            a_p += 1
        a_g.append(a_p)
        
    a_g.sort()
    return a_g

def js_substring(buf: bytes, start: int, end: int, length: int) -> bytes:
    """Matches String.prototype.substring(start, end) semantics in JS."""
    s = max(0, min(start, length))
    e = max(0, min(end, length))
    if s > e:
        s, e = e, s
    return buf[s:e]

def v_q(salt: bytes, payload: bytes, offsets: List[int]) -> bytes:
    """Interleave salt characters into payload at byte positions produced by v_n."""
    if len(offsets) < len(salt):
        raise ValueError(f"v_q: need {len(salt)} offsets for salt, got {len(offsets)}")
    
    bd = bytearray()
    be = 0
    plen = len(payload)
    
    for bg, salt_byte in enumerate(salt):
        cut = offsets[bg] - bg - 1
        bd.extend(js_substring(payload, be, cut, plen))
        bd.append(salt_byte)
        be = cut
        
    bd.extend(js_substring(payload, be, plen, plen))
    return bytes(bd)

def encrypt_sensor(events_json: bytes, pf: bytes, cu: bytes) -> bytes:
    """Top-level sensor encryptor (vP)."""
    secret_feed = v_l(pf)
    encrypted = h_p(jw(events_json, IS)).encode("ascii")
    offsets = v_n(len(secret_feed), len(encrypted), cu)
    return v_q(secret_feed, encrypted, offsets)

def build_synthetic_events(now_ms: int = None) -> List[Dict[str, Any]]:
    """Membangun batch event sensor sintetis PerimeterX / Human Security."""
    if not now_ms:
        now_ms = int(time.time() * 1000)
        
    events = [
        {"t": "PX11685", "d": {"PX11686": now_ms - 3200, "PX11687": "https://signup.live.com/"}},
        {"t": "PX11688", "d": {"PX11689": 1920, "PX11690": 1080, "PX11691": 24, "PX11692": 1}},
        {"t": "PX11693", "d": {"PX11694": "Win32", "PX11695": "en-US", "PX11696": "Google Inc. (NVIDIA)"}},
        {"t": "PX11697", "d": {"PX11698": 8, "PX11699": 8, "PX11700": 1}},
        {"t": "PX11701", "d": {"PX11702": now_ms - 2100, "PX11703": 450, "PX11704": 320, "PX11705": "mousemove"}},
        {"t": "PX11701", "d": {"PX11702": now_ms - 1500, "PX11703": 480, "PX11704": 350, "PX11705": "mousemove"}},
        {"t": "PX11701", "d": {"PX11702": now_ms - 800, "PX11703": 520, "PX11704": 410, "PX11705": "click"}}
    ]
    return events

class PerimeterXNativeSolver:
    """Kelas solver PerimeterX murni dalam Python."""
    
    def __init__(self, app_id: str = "PXzC5j78di", collector_url: str = "https://collector-pxzc5j78di.hsprotect.net/api/v2/msft"):
        self.app_id = app_id
        self.collector_url = collector_url

    def generate_sensor_payload(self, url: str = "https://signup.live.com/", cu: str = None) -> str:
        """Menghasilkan payload sensor terenkripsi (vP)."""
        if not cu:
            cu = str(uuid.uuid1())
            
        events = build_synthetic_events()
        events_json = json.dumps(events, separators=(',', ':')).encode('utf-8')
        pf = url.encode('utf-8')
        
        encrypted_bytes = encrypt_sensor(events_json, pf, cu.encode('utf-8'))
        return encrypted_bytes.decode('latin1', errors='ignore')

    def solve_for_microsoft(self, session, uaid: str) -> bool:
        """Mengirim payload sensor ke collector PerimeterX / Human Security."""
        now_uuid = str(uuid.uuid1())
        visitor_id = str(uuid.uuid1())
        session_id = str(uuid.uuid1())
        
        payload = self.generate_sensor_payload(url="https://signup.live.com/")
        
        form_data = {
            "payload": payload,
            "appId": self.app_id,
            "tag": "YjIYfyxJHRR9",
            "uuid": now_uuid,
            "ft": "369",
            "seq": "0",
            "en": "NTA",
            "pc": "9588108821778729",
            "p1": uaid,
            "vid": visitor_id,
            "sid": session_id,
            "rsc": "1"
        }
        
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Origin": "https://iframe.hsprotect.net",
            "Referer": "https://iframe.hsprotect.net/"
        }
        
        try:
            resp = session.post(self.collector_url, data=form_data, headers=headers)
            return resp.status_code == 200
        except Exception:
            return False
