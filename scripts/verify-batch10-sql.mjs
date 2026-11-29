/**
 * 10차 2번 — 아이가 자기 값만 바꾸는 SQL 함수 검증 (PGlite · PostgreSQL WASM)
 *
 *   node scripts/verify-batch10-sql.mjs        # .tmp/pgtest 처럼 @electric-sql/pglite 가 있는 곳에서
 *
 * schema.sql 전체를 실제 DB 에 한 번 실행한 뒤,
 * study_set_self_settings 가 (1) 자기 키만 바꾸고 (2) 남의 것은 건드리지 않는지 확인합니다.
 * 이 파일은 verify-batch10.py 가 .tmp/pgtest 로 복사해 실행합니다(네트워크·라이브 DB 무관).
 */
import { readFileSync } from 'node:fs';
import { PGlite } from '@electric-sql/pglite';

const SCHEMA = '/workspace/study-check-app/supabase/schema.sql';
const sql = readFileSync(SCHEMA, 'utf8');
const db = new PGlite();
let failed = 0;
const ok = (name, cond, extra = '') => {
  if (!cond) failed += 1;
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}${extra ? ' — ' + extra : ''}`);
};
const q = (text, params) => db.query(text, params);
async function expectError(name, text, code) {
  try {
    await q(text);
    ok(name, false, '오류가 나야 하는데 성공함');
  } catch (error) {
    const msg = String(error.message || error);
    ok(name, code ? msg.includes(code) || String(error.code || '') === code : true, `${error.code || ''} ${msg}`.slice(0, 120));
  }
}

await q(`create role anon nologin;`);
await q(`create role authenticated nologin;`);
await q(`create schema if not exists extensions;`);
await q(`create or replace function extensions.gen_salt(text) returns text language sql immutable as $$ select 'stub$salt'::text $$;`);
await q(`create or replace function extensions.crypt(pw text, salt text) returns text language sql immutable as $$ select 'stub$' || md5(pw) $$;`);
await db.exec(sql);
ok('schema.sql 전체 실행', true);

const fn = await q(`select proname from pg_proc where proname = 'study_set_self_settings'`);
ok('study_set_self_settings 함수 생성', fn.rows.length === 1);

const pin = { salt: 'a1b2c3d4e5f6a7b8', hash: 'a1b2c3d4e5f6a7b8a1b2c3d4e5f6a7b8' };

let res = await q(`select public.study_set_self_settings('mem_child1','mem_child1','예원이','중2','🦄',null,null,null,null) as out`);
let settings = res.rows[0].out.settings;
ok('아이 닉네임 저장', settings.profileNames?.mem_child1 === '예원이', JSON.stringify(settings.profileNames));
ok('아이 학년 저장', settings.profileGrades?.mem_child1 === '중2');
ok('아이 아이콘 저장', settings.profileEmoji?.mem_child1 === '🦄');

const items = [
  { id: 'ri_1', title: '수학 문제집', subject: 'math', days: [1, 3, 5], order: 0, needParent: true },
  { id: 'ri_2', title: '영어 단어', subject: 'english', days: [1, 2, 3, 4, 5], order: 1 },
];
res = await q(`select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'semester',$1::jsonb) as out`, [JSON.stringify(items)]);
settings = res.rows[0].out.settings;
const own = settings.presets?.semester?.items?.mem_child1 ?? [];
ok('아이 기본 목록 저장', own.length === 2, JSON.stringify(own.map((item) => item.title)));
ok('요일·순서·부모확인 유지', JSON.stringify(own[0].days) === '[1,3,5]' && own[0].order === 0 && own[0].needParent === true,
  JSON.stringify(own[0]));
ok('다른 사람 항목은 만들지 않음', settings.presets.semester.items.mem_child2 === undefined);

await q(`insert into public.family_app_settings (family_id, settings) values ('fam_our_home', $1::jsonb)
          on conflict (family_id) do update set settings = excluded.settings`, [JSON.stringify({
  ...settings,
  burstPercent: 50,
  profileNames: { ...settings.profileNames, mem_child2: '찬율이' },
})]);
res = await q(`select public.study_set_self_settings('mem_child1','mem_child1',null,'중3',null,null,null,null,null) as out`);
settings = res.rows[0].out.settings;
ok('부모가 둔 다른 아이 값 유지', settings.profileNames.mem_child2 === '찬율이' && settings.burstPercent === 50);
ok('아이 변경분 반영', settings.profileGrades.mem_child1 === '중3' && settings.profileNames.mem_child1 === '예원이');

res = await q(`select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,$1::jsonb,'set',null,null) as out`, [JSON.stringify(pin)]);
settings = res.rows[0].out.settings;
ok('아이 PIN 해시 저장', settings.profilePins?.mem_child1?.salt === pin.salt && settings.profilePins?.mem_child1?.hash === pin.hash);
res = await q(`select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,'clear',null,null) as out`);
settings = res.rows[0].out.settings;
ok('아이 PIN 지우기', settings.profilePins?.mem_child1 === undefined);

await expectError('남의 프로필 변경 차단', `select public.study_set_self_settings('mem_child1','mem_child2','몰래',null,null,null,null,null,null)`, '자기 프로필');
await expectError('없는 사용자 차단', `select public.study_set_self_settings('mem_nobody','mem_nobody',null,null,null,null,null,null,null)`, '사용자를 찾을 수 없습니다');
await expectError('이상한 프리셋 이름 검사', `select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'bad key','[]'::jsonb)`, '프리셋');
await expectError('PIN 형식 검사', `select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,'{"salt":"x","hash":"y"}'::jsonb,'set',null,null)`, 'PIN');
await expectError('닉네임 20자 제한', `select public.study_set_self_settings('mem_child1','mem_child1', '${'가'.repeat(21)}',null,null,null,null,null,null)`, '20자');

res = await q(`select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'semester','[]'::jsonb) as out`);
settings = res.rows[0].out.settings;
ok('기본 목록 비우기', settings.presets.semester.items.mem_child1 === undefined && settings.presets.semester.label === '학기중(평일)');

process.exit(failed === 0 ? 0 : 1);
