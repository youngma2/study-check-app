/**
 * 11차 2번 — 아이도 프리셋을 만들고·이름을 바꾸고·지우는 SQL 함수 검증 (PGlite · PostgreSQL WASM)
 *
 *   node scripts/verify-batch11-sql.mjs        # .tmp/pgtest 처럼 @electric-sql/pglite 가 있는 곳에서
 *
 * schema.sql 전체를 실제 DB 에 한 번 실행한 뒤,
 * study_set_self_settings 가 (1) 아이가 만든 프리셋만 바꾸고 (2) 남의 것은 건드리지 않으며
 * (3) 옛 9개 인자 호출도 그대로 되는지 확인합니다.
 * 이 파일은 verify-batch11.py 가 .tmp/pgtest 로 복사해 실행합니다(네트워크·라이브 DB 무관).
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
async function expectError(name, text, params, needle) {
  try {
    await q(text, params);
    ok(name, false, '오류가 나야 하는데 성공함');
  } catch (error) {
    const msg = String(error.message || error);
    ok(name, needle ? msg.includes(needle) : true, `${error.code || ''} ${msg}`.slice(0, 140));
  }
}

await q(`create role anon nologin;`);
await q(`create role authenticated nologin;`);
await q(`create schema if not exists extensions;`);
await q(`create or replace function extensions.gen_salt(text) returns text language sql immutable as $$ select 'stub$salt'::text $$;`);
await q(`create or replace function extensions.crypt(pw text, salt text) returns text language sql immutable as $$ select 'stub$' || md5(pw) $$;`);
await db.exec(sql);
ok('schema.sql 전체 실행', true);

const fn = await q(`select proname, pg_get_function_identity_arguments(oid) as args
                      from pg_proc where proname = 'study_set_self_settings'`);
ok('study_set_self_settings 함수는 하나(옛 모양 제거)', fn.rows.length === 1, String(fn.rows.length));
ok('새 인자(p_preset_op·p_preset_label) 포함',
  fn.rows[0].args.includes('p_preset_op') && fn.rows[0].args.includes('p_preset_label'), fn.rows[0].args);

const call = (op, key, label) =>
  q(`select public.study_set_self_settings(
        'mem_child1','mem_child1', null, null, null, null, null, $1, null, $2, $3
      ) as out`, [key, op, label]);

// 옛 9개 인자 그대로(예전 앱) — 기본값으로 동작해야 합니다.
let res = await q(`select public.study_set_self_settings('mem_child1','mem_child1','예원이','중1','🦄',null,null,null,null) as out`);
let settings = res.rows[0].out.settings;
ok('옛 9개 인자 호출도 그대로 동작', settings.profileNames?.mem_child1 === '예원이' && settings.profileGrades?.mem_child1 === '중1');

// 1) 프리셋 만들기
res = await call('create', 'p_weekend1', '주말');
settings = res.rows[0].out.settings;
ok('아이가 프리셋 만들기', settings.presets?.p_weekend1?.label === '주말', JSON.stringify(settings.presets?.p_weekend1));
ok('만든 프리셋은 빈 목록', JSON.stringify(settings.presets.p_weekend1.items) === '{}');
// 기본 3개(학기중·방학·시험기간)는 앱이 늘 기본값으로 채우므로 DB 에는 생기지 않습니다.
ok('만든 프리셋 하나만 늘어남', Object.keys(settings.presets).length === 1, JSON.stringify(Object.keys(settings.presets)));
ok('다른 사람 값은 그대로', settings.profileNames.mem_child1 === '예원이');

// 2) 그 프리셋에 내 목록 넣기
const items = [
  { id: 'ri_1', title: '주말 독서록', subject: 'reading', days: [0, 6], order: 0, needParent: true },
  { id: 'ri_2', title: '주말 수학 5문제', subject: 'math', days: [6], order: 1 },
];
res = await q(`select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'p_weekend1',$1::jsonb,null,null) as out`,
  [JSON.stringify(items)]);
settings = res.rows[0].out.settings;
const own = settings.presets.p_weekend1.items.mem_child1 ?? [];
ok('새 프리셋에 기본 목록 저장', own.length === 2 && own[0].title === '주말 독서록', JSON.stringify(own.map((i) => i.title)));
ok('부모 확인·요일 유지', own[0].needParent === true && JSON.stringify(own[0].days) === '[0,6]', JSON.stringify(own[0]));

// 3) 이름 바꾸기
res = await call('rename', 'p_weekend1', '주말(토·일)');
settings = res.rows[0].out.settings;
ok('프리셋 이름 바꾸기', settings.presets.p_weekend1.label === '주말(토·일)', settings.presets.p_weekend1.label);
ok('이름을 바꿔도 목록은 그대로', (settings.presets.p_weekend1.items.mem_child1 ?? []).length === 2);

// 4) 다른 아이(부모가 정한) 목록은 건드리지 않음
await q(`update public.family_app_settings
            set settings = jsonb_set(settings, '{presets,p_weekend1,items,mem_child2}', $1::jsonb)
          where family_id = 'fam_our_home'`,
  [JSON.stringify([{ id: 'ri_9', title: '찬율 주말', subject: 'etc', days: [6], order: 0 }])]);
res = await call('rename', 'p_weekend1', '주말2');
settings = res.rows[0].out.settings;
ok('같은 프리셋의 다른 아이 목록 유지', (settings.presets.p_weekend1.items.mem_child2 ?? [])[0]?.title === '찬율 주말');

// 5) 쓰던 프리셋을 지우면 학기중으로 돌아감
await q(`update public.family_app_settings
            set settings = jsonb_set(settings, '{activePreset}', '"p_weekend1"'::jsonb)
          where family_id = 'fam_our_home'`);
res = await call('delete', 'p_weekend1', null);
settings = res.rows[0].out.settings;
ok('프리셋 지우기', settings.presets?.p_weekend1 === undefined);
ok('쓰던 프리셋을 지우면 학기중으로', settings.activePreset === 'semester', String(settings.activePreset));

// 6) 막아야 하는 것들
await expectError('기본 프리셋 이름 바꾸기 차단',
  `select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'semester',null,'rename','방학')`,
  [], '기본 프리셋');
await expectError('기본 프리셋 지우기 차단',
  `select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'vacation',null,'delete',null)`,
  [], '기본 프리셋');
await expectError('이름 없는 프리셋 만들기 차단',
  `select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'p_noname',null,'create','  ')`,
  [], '프리셋 이름');
await expectError('20자 넘는 프리셋 이름 차단',
  `select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'p_longname',null,'create','${'가'.repeat(21)}')`,
  [], '20자');
await expectError('남의 프로필 프리셋 조작 차단',
  `select public.study_set_self_settings('mem_child1','mem_child2',null,null,null,null,null,'p_other1',null,'create','몰래')`,
  [], '자기 프로필');
await expectError('이상한 프리셋 열쇠 차단',
  `select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'BIG KEY',null,'create','이상')`,
  [], '프리셋');
await expectError('없는 프리셋 이름 바꾸기 차단',
  `select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'p_ghost',null,'rename','유령')`,
  [], '찾을 수 없습니다');

// 7) 프리셋은 12개까지
for (let index = 0; index < 12; index += 1) {
  await call('create', `p_many${index}`, `많이${index}`);
}
await expectError('프리셋 12개 초과 차단',
  `select public.study_set_self_settings('mem_child1','mem_child1',null,null,null,null,null,'p_toomany',null,'create','하나더')`,
  [], '12개');

process.exit(failed === 0 ? 0 : 1);
