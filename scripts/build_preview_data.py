"""Build lib/preview/data.json for the static UI preview from the real calendar fixtures.

Course, modules and teachers come from scripts/curriculum.py, the same data as the seed migration.
"""

import hashlib
import json

from scripts.curriculum import (
    COURSE,
    ROOT,
    calendars,
    minutes,
    module_aliases,
    module_rows,
    official_teachers,
    teacher_aliases,
    teacher_names,
)

COURSE_ID = 1
OUT = ROOT / "lib" / "preview" / "data.json"

REFERENCE_DATE = "2026-11-20"
REFERENCE_TIME = "14:00"
DRAFT_FILE = "11 NOVEMBRE.pdf"


def main() -> None:
    parsed = calendars()
    names = teacher_names(parsed)
    teachers = [{"id": i, "full_name": name} for i, name in enumerate(names.values(), start=1)]
    teacher_id_by_canonical = {key: i for i, key in enumerate(names, start=1)}
    teacher_by_key = {key: teacher_id_by_canonical[canonical] for key, canonical in teacher_aliases(parsed).items()}

    rows = module_rows()
    aliases = module_aliases(rows)
    official = official_teachers(parsed, aliases)
    modules = [
        {
            "id": i,
            "course_id": COURSE_ID,
            **row,
            "teacher_id": teacher_id_by_canonical.get(official.get(row["name"])),
        }
        for i, row in enumerate(rows, start=1)
    ]
    by_name = {m["name"]: m["id"] for m in modules}
    module_by_key = {key: by_name[name] for key, name in aliases.items()}
    extracted = [(path, hashlib.sha256(data).hexdigest(), result) for path, data, result in parsed]

    batches, lessons, events, draft_rows, skipped = [], [], [], [], []
    for batch_id, (path, sha256, result) in enumerate(extracted, start=1):
        file = result["file"]
        batches.append({
            "id": batch_id,
            "course_id": COURSE_ID,
            "file_name": path.name,
            "storage_path": f"{file['period_start'][:7]}/{sha256}.pdf",
            "sha256": sha256,
            "period_start": file["period_start"],
            "period_end": file["period_end"],
            "declared_hours": file["declared_hours"],
            "status": "applied",
            "report": file["report"],
        })
        for row in result["rows"]:
            module_id = module_by_key.get(row["module_key"])
            teacher_id = teacher_by_key.get(row["teacher_key"]) if row["teacher_key"] else None
            if path.name == DRAFT_FILE:
                draft_rows.append({**row, "module_id": module_id, "teacher_id": teacher_id})
            if any(i["severity"] == "error" for i in row["issues"]):
                skipped.append({"file": path.name, "reason": "parser error", "row": row["row_no"], "page": row["page"]})
                continue
            if row["kind"] == "event":
                events.append({
                    "course_id": COURSE_ID,
                    "event_date": row["row_date"],
                    "kind": row["event_kind"],
                    "title": row["title"],
                    "import_batch_id": batch_id,
                    "edited_at": None,
                    "edited_by": None,
                })
            elif module_id is None:
                skipped.append({"file": path.name, "reason": "unlinked module", "raw_module": row["raw_module"]})
            else:
                lessons.append({
                    "course_id": COURSE_ID,
                    "module_id": module_id,
                    "teacher_id": teacher_id,
                    "lesson_date": row["row_date"],
                    "start_time": row["start_time"],
                    "end_time": row["end_time"],
                    "assessment": row["assessment"],
                    "note": row["note"],
                    "hours": (minutes(row["end_time"]) - minutes(row["start_time"])) / 60,
                    "import_batch_id": batch_id,
                    "edited_at": None,
                    "edited_by": None,
                })

    lessons.sort(key=lambda l: (l["lesson_date"], l["start_time"]))
    for i, lesson in enumerate(lessons, start=1):
        lesson["id"] = i
    events.sort(key=lambda e: e["event_date"])
    for i, event in enumerate(events, start=1):
        event["id"] = i

    draft_source = next(b for b in batches if b["file_name"] == DRAFT_FILE)
    draft = {**draft_source, "id": len(batches) + 1, "status": "draft"}
    for i, row in enumerate(draft_rows, start=1):
        row["id"] = i
        row["batch_id"] = draft["id"]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "reference": {"date": REFERENCE_DATE, "time": REFERENCE_TIME},
        "course": {"id": COURSE_ID, **COURSE},
        "modules": modules,
        "teachers": teachers,
        "lessons": lessons,
        "calendar_events": events,
        "import_batches": batches + [draft],
        "import_rows": draft_rows,
        "skipped": skipped,
    }, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{len(lessons)} lessons, {len(events)} events, {len(skipped)} skipped rows -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
