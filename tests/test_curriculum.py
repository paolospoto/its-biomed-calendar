from scripts import build_seed_migration
from scripts.curriculum import calendars, module_aliases, module_rows, teacher_aliases


def test_every_calendar_lesson_links_to_a_module_and_teacher():
    parsed = calendars()
    aliases = module_aliases(module_rows())
    teachers = teacher_aliases(parsed)
    for path, _, result in parsed:
        for row in result["rows"]:
            if row["kind"] == "lesson" and row["module_key"]:
                assert row["module_key"] in aliases, (path.name, row["raw_module"])
            if row["teacher_key"]:
                assert row["teacher_key"] in teachers, (path.name, row["raw_teacher"])


def test_seed_migration_is_up_to_date(tmp_path, monkeypatch):
    committed = build_seed_migration.OUT
    out = tmp_path / committed.name
    monkeypatch.setattr(build_seed_migration, "OUT", out)
    monkeypatch.setattr(build_seed_migration, "ROOT", tmp_path)
    build_seed_migration.main()
    assert out.read_text() == committed.read_text()
