"""Vieno metrikų knygos skeno skaitymas su Claude Vision: visas tekstas, pavardės, koordinatės (nuo 2026-12-29).

    python vision_uzklausa.py skenas.jpg atsakymas.json [gim|sant]      # gimimai (numatyta) arba santuokos

Reikia Python 3.10+, Pillow ir prijungto Claude Code (`claude`). Skenas sumažinamas iki dydžio, kurio modelio serveris
nebemažina, todėl koordinatės yra siųsto vaizdo pikseliai (laukas "vaizdas"; originalo dydis - "originalas").
Failas savarankiškas; tas pats naudojamas konvejeryje ir laikomas viešame repo proteviai/joniskio-dekanatas-vision.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import io
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image

MODELIS = "claude-sonnet-5-6"
VERSIJA = "pilna-1.1"

UZKLAUSA = """The image is one scan ({w} x {h} px) from a Roman Catholic parish register of BIRTHS/BAPTISMS in Lithuania (18th-19th century; Russian, Polish or Latin handwriting). It shows either one page or an open spread of two pages.

This scan will be read only once, so extract EVERYTHING written on it. Two tasks: find every baptism record, and transcribe all the text.

Find EVERY baptism record, in reading order. Missing a record is the worst error. Do not invent records: headers, column titles, month titles, page totals, certifications and signatures are not records (they go to "other_text"). One entry is one record, also for twins. If an entry is not a baptism (marriage, death, conversion, note), still return it as a record and add "type": "marriage" | "death" | "other"; omit "type" for baptisms. A cover, blank page or certification page has no records: return an empty list.

Transcription rules: literal, in the original script and spelling, errors and abbreviations kept, nothing translated, expanded or modernised. Keep the line breaks of the page as \\n and hyphens at line ends as written. Write [...] for a word or part of a word you cannot read, and [lost] where the paper is torn, covered or cut off. Put [?] directly after a word you are unsure of, without a space. Never fill in what such records usually say; if the scribe left out a name or left a space, write [blank]. Copy abbreviations letter by letter (L.C., Bvi, Nne); leave out the strokes above them. Mark crossed-out text as [crossed out: ...] and later additions in another hand as [added: ...].

