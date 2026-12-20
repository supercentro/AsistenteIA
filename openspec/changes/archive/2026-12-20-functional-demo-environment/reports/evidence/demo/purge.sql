-- Demo environment, step "purge": runs in the DISPOSABLE cluster (superuser), after the read-only data copy and BEFORE any service starts.
-- Keeps only the two [PRUEBA] subjects and the 14 synthetic accounts that belong to them; everything else of the copy is removed.
\set ON_ERROR_STOP on
begin;
alter table users disable trigger user;
alter table student_metrics_eligibility disable trigger user;
alter table llm_usage_events disable trigger user;
delete from subjects where name not like '[PRUEBA] %';
delete from users where email <> all (array['teacher01@seed.example.com','teacher02@seed.example.com',
  'student01@seed.example.com','student02@seed.example.com','student03@seed.example.com','student04@seed.example.com',
  'student05@seed.example.com','student06@seed.example.com','student07@seed.example.com','student08@seed.example.com',
  'student09@seed.example.com','student10@seed.example.com','student11@seed.example.com','student12@seed.example.com']);
-- the hashes copied from the source must not survive a failed build: replaced by an unusable value until the demo logins are set
update users set password_hash = '!', token_version = token_version + 1;
truncate operator_audit_events;
truncate llm_usage_events;   -- the operational metering is not copied; the demo has no provider usage
alter table users enable trigger user;
alter table student_metrics_eligibility enable trigger user;
alter table llm_usage_events enable trigger user;
do $$
begin
  if (select count(*) from subjects) <> 2 then raise exception 'purge: expected exactly 2 subjects'; end if;
  if exists (select 1 from subjects where name not like '[PRUEBA] %') then raise exception 'purge: foreign subject left'; end if;
  if (select count(*) from users) <> 14 then raise exception 'purge: expected exactly 14 accounts'; end if;
  if exists (select 1 from users where email not like '%@seed.example.com' or role not in ('teacher','student')) then raise exception 'purge: foreign account left'; end if;
  if exists (select 1 from conversations c where not exists (select 1 from subjects s where s.id = c.subject_id)) then raise exception 'purge: orphan conversation'; end if;
  if exists (select 1 from practice_attempts a where not exists (select 1 from users u where u.id = a.student_id)) then raise exception 'purge: orphan attempt'; end if;
  if (select count(*) from operator_audit_events) <> 0 or (select count(*) from llm_usage_events) <> 0 then raise exception 'purge: audit or metering left'; end if;
end $$;
commit;
select 'purged: subjects ' || (select count(*) from subjects) || ', accounts ' || (select count(*) from users) || ', conversations ' || (select count(*) from conversations) || ', attempts ' || (select count(*) from practice_attempts);
