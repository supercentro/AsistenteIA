-- Demo environment, step "spread": moves the synthetic activity of the COPY to the four weeks that ended before :anchor (the last closed Sunday, UTC).
-- Only the disposable database is changed; the system clock and the application are untouched. Every rule of the application keeps holding:
--   * eligibility (forward-only) is approved before the first week; accounts, enrolments, subjects, documents and questions are older still;
--   * a conversation keeps its messages together (one shift per conversation); the attempts of one student on one document keep their order,
--     the oldest in the oldest week, so the evolution of a document spans weeks;
--   * every week of every subject has at least 5 distinct students asking (else this salt is refused and the caller tries the next one).
-- The order of the attempts of one student on one document is kept by construction ONLY up to 4 attempts (row_number by the original creation time, newest gets the newest week,
-- one week each). With 5 or more, several attempts share a week and their day and time are drawn independently, so their order may reverse (finding of the automated review of the
-- pull request). The copy used here has no such group (checked: 0 of 75 attempts); another source would need a tie-break before this script is reused.
-- Usage: psql -v anchor=YYYY-MM-DD -v salt=<text> -f spread.sql
\set ON_ERROR_STOP on
begin;
select set_config('demo.anchor', :'anchor', true) \gset
alter table users disable trigger user;
alter table student_metrics_eligibility disable trigger user;
alter table llm_usage_events disable trigger user;

create temp table cmap on commit drop as
select c.id, c.created_at as old_ts,
       get_byte(decode(md5(c.id::text || :'salt'), 'hex'), 0) as r1, get_byte(decode(md5(c.id::text || :'salt'), 'hex'), 1) as r2,
       get_byte(decode(md5(c.id::text || :'salt'), 'hex'), 2) as r3, get_byte(decode(md5(c.id::text || :'salt'), 'hex'), 3) as r4
from conversations c;
-- weight by week, newest first: 35 %, 30 %, 20 %, 15 %
alter table cmap add column new_ts timestamptz;
update cmap set new_ts = (:'anchor'::date
    - 7 * (case when r1 < 90 then 0 when r1 < 166 then 1 when r1 < 217 then 2 else 3 end)
    - (r2 % 7))::timestamp at time zone 'UTC' + make_interval(hours => 8 + r3 % 12, mins => r4 % 60);
update messages m set created_at = m.created_at - (cm.old_ts - cm.new_ts) from cmap cm where m.conversation_id = cm.id;
update conversations c set created_at = cm.new_ts from cmap cm where c.id = cm.id;

create temp table amap on commit drop as
select a.id, a.created_at as old_ts, row_number() over w as j, count(*) over (partition by a.student_id, a.document_id) as n,
       get_byte(decode(md5(a.id::text || :'salt'), 'hex'), 0) as r1, get_byte(decode(md5(a.id::text || :'salt'), 'hex'), 1) as r2,
       get_byte(decode(md5(a.id::text || :'salt'), 'hex'), 2) as r3, get_byte(decode(md5(a.id::text || :'salt'), 'hex'), 3) as r4
from practice_attempts a window w as (partition by a.student_id, a.document_id order by a.created_at, a.id);
alter table amap add column new_ts timestamptz;
update amap set new_ts = (:'anchor'::date
    - 7 * (case when n = 1 then (case when r1 < 90 then 0 when r1 < 166 then 1 when r1 < 217 then 2 else 3 end)
                else 3 - round((j - 1) * 3.0 / (n - 1))::int end)
    - (r2 % 7))::timestamp at time zone 'UTC' + make_interval(hours => 8 + r3 % 12, mins => r4 % 60);
update practice_attempts a set created_at = am.new_ts from amap am where a.id = am.id;

-- older records: all before the Monday of the oldest week (anchor - 27)
update student_metrics_eligibility set approved_at = (:'anchor'::date - 30)::timestamp at time zone 'UTC' + interval '9 hours';
update users set created_at = (:'anchor'::date - 40)::timestamp at time zone 'UTC' + interval '10 hours',
                 consent_accepted_at = case when consent_accepted_at is not null then (:'anchor'::date - 39)::timestamp at time zone 'UTC' + interval '10 hours' end,
                 consent_withdrawn_at = null, consent_withdrawn_version = null;
