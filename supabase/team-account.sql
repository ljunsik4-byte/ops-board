-- My Ops Desk: 팀 공용 계정 권한 (2026-12-27)
-- 먼저 Supabase > Authentication > Users > Add user 로 팀 계정을 만들고, 아래 '팀계정@주소' 두 곳을 그 이메일로 바꾼 뒤(실제 주소는 이 공개 저장소에 적지 않기),
-- SQL Editor > New query 에 이 파일 전체를 붙여 넣고 Run. 여러 번 실행해도 됩니다.
-- 팀 계정: Dashboard·Check·Map·AIP에 필요한 자료만 읽기. 쓰기는 Check 캡처 올리기(mod_team_upload)만.
-- 저장된 자료는 바꾸지 않습니다. 맨 끝에서 팀 계정으로 직접 읽어 보고, 허용하지 않은 자료가 하나라도 보이면 전부 되돌립니다.
begin;

do $$
declare o uuid; t uuid;
begin
  select id into t from auth.users where email = '팀계정@주소';
  if t is null then raise exception '팀 계정이 없습니다. Authentication > Users 에서 팀계정@주소 을 먼저 만들어 주세요.'; end if;
  -- 저장소 주인 = 자료를 가장 많이 가진 계정
  select owner into o from public.entries group by owner order by count(*) desc limit 1;
  if o is null or o = t then raise exception '저장소 주인 계정을 찾지 못했습니다.'; end if;
  update auth.users set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb) - 'mod_role' where raw_app_meta_data ? 'mod_role' and id not in (o, t);
  update auth.users set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb) || '{"mod_role":"owner"}' where id = o;
  update auth.users set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb) || '{"mod_role":"team"}' where id = t;
end $$;

-- 역할은 본인이 바꿀 수 없는 app_metadata에서만 읽음(이메일을 바꿔도 역할은 그대로)
create or replace function public.mod_role() returns text language sql stable security definer set search_path = '' as
$$ select raw_app_meta_data ->> 'mod_role' from auth.users where id = auth.uid() $$;
create or replace function public.mod_owner() returns uuid language sql stable security definer set search_path = '' as
$$ select id from auth.users where raw_app_meta_data ->> 'mod_role' = 'owner' limit 1 $$;
revoke all on function public.mod_role(), public.mod_owner() from public, anon;
grant execute on function public.mod_role(), public.mod_owner() to authenticated;

-- 팀 읽기: 허용하는 종류만 적음. 새 종류가 생겨도 여기에 넣기 전에는 팀에 보이지 않음
drop policy if exists "team read entries" on public.entries;
create policy "team read entries" on public.entries for select to authenticated using (
  (select public.mod_role()) = 'team' and owner = (select public.mod_owner()) and (
    (type in ('notam','notice','altn') and left(coalesce(data ->> 'owner', ''), 2) <> '__' and coalesce(data ->> 'hidden', '') <> 'true')
    or (type = 'notice' and data ->> 'owner' in ('__fpl__', '__firhit__', '__firmap__', '__xchk__', '__xres__'))));

-- 코멘트: 자동 NOTAM, AIP, 그리고 팀이 볼 수 있는 항목에 달린 것만(entries 조건은 위 규칙을 그대로 따름)
drop policy if exists "team read comments" on public.comments;
create policy "team read comments" on public.comments for select to authenticated using (
  (select public.mod_role()) = 'team' and owner = (select public.mod_owner()) and (
    rec ~ '^((ack|new|link):)?auto:' or rec ~ '^((ack|edit):)?[0-9]{4}-[A-Z]'
    or exists (select 1 from public.entries e where e.id::text = comments.rec)));

drop policy if exists "team read settings" on public.settings;
create policy "team read settings" on public.settings for select to authenticated using (
  (select public.mod_role()) = 'team' and owner = (select public.mod_owner()));

