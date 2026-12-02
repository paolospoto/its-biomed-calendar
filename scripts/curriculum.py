"""Course data shared by the preview builder and the seed migration builder.

Modules, semesters and planned hours are transcribed from the scanned
"Quadro orario" (tests/fixtures/programma Biomed 2025-27.pdf). Teachers come
from the monthly calendars in tests/fixtures/.
"""

import re
from collections import defaultdict
from pathlib import Path

from calendar_parser import extract_calendar
from calendar_parser.extract import make_key

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"

COURSE = {
    "code": "BIOMED 4.0",
    "name": "Informatico biomedicale tecnico superiore per la digitalizzazione e l'applicazione di tecnologie abilitanti nelle biotecnologie e nel biomedicale",
    "edition": "2025–2027",
    "venue": "Via Principe di Belmonte 105, Palermo",
    "timezone": "Europe/Rome",
}

# (name, area, semesters, planned hours). Ranges such as "I – III" mean semesters I to III.
MODULES = [
    ("Orientamento al ruolo", "theory", [1, 2, 3], 15),
    ("Comunicazione scritta, pubblica ed efficace", "theory", [1], 10),
    ("Competenze per la vita (LifeComp)", "theory", [1], 10),
    ("Inglese tecnico", "theory", [1, 2, 3], 110),
    ("Elementi di biologia umana", "theory", [1], 25),
    ("Elementi di matematica e fisica e statistica", "theory", [1, 2], 30),
    ("Fondamenti di networking", "theory", [2], 25),
    ("Economia di base e creazione di impresa per l'industria 4.0", "theory", [1, 2, 3], 25),
    ("Principi giuridici e responsabilità professionale", "theory", [1, 2], 30),
    ("Normativa di riferimento: gestione della qualità - il software come dispositivo medico", "theory", [1], 20),
    ("Sicurezza e prevenzione degli infortuni sui luoghi di lavoro", "theory", [1, 2], 25),
    ("Proprietà industriale e processo di innovazione aperta", "theory", [3], 25),
    ("Organizzazione sanitaria e modelli di percorsi intra ed extra ospedalieri", "theory", [2, 3], 40),
    ("Tassonomia delle apparecchiature biomediche", "theory", [2, 3], 35),
    ("Project management per l'industria 4.0 e design thinking", "theory", [1, 2], 15),
    ("Pari opportunità e contrasto ad ogni forma di discriminazione", "theory", [1], 20),
    ("Sostenibilità ambientale e sociale nel settore biomedicale", "theory", [1], 30),
    ("Informatica ECDL", "lab", [1, 2], 40),
    ("Project management per l'industria 4.0 e design thinking (laboratorio)", "lab", [1, 2], 15),
    ("Primo soccorso", "lab", [1], 20),
    ("Fondamenti di informatica: programmazione ad oggetti", "lab", [1, 2], 30),
    ("Fondamenti di informatica: programmazione back end", "lab", [1, 2], 20),
    ("Fondamenti di informatica: programmazione front end", "lab", [1, 2], 30),
    ("Fondamenti di informatica: ingegneria del software", "lab", [1, 2], 20),
    ("Fondamenti di informatica: analisi dei requisiti di un software medicale", "lab", [1, 2], 20),
    ("Complementi di informatica medica: architettura dei calcolatori", "lab", [2], 30),
    ("Complementi di informatica medica: reti di calcolatori e networking", "lab", [2], 30),
    ("Complementi di informatica medica: sistemi operativi e laboratorio SW", "lab", [2], 30),
    ("Complementi di informatica medica: basi di dati", "lab", [2], 30),
    ("Privacy e sicurezza dei dati", "lab", [2, 3], 30),
    ("Elementi di informatica medica I: cybersecurity per dispositivi medici nelle reti IT medicali", "lab", [2, 3], 40),
    ("Elementi di informatica medica I: dispositivi medici software, app e mHealth - 1", "lab", [2, 3], 40),
    ("Elementi di informatica medica I: standard: DICOM, HL7 e iniziativa IHE", "lab", [2, 3], 40),
    ("Elementi di informatica medica II: modelli di cartella clinica, infermieristica e socio-sanitaria elettronica", "lab", [3], 40),
    ("Elementi di informatica medica II: dispositivi medici software, app e mHealth - 2", "lab", [3], 40),
    ("Elementi di informatica medica II: fondamenti di IoHT – cloud-Azure e AWS", "lab", [3], 40),
    ("Elementi di realtà aumentata, realtà virtuale e realtà mista", "lab", [3], 35),
    ("Fondamenti di intelligenza artificiale", "lab", [3], 35),
    ("Project work", "lab", [3], 55),
    ("Stage aziendali/tirocini", "internship", [4], 800),
]

