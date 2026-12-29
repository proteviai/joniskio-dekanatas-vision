"""Nukopijuoja užbaigtų knygų neapdorotus Vision atsakymus į šį repo ir perkuria skenai.tsv.

Leisti iš repo šaknies, esančios greta `vision/`, `vision_bandymas/` ir `manifest_<byla>.json`:
    python irankiai/atnaujinti.py 1 4 7 1024 1025

Nurodyti tik iki galo perskaitytas knygas. Failai kopijuojami baitas į baitą, jau esantys nekeičiami.
Jei faile aptinkama raktų, vietinių kelių ar el. pašto, niekas nekopijuojama.
"""
import csv
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WORK = REPO.parent
MODELIAI = {"opus": "claude-opus-5-6", "sonnet": "claude-sonnet-5-6"}  # trumpi bandymo vardai
DRAUDZIAMA = re.compile(r"(?i)[a-z]:[\\/]{1,2}(?:src|users)|/home/|/mnt/|[\w.+-]+@[\w-]+\.\w{2,}|sk-ant|gh[pousr]_"
                        r"|github_pat_|password|secret\s*[\"']?\s*[:=]|bearer\s+[\w.-]{16}|session_id|localhost|\.ts\.net")
IP = re.compile(r"\d+\.\d+\.\d+\.\d+")   # atsakyme neieškoma: skenuose būna datų „1.2.3.4“


def saltiniai(knygos):
    """(byla, skenas, šaltinio failas, kelias repo)"""
    for b in knygos:
        for f in sorted((WORK / "vision" / b / "zali").glob("[0-9]*__*.json")):
            yield b, int(f.name.split("__")[0]), f, f"atsakymai/{b}/{f.name}"
    for f in sorted((WORK / "vision_bandymas" / "zali").glob("*.json")):
        b, s = f.name.split("__")[0].split("_")
        yield b, int(s), f, f"bandymas/{f.name}"


def main():
    eil, manifestai = [], {}
    kopijos = []
    for b, s, f, kelias in saltiniai(sys.argv[1:]):
        baitai = f.read_bytes()
        tekstas = baitai.decode("utf-8")
        if m := DRAUDZIAMA.search(tekstas):
            sys.exit(f"{f}: neviešintinas tekstas: {m.group()!r}")
        d = json.loads(tekstas)
        if m := IP.search(json.dumps({k: v for k, v in d.items() if k != "atsakymas"})):
            sys.exit(f"{f}: neviešintinas tekstas: {m.group()!r}")
        tikslas = REPO / kelias
        if tikslas.exists() and tikslas.read_bytes() != baitai:
            sys.exit(f"{kelias}: jau paskelbtas failas skiriasi nuo šaltinio")
        kopijos.append((tikslas, baitai))
        if b not in manifestai:
            manifestai[b] = json.loads((WORK / f"manifest_{b}.json").read_text("utf-8"))
        mf = manifestai[b]
        v = mf["items"][s - 1]["items"][0]["items"][0]["body"]
        met = {x["label"]["lt"][0]: x["value"]["lt"][0] for x in mf["metadata"]}
        w, h = d["vaizdas"]
        if abs(v["width"] / v["height"] - w / h) > .01:
            sys.exit(f"{kelias}: vaizdo proporcijos nesutampa su manifestu")
        failo_id = re.search(r"/file(\d+)/", mf["items"][s - 1]["id"]).group(1)
        eil.append([kelias, b, s, met["Numeris"].replace(" ", ""), met["Chronologinės ribos"].replace(" ", ""),
                    MODELIAI.get(d["modelis"], d["modelis"]), d["data"], w, h, v["width"], v["height"],
                    f"https://eais.archyvai.lt/repo-ext/view/{failo_id}", v["id"], d.get("uzklausos_versija", "pavardes")])
    for t, baitai in kopijos:
        if not t.exists():
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(baitai)
    with open(REPO / "skenai.tsv", "w", encoding="utf-8", newline="") as o:
        w = csv.writer(o, delimiter="\t", lineterminator="\n")
        w.writerow("failas byla skenas archyvo_sifras knygos_datos modelis perskaityta siusta_plotis siusta_aukstis "
                   "originalo_plotis originalo_aukstis eais iiif uzklausa".split())
        w.writerows(eil)
    print(len(eil), "failų")


if __name__ == "__main__":
    main()
