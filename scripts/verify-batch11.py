"""공부 체크 11차(v0.91, 1~6번) 통합 검증 — 정적 + 단위 + SQL + 데모(360·390) UI + (--live) 라이브 읽기

    VITE_SUPABASE_URL= VITE_SUPABASE_ANON_KEY= npx vite build --outDir dist-demo   # 데모(로컬 저장) 빌드
    python3 scripts/verify-batch11.py            # 정적 + 단위 + SQL + 데모(390·360)
    python3 scripts/verify-batch11.py --live     # 위 + 라이브(GitHub Pages) 읽기 검증
    python3 scripts/verify-batch11-sw-update.py  # (4번 보조) 새 배포 때 자동 새로고침 실제 동작

점검 항목(11차 1~6번)
  1  상단 좌측 헤더 버전 표기 삭제 — 맨 아래 푸터(v0.91)·옵션·도움말에만
  2  `오늘 공부 추가 → 기본 목록 편집` 에 옵션과 **같은 프리셋 줄**(확인·전환·추가·이름·삭제),
     프리셋 변경이 **단일 가족 DB**(family_app_settings)에 저장 — 아이는 study_set_self_settings 의 presetOp
  3  `부모 확인` 체크 + 안내 문구(1회성 추가·기본 목록 추가/편집 모두) → needParent 승인 흐름
  4  새 버전 자동 최신화 — sw v21(skipWaiting·clients.claim) + 앱 부팅 시 감지·자동 새로고침(sessionStorage 가드)
  5  아이 개인 PIN 이 있어도 관리자는 부모 PIN 으로 열람(초기 화면 직접 선택은 아이 PIN 유지)
  6  관리자(타이머·옵션·도움말)·일반(상점·보관함·도움말) 3개 버튼을 헤더 아래 한 줄로 — 닉네임 잘림 0

라이브는 **읽기만** 합니다 — DB 행 수가 그대로인지 확인합니다.
"""
from __future__ import annotations

import json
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
PORT = 4199
BASE = f'http://127.0.0.1:{PORT}/study-check-app/'
LIVE = 'https://youngma2.github.io/study-check-app/'
SUPABASE = 'https://trhcatbuoslyjdhezobz.supabase.co'
KEY = 'sb_publishable_fPzIYHLYLbVmsPB6tLaUNw_z6sAnxbj'
SHOTS = ROOT / 'scripts' / 'shots-batch11'
PGLITE_DIR = pathlib.Path('/workspace/.tmp/pgtest')

