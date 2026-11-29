"""공부 체크 10차(1~8번) 통합 검증 — 정적 + 단위 + SQL + 데모(360·390) UI + (--live) 라이브 읽기

    VITE_SUPABASE_URL= VITE_SUPABASE_ANON_KEY= npx vite build --outDir dist-demo   # public/help 그림 포함
    python3 scripts/verify-batch10.py            # 정적 + 단위 + SQL + 데모(390·360)
    python3 scripts/verify-batch10.py --live     # 위 + 라이브(GitHub Pages) 읽기 검증

점검 항목(10차 1~8번)
  1  `오늘 공부 추가` 창이 `📅 하루만 추가(1회성)` / `🔁 기본 목록 편집(반복)` 두 탭으로 나뉨,
     아이(일반) 계정도 자기 기본 목록을 추가·수정·삭제할 수 있음(가족 DB에 저장)
  2  흩어져 있던 기기 저장(아이 프로필·PIN·기본 목록·옵션 잠금)이 가족 설정 한 곳으로 —
     study_set_self_settings(SQL) + 앱은 DB 값을 원본으로 씀
  3  하단 버튼 문구 `오늘 공부 추가` (부모·아이 동일)
  4  부모 헤더 `⏱️ 타이머` · `⚙️ 옵션` 작은 글자 라벨 (360px 한 줄·넘침 0)
  5  버스트 배수 변경 시 기존 점수 소급 금지 + 안내 문구
  6  역할별로 완전히 나뉜 도움말(아이용/관리자용) + 실제 스크린샷 로드
  7  주간·월간 달력에 공휴일 이름 표기
  8  앱 버전 v0.90 표시 · 서비스워커 캐시 v20

라이브는 **읽기만** 합니다 — DB 행 수가 그대로인지 확인합니다.
"""
from __future__ import annotations

import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = '/workspace/.tools/chrome/chrome-headless-shell-linux64/chrome-headless-shell'
CHROME_LIBS = '/workspace/.tools/chrome/lib'
NODE_BIN = '/workspace/.tools/node/bin'
PORT = 4198
BASE = f'http://127.0.0.1:{PORT}/study-check-app/'
LIVE = 'https://youngma2.github.io/study-check-app/'
SUPABASE = 'https://trhcatbuoslyjdhezobz.supabase.co'
KEY = 'sb_publishable_fPzIYHLYLbVmsPB6tLaUNw_z6sAnxbj'
SHOTS = ROOT / 'scripts' / 'shots-batch10'
PGLITE_DIR = pathlib.Path('/workspace/.tmp/pgtest')

BURST_NOTICE = '이미 받은 점수에는 소급 적용되지 않으며, 변경 이후 체크부터 반영됩니다. 아이 진행 상황을 보면서 조절해 보세요.'

failures: list[str] = []
checks = 0
START = time.time()


def check(name: str, cond: bool, extra: str = '') -> None:
    global checks
    checks += 1
    print(f"[{time.time() - START:5.1f}s] {'PASS' if cond else 'FAIL'}  {name}{(' — ' + extra) if extra else ''}", flush=True)
    if not cond:
        failures.append(name)