-- 팀 쓰기 금지(기존 "own …" 규칙이 자기 이름의 줄을 쓰게 두므로 따로 막음)
do $$
declare x text; c text;
begin
  foreach x in array array['entries', 'comments', 'settings'] loop
    execute format('drop policy if exists "team no insert" on public.%I', x);
    execute format('drop policy if exists "team no update" on public.%I', x);
    execute format('drop policy if exists "team no delete" on public.%I', x);
    execute format('create policy "team no insert" on public.%I as restrictive for insert to authenticated with check ((select public.mod_role()) is distinct from ''team'')', x);
    execute format('create policy "team no update" on public.%I as restrictive for update to authenticated using ((select public.mod_role()) is distinct from ''team'')', x);
    execute format('create policy "team no delete" on public.%I as restrictive for delete to authenticated using ((select public.mod_role()) is distinct from ''team'')', x);
  end loop;
  -- 그 밖의 표는 읽기까지 모두 막음
  for x in select k.relname from pg_class k where k.relnamespace = 'public'::regnamespace and k.relkind in ('r', 'p') and k.relrowsecurity and k.relname not in ('entries', 'comments', 'settings') loop
    execute format('drop policy if exists "team none" on public.%I', x);
    execute format('create policy "team none" on public.%I as restrictive for all to authenticated using ((select public.mod_role()) is distinct from ''team'')', x);
  end loop;
end $$;

-- 인물 트래커 파일(Storage)은 읽기·쓰기 모두 막음
drop policy if exists "team no files" on storage.objects;
create policy "team no files" on storage.objects as restrictive for all to authenticated
  using ((select public.mod_role()) is distinct from 'team') with check ((select public.mod_role()) is distinct from 'team');

-- 팀 캡처 올리기: 캡처 줄만, 주인 이름으로 저장(미니PC 자동 검수가 그대로 읽음). 주인이 올린 묶음에는 끼워 넣지 못함
create or replace function public.mod_team_upload(p_batch text, p_title text, p_w int, p_h int, p_thumb text, p_img text)
returns void language plpgsql security definer set search_path = '' as $$
declare o uuid := public.mod_owner();
begin
  if public.mod_role() is distinct from 'team' or o is null then raise exception '팀 계정만 쓸 수 있습니다'; end if;
  if coalesce(p_batch, '') !~ '^[A-Za-z0-9]{6,40}$' then raise exception '묶음 이름이 올바르지 않습니다'; end if;
  if coalesce(p_img, '') !~ '^data:image/(png|jpeg|webp);base64,' or length(p_img) > 3600000 then raise exception '캡처 형식이나 크기가 올바르지 않습니다'; end if;
  if coalesce(p_thumb, '') !~ '^data:image/(png|jpeg|webp);base64,' or length(p_thumb) > 300000 then raise exception '미리보기 형식이 올바르지 않습니다'; end if;
  if exists (select 1 from public.entries e where e.owner = o and e.data ->> 'owner' in ('__xchk__', '__xres__') and e.data ->> 'batch' = p_batch and e.data ->> 'by' is distinct from 'team')
    then raise exception '이미 있는 묶음입니다'; end if;
  insert into public.entries (owner, type, data) values (o, 'notice', jsonb_build_object('owner', '__xchk__', 'by', 'team', 'batch', p_batch,
    'title', left(coalesce(p_title, ''), 120), 'date', now(), 'w', p_w, 'h', p_h, 'thumb', p_thumb, 'img', p_img));
end $$;
revoke all on function public.mod_team_upload(text, text, int, int, text, text) from public, anon;
grant execute on function public.mod_team_upload(text, text, int, int, text, text) to authenticated;