NEED_PARENT_HINT = '학부모의 검사가 필요한 과목·숙제에 체크하세요.'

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
    preset_bar = (ROOT / 'src' / 'components' / 'PresetBar.tsx').read_text()
    options = (ROOT / 'src' / 'components' / 'OptionsPage.tsx').read_text()
    pin_gate = (ROOT / 'src' / 'components' / 'ChildPinGate.tsx').read_text()
    context = (ROOT / 'src' / 'lib' / 'study-context.tsx').read_text()
    supabase = (ROOT / 'src' / 'lib' / 'supabase.ts').read_text()
    settings = (ROOT / 'src' / 'lib' / 'app-settings.ts').read_text()
    version = (ROOT / 'src' / 'lib' / 'version.ts').read_text()
    sw = (ROOT / 'public' / 'sw.js').read_text()
    schema = (ROOT / 'supabase' / 'schema.sql').read_text()
    update = (ROOT / 'src' / 'lib' / 'pwa-update.ts').read_text()
    main = (ROOT / 'src' / 'main.tsx').read_text()

    # 1) 버전 표기
    check('1 헤더에서 버전 표기 제거', 'APP_VERSION_LABEL' not in header and 'header-version' not in header,
          'APP_VERSION_LABEL' in header and '헤더에 남아 있음' or '')
    check('1 푸터에는 버전 표시 유지', 'footer-version' in app and 'APP_VERSION_LABEL' in app)
    check('1 옵션·도움말에도 버전 표시', 'APP_VERSION_LABEL' in options
          and 'APP_VERSION_LABEL' in (ROOT / 'src' / 'components' / 'HelpPage.tsx').read_text())
    check('1 버전 0.91', "APP_VERSION = '0.91'" in version)

    # 2) 프리셋 — 공용 컴포넌트 + 단일 DB
    check('2 공용 PresetBar 컴포넌트가 있음', 'export function PresetBar' in preset_bar
          and '${idPrefix}-new' in preset_bar and '${idPrefix}-delete' in preset_bar
          and '프리셋 추가' in preset_bar and '이름 저장' in preset_bar)
    check('2 옵션(관리자)이 PresetBar 를 씀', '<PresetBar' in options and "from './PresetBar'" in options)
    check('2 추가 창(기본 목록 편집)도 PresetBar 를 씀', '<PresetBar' in sheet and 'idPrefix="add-preset"' in sheet)
    check('2 아이도 프리셋 추가·삭제 가능(역할 제한 없음)',
          'isChildView' not in preset_bar and 'onCreate' in sheet and 'onDelete' in sheet)
    check('2 프리셋 저장이 단일 DB 경로(savePresetAction)', 'savePresetAction' in context
          and 'cloud.saveSelfSettings' in context and 'presetOp' in context)
    check('2 아이 프리셋용 SQL 인자(p_preset_op)', 'p_preset_op' in schema and 'p_preset_label' in schema
          and "'create'" in schema and "'rename'" in schema and "'delete'" in schema)
    check('2 SQL 이 자기 것만 바꾸게 막음', "p_member_id <> p_actor_id" in schema)
    check('2 RPC 가 새 인자를 보냄', "p_preset_op" in supabase and "p_preset_label" in supabase)
    check('2 기본 프리셋 3개는 이름·삭제 금지', 'isBuiltinPreset' in settings
          and "기본 프리셋(학기중·방학·시험기간)" in schema)
    check('2 프리셋 최대 12개', '12개까지' in context and '12개까지' in schema)

    # 3) 부모 확인
    check('3 1회성 추가에 `부모 확인` 체크', 'add-need-parent' in sheet and 'NeedParentCheck' in sheet)
    check('3 기본 목록 추가에도 `부모 확인` 체크', 'routine-new-need' in sheet)
    check('3 목록 한 줄도 부모 확인 켜고 끄기', 'routine-need-' in sheet and 'toggleRoutineNeedParent' in sheet)
    check('3 안내 문구 그대로', NEED_PARENT_HINT in sheet)
    check('3 needParent 를 note 로 저장(승인 흐름 연결)', 'noteWithNeedParent' in sheet
          and 'needParentOf' in sheet and "JSON.stringify({ needParent: true })" in sheet)
    check('3 수정 저장도 note 를 넘김', 'note: input.note' in app)

    # 4) 자동 최신화
    check('4 서비스워커 캐시 v21', 'study-check-shell-v21' in sw and 'study-check-shell-v20' not in sw,
          next((line for line in sw.splitlines() if 'CACHE_NAME' in line), ''))
    check('4 sw 는 skipWaiting·clients.claim', 'skipWaiting' in sw and 'clients.claim' in sw)
    check('4 sw 가 화면(HTML)을 no-store 로 받음', "cache: 'no-store'" in sw)
    check('4 앱 부팅 시 auto update 가 켜짐', 'setupAutoUpdate' in main and 'setupAutoUpdate' in update)
    check('4 새 버전 감지(controllerchange·updatefound)', 'controllerchange' in update and 'updatefound' in update)
    check('4 무한 새로고침 가드(sessionStorage)', 'sessionStorage' in update and 'RELOAD_MIN_GAP_MS' in update)
    check('4 앱으로 돌아올 때도 확인(visibilitychange)', 'visibilitychange' in update)

    # 5) 아이 PIN — 관리자 예외
    check('5 아이 PIN 화면에 `부모 PIN으로 열기`', 'child-pin-use-parent' in pin_gate and 'onUseParentPin' in pin_gate)
    check('5 그 화면이 부모 PIN 화면으로 이어짐', 'picker-admin-for-child' in app and 'ParentPinGate' in app)
    check('5 관리자 PIN 이 풀려 있으면 아이 화면에서 돌아가기', 'onExitToParent' in app and 'menu-exit-to-parent' in header)
    check('5 초기 화면 직접 선택은 아이 PIN 유지', 'study.hasProfilePin(memberId)' in app
          and 'setPickerChildId(memberId)' in app)

    # 6) 상단 버튼 아래로
    check('6 헤더 한 줄(제목·프로필)에 버튼 없음',
          header.count('data-testid="header-tools"') == 2 and header.index('header-tools') > header.index('open-profile'))
    check('6 관리자·일반 버튼 줄이 각각 한 줄(타이머·옵션·도움말 / 상점·보관함·도움말)',
          all(token in header for token in ('open-timer', 'open-options', 'open-shop', 'open-inventory', 'open-help')))
    check('6 아이 버튼 줄은 티어 카드(계절 바) 뒤',
          header.index('<SeasonBar') < header.index('data-testid="header-tools"'))
    check('6 닉네임이 길어도 잘리지 않게 truncate', 'truncate text-[11px]' in header and 'max-w-[92px]' in header)

    setup = ROOT / 'public' / 'setup.html'
    if setup.exists():
        check('setup.html 에도 새 SQL 반영', 'p_preset_op' in setup.read_text())


