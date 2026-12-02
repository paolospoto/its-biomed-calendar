import Link from "next/link";
import { AppShell } from "@/components/calendar-ui/AppShell";
import {
  AREA_LABEL,
  percent,
  semesters,
  shortModuleName,
} from "@/components/calendar-ui/format";
import { Icon } from "@/components/calendar-ui/icons";
import ui from "@/components/calendar-ui/ui.module.css";
import { getModule, moduleProgress } from "@/lib/preview/data";
import { navLinks, student } from "../_view";
import s from "./modules.module.css";

export default function PreviewModulesPage() {
  const rows = moduleProgress()
    .map((p) => {
      const mod = getModule(p.module_id)!;
      return { mod, pct: percent(p.done_hours ?? 0, p.planned_hours ?? 0) };
    })
    .sort((a, b) => a.mod.name.localeCompare(b.mod.name, "it"));

  return (
    <AppShell user={student} active="modules" links={navLinks}>
      <header className={ui.pageHeader}>
        <div>
          <h1 className={ui.title}>Moduli</h1>
          <p className={ui.subtitle}>{rows.length} moduli del corso</p>
        </div>
      </header>

      <section className={`${ui.card} ${s.list}`}>
        <div className={`${s.row} ${s.head}`} aria-hidden="true">
          <span>Modulo</span>
          <span>Completamento</span>
        </div>
        <ul>
          {rows.map(({ mod, pct }) => (
            <li key={mod.id}>
              <Link href={`/anteprima/moduli/${mod.id}`} className={s.row}>
                <span className={s.name}>
                  <strong>{shortModuleName(mod.name)}</strong>
                  <span className={ui.muted}>
                    {AREA_LABEL[mod.area]}
                    {mod.semesters.length > 0 && ` · Semestri ${semesters(mod.semesters)}`}
                  </span>
                </span>
                <span className={s.progress}>
                  <span className={s.bar}>
                    <span style={{ width: `${Math.min(pct, 100)}%` }} />
                  </span>
                  <strong className={s.pct}>{pct}%</strong>
                </span>
                <Icon name="arrowRight" size={16} />
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </AppShell>
  );
}

