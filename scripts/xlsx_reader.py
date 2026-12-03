"""Pembaca .xlsx minimal berbasis stdlib (tanpa pandas/openpyxl).

Membaca nilai cache sel (termasuk hasil rumus) dari setiap sheet dan
mengembalikannya sebagai list[dict] dengan header dari baris pertama.
"""
import datetime as dt
import re
import zipfile
import xml.etree.ElementTree as ET

_M = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_NS = {"m": _M, "r": _R}
_EPOCH = dt.date(1899, 12, 30)


def _col_index(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + ord(ch) - 64
    return n - 1


def _text(el):
    return "".join(t.text or "" for t in el.iter("{%s}t" % _M))


def read_workbook(path):
    """Kembalikan {nama_sheet: [ {header: nilai_str}, ... ]}. Sel kosong = ''."""
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        shared = [_text(si) for si in root.findall("m:si", _NS)]

    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    targets = {r.get("Id"): r.get("Target") for r in rels}

    sheets = {}
    for s in wb.find("m:sheets", _NS):
        target = targets[s.get("{%s}id" % _R)].lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        root = ET.fromstring(z.read(target))
        rows = []
        for r in root.iter("{%s}row" % _M):
            row = {}
            for c in r.findall("m:c", _NS):
                v = c.find("m:v", _NS)
                typ = c.get("t")
                if typ == "s" and v is not None:
                    val = shared[int(v.text)]
                elif typ == "inlineStr":
                    val = _text(c)
                else:
                    val = v.text if v is not None and v.text is not None else ""
                row[_col_index(c.get("r"))] = val
            if row:
                rows.append([row.get(i, "") for i in range(max(row) + 1)])
        if not rows:
            sheets[s.get("name")] = []
            continue
        header = [h.strip() for h in rows[0]]
        data = []
        for raw in rows[1:]:
            raw = raw + [""] * (len(header) - len(raw))
            rec = {h: raw[i] for i, h in enumerate(header) if h}
            if any(str(x).strip() for x in rec.values()):
                data.append(rec)
        sheets[s.get("name")] = data
    return sheets


def excel_date(value):
    """Serial Excel -> datetime.date, atau None bila kosong/tidak valid."""
    if value in ("", None):
        return None
    try:
        return _EPOCH + dt.timedelta(days=int(float(value)))
    except (TypeError, ValueError):
        return None


def excel_time(value):
    """Pecahan hari Excel -> 'HH:MM', atau None."""
    if value in ("", None):
        return None
    try:
        minutes = round(float(value) * 1440)
    except (TypeError, ValueError):
        return None
    return f"{minutes // 60:02d}:{minutes % 60:02d}"