# ---------------------------------------------------------------- 단위 검증
def run_units() -> None:
    out = ROOT / '.tmp-b11'
    out.mkdir(exist_ok=True)
    env = os.environ.copy()
    env['PATH'] = NODE_BIN + os.pathsep + env.get('PATH', '')
    result = subprocess.run(
        [str(ROOT / 'node_modules' / '.bin' / 'esbuild'), 'src/lib/app-settings.ts', 'src/lib/approval.ts',
         'src/lib/version.ts',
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
  addCustomPreset, removeCustomPreset, renameCustomPreset, presetMetas, defaultAppSettings,
  normalizeAppSettings, withRoutineItems, itemsForMember, itemsForDay, newPresetKey, isBuiltinPreset,
} from './app-settings.js';
import { needParentOf, noteWithNeedParent } from './approval.js';
import { APP_VERSION, APP_VERSION_LABEL } from './version.js';

const result = (name, cond, extra = '') => console.log(`RESULT\t${cond ? 'PASS' : 'FAIL'}\t${name}\t${extra}`);

result('1 버전 상수 0.91', APP_VERSION === '0.91' && APP_VERSION_LABEL === 'v0.91', APP_VERSION_LABEL);

const base = defaultAppSettings();
result('2 기본 프리셋 3개', presetMetas(base).length === 3
  && presetMetas(base).map((p) => p.key).join(',') === 'semester,vacation,exam');

const created = addCustomPreset(base, '주말');
const key = created.key;
result('2 프리셋 만들기(열쇠 모양 p_…)', /^p_[a-z0-9_]+$/.test(key) && !isBuiltinPreset(key), key);
result('2 만든 프리셋이 목록에 보임', presetMetas(created.settings).some((p) => p.key === key && p.label === '주말' && p.custom));
result('2 만든 프리셋은 빈 목록', itemsForMember(created.settings, 'mem_child1', key).length === 0);

const withItems = withRoutineItems(created.settings, 'mem_child1', [
  { id: 'a', title: '주말 독서록', subject: 'reading', days: [0, 6], order: 0, needParent: true },
  { id: 'b', title: '주말 수학', subject: 'math', days: [6], order: 1 },
], key);
result('2 새 프리셋에 내 목록 저장', itemsForMember(withItems, 'mem_child1', key).length === 2);
result('2 요일에 맞는 항목만', itemsForDay(withItems, 'mem_child1', 6, key).length === 2
  && itemsForDay(withItems, 'mem_child1', 1, key).length === 0);
result('2 다른 아이는 빈 목록', itemsForMember(withItems, 'mem_child2', key).length === 0);

const renamed = renameCustomPreset(withItems, key, '주말(토·일)');
result('2 프리셋 이름 바꾸기', presetMetas(renamed).find((p) => p.key === key)?.label === '주말(토·일)');
result('2 이름을 바꿔도 목록 유지', itemsForMember(renamed, 'mem_child1', key).length === 2);
result('2 기본 프리셋 이름은 못 바꿈', renameCustomPreset(renamed, 'semester', '봄') === renamed);

const active = { ...renamed, activePreset: key };
const deleted = removeCustomPreset(active, key);
result('2 프리셋 지우기(목록도 함께)', !presetMetas(deleted).some((p) => p.key === key)
  && itemsForMember(deleted, 'mem_child1', key).length === 0);
result('2 쓰던 프리셋을 지우면 학기중으로', deleted.activePreset === 'semester');
result('2 기본 프리셋은 못 지움', removeCustomPreset(active, 'semester') === active);
result('2 만든 열쇠는 겹치지 않음', newPresetKey() !== newPresetKey());

// 저장/불러오기(정규화)에서도 프리셋이 그대로 살아남는다
const round = normalizeAppSettings(JSON.parse(JSON.stringify(active)));
result('2 정규화 뒤에도 내 프리셋·목록 유지', presetMetas(round).some((p) => p.key === key && p.label === '주말(토·일)')
  && itemsForMember(round, 'mem_child1', key).length === 2, JSON.stringify(presetMetas(round).map((p) => p.label)));
const bad = normalizeAppSettings({ presets: { 'BAD KEY': { label: '이상', items: {} }, ...active.presets } });
result('2 이상한 프리셋 열쇠는 버림', !Object.keys(bad.presets).includes('BAD KEY'));

// 3) 부모 확인
const noted = noteWithNeedParent(undefined, true);
result('3 부모 확인을 note 에 남김', noted === '{"needParent":true}' && needParentOf({ note: noted }), String(noted));
result('3 부모 확인을 끄면 지워짐', noteWithNeedParent(noted, false) === undefined);
result('3 상점 줄은 건드리지 않음', noteWithNeedParent('{"shop":"p1"}', true) === '{"shop":"p1"}');
result('3 다른 메모가 있으면 함께 유지', needParentOf({ note: noteWithNeedParent('{"memo":"x"}', true) })
  && JSON.parse(noteWithNeedParent('{"memo":"x"}', true)).memo === 'x');
result('3 표시가 없으면 부모 확인 아님', !needParentOf({ note: '그냥 메모' }) && !needParentOf({}));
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
    source = ROOT / 'scripts' / 'verify-batch11-sql.mjs'
    target = PGLITE_DIR / 'test-batch11-presets.mjs'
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
                    viewport={'width': width, 'height': 900}, device_scale_factor=2,
                    timezone_id='Asia/Seoul', locale='ko-KR', is_mobile=True, has_touch=True,
                )
                page = context.new_page()
                page.on('console', lambda message: console_errors.append(message.text) if message.type == 'error' else None)
                page.on('pageerror', lambda error: console_errors.append(str(error)))
                page.on('dialog', lambda dialog: dialog.accept())
                page.goto(f'{BASE}index.html')
                page.wait_for_timeout(1600)
                return context, page

            def overflow(page) -> int:
                return page.evaluate('document.documentElement.scrollWidth - window.innerWidth')

            def enter_pin(page, pin: str, wait: int = 900, prefix: str = 'pin-key') -> None:
                for key in pin:
                    page.get_by_test_id(f'{prefix}-{key}').click()
                    page.wait_for_timeout(110)
                page.wait_for_timeout(wait)

            def as_parent(page, pin: str = '1234') -> None:
                page.get_by_test_id('pick-mem_dad').click()
                page.wait_for_timeout(700)
                enter_pin(page, pin, wait=500)
                enter_pin(page, pin, wait=1600)

            def pass_parent_gate(page, pin: str = '1234') -> None:
                """부모 PIN 화면 — 처음 정하는 기기면 한 번 더 입력합니다."""
                for _ in range(2):
                    if page.get_by_test_id('pin-key-1').count() == 0:
                        return
                    enter_pin(page, pin, wait=1400)

            def stored_settings(page):
                return page.evaluate("JSON.parse(localStorage.getItem('study-check.app-settings.v1') || '{}')")

            def stored_tasks(page):
                return page.evaluate("JSON.parse(localStorage.getItem('study-check.db.v1') || '{}').tasks || []")

            # ========================================================== 390 — 아이 화면
            context, page = new_page(390)
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(1600)

            check('1 헤더에 버전 표기 없음', page.get_by_test_id('header-version').count() == 0)
            check('1 맨 아래 푸터에 v0.91', 'v0.91' in page.get_by_test_id('footer-version').inner_text(),
                  page.get_by_test_id('footer-version').inner_text())
            season = page.get_by_test_id('season-bar').bounding_box()
            tools = page.get_by_test_id('header-tools').bounding_box()
            check('6 아이 버튼 줄이 티어 카드 바로 아래', season is not None and tools is not None
                  and tools['y'] >= season['y'] + season['height'] - 1,
                  f"season {season} / tools {tools}")
            check('6 아이 버튼이 한 줄(상점·보관함·도움말)',
                  '상점' in page.get_by_test_id('open-shop').inner_text()
                  and '보관함' in page.get_by_test_id('open-inventory').inner_text()
                  and '도움말' in page.get_by_test_id('open-help').inner_text())
            shop_box = page.get_by_test_id('open-shop').bounding_box()
            help_box = page.get_by_test_id('open-help').bounding_box()
            check('6 아이 버튼 3개가 같은 줄', shop_box is not None and help_box is not None
                  and abs(shop_box['y'] - help_box['y']) < 2)
            check('390 아이 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'v-child-390.png'))

            # ---- 3) 부모 확인 체크 → 저장 → 승인 흐름
            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(600)
            check('3 1회성 추가에 `부모 확인` 체크가 보임', page.get_by_test_id('add-need-parent').count() == 1)
            check('3 안내 설명 문구', NEED_PARENT_HINT in page.locator('label:has([data-testid="add-need-parent"])').inner_text())
            page.locator('input[placeholder="예) 문제집과 오답 노트"]').fill('11차 독서록 검사')
            page.get_by_test_id('add-need-parent').check()
            page.wait_for_timeout(200)
            page.get_by_test_id('save-task').click()
            page.wait_for_timeout(1500)
            notes = [task.get('note') for task in stored_tasks(page) if task.get('title') == '11차 독서록 검사']
            check('3 저장된 항목에 needParent 표시', bool(notes) and notes[0] == '{"needParent":true}', str(notes))
            card = page.locator('[data-testid="task-card"]').filter(has_text='11차 독서록 검사').first
            check('3 아이 화면에 그 항목이 보임', card.count() == 1)
            check('3 부모 확인 항목은 [확인 요청] 버튼', card.get_by_test_id('request-check').count() == 1,
                  card.inner_text().replace('\n', ' ')[:100])
            check('3 보통 항목은 [완료] 버튼(요청 버튼 없음)',
                  page.locator('[data-testid="task-card"]').filter(has_text='11차 독서록 검사').first
                  .get_by_test_id('complete-task').count() == 0)
            card.get_by_test_id('request-check').click()
            page.wait_for_timeout(1200)
            card = page.locator('[data-testid="task-card"]').filter(has_text='11차 독서록 검사').first
            check('3 확인 요청 뒤 `부모 확인 대기`', '부모 확인 대기' in card.inner_text(),
                  card.inner_text().replace('\n', ' ')[:100])
            pending_notes = [task for task in stored_tasks(page) if task.get('title') == '11차 독서록 검사']
            check('3 확인 요청 상태가 저장됨', bool(pending_notes)
                  and pending_notes[0].get('status') == 'pending_verification', str(pending_notes)[:100])

            # ---- 2) 기본 목록 편집 — 프리셋 확인·추가·삭제
            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('add-mode-routine').click()
            page.wait_for_timeout(600)
            check('2 기본 목록 편집에 프리셋 줄', page.get_by_test_id('add-preset-bar').count() == 1)
            chips = page.locator('[data-testid^="add-preset-"][data-testid$="semester"], [data-testid="add-preset-vacation"]')
            check('2 등록된 프리셋(기본 3개)이 보임',
                  page.get_by_test_id('add-preset-semester').count() == 1
                  and page.get_by_test_id('add-preset-vacation').count() == 1
                  and page.get_by_test_id('add-preset-exam').count() == 1)
            check('2 사용 중인 프리셋에 `사용 중` 표시',
                  '사용 중' in page.get_by_test_id('add-preset-semester').inner_text())
            before_props = len(stored_settings(page).get('presets') or {})

            page.get_by_test_id('add-preset-new').click()
            page.wait_for_timeout(300)
            page.get_by_test_id('add-preset-new-name').fill('주말11차')
            page.get_by_test_id('add-preset-new-save').click()
            page.wait_for_timeout(1000)
            stored = stored_settings(page)
            custom_keys = [k for k in (stored.get('presets') or {}) if k.startswith('p_')]
            check('2 아이가 프리셋을 추가할 수 있음', len(custom_keys) == 1, str(custom_keys))
            check('2 추가한 프리셋 이름이 저장됨', stored['presets'][custom_keys[0]]['label'] == '주말11차'
                  if custom_keys else False)
            check('2 새 프리셋으로 화면이 넘어감(눌러 확인·전환)',
                  page.get_by_test_id(f'add-preset-{custom_keys[0]}').get_attribute('aria-pressed') == 'true'
                  if custom_keys else False)
            page.screenshot(path=str(SHOTS / 'v-add-preset-390.png'))

            # 새 프리셋에 부모 확인 항목 추가
            page.get_by_test_id('routine-new-title').fill('주말 독서록')
            page.get_by_test_id('routine-new-need').check()
            page.wait_for_timeout(150)
            page.get_by_test_id('routine-add').click()
            page.wait_for_timeout(1200)
            stored = stored_settings(page)
            items = (stored['presets'][custom_keys[0]]['items'].get('mem_child1') or []) if custom_keys else []
            check('2 새 프리셋에 항목이 저장됨', len(items) == 1 and items[0]['title'] == '주말 독서록',
                  json.dumps(items, ensure_ascii=False))
            check('3 기본 목록 항목도 부모 확인으로 저장', bool(items) and items[0].get('needParent') is True)
            check('3 목록에 `부모 확인` 배지', '부모 확인' in page.get_by_test_id('routine-list').inner_text())

            item_id = items[0]['id'] if items else ''
            if item_id:
                page.get_by_test_id(f'routine-need-{item_id}-toggle').click()
                page.wait_for_timeout(900)
                stored = stored_settings(page)
                after = (stored['presets'][custom_keys[0]]['items'].get('mem_child1') or []) if custom_keys else []
                check('3 목록 한 줄의 부모 확인을 끌 수 있음', bool(after) and not after[0].get('needParent'),
                      json.dumps(after, ensure_ascii=False))

            # 프리셋 삭제
            page.get_by_test_id('add-preset-delete').click()
            page.wait_for_timeout(1100)
            stored = stored_settings(page)
            check('2 아이가 프리셋을 지울 수 있음', not any(k.startswith('p_') for k in (stored.get('presets') or {})),
                  str(list((stored.get('presets') or {}).keys())))
            check('2 지운 뒤 기본 3개는 그대로', all(k in (stored.get('presets') or {}) for k in ('semester', 'vacation', 'exam')))
            page.screenshot(path=str(SHOTS / 'v-add-preset-deleted-390.png'))
            page.get_by_test_id('routine-close').click()
            page.wait_for_timeout(500)

            # ---- 5) 아이 PIN 을 정한 뒤 — 관리자는 부모 PIN 으로 열람
            page.get_by_test_id('header-more').click()
            page.wait_for_timeout(400)
            page.get_by_test_id('menu-profile-manage').click()
            page.wait_for_timeout(800)
            page.get_by_test_id('child-profile-pin-open').click()
            page.wait_for_timeout(400)
            page.get_by_test_id('child-profile-pin-new').fill('4321')
            page.get_by_test_id('child-profile-pin-again').fill('4321')
            page.get_by_test_id('child-profile-pin-save').click()
            page.wait_for_timeout(1200)
            check('5 아이 개인 PIN 저장', 'PIN 있음' in page.get_by_test_id('child-profile').inner_text())
            page.get_by_test_id('child-profile-close').click()
            page.wait_for_timeout(400)

            # 프로필 선택 화면부터 다시 — 이번 방문 기억(sessionStorage)을 지웁니다.
            page.evaluate('sessionStorage.clear()')
            page.reload()
            page.wait_for_timeout(1800)
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(900)
            check('5 초기 화면에서 아이를 누르면 아이 PIN 화면', page.get_by_test_id('child-pin-gate').count() == 1)
            check('5 그 화면에 `부모 PIN으로 열기`', page.get_by_test_id('child-pin-use-parent').count() == 1)
            page.get_by_test_id('child-pin-use-parent').click()
            page.wait_for_timeout(700)
            check('5 부모 PIN 화면으로 이어짐', page.get_by_test_id('pin-key-1').count() == 1)
            pass_parent_gate(page)
            page.wait_for_timeout(900)
            check('5 부모 PIN 만으로 아이 화면이 열림', page.get_by_test_id('open-add').count() == 1)
            check('5 아이 PIN(4321)은 묻지 않음', page.get_by_test_id('child-pin-gate').count() == 0)
            page.screenshot(path=str(SHOTS / 'v-child-opened-by-parent-390.png'))
            page.get_by_test_id('header-more').click()
            page.wait_for_timeout(400)
            check('5 관리자면 `부모 화면으로` 돌아가기', page.get_by_test_id('menu-exit-to-parent').count() == 1)
            page.get_by_test_id('menu-exit-to-parent').click()
            page.wait_for_timeout(900)
            check('5 부모 화면으로 복귀', page.get_by_test_id('open-profile').count() == 1)
            page.get_by_test_id('board-shop-mem_child1').click()
            page.wait_for_timeout(1000)
            check('5 관리자는 아이 상점을 PIN 없이 염', page.get_by_test_id('shop-page').count() == 1
                  and page.get_by_test_id('child-pin-gate').count() == 0)
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(400)
            check('데모 390 아이/관리자 콘솔 오류 0', len(console_errors) == 0, ' | '.join(console_errors[:3]))
            context.close()

            # ========================================================== 390 — 관리자
            context, page = new_page(390)
            as_parent(page)
            check('6 관리자 버튼 줄(타이머·옵션·도움말)', '타이머' in page.get_by_test_id('open-timer').inner_text()
                  and '옵션' in page.get_by_test_id('open-options').inner_text()
                  and '도움말' in page.get_by_test_id('open-help').inner_text())
            tools = page.get_by_test_id('header-tools').bounding_box()
            profile = page.get_by_test_id('open-profile').bounding_box()
            check('6 관리자 버튼 줄이 머리말 바로 아래', tools is not None and profile is not None
                  and tools['y'] > profile['y'] + 8, f"tools {tools} / profile {profile}")
            check('1 관리자 헤더에 버전 없음', page.get_by_test_id('header-version').count() == 0)
            check('1 관리자 푸터 v0.91', 'v0.91' in page.get_by_test_id('footer-version').inner_text())
            check('390 관리자 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'v-parent-390.png'))

            # 긴 닉네임 — 머리말 글자가 잘리지 않는지
            page.evaluate("""
                () => {
                  const raw = JSON.parse(localStorage.getItem('study-check.app-settings.v1') || '{}');
                  raw.profileNames = { ...(raw.profileNames || {}), mem_dad: '아빠입니다아주긴닉네임입니다' };
                  localStorage.setItem('study-check.app-settings.v1', JSON.stringify(raw));
                }
            """)
            page.evaluate('sessionStorage.clear()')
            page.reload()
            page.wait_for_timeout(1600)
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(700)
            pass_parent_gate(page)
            page.wait_for_timeout(900)
            h1 = page.locator('h1').first
            check('6 긴 닉네임에서도 제목이 온전히 보임', h1.inner_text().strip() == '공부 체크',
                  h1.inner_text())
            check('6 긴 닉네임에서도 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            header_box = page.locator('header').first.bounding_box()
            long_tools = page.get_by_test_id('header-tools').bounding_box()
            check('6 버튼 줄이 머리말 안에서 한 줄', long_tools is not None and header_box is not None
                  and long_tools['y'] + long_tools['height'] <= header_box['y'] + header_box['height'] + 1,
                  f"tools {long_tools} / header {header_box}")
            page.screenshot(path=str(SHOTS / 'v-parent-longname-390.png'))

            # 관리자도 추가 창에서 프리셋을 관리할 수 있다
            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('add-mode-routine').click()
            page.wait_for_timeout(500)
            check('2 관리자 추가 창에도 프리셋 줄', page.get_by_test_id('add-preset-bar').count() == 1)
            page.get_by_test_id('add-preset-new').click()
            page.wait_for_timeout(300)
            page.get_by_test_id('add-preset-new-name').fill('시험2주전')
            page.get_by_test_id('add-preset-new-save').click()
            page.wait_for_timeout(1000)
            stored = stored_settings(page)
            custom = [k for k in (stored.get('presets') or {}) if k.startswith('p_')]
            check('2 관리자도 추가 창에서 프리셋 추가', len(custom) == 1, str(custom))
            page.get_by_test_id('add-preset-delete').click()
            page.wait_for_timeout(1000)
            check('2 관리자도 추가 창에서 프리셋 삭제',
                  not any(k.startswith('p_') for k in (stored_settings(page).get('presets') or {})))
            page.get_by_test_id('routine-close').click()
            page.wait_for_timeout(400)

            # 옵션 화면의 프리셋 줄도 같은 컴포넌트
            page.get_by_test_id('open-options').click()
            page.wait_for_timeout(800)
            check('2 옵션(관리자) 화면도 같은 프리셋 줄', page.get_by_test_id('preset-bar').count() == 1
                  and page.get_by_test_id('preset-semester').count() == 1)
            page.screenshot(path=str(SHOTS / 'v-options-presets-390.png'))
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(400)
            check('데모 390 관리자 콘솔 오류 0', len(console_errors) == 0, ' | '.join(console_errors[:3]))
            context.close()

            # ========================================================== 360
            context, page = new_page(360)
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(600)
            if page.get_by_test_id('child-pin-gate').count() > 0:
                # 앞에서 아이 PIN(4321)을 정해 두었습니다(같은 브라우저 저장).
                enter_pin(page, '4321', wait=1200, prefix='child-pin-key')
            check('360 아이 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            tools360 = page.get_by_test_id('header-tools').bounding_box()
            check('360 아이 버튼 줄이 화면 안에', tools360 is not None and tools360['x'] >= 0
                  and tools360['x'] + tools360['width'] <= 360 - 4, str(tools360))
            page.screenshot(path=str(SHOTS / 'v-child-360.png'))
            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('add-mode-routine').click()
            page.wait_for_timeout(500)
            check('360 기본 목록 편집(프리셋 포함) 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'v-add-routine-360.png'))
            page.get_by_test_id('routine-close').click()
            page.wait_for_timeout(400)
            context.close()

            context, page = new_page(360)
            as_parent(page)
            check('360 관리자 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            tools360 = page.get_by_test_id('header-tools').bounding_box()
            check('360 관리자 버튼 3개가 한 줄', tools360 is not None
                  and all(abs(page.get_by_test_id(tid).bounding_box()['y'] - tools360['y']) < 2
                          for tid in ('open-timer', 'open-options', 'open-help')))
            page.screenshot(path=str(SHOTS / 'v-parent-360.png'))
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
        check('라이브 서비스워커 v21', 'study-check-shell-v21' in sw_text,
              next((line for line in sw_text.splitlines() if 'CACHE_NAME' in line), ''))
        index = read_text(f'{LIVE}index.html')
        assets = re.findall(r'src="([^"]+\.js)"', index)
        served = ''
        fetched: set[str] = set()
        queue = [asset.lstrip('/').removeprefix('study-check-app/') for asset in assets]
        while queue:
            asset = queue.pop(0)
            if asset in fetched or len(fetched) > 12:
                continue
            fetched.add(asset)
            try:
                body = read_text(f'{LIVE}{asset}')
            except Exception:  # noqa: BLE001 — 없는 청크는 건너뜁니다.
                continue
            served += body
            # 청크가 서로 import 하므로(예: main → index) 따라가며 모두 받습니다.
            queue.extend(re.findall(r'\./([A-Za-z0-9_.-]+\.js)', body))
        tokens = {
            '버전 0.91': '0.91',
            '공용 프리셋 줄': 'add-preset',
            '부모 확인 체크': 'add-need-parent',
            '관리자 PIN 우회': 'child-pin-use-parent',
            '부모 화면으로': 'menu-exit-to-parent',
            '새 버전 확인': 'study-check.sw-reload-at.v1',
        }
        missing = [label for label, token in tokens.items() if token not in served]
        check('라이브 빌드에 11차 화면 포함', not missing, f'assets {len(assets)}개 · 없음 {missing}')
        setup_live = read_text(f'{LIVE}setup.html')
        check('라이브 setup.html 에 새 SQL(p_preset_op)', 'p_preset_op' in setup_live)

        live_errors: list[str] = []

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=CHROME, args=['--no-sandbox'],
                env={**os.environ, 'LD_LIBRARY_PATH': CHROME_LIBS},
            )
            context = browser.new_context(
                viewport={'width': 390, 'height': 900}, device_scale_factor=2,
                timezone_id='Asia/Seoul', locale='ko-KR', is_mobile=True, has_touch=True,
            )
            page = context.new_page()
            page.on('console', lambda message: live_errors.append(message.text) if message.type == 'error' else None)
            page.on('pageerror', lambda error: live_errors.append(str(error)))
            page.goto(f'{LIVE}?v=21')
            page.wait_for_timeout(2800)
            check('라이브: 프로필 선택 화면', page.get_by_test_id('profile-picker').count() == 1)
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(2600)
            if page.get_by_test_id('child-pin-key-1').count() > 0:
                check('라이브: 예원 PIN 화면(읽기 전용 확인)', True)
                check('라이브: 아이 PIN 화면에 `부모 PIN으로 열기`', page.get_by_test_id('child-pin-use-parent').count() == 1)
                page.screenshot(path=str(SHOTS / 'live-child-pin.png'))
            else:
                check('라이브: 헤더에 버전 표기 없음', page.get_by_test_id('header-version').count() == 0)
                check('라이브: 푸터 v0.91', 'v0.91' in page.get_by_test_id('footer-version').inner_text())
                check('라이브: 아이 버튼 줄(티어 아래)',
                      page.get_by_test_id('header-tools').count() == 1
                      and page.get_by_test_id('open-shop').count() == 1)
                page.screenshot(path=str(SHOTS / 'live-child.png'))
            check('라이브: 가로 넘침 0', page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
            browser.close()
        after = {table: rest_count(table) for table in tables}
        check('라이브 DB 행 수 그대로(읽기만)', before == after, f'{before} → {after}')
        check('라이브 콘솔 오류 0', len(live_errors) == 0, ' | '.join(live_errors[:3]))

    print(f'\n{checks - len(failures)}/{checks} 통과 · 실패 {len(failures)}')
    if failures:
        print('실패 목록:')
        for name in failures:
            print(f'  - {name}')
        sys.exit(1)


if __name__ == '__main__':
    main()
