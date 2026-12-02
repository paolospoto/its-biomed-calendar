# its-biomed-calendar

## Local operations

Everything runs from your machine. Secrets live only in `infra/terraform/terraform.tfvars` (git-ignored), and the Terraform state stays local.

Requirements: [Terraform](https://developer.hashicorp.com/terraform/install) >= 1.10, the [Supabase CLI](https://supabase.com/docs/guides/local-development/cli/getting-started), the Vercel CLI for deploys, and Docker for the local database.

### Infrastructure (`scripts/infra.sh`)

```bash
scripts/infra.sh init      # once
scripts/infra.sh plan      # writes infra/terraform/tfplan
scripts/infra.sh apply     # backs up the state, applies the saved plan
scripts/infra.sh output supabase_project_ref
```

Before every `apply` and `destroy` the state is copied to `~/.its-biomed-calendar/tfstate-backups/` (override with `TF_STATE_BACKUP_DIR`). Keep that folder backed up: losing the state means Terraform no longer knows the Supabase and Vercel projects it created.

### Database migrations (`scripts/db.sh`)

```bash
scripts/db.sh init                 # once, creates supabase/config.toml
scripts/db.sh new initial_schema   # empty file in supabase/migrations
scripts/db.sh start                # local stack
scripts/db.sh reset                # rebuild the local database from all migrations
scripts/db.sh diff                 # what push would apply to the remote project
scripts/db.sh push                 # dry run, confirmation, then apply
scripts/db.sh status               # local vs remote migration history
scripts/db.sh types                # TypeScript types from the remote schema
```

Remote commands target the project in the Terraform state (`supabase_project_ref`) and reuse `supabase_access_token` and `supabase_database_password` from `terraform.tfvars`. `SUPABASE_PROJECT_REF`, `SUPABASE_ACCESS_TOKEN` and `SUPABASE_DB_PASSWORD` override them.

### Deploy (`scripts/deploy.sh`)

```bash
scripts/deploy.sh         # preview deployment
scripts/deploy.sh prod    # confirmation, then production
```

Requires the [Vercel CLI](https://vercel.com/docs/cli) and an applied Terraform state. The Vercel project is not linked to the repository, so the local working tree is uploaded; `.vercelignore` keeps infrastructure files, scripts and tests out of the upload.

### Users

Auth users are managed with the git-ignored scripts in `scripts/admin/`; see `infra/terraform/README.md`.

## Web app

Next.js (App Router) with Supabase Auth, sessions refreshed in `proxy.ts`. The calendar is visible only after login; admins are the rows of `public.app_admin` and see `/manutenzione`.

```bash
cp .env.example .env.local   # fill in the Supabase URL and publishable key
npm install
npm run dev
```

PDF extraction lives in `api/extract_calendar.py` (Vercel Python function, package `calendar_parser`). It is called by the `/manutenzione/importa` Server Action with the `EXTRACT_FUNCTION_SECRET` header. Next.js and the Python function are deployed together in one Vercel project.

### Static UI preview (`/anteprima`)

The approved mockups are rebuilt as static pages under `/anteprima` (login, home, modules list, module, import review, row correction, calendar editing). They never call Supabase: the presentational components in `components/calendar-ui/` receive rows shaped like `types/database.types.ts`, read from `lib/preview/data.json`. Like the rest of the app, the pages are visible only after login.

`lib/preview/data.json` is generated from the real calendars in `tests/fixtures/` with the parser, plus the course data in `scripts/curriculum.py`. The reference date is fixed to 20 November 2026, 14:00, as in the mockups.

```bash
python -m scripts.build_preview_data   # with the parser requirements installed
```

### Course data (`scripts/curriculum.py`)

The course, its modules (area, semesters, planned hours) and the calendar spelling variants are transcribed from the scanned "Quadro orario" (`tests/fixtures/programma Biomed 2025-27.pdf`), which the parser cannot read. Teachers, their aliases and each module's official teacher (most lesson hours) come from the calendars. Lessons that belong to no module of the quadro (EUROLINGUE, ASP_SICUREZZA) go to the module "Altri", outside the curriculum.

The migration `supabase/migrations/20261202100100_seed_curriculum.sql` inserts this data, so the first import links every lesson. It is generated, not written by hand:

```bash
python -m scripts.build_seed_migration
```

Once applied, change the data with a new migration rather than by regenerating this one.

## Calendar parser

`calendar_parser.extract_calendar(pdf_bytes)` reads a monthly calendar exported from Excel and returns `{"file": {...}, "rows": [...]}` in the shape expected by `create_import_batch`:

- `file`: `period_start` and `period_end` from the "CALENDARIO DIDATTICO ..." title (whole months), `declared_hours` from the "ORE TOTALI" row, and a `report` with counts, computed hours and the notes written in the totals row.
- `rows`: one `lesson` per time slot, one `event` per day for rows without a time slot (holidays, suspensions, early exits, events spanning several days). `module_key` and `teacher_key` are the raw names upper-cased without accents and punctuation, used to match `module_alias` and `teacher_alias`.
- `issues` on each row: `error` (no date, date outside the period, invalid time, missing module, overlapping lessons) or `warning` (missing teacher, weekday not matching the date, ORE column not matching the time slot, note not recognised as an assessment).

A PDF without the calendar table (for example a scan) raises `ValueError`, answered with 422.

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest                                       # also run by .github/workflows/parser.yml
python -m calendar_parser "tests/fixtures/11 NOVEMBRE.pdf"   # print the extraction as JSON
```

The tests use the real calendars in `tests/fixtures/` (November 2025 to November 2026) and pin the anomalies they contain, such as a day dated 2023 in the November–December 2025 file and a lesson on 21 July 2026 whose ORE column says 5 for a 9:00–13:00 slot.
