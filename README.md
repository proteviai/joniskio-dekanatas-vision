# Joniškio metrikų knygos: neapdoroti Vision skaitymai

Neapdoroti Claude Vision atsakymai, gauti skaitant Joniškio bažnyčios ir dekanato gimimo ir santuokų metrikų knygų skenus. Laikomi tam, kad vėliau juos būtų galima apdoroti kitu algoritmu, skenų neskaitant iš naujo.

**Tai mašininis skaitymas, žmogaus netikrintas.** Pavardės ir numeriai gali būti klaidingi, langeliai kartais nukerpa pavardę. Patikrinti ir patikslinti duomenys čia nededami.

| Knyga | Archyvo šifras (LVIA) | Metai | Perskaityta skenų | Kas skaityta |
|---|---|---|---|---|
| 1 | 669/12/1 | 1865 | 56 | tik Joniškio dalis (sk. 3–58) |
| 4 | 669/12/4 | 1866 | 74 | tik Joniškio dalis (sk. 3–76) |
| 7 | 669/12/7 | 1867 | 50 | Joniškio dalis (sk. 3–67) be 15 skenų, kurie jau buvo karpyti ranka |
| 1024 | 1196/1/35 | 1846–1848 | 235 | sk. 4–238 |
| 1025 | 1196/1/31 | 1841–1846 | 454 | visa knyga |
| 1029 | 1196/1/25 | 1835–1841 | 485 | visa knyga |
| 1030 | 1196/1/23 | 1832–1834 | 187 | visa knyga |
| 1031 | 1196/1/22 | 1828–1832 | 335 | sk. 1–388 |
| 1032 | 1196/1/18 | 1821–1827 | 407 | visa knyga |
| 1033 | 1196/1/16 | 1814–1821 | 438 | visa knyga |
| 1034 | 1196/1/14 | 1808–1814 | 367 | visa knyga |
| 1035 | 1196/1/12 | 1803–1808 | 205 | visa knyga |
| 1036 | 1196/1/10 | 1798–1803 | 375 | visa knyga |
| 1037 | 1196/1/9 | 1794–1798 | 188 | visa knyga |
| 1038 | 1196/1/8 | 1775–1790 | 540 | visa knyga |
| 1039 | 1196/1/6 | 1765–1775 | 362 | visa knyga |
| 1040 | 1196/1/3 | 1748–1765 | 720 | sk. 1–756 |
| 1041 | 1196/1/2 | 1703–1716 | 211 | sk. 1–287 |
| 1006 | 1196/1/40 | 1860–1866 | 330 | visa knyga |
| 1005 | 1196/1/37 | 1849–1860 | 487 | visa knyga |
| 1028 | 1196/1/34 | 1845–1848 | 84 | visa knyga |

Santuokų knygos: 1005, 1006, 1026, 1028. Visos kitos – gimimo.

Aplanke `bandymas/` yra 22 skenai iš įvairių 1794–1868 m. knygų, kiekvienas skaitytas dviem modeliais (Opus ir Sonnet).

## Užklausos

- **`pavardes`** (skaityta iki 2026-12-29 ryto): įrašų ir pavardžių langeliai, pavardė, pirma raidė, įrašo numeris. Įrašo teksto **nėra**.
- **`pilna-…`** (nuo 2026-12-29): visas skeno tekstas originalia rašyba su eilučių lūžiais, pagal stulpelius; pavardė paraštėje ir pavardė tekste atskirai; antraštės, puslapių numeriai, parašai (`other_text`); visų jų langeliai. Žymos tekste: `[...]` – neįskaitoma, `[lost]` – lapas nuplėštas ar uždengtas, `[blank]` – raštininko palikta tuščia ar praleista, `[?]` po žodžio – skaitymas abejotinas, `[crossed out: …]`, `[added: …]`.
- **`pilna-sant-…`** (santuokų knygos): tas pats visas tekstas; pagrindinė pavardė yra jaunikio, nuotakos pavardė ir jos langelis – laukuose `bride_surname` ir `bride_surname_box`.

Kuria užklausa skaitytas skenas, rodo `skenai.tsv` stulpelis `uzklausa`; visa užklausa yra kiekviename faile. Skaitymo skriptas – `irankiai/vision_uzklausa.py`.

Kai pavardė yra ištisiniame tekste (senesnės knygos), jos langelis dažnai netikslus: patikimiau rasti jos eilutę `columns` tekste ir kirpti ją iš viso įrašo langelio. Metai ir mėnuo dažnai parašyti tik antraštėje (`other_text`), kartais ankstesniame skene.

## Failai

- `atsakymai/<knyga>/<skenas>__<modelis>.json` – vienas failas vienam skenui, toks, koks buvo išsaugotas skaitymo metu.
- `bandymas/<knyga>_<skenas>__<modelis>.json` – tas pats bandymo skenams.
- `skenai.tsv` – visų failų sąrašas: šifras, modelis, data, vaizdų dydžiai ir nuorodos į originalų skeną (EAIS ir IIIF).
- `irankiai/atnaujinti.py` – kaip šis rinkinys sudaromas.

Svarbiausi JSON laukai: `modeliai` (tikslus modelis), `data` (Lietuvos laikas), `vaizdas` (modeliui siųsto vaizdo plotis ir aukštis), `uzklausa` (visa užklausa), `atsakymas` (modelio atsakymas, tekstas su JSON), `usage` ir `kaina` (žetonai ir kaina USD). Pilnos užklausos failuose dar yra `uzklausos_versija`, `originalas` (skeno dydis), `vaizdo_sha256` ir `originalo_sha256` (siųsto vaizdo ir originalo kontrolinės sumos), `patikra` (automatiškai rasti neatitikimai: blogi langeliai, pavardė, kurios nėra įrašo tekste).

## Koordinatės

Atsakymo langeliai `[x1, y1, x2, y2]` yra **siųsto, sumažinto** vaizdo pikseliais. Originalo koordinatės:

    x_orig = x * originalo_plotis / siusta_plotis
    y_orig = y * originalo_aukstis / siusta_aukstis

Dydžiai yra `skenai.tsv`. Patys skenai čia nededami, juos pagal `iiif` nuorodą teikia Lietuvos valstybės istorijos archyvas (EAIS).

## English

Raw, unverified Claude Vision responses for scans of Joniškis (Lithuania) Roman Catholic birth and marriage registers (books 1005, 1006, 1026 and 1028 are marriages), one JSON file per scan, with the model, date, full prompt and sent image size. Box coordinates refer to the downscaled image that was sent; `skenai.tsv` has both sizes and links to the original scans. Its column `uzklausa` tells which prompt was used: `pavardes` = surnames and boxes only, `pilna-…` = full literal transcription of the scan with boxes.

Licencija / License: CC BY 4.0. Svetainė / Website: https://proteviai.github.io/joniskio-dekanatas/