For each record return:
- "nr": the record number if you can actually see it (integer), else null. Do not fill it in from the sequence.
- "record": box [x1, y1, x2, y2] of the WHOLE record: every column and all text of it, margin included. In some forms one record runs across both pages of the spread, in others each page has its own records; decide from the page.
- "surname_box": box tightly around the family's surname as written for indexing. In 19th-century forms this is normally in the left or right margin beside the record, often written VERTICALLY (rotated 90 degrees), often after or next to the record number. If there is no such margin entry, box the father's surname in the text (the mother's for an illegitimate child). Include the complete word(s); too wide is better than cut off.
- "surname_dir": "up" (vertical, reads bottom to top), "down" (vertical, reads top to bottom) or "horizontal".
- "surname_place": "margin" or "text".
- "surname": your best reading in the original script, on one line, line-break hyphens joined, no [?] or other marks. It must agree with your transcription. If only given names are written, or the surname is lost, use null for "surname", "letter" and "surname_box" and set "note" to "no_surname". Words for religion, estate or occupation (Luteranorum, Judaei, laboriosi) are not surnames. In older records the family surname is often underlined.
- "letter": first letter of the surname, in the original script; "letter2": second candidate if unsure, else null. If the beginning of the surname is lost, "letter" is null and "surname" is the part that is left.
- "text_surname" and "text_surname_box": only when "surname_place" is "margin": the family's surname as in the running text, read independently of the margin, on one line, hyphens joined; null if none is written. Omit both keys when "surname_place" is "text".
- "columns": every column of the record from left to right, the margin first, including number, day and month columns: [{{"box": [..], "text": ".."}}]. A record without ruled columns is one column: give only {{"text": ".."}} without "box". Skip empty columns. Together they must hold all the text of the record: child, parents, place, dates, priest, godparents, notes.
- "note": null, or "continues_next" (the text really goes on on another page) / "continued_from_previous" (the top entry is the rest of a record begun earlier) / "unclear" / "no_surname".

"other_text": everything written or printed outside the records: page and folio numbers, year, month and village headings, column titles, totals, certifications, signatures, stamps: [{{"kind": "page_number" | "year" | "month" | "village" | "column_titles" | "total" | "certification" | "signature" | "stamp" | "other", "box": [..], "text": ".."}}]. Give all printed column titles as ONE "column_titles" entry, titles separated by " | ", without line breaks. Do not describe lines, flourishes or stains. Year, month and village headings between records must each be a separate entry with its box.

All coordinates are absolute pixels of the {w} x {h} image, origin top left. Every box is [left, top, right, bottom] with left < right and top < bottom. For a surname in running text, first find its line, then box that word, not the given name before it.

Reply with JSON only, no other text:
{{"page_type": "single" | "spread" | "no_records", "records_span_both_pages": true | false, "languages": [".."], "other_text": [..], "records": [{{"nr": .., "record": [..], "surname_box": [..], "surname_dir": "..", "surname_place": "..", "surname": "..", "letter": "..", "letter2": .., "text_surname": .., "text_surname_box": [..], "columns": [..], "note": ..}}]}}
"""


# Santuokos - ta pati užklausa, pakeista tik tai, kas skiriasi: paraštėje jaunikio pavardė, nuotakos - tik tekste.
SANT_KEITIMAI = [
    ("BIRTHS/BAPTISMS", "MARRIAGES"),
    ("find every baptism record", "find every marriage record"),
    ("Find EVERY baptism record", "Find EVERY marriage record"),
    ('One entry is one record, also for twins. If an entry is not a baptism (marriage, death, conversion, note), still return it as a record and add "type": "marriage" | "death" | "other"; omit "type" for baptisms.',
     'One marriage is one record. If an entry is not a marriage (baptism, death, note), still return it as a record and add "type": "baptism" | "death" | "other"; omit "type" for marriages.'),
    ("box tightly around the family's surname as written for indexing.", "box tightly around the surname as written for indexing, normally the GROOM's."),
    ("box the father's surname in the text (the mother's for an illegitimate child)", "box the groom's surname in the text"),
    ("the family's surname as in the running text, read independently of the margin", "the groom's surname as in the running text, read independently of the margin"),
    ('- "columns": every column', '- "bride_surname" and "bride_surname_box": the bride\'s own surname (maiden name, or the name she bore as a widow) as in the running text where the couple is named, on one line, hyphens joined; null if none is written.\n- "columns": every column'),
    ("child, parents, place, dates, priest, godparents, notes", "banns, couple, ages, parents, places, dates, priest, witnesses, notes added later"),
    ('"text_surname_box": [..], "columns"', '"text_surname_box": [..], "bride_surname": .., "bride_surname_box": [..], "columns"'),
]


def _keisk(t: str, keitimai: list[tuple[str, str]]) -> str:
    for a, b in keitimai:
        if t.count(a) != 1:
            raise ValueError(f"užklausoje turi būti lygiai kartą: {a}")
        t = t.replace(a, b)
    return t


UZKLAUSOS = {"gim": UZKLAUSA, "sant": _keisk(UZKLAUSA, SANT_KEITIMAI)}
VERSIJOS = {"gim": VERSIJA, "sant": "pilna-sant-1.0"}


def dydis(w: int, h: int, me: int = 2000, mt: int = 4784) -> tuple[int, int]:
    """Didžiausias dydis, kurio serveris nebemažina: koordinatės lieka mūsų vaizdo."""
    k = min(1.0, me / max(w, h))
    while math.ceil(w * k / 28) * math.ceil(h * k / 28) > mt:
        k *= .999
    return int(w * k), int(h * k)


def isimk(tekstas: str) -> dict:
    a, b = tekstas.index("{"), tekstas.rindex("}")
    return json.loads(tekstas[a:b + 1])


def _sulietas(t: str) -> str:
    return re.sub(r"\[(?:\?|\.\.\.|lost|blank)\]|[-=–—:]?\s*\n\s*|[\s\-.,:]", "", t).lower()


def tikrink(d: dict, w: int, h: int) -> list[str]:
    """Neatitikimai atsakyme (tik pažymimi, atsakymas nekeičiamas): blogi rėmeliai, pavardė, kurios nėra įrašo tekste."""
    bloga = []

    def remelis(kur: str, b: object) -> None:
        if b is not None and not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)
                                  and -5 <= b[0] < b[2] <= w + 5 and -5 <= b[1] < b[3] <= h + 5):
            bloga.append(f"{kur}: rėmelis {b}")
    for i, r in enumerate(d["records"], 1):
        for k in ("record", "surname_box", "text_surname_box", "bride_surname_box"):
            remelis(f"{i} {k}", r.get(k))
        st = r.get("columns") or []
        for j, c in enumerate(st, 1):
            remelis(f"{i} columns {j}", c.get("box"))
        visas = _sulietas("\n".join(c.get("text") or "" for c in st))
        if not visas:
            bloga.append(f"{i}: nėra teksto")
        for k in ("surname", "text_surname", "bride_surname"):
            if r.get(k) and _sulietas(r[k]) not in visas:
                bloga.append(f"{i} {k}: {r[k]} nerasta tekste")
    for i, x in enumerate(d.get("other_text") or [], 1):
        remelis(f"other_text {i}", x.get("box"))
    return bloga


def klausk(jpg: bytes, modelis: str = MODELIS, ivykis: str = "gim") -> tuple[dict, list[dict]]:
    """Viena užklausa be įrankių ir be projekto konteksto -> (atsakymo įrašas, claude įvykiai)."""
    w, h = Image.open(io.BytesIO(jpg)).size
    q = UZKLAUSOS[ivykis].format(w=w, h=h)
    zin = {"type": "user", "message": {"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(jpg).decode()}},
        {"type": "text", "text": q}]}}
    tuscias = Path(tempfile.gettempdir()) / "claude_lean_cwd"
    tuscias.mkdir(exist_ok=True)
    t = time.time()
    r = subprocess.run([shutil.which("claude") or "claude", "-p", "--model", modelis, "--tools", "", "--setting-sources", "project,local",
                        "--strict-mcp-config", "--disable-slash-commands", "--output-format", "stream-json",
                        "--input-format", "stream-json", "--verbose", "--no-session-persistence"],
                       input=json.dumps(zin) + "\n", capture_output=True, text=True, encoding="utf-8", cwd=tuscias, timeout=900)
    ev = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    rez = next((e for e in ev if e.get("type") == "result"), None)
    if not rez or rez.get("is_error"):
        return {"klaida": f"rc={r.returncode} {(rez or {}).get('result')} {r.stderr[-300:]}"}, ev
    return {"modelis": modelis, "modeliai": list(rez.get("modelUsage", {})), "data": dt.datetime.now().isoformat(timespec="seconds"),
            "vaizdas": [w, h], "vaizdo_sha256": hashlib.sha256(jpg).hexdigest(), "uzklausos_versija": VERSIJOS[ivykis], "uzklausa": q,
            "kaina": rez["total_cost_usd"], "laikas_s": round(time.time() - t), "usage": rez["usage"],
            "pabaiga": rez.get("stop_reason"), "atsakymas": rez["result"]}, ev


def main() -> int:
    if len(sys.argv) not in (3, 4) or sys.argv[3:] and sys.argv[3] not in UZKLAUSOS:
        print(__doc__)
        return 2
    b = Path(sys.argv[1]).read_bytes()
    im = Image.open(io.BytesIO(b)).convert("RGB")
    o = io.BytesIO()
    im.resize(dydis(*im.size), Image.LANCZOS).save(o, "JPEG", quality=88)
    r, _ = klausk(o.getvalue(), ivykis=(sys.argv[3:] or ["gim"])[0])
    if "klaida" in r:
        print(r["klaida"])
        return 1
    r |= {"originalas": list(im.size), "originalo_sha256": hashlib.sha256(b).hexdigest(), "patikra": tikrink(isimk(r["atsakymas"]), *r["vaizdas"])}
    Path(sys.argv[2]).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