# Not in the quadro orario: holds calendar lessons that belong to no module.
OTHER_MODULE = "Altri"

# Calendar names that differ from the module name. EUROLINGUE and ASP_SICUREZZA match no module of the
# quadro orario and go to OTHER_MODULE.
MODULE_ALIASES = {
    "ELEMENTI DI MATEMATICA FISICA E STATISTICA": "Elementi di matematica e fisica e statistica",
    "ECONOMIA DI BASE E CREAZIONE D IMPRESA PER L INDUSTRIA 4 0": "Economia di base e creazione di impresa per l'industria 4.0",
    "PRIMO SOCCORSO ASP SICUREZZA": "Primo soccorso",
    "EUROLINGUE": "Altri",
    "ASP SICUREZZA": "Altri",
}
TEACHER_ALIASES = {
    "TROIA GIAMMARCO": "TROIA GIANMARCO",
    "RICCA CARMELO": "RICCA CARMELO CRISTIAN",
}


def teacher_name(raw: str) -> str:
    name = re.sub(r"([AEIOU])'(?=\s|$)", lambda m: {"A": "À", "E": "È", "I": "Ì", "O": "Ò", "U": "Ù"}[m[1]], raw.strip())
    return name.title()


def module_rows() -> list[dict]:
    """Modules in quadro orario order, followed by OTHER_MODULE."""
    rows = [
        {"name": name, "area": area, "semesters": semesters, "planned_hours": hours, "in_curriculum": True}
        for name, area, semesters, hours in MODULES
    ]
    rows.append({"name": OTHER_MODULE, "area": "theory", "semesters": [], "planned_hours": None, "in_curriculum": False})
    for i, row in enumerate(rows, start=1):
        row["sort_order"] = i
    return rows


def module_aliases(modules: list[dict]) -> dict[str, str]:
    """Calendar key -> module name."""
    aliases: dict[str, str] = {}
    for m in modules:
        key = make_key(m["name"])
        if key in aliases:
            raise ValueError(f"Duplicate module key {key!r}")
        aliases[key] = m["name"]
    names = {m["name"] for m in modules}
    for key, name in MODULE_ALIASES.items():
        if name not in names:
            raise ValueError(f"Alias {key!r} points to unknown module {name!r}")
        aliases[key] = name
    return aliases


def calendars() -> list[tuple[Path, bytes, dict]]:
    """Every monthly calendar in the fixtures, parsed and sorted by period."""
    parsed = [
        (path, data, extract_calendar(data))
        for path in FIXTURES.glob("*.pdf")
        if not path.name.startswith("programma")
        for data in [path.read_bytes()]
    ]
    return sorted(parsed, key=lambda item: item[2]["file"]["period_start"])


def teacher_names(parsed: list[tuple[Path, bytes, dict]]) -> dict[str, str]:
    """Canonical teacher key -> display name, spelled as most often in the calendars."""
    raw_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for _, _, result in parsed:
        for row in result["rows"]:
            key = row["teacher_key"]
            # Spelling variants still create the teacher, but never give it its name.
            if key:
                raw_counts[TEACHER_ALIASES.get(key, key)][row["raw_teacher"] if key not in TEACHER_ALIASES else ""] += 1
    raw_counts = {key: {raw: n for raw, n in counts.items() if raw} or {key: 1} for key, counts in raw_counts.items()}
    return {key: teacher_name(max(counts.items(), key=lambda kv: kv[1])[0]) for key, counts in sorted(raw_counts.items())}


def teacher_aliases(parsed: list[tuple[Path, bytes, dict]]) -> dict[str, str]:
    """Every teacher key found in the calendars -> canonical teacher key."""
    keys = {row["teacher_key"] for _, _, result in parsed for row in result["rows"] if row["teacher_key"]}
    return {key: TEACHER_ALIASES.get(key, key) for key in sorted(keys)}


def official_teachers(parsed: list[tuple[Path, bytes, dict]], aliases: dict[str, str]) -> dict[str, str]:
    """Module name -> canonical key of the teacher with the most lesson hours in it (none for OTHER_MODULE)."""
    hours: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for _, _, result in parsed:
        for row in result["rows"]:
            module = aliases.get(row["module_key"])
            if row["kind"] != "lesson" or module in (None, OTHER_MODULE) or not row["teacher_key"] or not row["start_time"] or not row["end_time"]:
                continue
            teacher = TEACHER_ALIASES.get(row["teacher_key"], row["teacher_key"])
            hours[module][teacher] += (minutes(row["end_time"]) - minutes(row["start_time"])) / 60
    return {module: max(by_teacher.items(), key=lambda kv: (kv[1], kv[0]))[0] for module, by_teacher in hours.items()}


def minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)