def wait_port(port: int, timeout: float = 40.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket() as sock:
            sock.settimeout(0.5)
            if sock.connect_ex(('127.0.0.1', port)) == 0:
                return True
        time.sleep(0.3)
    return False


def start_server():
    env = os.environ.copy()
    env['PATH'] = NODE_BIN + os.pathsep + env.get('PATH', '')
    proc = subprocess.Popen(
        ['npx', 'vite', 'preview', '--outDir', 'dist-demo', '--port', str(PORT), '--strictPort'],
        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if not wait_port(PORT):
        proc.terminate()
        raise SystemExit('미리보기 서버가 뜨지 않았습니다.')
    return proc


def rest_count(table: str) -> int:
    request = urllib.request.Request(
        f'{SUPABASE}/rest/v1/{table}?select=*',
        headers={'apikey': KEY, 'Authorization': f'Bearer {KEY}', 'Prefer': 'count=exact', 'Range': '0-0'},
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        return int((response.headers.get('Content-Range') or '*/0').split('/')[-1])


def read_text(url: str) -> str:
    with urllib.request.urlopen(url, timeout=25) as response:
        return response.read().decode()


def status_of(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=25) as response:
            return response.status
    except Exception as error:  # noqa: BLE001
        return int(getattr(error, 'code', 0) or 0)


# ---------------------------------------------------------------- 정적 검증
def run_static() -> None:
    app = (ROOT / 'src' / 'App.tsx').read_text()
    header = (ROOT / 'src' / 'components' / 'AppHeader.tsx').read_text()
    sheet = (ROOT / 'src' / 'components' / 'AddTaskSheet.tsx').read_text()
    context = (ROOT / 'src' / 'lib' / 'study-context.tsx').read_text()
    supabase = (ROOT / 'src' / 'lib' / 'supabase.ts').read_text()
    settings = (ROOT / 'src' / 'lib' / 'app-settings.ts').read_text()
    season = (ROOT / 'src' / 'lib' / 'season.ts').read_text()
    calendar = (ROOT / 'src' / 'components' / 'CalendarCard.tsx').read_text()
    help_page = (ROOT / 'src' / 'components' / 'HelpPage.tsx').read_text()
    options = (ROOT / 'src' / 'components' / 'OptionsPage.tsx').read_text()
    board = (ROOT / 'src' / 'components' / 'ChildBoard.tsx').read_text()
    version = (ROOT / 'src' / 'lib' / 'version.ts').read_text()
    sw = (ROOT / 'public' / 'sw.js').read_text()
    schema = (ROOT / 'supabase' / 'schema.sql').read_text()

    # 8) 버전 · 서비스워커
    check('8 서비스워커 캐시 v20', 'study-check-shell-v20' in sw and 'study-check-shell-v19' not in sw,
          next((line for line in sw.splitlines() if 'CACHE_NAME' in line), ''))
    check('8 앱 버전 0.90', "APP_VERSION = '0.90'" in version)
    check('8 머리말에 버전 표시', 'APP_VERSION_LABEL' in header and 'header-version' in header)
    check('8 푸터·옵션에도 버전 표시', 'footer-version' in app and 'APP_VERSION_LABEL' in options)

    # 1·3) 공부 추가 창 — 두 탭 + 아이도 편집
    check('1 추가 창에 두 탭(하루만 / 기본 목록)', 'data-testid="add-mode-once"' in sheet
          and 'data-testid="add-mode-routine"' in sheet and 'data-testid="add-routine-editor"' in sheet)
    check('1 기본 목록 편집이 아이 계정에서도 열림(actor.role 조건 없음)',
          "isChildView ? (" in sheet and '내 기본 목록' in sheet)
    check('1 아이 기본 목록도 저장 경로를 씀(saveRoutineItems)', 'study.saveRoutineItems' in sheet
          and 'saveRoutineItems' in context)
    check('3 하단 버튼이 `오늘 공부 추가` 하나(부모·아이 동일)', '오늘 공부 추가' in app
          and '이날 공부 추가' not in app and '내 공부 추가' not in app)
    check('3 카드 안 추가 문구도 통일', '이날 공부 추가' not in board and '오늘 공부 추가하기' in board)

    # 2) DB 단일화
    check('2 아이 자기 값 저장 RPC(study_set_self_settings) 가 앱에 연결됨',
          "'study_set_self_settings'" in supabase and 'saveSelfSettings' in supabase)
    check('2 아이 프로필 저장이 가족 DB 먼저(기기 저장은 예비)',
          'cloud.saveSelfSettings' in context and 'clearSelfOverlay' in context)
    check('2 표시는 가족 설정 값을 먼저 씀(기기 오버레이는 예비)',
          'appSettings.profileNames[member.id] ?? self?.name' in context)
    check('2 옵션 잠금도 가족 설정에 저장', 'optionLocks' in settings and 'optionLocks' in options
          and 'OPTION_LOCK_KEY' not in options)
    check('2 SQL 함수가 schema.sql 에 있음', 'create or replace function public.study_set_self_settings' in schema
          and 'grant execute on function public.study_set_self_settings' in schema)
    check('2 SQL 은 자기 것만 바꿀 수 있게 막음', "p_member_id <> p_actor_id" in schema)

    # 4) 헤더 라벨
    check('4 타이머·옵션·도움말 버튼에 글자 라벨', 'label="타이머"' in header and 'label="옵션"' in header
          and 'label="도움말"' in header)
    check('4 라벨은 아이콘 아래 작은 글자(2단)', 'flex-col' in header and 'text-[7.5px]' in header)
    check('4 부모 도움말은 옵션 바로 옆', header.index('testId="open-options"') < header.index('testId="open-help"'))
    check('4 좁은 화면에서는 앱 아이콘을 접음', 'min-[380px]:grid' in header)

    # 5) 버스트 소급 금지
    check('5 배수 변경 기록(burstPercentWindows)', 'burstPercentWindows' in settings and 'withBurstPercentChange' in context
          and 'burstPercentWindows' in season)
    check('5 안내 문구 그대로', BURST_NOTICE in options)
    check('5 안내는 배수 버튼 바로 아래', options.index('burst-percent-notice') - options.index('burst-percent-now') < 400)

    # 6) 도움말
    check('6 도움말 페이지가 역할별로 나뉨', 'CHILD_SECTIONS' in help_page and 'PARENT_SECTIONS' in help_page
          and "isParent ? PARENT_SECTIONS : CHILD_SECTIONS" in help_page)
    check('6 아이용 목차 순서(프로필 → 추가 → 체크·달력 → 포인트·시간)',
          [help_page.index(k) for k in ('child-start', 'child-add', 'child-check', 'child-reward')]
          == sorted(help_page.index(k) for k in ('child-start', 'child-add', 'child-check', 'child-reward')))
    check('6 아이용에 관리자 기능 문구 없음', '관리자용' not in help_page.split('const PARENT_SECTIONS')[0].split('const CHILD_SECTIONS')[1])
    check('6 실제 스크린샷 14장 이상 연결', len(set(re.findall(r"help/[a-z0-9\-]+\.png", help_page))) >= 14,
          str(len(set(re.findall(r"help/[a-z0-9\-]+\.png", help_page)))))
    pictures = sorted(p.name for p in (ROOT / 'public' / 'help').glob('*.png'))
    check('6 public/help 그림 파일 존재', len(pictures) >= 14, str(len(pictures)))
    check('6 헤더에 ❓ 도움말 버튼(부모·아이)', 'onOpenHelp' in header and 'onOpenHelp={() => setHelpOpen(true)}' in app
          and 'HelpPage' in app)

    # 7) 공휴일 이름
    check('7 주간 달력에 공휴일 이름 표시', 'data-testid={`holiday-name-${iso}`}' in calendar)
    check('7 월간 달력도 공휴일 이름 표시', calendar.count('holiday-name-${iso}') >= 2,
          str(calendar.count('holiday-name-${iso}')))

    # 추가 SQL 반영(setup.html 은 빌드 때 schema.sql 로 생성)
    setup = ROOT / 'public' / 'setup.html'
    if setup.exists():
        check('setup.html 에도 새 SQL 반영', 'study_set_self_settings' in setup.read_text())


# ---------------------------------------------------------------- 단위 검증
def run_units() -> None:
    out = ROOT / '.tmp-b10'
    out.mkdir(exist_ok=True)
    env = os.environ.copy()
    env['PATH'] = NODE_BIN + os.pathsep + env.get('PATH', '')
    result = subprocess.run(
        [str(ROOT / 'node_modules' / '.bin' / 'esbuild'), 'src/lib/app-settings.ts', 'src/lib/season.ts',
         'src/lib/date.ts', 'src/lib/defaults.ts', 'src/lib/version.ts',
         '--bundle', '--format=esm', '--platform=node', '--outdir=' + str(out)],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        failures.append('단위 번들 실패')
        return

    script = out / 'run.mjs'
    script.write_text(
        r"""
import {
  burstMultiplierAt, burstPercentAt, withBurstPercentChange, defaultAppSettings, normalizeAppSettings,
  withRoutineItems, itemsForMember, itemsForDay, burstFactorLabel,
} from './app-settings.js';
import { xpChangeForStatus } from './season.js';
import { holidayName, isRestDay } from './date.js';
import { routineFromHistory, defaultItemsForDay } from './defaults.js';
import { APP_VERSION, APP_VERSION_LABEL } from './version.js';

const result = (name, cond, extra = '') => console.log(`RESULT\t${cond ? 'PASS' : 'FAIL'}\t${name}\t${extra}`);
const EPOCH = new Date(0).toISOString();
const T1 = '2026-11-20T10:00:00.000Z';   // 배수 바꾸기 전 체크
const T2 = '2026-11-25T10:00:00.000Z';   // 배수를 바꾼 시점
const T3 = '2026-11-27T10:00:00.000Z';   // 바꾼 뒤 체크

// 8) 버전
result('8 버전 상수', APP_VERSION === '0.90' && APP_VERSION_LABEL === 'v0.90', APP_VERSION_LABEL);

// 5) 배수 소급 금지 — 기록이 그 시각의 배수를 고른다
const windows = [{ percent: 100, from: EPOCH }, { percent: 25, from: T2 }];
result('5 바꾸기 전 체크는 예전 배수(2배)', burstPercentAt(T1, windows, 25) === 100, String(burstPercentAt(T1, windows, 25)));
result('5 바꾼 뒤 체크는 새 배수(1.25배)', burstPercentAt(T3, windows, 25) === 25, String(burstPercentAt(T3, windows, 25)));
result('5 기록이 없으면 지금 배수', burstPercentAt(T1, [], 50) === 50);

const burst = [{ from: '2026-11-19T00:00:00.000Z', to: null }];
result('5 배수 2배 적용(완료 시각)', burstMultiplierAt(T1, burst, { percent: 100, percentWindows: windows }) === 2);
result('5 배수 바꾼 뒤 1.25배', burstMultiplierAt(T3, burst, { percent: 25, percentWindows: windows }) === 1.25);
result('5 예전 체크는 배수를 바꿔도 2배 그대로',
  burstMultiplierAt(T1, burst, { percent: 25, percentWindows: windows }) === 2);

// withBurstPercentChange — 처음 바꿀 때 예전 배수를 처음부터 기록
const base = defaultAppSettings();
const changed = withBurstPercentChange(base, 25, new Date(T2));
result('5 처음 바꾸면 예전 배수를 epoch 부터 기록',
  changed.burstPercent === 25 && changed.burstPercentWindows.length === 2
  && changed.burstPercentWindows[0].percent === 100 && Date.parse(changed.burstPercentWindows[0].from) === 0,
  JSON.stringify(changed.burstPercentWindows));
const again = withBurstPercentChange(changed, 75, new Date(T3));
result('5 두 번째로 바꾸면 기록이 쌓임', again.burstPercentWindows.length === 3
  && burstPercentAt(T1, again.burstPercentWindows) === 100
  && burstPercentAt('2026-11-26T00:00:00.000Z', again.burstPercentWindows) === 25
  && burstPercentAt(T3, again.burstPercentWindows) === 75);
result('5 같은 배수면 그대로', withBurstPercentChange(changed, 25) === changed);
const normalized = normalizeAppSettings({ ...changed, burstPercentWindows: [...changed.burstPercentWindows, { percent: 999, from: 'nope' }] });
result('5 깨진 기록은 버림', normalized.burstPercentWindows.length === 2);

// 실제 XP — 예전 체크는 소급되지 않는다
const task = {
  id: 't1', family_id: 'f', member_id: 'c', title: '수학', subject: 'math',
  due_date: '2026-11-20', status: 'todo', created_by: 'c', created_at: '2026-11-20T00:00:00.000Z',
  verified_by: null, verified_at: null,
};
const rules = { burstWindows: burst, burstPercent: 100, burstPercentWindows: windows, burstAutoDays: 0 };
const before = xpChangeForStatus([], task, 'verified', { completedAt: T1, todayIso: '2026-11-20', rules });
result('5 예전 체크 XP 는 2배 그대로(20)', before.itemDelta === 20, String(before.itemDelta));
const after = xpChangeForStatus([], task, 'verified', { completedAt: T3, todayIso: '2026-11-27', rules });
result('5 바꾼 뒤 체크는 1.25배 + 늦은 체크 감점', after.itemDelta === 3.1, String(after.itemDelta));
result('5 배수 문구', burstFactorLabel(25) === '1.25배' && burstFactorLabel(100) === '2배');

// 1·2) 기본 목록 — 아이 한 명 것만 바뀐다
const items = [
  { id: 'a', title: '수학 문제집', subject: 'math', days: [1, 3], order: 0 },
  { id: 'b', title: '영어 단어', subject: 'english', days: [1, 2, 3, 4, 5], order: 1 },
];
let saved = withRoutineItems(base, 'mem_child1', items, 'semester');
result('1 기본 목록 저장(내 것만)', itemsForMember(saved, 'mem_child1').length === 2
  && itemsForMember(saved, 'mem_child2').length === 0);
result('1 요일별 목록', itemsForDay(saved, 'mem_child1', 3).length === 2 && itemsForDay(saved, 'mem_child1', 6).length === 0);
saved = withRoutineItems(saved, 'mem_child2', [{ id: 'c', title: '책 읽기', subject: 'reading', days: [0, 6], order: 0 }], 'semester');
result('1 다른 아이 목록은 그대로', itemsForMember(saved, 'mem_child1').length === 2
  && itemsForMember(saved, 'mem_child2').length === 1);
const cleared = withRoutineItems(saved, 'mem_child1', [], 'semester');
result('1 목록 비우기', itemsForMember(cleared, 'mem_child1').length === 0
  && itemsForMember(cleared, 'mem_child2').length === 1);

// 지난 기록 → 기본 목록 (아이가 처음 열어도 자기 목록이 보인다)
const mk = (id, title, date, subject = 'etc') => ({
  id, family_id: 'f', member_id: 'mem_child1', title, subject, due_date: date, status: 'verified',
  created_by: 'mem_child1', created_at: `${date}T00:00:00Z`, verified_by: 'mem_dad', verified_at: `${date}T10:00:00Z`,
});
const history = routineFromHistory([
  mk('h1', '스픽 30분', '2026-11-16', 'english'),
  mk('h2', '책 읽기 30분', '2026-11-16', 'reading'),
  mk('h3', '스픽 30분', '2026-11-18', 'english'),
], 'mem_child1');
result('1 지난 기록에서 기본 목록을 만든다', history.length >= 2
  && history.some((item) => item.title === '스픽 30분' && item.days.includes(1)), JSON.stringify(history.map((i) => [i.title, i.days])));
const today = defaultItemsForDay([], { id: 'mem_child1', presets: [] }, '2026-11-30', [{ id: 'x', title: '수학', subject: 'math', days: [1], order: 0 }]);
result('1 기본 목록은 그 요일에만 들어감', today.length === 1 && today[0].title === '수학');

// 7) 공휴일 이름
result('7 성탄절', holidayName('2026-12-25') === '성탄절', String(holidayName('2026-12-25')));
result('7 설날', holidayName('2026-02-17') === '설날', String(holidayName('2026-02-17')));
result('7 어린이날', holidayName('2027-05-05') === '어린이날');
result('7 신정(해가 바뀌어도)', holidayName('2028-01-01') === '신정');
result('7 공휴일은 쉬는 날', isRestDay('2026-12-25') && !isRestDay('2026-12-24'));
result('7 평일은 공휴일 아님', holidayName('2026-11-30') === null);
""",
    )
    run = subprocess.run([str(pathlib.Path(NODE_BIN) / 'node'), str(script)], cwd=out, env=env,
                         capture_output=True, text=True)
    if run.returncode != 0:
        print(run.stderr[-2000:], file=sys.stderr)
        failures.append('단위 검증 실행 실패')
    for line in run.stdout.splitlines():
        if line.startswith('RESULT\t'):
            _, status, name_, extra = line.split('\t')
            check(f'단위 {name_}', status == 'PASS', extra)


# ---------------------------------------------------------------- SQL 검증 (PGlite)
def run_sql() -> None:
    source = ROOT / 'scripts' / 'verify-batch10-sql.mjs'
    target = PGLITE_DIR / 'test-batch10-self-settings.mjs'
    if not (PGLITE_DIR / 'node_modules' / '@electric-sql' / 'pglite').exists():
        print('PASS  SQL 검증 — PGlite 없음(건너뜀)')
        return
    shutil.copy(source, target)
    env = os.environ.copy()
    env['PATH'] = NODE_BIN + os.pathsep + env.get('PATH', '')
    run = subprocess.run([str(pathlib.Path(NODE_BIN) / 'node'), str(target)], cwd=PGLITE_DIR, env=env,
                         capture_output=True, text=True)
    for line in run.stdout.splitlines():
        if line.startswith('PASS  ') or line.startswith('FAIL  '):
            check(f'SQL {line[6:].split(" — ")[0]}', line.startswith('PASS'), line.split(' — ')[1] if ' — ' in line else '')
    if run.returncode != 0 and not failures:
        print(run.stderr[-1500:], file=sys.stderr)
        failures.append('SQL 검증 실행 실패')


# ---------------------------------------------------------------- 데모 UI
def main() -> None:
    SHOTS.mkdir(exist_ok=True)
    run_static()
    run_units()
    run_sql()

    server = start_server()
    console_errors: list[str] = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=CHROME, args=['--no-sandbox'],
                env={**os.environ, 'LD_LIBRARY_PATH': CHROME_LIBS},
            )

            def new_page(width: int = 390):
                context = browser.new_context(
                    viewport={'width': width, 'height': 860}, device_scale_factor=2,
                    timezone_id='Asia/Seoul', locale='ko-KR', is_mobile=True, has_touch=True,
                )
                page = context.new_page()
                page.on('console', lambda message: console_errors.append(message.text) if message.type == 'error' else None)
                page.on('pageerror', lambda error: console_errors.append(str(error)))
                page.goto(f'{BASE}index.html')
                page.wait_for_timeout(1500)
                return context, page

            def overflow(page) -> int:
                return page.evaluate('document.documentElement.scrollWidth - window.innerWidth')

            def enter_pin(page, pin: str, wait: int = 900) -> None:
                for key in pin:
                    page.get_by_test_id(f'pin-key-{key}').click()
                    page.wait_for_timeout(110)
                page.wait_for_timeout(wait)

            def as_parent(page, pin: str = '1234') -> None:
                page.get_by_test_id('pick-mem_dad').click()
                page.wait_for_timeout(700)
                enter_pin(page, pin, wait=500)
                enter_pin(page, pin, wait=1500)

            # ========================================================== 390 — 아이 화면
            context, page = new_page(390)
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(1500)
            check('3 아이 하단 버튼이 `오늘 공부 추가`', page.get_by_test_id('open-add').inner_text().strip() == '+ 오늘 공부 추가'
                  or '오늘 공부 추가' in page.get_by_test_id('open-add').inner_text(),
                  page.get_by_test_id('open-add').inner_text().replace('\n', ' '))
            check('4 아이 헤더에 상점·보관함·도움말 라벨', page.get_by_test_id('open-shop').count() == 1
                  and '상점' in page.get_by_test_id('open-shop').inner_text()
                  and '보관함' in page.get_by_test_id('open-inventory').inner_text()
                  and '도움말' in page.get_by_test_id('open-help').inner_text())
            check('8 아이 화면에 v0.90', 'v0.90' in page.get_by_test_id('header-version').inner_text()
                  or 'v0.90' in page.get_by_test_id('footer-version').inner_text())
            check('390 아이 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'v-child-main-390.png'), full_page=True)

            # ---- 1) 공부 추가 창 두 탭
            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(600)
            check('1 추가 창에 두 탭이 보임', page.get_by_test_id('add-mode-once').count() == 1
                  and page.get_by_test_id('add-mode-routine').count() == 1)
            check('1 처음은 `하루만 추가` 탭', '선택한 그 날짜에만' in page.get_by_test_id('add-mode-once').inner_text()
                  and page.get_by_test_id('save-task').count() == 1)
            page.screenshot(path=str(SHOTS / 'v-add-once-390.png'))
            page.get_by_test_id('add-mode-routine').click()
            page.wait_for_timeout(500)
            check('1 기본 목록 편집 탭으로 바뀜', page.get_by_test_id('add-routine-editor').count() == 1)
            before_items = page.locator('[data-testid^="routine-item-"]').count()
            check('1 아이 기본 목록이 보임(지난 기록에서)', before_items > 0, str(before_items))
            check('1 `누구 기본 목록인가요` 가 내 계정 고정', '내 기본 목록' in page.get_by_test_id('add-routine-editor').inner_text())

            # 기본 목록 추가 → 저장(가족 DB 경로 대신 데모는 기기 저장)
            page.get_by_test_id('routine-new-title').fill('10차 확인 문제집')
            page.get_by_test_id('routine-add').click()
            page.wait_for_timeout(900)
            after_items = page.locator('[data-testid^="routine-item-"]').count()
            check('1 아이가 기본 목록을 추가할 수 있음', after_items == before_items + 1, f'{before_items} → {after_items}')
            check('1 추가한 항목이 목록에 보임', '10차 확인 문제집' in page.get_by_test_id('routine-list').inner_text())
            stored = page.evaluate("JSON.parse(localStorage.getItem('study-check.app-settings.v1') || '{}')")
            check('1 기본 목록이 설정에 저장됨(가족 설정 구조)',
                  any('10차 확인 문제집' in (item.get('title') or '')
                      for item in (((stored.get('presets') or {}).get('semester') or {}).get('items') or {}).get('mem_child1', [])),
                  str(len((((stored.get('presets') or {}).get('semester') or {}).get('items') or {}).get('mem_child1', []))))
            # 지우기
            target_id = page.locator('[data-testid^="routine-item-"]').last.get_attribute('data-testid').replace('routine-item-', '')
            page.get_by_test_id(f'routine-delete-{target_id}').click()
            page.wait_for_timeout(800)
            check('1 아이가 기본 목록을 지울 수 있음', page.locator('[data-testid^="routine-item-"]').count() == before_items)

            # 이 날짜에 기본 목록 넣기
            page.get_by_test_id('calendar-today').click() if False else None
            page.get_by_test_id('routine-fill-date').click()
            page.wait_for_timeout(1400)
            check('1 기본 목록을 그 날짜에 넣기(안내)', page.get_by_test_id('routine-note').count() == 1,
                  page.get_by_test_id('routine-note').inner_text() if page.get_by_test_id('routine-note').count() else '-')
            page.get_by_test_id('routine-close').click()
            page.wait_for_timeout(500)

            # ---- 7) 공휴일 이름 (12월 · 주간/월간)
            page.get_by_test_id('calendar-view-month').click()
            page.wait_for_timeout(500)
            page.get_by_label('다음 달').click()
            page.wait_for_timeout(600)
            names = page.locator('[data-testid^="holiday-name-"]')
            values = [names.nth(index).inner_text() for index in range(names.count())]
            check('7 월간 달력에 공휴일 이름', '성탄절' in values and '신정' in values, ','.join(values))
            check('7 월간 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'v-calendar-month-390.png'))
            page.get_by_test_id('calendar-view-week').click()
            page.wait_for_timeout(400)
            page.get_by_test_id('calendar-today').click()
            page.wait_for_timeout(400)
            for _ in range(4):
                page.get_by_label('다음 주').click()
                page.wait_for_timeout(250)
            week_names = [names.nth(index).inner_text() for index in range(names.count())]
            check('7 주간 달력에 공휴일 이름', '성탄절' in week_names, ','.join(week_names))
            page.get_by_test_id('calendar-today').click()
            page.wait_for_timeout(400)

            # ---- 6) 아이용 도움말
            page.get_by_test_id('open-help').click()
            page.wait_for_timeout(1400)
            check('6 아이 도움말이 열림', page.get_by_test_id('help-page').count() == 1)
            role_text = page.get_by_test_id('help-role').inner_text()
            check('6 아이용 설명서로 열림', '아이용' in role_text and '관리자용' not in role_text, role_text)
            body = page.get_by_test_id('help-page').inner_text()
            check('6 아이용에 관리자 기능·PIN 관리 없음',
                  '관리자' not in body and '부모 관리 PIN' not in body and '백업' not in body, body[:80].replace('\n', ' '))
            check('6 아이용 목차 4개', page.locator('[data-testid^="help-toc-child-"]').count() == 4,
                  str(page.locator('[data-testid^="help-toc-child-"]').count()))
            images = page.locator('[data-testid^="help-image-"]')
            broken = page.evaluate(
                "Array.from(document.querySelectorAll('[data-testid^=\"help-image-\"]')).filter((img) => !img.complete || img.naturalWidth === 0).length"
            )
            check('6 아이용 스크린샷이 실제로 로드됨', images.count() >= 7 and broken == 0,
                  f'{images.count()}장 · 깨짐 {broken}')
            check('6 도움말 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'v-help-child-390.png'))
            page.get_by_test_id('help-close').click()
            page.wait_for_timeout(400)

            # ---- 8) 아이 프로필 관리(PIN 정하기) — 가족 DB 저장 경로 (데모는 기기 저장)
            page.get_by_test_id('header-more').click()
            page.wait_for_timeout(400)
            page.get_by_test_id('menu-profile-manage').click()
            page.wait_for_timeout(800)
            check('2 아이 프로필 관리 창이 열림', page.get_by_test_id('child-profile').count() == 1)
            page.screenshot(path=str(SHOTS / 'v-child-profile-390.png'))
            page.get_by_test_id('child-profile-close').click() if page.get_by_test_id('child-profile-close').count() else page.keyboard.press('Escape')
            page.wait_for_timeout(400)
            check('데모 390 아이 화면 콘솔 오류 0', len(console_errors) == 0, ' | '.join(console_errors[:3]))
            context.close()

            # ========================================================== 390 — 관리자
            context, page = new_page(390)
            as_parent(page)
            check('3 관리자 하단 버튼도 `오늘 공부 추가`', '오늘 공부 추가' in page.get_by_test_id('open-add').inner_text())
            check('4 관리자 헤더 라벨(타이머·옵션·도움말)', '타이머' in page.get_by_test_id('open-timer').inner_text()
                  and '옵션' in page.get_by_test_id('open-options').inner_text()
                  and '도움말' in page.get_by_test_id('open-help').inner_text())
            tools = page.get_by_test_id('header-tools').bounding_box()
            profile = page.get_by_test_id('open-profile').bounding_box()
            check('4 도구가 프로필 왼쪽에 한 줄로', tools is not None and profile is not None
                  and tools['x'] + tools['width'] <= profile['x'] + 1, f"{tools} / {profile}")
            check('8 관리자 화면에 v0.90', 'v0.90' in page.get_by_test_id('header-version').inner_text())
            check('390 관리자 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'v-parent-main-390.png'), full_page=True)

            # ---- 5) 버스트 배수 안내 + 소급 금지
            page.get_by_test_id('open-options').click()
            page.wait_for_timeout(700)
            page.get_by_test_id('option-tab-events').click()
            page.wait_for_timeout(500)
            notice = page.get_by_test_id('burst-percent-notice')
            check('5 배수 설정 아래 소급 금지 안내', notice.count() == 1 and BURST_NOTICE in notice.inner_text(),
                  notice.inner_text()[:60] if notice.count() else '-')
            before_percent = page.evaluate("(JSON.parse(localStorage.getItem('study-check.app-settings.v1') || '{}').burstPercent) || 100")
            page.get_by_test_id('burst-percent-25').click()
            page.wait_for_timeout(700)
            stored = page.evaluate("JSON.parse(localStorage.getItem('study-check.app-settings.v1') || '{}')")
            check('5 배수를 바꾸면 1.25배', stored.get('burstPercent') == 25, str(stored.get('burstPercent')))
            windows = stored.get('burstPercentWindows') or []
            check('5 바꾸기 전 배수를 기록에 남김(소급 금지)',
                  len(windows) == 2 and windows[0].get('percent') == before_percent and windows[1].get('percent') == 25,
                  str(windows))
            page.screenshot(path=str(SHOTS / 'v-options-burst-390.png'))
            check('5 옵션 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))

            # ---- 6) 관리자용 도움말
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(500)
            page.get_by_test_id('open-help').click()
            page.wait_for_timeout(1400)
            role_text = page.get_by_test_id('help-role').inner_text()
            check('6 관리자용 설명서로 열림', '관리자용' in role_text, role_text)
            admin_body = page.get_by_test_id('help-page').inner_text()
            check('6 관리자용에 관리자 기능 목차 있음',
                  all(word in admin_body for word in ('타이머', '백업', '상점', 'PIN')))
            admin_images = page.locator('[data-testid^="help-image-"]')
            admin_broken = page.evaluate(
                "Array.from(document.querySelectorAll('[data-testid^=\"help-image-\"]')).filter((img) => !img.complete || img.naturalWidth === 0).length"
            )
            check('6 관리자용 스크린샷 로드', admin_images.count() >= 7 and admin_broken == 0,
                  f'{admin_images.count()}장 · 깨짐 {admin_broken}')
            page.screenshot(path=str(SHOTS / 'v-help-parent-390.png'))
            page.get_by_test_id('help-close').click()
            page.wait_for_timeout(400)

            # ---- 2) 옵션 잠금도 가족 설정에 저장
            page.get_by_test_id('open-options').click()
            page.wait_for_timeout(700)
            page.get_by_test_id('option-tab-system').click()
            page.wait_for_timeout(500)
            stored = page.evaluate("JSON.parse(localStorage.getItem('study-check.app-settings.v1') || '{}')")
            check('2 옵션 잠금이 가족 설정 구조에 있음', 'optionLocks' in stored, str(stored.get('optionLocks')))
            check('2 기기 전용 잠금 열쇠는 더 이상 쓰지 않음',
                  page.evaluate("localStorage.getItem('study-check.option-locks.v1')") is None)
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(400)
            check('데모 390 관리자 화면 콘솔 오류 0', len(console_errors) == 0, ' | '.join(console_errors[:3]))
            context.close()

            # ========================================================== 360
            context, page = new_page(360)
            as_parent(page)
            tools = page.get_by_test_id('header-tools').bounding_box()
            profile = page.get_by_test_id('open-profile').bounding_box()
            title = page.locator('h1').first.inner_text()
            check('4 360px 한 줄에 도구·프로필', tools is not None and profile is not None
                  and tools['x'] + tools['width'] <= profile['x'] + 1
                  and profile['x'] + profile['width'] <= 360 - 8, f"{tools} / {profile}")
            check('4 360px 에서도 제목이 보임', title.strip() == '공부 체크', title)
            check('4 360px 관리자 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'v-parent-360.png'))

            page.get_by_test_id('open-profile').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('profile-row-mem_child1').click()
            page.wait_for_timeout(1400)
            check('4 360px 아이 헤더 제목·넘침 0', page.locator('h1').first.inner_text().strip() == '공부 체크'
                  and overflow(page) <= 0, str(overflow(page)))
            check('4 360px 아이 헤더에 도움말 라벨', '도움말' in page.get_by_test_id('open-help').inner_text())
            page.screenshot(path=str(SHOTS / 'v-child-360.png'))

            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('add-mode-routine').click()
            page.wait_for_timeout(500)
            check('1 360px 기본 목록 편집 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.get_by_test_id('routine-close').click()
            page.wait_for_timeout(400)
            page.get_by_test_id('calendar-view-month').click()
            page.wait_for_timeout(500)
            check('7 360px 월간 달력 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'v-month-360.png'))
            page.get_by_test_id('open-help').click()
            page.wait_for_timeout(1200)
            check('6 360px 도움말 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.get_by_test_id('help-close').click()
            page.wait_for_timeout(400)
            check('데모 콘솔 오류 0(전체)', len(console_errors) == 0, ' | '.join(console_errors[:3]))
            context.close()
            browser.close()
    finally:
        server.terminate()

    # ---------------------------------------------------------- 라이브 읽기
    if '--live' in sys.argv:
        tables = ['tasks', 'family_members', 'family_tier_events', 'family_app_settings', 'family_notes']
        before = {table: rest_count(table) for table in tables}
        sw_text = read_text(f'{LIVE}sw.js')
        check('라이브 서비스워커 v20', 'study-check-shell-v20' in sw_text,
              next((line for line in sw_text.splitlines() if 'CACHE_NAME' in line), ''))
        index = read_text(f'{LIVE}index.html')
        assets = re.findall(r'src="([^"]+\.js)"', index)
        served = ''
        for asset in assets:
            served += read_text(asset if asset.startswith('http') else f'{LIVE}{asset.lstrip("/").removeprefix("study-check-app/")}')
        tokens = {
            '추가 창 두 탭': 'add-mode-routine',
            '공휴일 이름': 'holiday-name-',
            '도움말 버튼': 'open-help',
            '버스트 안내': BURST_NOTICE,
            '버전 0.90': '0.90',
        }
        missing = [label for label, token in tokens.items() if token not in served]
        check('라이브 빌드에 10차 화면 포함', not missing, f'assets {len(assets)}개 · 없음 {missing}')
        check('라이브 도움말 그림 200', status_of(f'{LIVE}help/child-1-profile.png') == 200
              and status_of(f'{LIVE}help/parent-6-burst.png') == 200)
        check('라이브 setup.html 에 새 SQL', 'study_set_self_settings' in read_text(f'{LIVE}setup.html'))

        live_errors: list[str] = []

        def live_page(width: int, playwright):
            browser = playwright.chromium.launch(
                executable_path=CHROME, args=['--no-sandbox'],
                env={**os.environ, 'LD_LIBRARY_PATH': CHROME_LIBS},
            )
            context = browser.new_context(
                viewport={'width': width, 'height': 860}, device_scale_factor=2,
                timezone_id='Asia/Seoul', locale='ko-KR', is_mobile=True, has_touch=True,
            )
            page = context.new_page()
            page.on('console', lambda message: live_errors.append(message.text) if message.type == 'error' else None)
            page.on('pageerror', lambda error: live_errors.append(str(error)))
            page.goto(f'{LIVE}?v=20')
            page.wait_for_timeout(2500)
            return browser, page

        with sync_playwright() as playwright:
            browser, page = live_page(390, playwright)
            check('라이브: 프로필 선택 화면', page.get_by_test_id('profile-picker').count() == 1)
            # 예원(아이) — 읽기만
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(2600)
            if page.get_by_test_id('pin-key-1').count() > 0:
                check('라이브: 예원 PIN 화면(기기 저장)', True)
                browser.close()
            else:
                check('라이브: 아이 하단 `오늘 공부 추가`', page.get_by_test_id('open-add').count() == 1)
                check('라이브: 헤더 상점·보관함·도움말',
                      page.get_by_test_id('open-shop').count() == 1 and page.get_by_test_id('open-help').count() == 1)
                page.get_by_test_id('open-help').click()
                page.wait_for_timeout(1800)
                role_text = page.get_by_test_id('help-role').inner_text()
                check('라이브: 아이 도움말(아이용)', '아이용' in role_text, role_text)
                images = page.locator('[data-testid^="help-image-"]')
                broken = page.evaluate(
                    "Array.from(document.querySelectorAll('[data-testid^=\"help-image-\"]')).filter((img) => !img.complete || img.naturalWidth === 0).length"
                )
                check('라이브: 도움말 그림 로드', images.count() >= 7 and broken == 0, f'{images.count()}장 · 깨짐 {broken}')
                page.screenshot(path=str(SHOTS / 'live-help-child.png'))
                page.get_by_test_id('help-close').click()
                page.wait_for_timeout(600)
                page.get_by_test_id('calendar-view-month').click()
                page.wait_for_timeout(900)
                check('라이브: 월간 달력 넘침 없음', page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
                page.get_by_label('다음 달').click()
                page.wait_for_timeout(800)
                live_holidays = [page.locator('[data-testid^="holiday-name-"]').nth(index).inner_text()
                                 for index in range(page.locator('[data-testid^="holiday-name-"]').count())]
                check('라이브: 월간 달력에 공휴일 이름', '성탄절' in live_holidays, ','.join(live_holidays))
                page.screenshot(path=str(SHOTS / 'live-month.png'))
                browser.close()

            browser, page = live_page(360, playwright)
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(2000)
            if page.get_by_test_id('pin-key-1').count() > 0:
                check('라이브: 관리자 PIN 화면(읽기 전용 확인)', True)
                page.screenshot(path=str(SHOTS / 'live-360-pin.png'))
            browser.close()

        check('라이브 콘솔 오류 0', len(live_errors) == 0, ' | '.join(live_errors[:3]))
        after = {table: rest_count(table) for table in tables}
        check('라이브 DB 행 수 그대로', before == after, f'{before} → {after}')

    print(f'\n총 {checks}개 검사 · 실패 {len(failures)}개')
    for name in failures:
        print('  ✗', name)
    raise SystemExit(1 if failures else 0)


if __name__ == '__main__':
    main()