update enrollments set created_at = (:'anchor'::date - 35)::timestamp at time zone 'UTC' + interval '11 hours';
update subjects set created_at = (:'anchor'::date - 38)::timestamp at time zone 'UTC' + interval '9 hours', last_unenrolment_at = null;
update documents set created_at = (:'anchor'::date - 37)::timestamp at time zone 'UTC' + interval '10 hours';
update document_chunks set created_at = (:'anchor'::date - 37)::timestamp at time zone 'UTC' + interval '10 hours';
update document_topic_sets set ranges_changed_at = (:'anchor'::date - 37)::timestamp at time zone 'UTC' + interval '10 hours';
update ingestion_jobs set created_at = (:'anchor'::date - 37)::timestamp at time zone 'UTC' + interval '10 hours',
                          updated_at = (:'anchor'::date - 37)::timestamp at time zone 'UTC' + interval '10 hours',
                          available_at = (:'anchor'::date - 37)::timestamp at time zone 'UTC' + interval '10 hours';
update practice_questions set created_at = (:'anchor'::date - 28)::timestamp at time zone 'UTC' + interval '12 hours',
                              updated_at = (:'anchor'::date - 28)::timestamp at time zone 'UTC' + interval '12 hours';
update student_subject_preferences set created_at = (:'anchor'::date - 20)::timestamp at time zone 'UTC', updated_at = (:'anchor'::date - 20)::timestamp at time zone 'UTC';

-- The substitute model of the scenario writes answers with no citation marker, so the application would read every answer as "retrieved" and the topic
-- ranking and the learning signals would stay empty. In the COPY only, the stored ranks are written at the end of the answer as the markers a real model
-- uses ("[1, 2]"), so the application derives "cited" from them exactly as it does for a real answer. About one answer in six keeps no marker, to show both states.
update messages m set content = m.content || ' [' || r.ranks || ']'
from (select ms.message_id, string_agg(ms.rank::text, ', ' order by ms.rank) as ranks from message_sources ms group by ms.message_id) r
where m.id = r.message_id and m.role = 'assistant' and m.content !~ '\[[0-9]'
  and get_byte(decode(md5(m.id::text || :'salt'), 'hex'), 5) % 6 <> 0;

alter table users enable trigger user;
alter table student_metrics_eligibility enable trigger user;
alter table llm_usage_events enable trigger user;

create temp table weekly on commit drop as
select s.name as subject, (date_trunc('week', c.created_at at time zone 'UTC'))::date as week_start, count(*) as questions, count(distinct c.student_id) as students
from conversations c join subjects s on s.id = c.subject_id group by 1, 2;
do $$
begin
  if exists (select 1 from weekly where students < 5) or (select count(*) from weekly) <> 8 then
    raise exception 'spread: a week has fewer than 5 distinct students or is empty (salt refused)';
  end if;
  if exists (select 1 from messages m join conversations c on c.id = m.conversation_id where m.created_at < c.created_at) then raise exception 'spread: a message precedes its conversation'; end if;
  if exists (select 1 from conversations c join student_metrics_eligibility e on e.student_id = c.student_id where c.created_at < e.approved_at) then raise exception 'spread: activity before approval'; end if;
  if exists (select 1 from practice_attempts a join practice_questions q on q.document_id = a.document_id where a.created_at < q.created_at) then raise exception 'spread: attempt before its questions'; end if;
  if exists (select 1 from conversations where created_at >= (current_setting('demo.anchor')::date + 1)::timestamp at time zone 'UTC') then raise exception 'spread: activity after the anchor week'; end if;
  if exists (select 1 from messages where created_at >= (current_setting('demo.anchor')::date + 1)::timestamp at time zone 'UTC') then raise exception 'spread: a message after the anchor week'; end if;
  if exists (select 1 from practice_attempts where created_at >= (current_setting('demo.anchor')::date + 1)::timestamp at time zone 'UTC') then raise exception 'spread: an attempt after the anchor week'; end if;
end $$;
select subject, week_start, questions, students from weekly order by 1, 2;
commit;
