-- Official teacher of a module: one teacher per module, a teacher can hold several modules.
-- Lessons keep their own teacher_id, which can differ (substitutions, shared modules).
alter table public.module
  add column teacher_id bigint references public.teacher (id) on delete set null;

create index module_teacher_id_idx on public.module (teacher_id);