-- 확인: 팀 계정이 되어 실제로 읽어 봄. 허용하지 않은 것이 보이거나 쓸 수 있으면 오류를 내고 전부 되돌림
do $$
declare t uuid; o uuid := public.mod_owner(); me text := current_user; x record; n bigint; bad bigint; vis jsonb; ks jsonb; cv bigint; cb bigint; sv bigint; fv bigint; w text := ''; res jsonb;
begin
  select id into t from auth.users where raw_app_meta_data ->> 'mod_role' = 'team';
  perform set_config('request.jwt.claims', json_build_object('sub', t, 'role', 'authenticated')::text, true);
  perform set_config('request.jwt.claim.sub', t::text, true);
  execute 'set local role authenticated';
  select coalesce(jsonb_object_agg(k, c), '{}') into vis from (select type || ' ' || case when left(coalesce(data ->> 'owner', ''), 2) = '__' then data ->> 'owner' else '일반' end k, count(*) c from public.entries group by 1) q;
  select count(*), count(*) filter (where rec like 'chk:%') into cv, cb from public.comments;
  select count(*) into sv from public.settings;
  select count(*) into fv from storage.objects;
  begin insert into public.entries (type, data) values ('todo', '{}'); w := w || ' 항목 쓰기'; exception when others then null; end;
  begin insert into public.comments (rec, text) values ('auto:x', 'x'); w := w || ' 코멘트 쓰기'; exception when others then null; end;
  begin insert into public.settings (routes) values ('[]'); w := w || ' 설정 쓰기'; exception when others then null; end;
  update public.entries set updated_at = updated_at; get diagnostics n = row_count; if n > 0 then w := w || ' 항목 수정'; end if;
  delete from public.comments; get diagnostics n = row_count; if n > 0 then w := w || ' 코멘트 삭제'; end if;
  delete from public.entries; get diagnostics n = row_count; if n > 0 then w := w || ' 항목 삭제'; end if;
  update public.settings set updated_at = updated_at; get diagnostics n = row_count; if n > 0 then w := w || ' 설정 수정'; end if;
  for x in select k.oid::regclass::text f, k.relname from pg_class k where k.relnamespace = 'public'::regnamespace and k.relkind in ('r', 'p', 'v', 'm') and k.relname not in ('entries', 'comments', 'settings') and has_table_privilege(k.oid, 'select') loop
    execute 'select count(*) from ' || x.f into n; if n > 0 then w := w || ' ' || x.relname || ' 표가 보임'; end if;
  end loop;
  execute format('set local role %I', me);
  perform set_config('request.jwt.claims', '', true); perform set_config('request.jwt.claim.sub', '', true);
  if w <> '' then raise exception '팀 계정에 막혀야 할 것이 열려 있어 되돌립니다:%', w; end if;
  if fv > 0 then raise exception '트래커 파일이 팀 계정에 보여 되돌립니다(%건)', fv; end if;
  if cb > 0 then raise exception '점검 기록 코멘트가 팀 계정에 보여 되돌립니다'; end if;
  select coalesce(jsonb_object_agg(k, c), '{}') into ks from (select type || ' ' || case when left(coalesce(data ->> 'owner', ''), 2) = '__' then data ->> 'owner' else '일반' end k, count(*) c from public.entries where owner = o group by 1) q;
  select count(*) into bad from jsonb_object_keys(vis) k where k not in ('notam 일반', 'notice 일반', 'altn 일반', 'notice __fpl__', 'notice __firhit__', 'notice __firmap__', 'notice __xchk__', 'notice __xres__');
  if bad > 0 then raise exception '허용하지 않은 항목이 팀 계정에 보여 되돌립니다: %', vis; end if;
  select coalesce(jsonb_agg(jsonb_build_object('항목', k, '전체', (ks ->> k)::bigint, '팀', coalesce((vis ->> k)::bigint, 0)) order by (vis ->> k) is null, k), '[]') into res from jsonb_object_keys(ks) k;
  res := res || jsonb_build_object('항목', '코멘트', '전체', (select count(*) from public.comments where owner = o), '팀', cv);
  res := res || jsonb_build_object('항목', 'Settings 노선', '전체', (select count(*) from public.settings where owner = o), '팀', sv);
  res := res || jsonb_build_object('항목', '트래커 파일', '전체', (select count(*) from storage.objects), '팀', fv);
  perform set_config('mod.result', res::text, false);
end $$;
commit;
select e ->> '항목' as 항목, (e ->> '전체')::bigint as 전체, (e ->> '팀')::bigint as 팀에_보임
from jsonb_array_elements(current_setting('mod.result')::jsonb) with ordinality t(e, n) order by n;
