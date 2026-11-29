"""공부 체크 7차(1~2번) 통합 검증 — 정적 + 단위 + 데모(기기 저장) UI + (--live) 라이브 읽기

    # 데모(기기 저장) 빌드
    VITE_SUPABASE_URL= VITE_SUPABASE_ANON_KEY= npx vite build --outDir dist-demo
    python3 scripts/verify-batch7.py            # 정적 + 단위 + 데모(390·360)
    python3 scripts/verify-batch7.py --live     # 위 + 라이브(GitHub Pages) 읽기 검증

점검 항목(7차 1~2번)
  1  관리자(부모) 옵션 → 🔐 설정·백업 안 `👥 프로필·계정 관리` 에서 학생 계정 삭제
     · 초기 프로필 선택 화면에는 삭제 버튼이 없음
     · 2단계 확인 팝업(취소하면 그대로 / 삭제하면 계정·공부 기록이 함께 사라짐)
  2  관리자(부모) 계정도 삭제 가능 — 단, 관리자는 최소 1명이 남고 마지막 관리자는 삭제 불가
     (버튼 잠금 + 안내 문구, 눌러도 삭제되지 않음)
     · 지금 쓰던 관리자를 지우면 남은 관리자로 이어서 사용(옵션 화면 유지)

라이브는 **읽기만** 합니다 — DB 행 수가 그대로인지 확인합니다.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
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
SHOTS = ROOT / 'scripts' / 'shots-batch7'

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


# ---------------------------------------------------------------- 정적 검증
def run_static() -> None:
    options = (ROOT / 'src' / 'components' / 'OptionsPage.tsx').read_text()
    picker = (ROOT / 'src' / 'components' / 'ProfilePicker.tsx').read_text()
    store = (ROOT / 'src' / 'lib' / 'store.ts').read_text()
    context = (ROOT / 'src' / 'lib' / 'study-context.tsx').read_text()
    settings = (ROOT / 'src' / 'lib' / 'app-settings.ts').read_text()
    supabase = (ROOT / 'src' / 'lib' / 'supabase.ts').read_text()
    sw = (ROOT / 'public' / 'sw.js').read_text()
    app = (ROOT / 'src' / 'App.tsx').read_text()

    check('서비스 워커 캐시 v17', 'study-check-shell-v17' in sw,
          next((line for line in sw.splitlines() if 'CACHE_NAME' in line), ''))

    # 1) 관리자 페이지 안 계정 관리 + 2단계 확인
    check('1 옵션(관리자) 안에 👥 프로필·계정 관리 섹션이 있음',
          'data-testid="accounts-section"' in options and '👥 프로필·계정 관리' in options)
    check('1 계정마다 삭제 버튼(account-delete-*)', 'account-delete-${item.id}' in options)
    check('1 2단계 확인 팝업(account-delete-confirm)과 [취소]/[삭제]',
          'account-delete-confirm' in options and 'account-delete-cancel' in options
          and 'account-delete-apply' in options)
    check('1 초기 프로필 선택 화면에는 계정 삭제 버튼이 없음',
          'account-delete' not in picker and '계정을 지울' not in picker
          and 'deleteMember' not in picker)

    # 2) 마지막 관리자 차단 규칙
    check('2 마지막 관리자 판정 함수(deleteBlockReason)를 화면과 데이터 계층이 함께 씀',
          'export function deleteBlockReason' in store and 'deleteBlockReason' in options
          and 'deleteBlockReason' in context)
    check('2 안내 문구가 화면에 보임(account-block-*)',
          'account-block-${item.id}' in options and '관리자는 최소 1명' in store)
    check('2 삭제 불가면 버튼을 잠금(disabled)', 'disabled={Boolean(reason) || deleteBusy}' in options)
    check('2 관리자 계정도 삭제 대상(부모 role 을 막지 않음)',
          "item.role === 'parent' ? '관리자'" in options and 'role === \'parent\' && !remaining.some' in store)

    # 데이터 계층
    check('구성원·공부 줄을 함께 지우는 deleteMember', 'export function deleteMember' in store
          and 'tasks: db.tasks.filter((task) => task.member_id !== memberId)' in store)
    check('가족 DB 모드는 지운 목록(removedMembers)으로 화면에서 숨김',
          'removedMembers' in settings and 'withoutRemoved' in context
          and "modeRef.current === 'supabase'" in context)
    check('추가 SQL 없음 — Supabase 어댑터에 새 삭제 함수가 없음',
          'delete_member' not in supabase and 'removedMembers' not in supabase)
    check('지운 계정의 프로필 설정·PIN·시간 기록도 정리',
          'profilePins: drop(settings.profilePins)' in context
          and 'timeUsage: settings.timeUsage.filter' in context)
    check('지금 쓰던 계정을 지우면 남은 관리자로 이어서 사용',
          'const fallback = dbRef.current.members.find((member) => member.role === \'parent\')' in context)
    check('지운 아이 프로필을 들고 있던 아이 폰은 관리자 화면 대신 프로필 선택부터',
          'pickedChildGone' in app and 'if (!profilePicked || pickedChildGone)' in app)


# ---------------------------------------------------------------- 단위 검증
def run_units() -> None:
    out = ROOT / '.tmp-b7'
    out.mkdir(exist_ok=True)
    env = os.environ.copy()
    env['PATH'] = NODE_BIN + os.pathsep + env.get('PATH', '')
    result = subprocess.run(
        [str(ROOT / 'node_modules' / '.bin' / 'esbuild'), 'src/lib/store.ts', 'src/lib/seed.ts', '--bundle',
         '--format=esm', '--platform=node', '--outdir=' + str(out / 'bundle')],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        failures.append('단위 번들 실패(store·seed)')
        return

    script = out / 'run.mjs'
    script.write_text(
        r"""
import { createSeedDB } from './bundle/seed.js';
import { deleteMember, deleteBlockReason, PermissionError } from './bundle/store.js';

const result = (name, cond, extra = '') => console.log(`RESULT\t${cond ? 'PASS' : 'FAIL'}\t${name}\t${extra}`);

const db = createSeedDB(new Date('2026-11-29T06:00:00.000Z'));
const dad = db.members.find((m) => m.id === 'mem_dad');
const mom = db.members.find((m) => m.id === 'mem_mom');
const child1 = db.members.find((m) => m.id === 'mem_child1');
const child2 = db.members.find((m) => m.id === 'mem_child2');

// 1) 학생 계정 삭제 — 구성원과 그 사람 공부 줄이 함께 사라진다
const child2Tasks = db.tasks.filter((t) => t.member_id === 'mem_child2').length;
const next = deleteMember(db, dad, 'mem_child2', db.members);
result('1 학생 계정이 목록에서 사라짐', !next.members.some((m) => m.id === 'mem_child2'),
  next.members.map((m) => m.id).join(','));
result('1 그 학생의 공부 줄도 함께 삭제', child2Tasks > 0
  && next.tasks.every((t) => t.member_id !== 'mem_child2')
  && next.tasks.length === db.tasks.length - child2Tasks,
  `${db.tasks.length} → ${next.tasks.length} (빼는 줄 ${child2Tasks})`);
result('1 다른 사람의 공부 줄은 그대로',
  next.tasks.filter((t) => t.member_id === 'mem_child1').length === db.tasks.filter((t) => t.member_id === 'mem_child1').length);
result('1 원본 DB 는 바뀌지 않음(순수 함수)', db.members.length === 4 && db.tasks.length > next.tasks.length);

// 2) 관리자 계정 삭제 — 다른 관리자가 남아 있으면 가능
const afterMom = deleteMember(db, dad, 'mem_mom', db.members);
result('2 관리자(엄마) 계정도 삭제 가능', !afterMom.members.some((m) => m.id === 'mem_mom'));
const afterDad = deleteMember(db, mom, 'mem_dad', db.members);
result('2 다른 관리자(아빠) 계정도 삭제 가능', !afterDad.members.some((m) => m.id === 'mem_dad'));

// 3) 마지막 관리자 1명은 삭제 불가
let blocked = '';
try { deleteMember(db, dad, 'mem_dad', [dad, child1]); } catch (error) { blocked = String(error.message || error); }
result('2 마지막 관리자는 삭제 차단', blocked.includes('최소 1명'), blocked);
result('2 마지막 관리자 판정(화면용 함수)', (deleteBlockReason([dad, child1], 'mem_dad') || '').includes('최소 1명'),
  String(deleteBlockReason([dad, child1], 'mem_dad')));
result('2 관리자가 둘이면 아무도 막히지 않음',
  deleteBlockReason([dad, mom, child1], 'mem_dad') === null && deleteBlockReason([dad, mom, child1], 'mem_mom') === null);
result('2 학생은 관리자가 한 명뿐이어도 삭제 가능', deleteBlockReason([dad, child1], 'mem_child1') === null);
result('2 마지막 계정 하나는 삭제 불가', (deleteBlockReason([dad], 'mem_dad') || '').includes('마지막 계정'),
  String(deleteBlockReason([dad], 'mem_dad')));

// 4) 권한 — 아이는 계정을 지울 수 없다
let childBlocked = false;
try { deleteMember(db, child1, 'mem_child2', db.members); } catch (error) { childBlocked = error instanceof PermissionError; }
result('1 아이는 계정 삭제 불가(부모만)', childBlocked);

// 5) 가족 설정으로 만든 관리자(extraMembers)까지 세어 마지막 관리자 판정
const extraMom = { ...mom, id: 'mem_p_extra', name: '새 관리자' };
result('2 설정으로 만든 관리자도 남아 있으면 현재 관리자 삭제 가능',
  deleteBlockReason([dad, extraMom], 'mem_dad') === null);
result('2 설정으로 만든 관리자만 남으면 그 관리자가 마지막 관리자',
  (deleteBlockReason([extraMom, db.members.find((m) => m.id === 'mem_child1')], 'mem_p_extra') || '').includes('최소 1명'),
  String(deleteBlockReason([extraMom, child1], 'mem_p_extra')));
""",
    )
    env2 = os.environ.copy()
    env2['PATH'] = NODE_BIN + os.pathsep + env2.get('PATH', '')
    run = subprocess.run([str(pathlib.Path(NODE_BIN) / 'node'), str(script)], cwd=out, env=env2,
                         capture_output=True, text=True)
    if run.returncode != 0:
        print(run.stderr[-2000:], file=sys.stderr)
        failures.append('단위 검증 실행 실패')
    for line in run.stdout.splitlines():
        if line.startswith('RESULT\t'):
            _, status, name_, extra = line.split('\t')
            check(f'단위 {name_}', status == 'PASS', extra)


# ---------------------------------------------------------------- 데모 UI 검증
def main() -> None:
    SHOTS.mkdir(exist_ok=True)
    run_static()
    run_units()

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
                    viewport={'width': width, 'height': 844}, device_scale_factor=2,
                    timezone_id='Asia/Seoul', locale='ko-KR', is_mobile=True, has_touch=True,
                    accept_downloads=True,
                )
                page = context.new_page()
                page.on('console', lambda message: console_errors.append(message.text) if message.type == 'error' else None)
                page.on('pageerror', lambda error: console_errors.append(str(error)))
                return context, page

            def overflow(page) -> int:
                return page.evaluate('document.documentElement.scrollWidth - window.innerWidth')

            def card_overflow(page, testid: str) -> int:
                return page.evaluate(
                    """(id) => {
                        const el = document.querySelector(`[data-testid="${id}"]`);
                        if (!el) return -1;
                        const card = el.closest('section') || el;
                        return card.scrollWidth - card.clientWidth;
                    }""",
                    testid,
                )

            def enter_pin(page, prefix: str, pin: str, wait: int = 900) -> None:
                for key in pin:
                    page.get_by_test_id(f'{prefix}{key}').click()
                    page.wait_for_timeout(110)
                page.wait_for_timeout(wait)

            def open_accounts(page) -> None:
                page.get_by_test_id('open-options').click()
                page.wait_for_timeout(700)
                page.get_by_test_id('option-tab-system').click()
                page.wait_for_timeout(400)

            def local_db(page) -> dict:
                raw = page.evaluate("localStorage.getItem('study-check.db.v1')")
                return json.loads(raw) if raw else {}

            def local_settings(page) -> dict:
                raw = page.evaluate("localStorage.getItem('study-check.app-settings.v1')")
                return json.loads(raw) if raw else {}

            # ========================================================== 390px — 1·2번 전체 흐름
            context, page = new_page(390)
            page.goto(f'{BASE}index.html')
            page.wait_for_timeout(1500)
            check('초기 화면은 프로필 선택', page.get_by_test_id('profile-picker').count() == 1)
            check('1 초기 화면에 계정 삭제 버튼이 없음',
                  page.locator('[data-testid^="account-delete"]').count() == 0)
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(700)
            enter_pin(page, 'pin-key-', '1234', wait=500)
            enter_pin(page, 'pin-key-', '1234', wait=1500)
            check('부모 화면 입장', page.get_by_test_id('open-options').count() == 1)

            open_accounts(page)
            check('1 옵션 → 🔐 설정·백업 안에 👥 프로필·계정 관리', page.get_by_test_id('accounts-section').count() == 1)
            rows = page.locator('[data-testid^="account-row-"]')
            check('1 가족 계정 4개가 모두 보임', rows.count() == 4, str(rows.count()))
            check('1 계정마다 삭제 버튼', page.locator('[data-testid^="account-delete-"]').count() == 4)
            check('1 학생(첫째) 삭제 버튼 사용 가능',
                  page.get_by_test_id('account-delete-mem_child1').is_enabled())
            check('1 관리자(엄마) 삭제 버튼 사용 가능(관리자 둘)',
                  page.get_by_test_id('account-delete-mem_mom').is_enabled())
            check('1 지금 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            check('1 계정 관리 카드 가로 넘침 0', card_overflow(page, 'accounts-section') <= 0,
                  str(card_overflow(page, 'accounts-section')))
            page.screenshot(path=str(SHOTS / 'accounts-390.png'), full_page=True)

            before_total = 0
            stat = page.get_by_test_id('day-stat-mem_child2')
            if stat.count():
                label = stat.get_attribute('aria-label') or ''
                matched = re.search(r'전체 (\d+)개', label)
                before_total = int(matched.group(1)) if matched else 0
            check('기준: 둘째에게 오늘 공부 줄이 있음', before_total > 0, f'{before_total}개')

            # 1단계 — [삭제] → 확인 팝업. [취소] 면 그대로
            page.get_by_test_id('account-delete-mem_child2').click()
            page.wait_for_timeout(400)
            check('1 [삭제] 1단계 → 확인 팝업', page.get_by_test_id('account-delete-confirm').count() == 1)
            warning = page.get_by_test_id('account-delete-warning').inner_text()
            check('1 확인 팝업이 기록 삭제·되돌릴 수 없음을 알림',
                  '공부 기록' in warning and '되살릴 수 없' in warning, warning.replace('\n', ' ')[:80])
            page.screenshot(path=str(SHOTS / 'accounts-confirm-390.png'), full_page=True)
            page.get_by_test_id('account-delete-cancel').click()
            page.wait_for_timeout(400)
            check('1 [취소] 하면 팝업만 닫히고 계정은 그대로',
                  page.get_by_test_id('account-delete-confirm').count() == 0
                  and page.get_by_test_id('account-row-mem_child2').count() == 1)

            # 2단계 — 다시 [삭제] → 팝업 [삭제]
            page.get_by_test_id('account-delete-mem_child2').click()
            page.wait_for_timeout(300)
            page.get_by_test_id('account-delete-apply').click()
            page.wait_for_timeout(1200)
            check('1 팝업 [삭제] → 둘째 계정이 사라짐',
                  page.get_by_test_id('account-row-mem_child2').count() == 0)
            check('1 계정 목록이 3개로 줄어듦', page.locator('[data-testid^="account-row-"]').count() == 3,
                  str(page.locator('[data-testid^="account-row-"]').count()))
            after = local_db(page)
            remaining = after.get('tasks', [])
            check('1 기기 저장에서도 구성원이 지워짐(3명)',
                  len(after.get('members', [])) == 3, str([m.get('id') for m in after.get('members', [])]))
            check('1 둘째의 공부 줄은 함께 지워지고 첫째 줄은 그대로',
                  before_total > 0 and len(remaining) > 0
                  and all(t.get('member_id') != 'mem_child2' for t in remaining)
                  and all(t.get('member_id') == 'mem_child1' for t in remaining),
                  f"{len(remaining)}줄 · {sorted({t.get('member_id') for t in remaining})}")
            check('1 둘째의 오늘 통계도 화면에서 사라짐', page.get_by_test_id('day-stat-mem_child2').count() == 0)
            check('1 지운 계정이 가족 설정에도 기록됨',
                  'mem_child2' in (local_settings(page).get('removedMembers') or []),
                  str(local_settings(page).get('removedMembers')))
            page.screenshot(path=str(SHOTS / 'accounts-after-child-390.png'), full_page=True)

            # 2번 — 다른 관리자 삭제 후 마지막 관리자 잠금
            page.get_by_test_id('account-delete-mem_mom').click()
            page.wait_for_timeout(300)
            page.get_by_test_id('account-delete-apply').click()
            page.wait_for_timeout(1200)
            check('2 다른 관리자(엄마) 계정 삭제', page.get_by_test_id('account-row-mem_mom').count() == 0)
            check('2 남은 관리자(아빠)는 삭제 버튼이 잠김',
                  not page.get_by_test_id('account-delete-mem_dad').is_enabled())
            block = page.get_by_test_id('account-block-mem_dad').inner_text() if page.get_by_test_id('account-block-mem_dad').count() else ''
            check('2 마지막 관리자 차단 안내 문구가 보임', '최소 1명' in block, block.replace('\n', ' ')[:70])
            page.evaluate("document.querySelector('[data-testid=\"account-delete-mem_dad\"]').click()")
            page.wait_for_timeout(500)
            check('2 잠긴 버튼을 눌러도 확인 팝업이 뜨지 않음',
                  page.get_by_test_id('account-delete-confirm').count() == 0)
            check('2 마지막 관리자 계정은 그대로',
                  page.get_by_test_id('account-row-mem_dad').count() == 1)
            check('2 학생(첫째)은 관리자가 한 명이어도 삭제 가능',
                  page.get_by_test_id('account-delete-mem_child1').is_enabled())
            check('2 화면 가로 넘침 0(삭제 뒤)', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'accounts-last-admin-390.png'), full_page=True)

            # 지운 아이의 폰(그 아이 프로필을 고른 채)이면 관리자 화면 대신 프로필 선택부터
            page.evaluate("sessionStorage.setItem('study-check.profile-picked-member.v1', JSON.stringify({id:'mem_child2', role:'child'}))")
            page.reload()
            page.wait_for_timeout(1500)
            check('1 지운 아이 프로필을 들고 있던 아이 폰은 프로필 선택 화면으로',
                  page.get_by_test_id('profile-picker').count() == 1
                  and page.get_by_test_id('pick-mem_child2').count() == 0)
            context.close()

            # ========================================================== 360px — 지금 쓰는 관리자 삭제 + 좁은 화면
            context, page = new_page(360)
            page.goto(f'{BASE}index.html')
            page.wait_for_timeout(1500)
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(700)
            enter_pin(page, 'pin-key-', '1234', wait=500)
            enter_pin(page, 'pin-key-', '1234', wait=1500)
            open_accounts(page)
            check('360px 계정 관리 카드 가로 넘침 0', card_overflow(page, 'accounts-section') <= 0,
                  str(card_overflow(page, 'accounts-section')))
            check('360px 페이지 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'accounts-360.png'), full_page=True)

            page.get_by_test_id('account-delete-mem_dad').click()
            page.wait_for_timeout(300)
            page.get_by_test_id('account-delete-apply').click()
            page.wait_for_timeout(1300)
            check('2 지금 쓰던 관리자 계정도(다른 관리자가 있으면) 삭제 가능',
                  page.get_by_test_id('account-row-mem_dad').count() == 0)
            check('2 삭제 뒤에도 관리자 옵션 화면이 그대로 열림',
                  page.get_by_test_id('options-page').count() == 1
                  and page.get_by_test_id('accounts-section').count() == 1)
            mom_row = page.get_by_test_id('account-row-mem_mom')
            check('2 남은 관리자로 이어서 사용(지금 사용 중 표시)',
                  mom_row.count() == 1 and '지금 사용 중' in mom_row.inner_text(),
                  mom_row.inner_text().replace('\n', ' ') if mom_row.count() else '')
            check('2 남은 관리자도 마지막 관리자라 잠김',
                  not page.get_by_test_id('account-delete-mem_mom').is_enabled()
                  and page.get_by_test_id('account-block-mem_mom').count() == 1)
            page.evaluate("document.querySelector('[data-testid=\"account-delete-mem_mom\"]').click()")
            page.wait_for_timeout(400)
            check('2 잠긴 마지막 관리자는 눌러도 삭제되지 않음',
                  page.get_by_test_id('account-delete-confirm').count() == 0
                  and page.get_by_test_id('account-row-mem_mom').count() == 1)
            check('360px 삭제 뒤 페이지 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'accounts-self-delete-360.png'), full_page=True)
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(500)
            check('남은 관리자 화면으로 이어짐(부모 메인)', page.get_by_test_id('open-options').count() == 1)
            context.close()

            # ========================================================== 지운 계정은 다시 들어올 수 없음
            context, page = new_page(390)
            page.goto(f'{BASE}index.html')
            page.wait_for_timeout(1500)
            # 360px 검증에서 지운 계정 상태를 이어받지 않으므로, 이 기기에서 한 번 더 지운 뒤 확인합니다.
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(700)
            enter_pin(page, 'pin-key-', '1234', wait=500)
            enter_pin(page, 'pin-key-', '1234', wait=1500)
            open_accounts(page)
            page.get_by_test_id('account-delete-mem_child2').click()
            page.wait_for_timeout(300)
            page.get_by_test_id('account-delete-apply').click()
            page.wait_for_timeout(1000)
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(400)
            page.evaluate('sessionStorage.clear()')
            page.reload()
            page.wait_for_timeout(1400)
            check('1 지운 학생은 프로필 선택 화면에 다시 나오지 않음',
                  page.get_by_test_id('pick-mem_child2').count() == 0)
            check('남은 프로필 3개(아빠·엄마·첫째)',
                  page.locator('[data-testid^="pick-mem_"]').count() == 3,
                  str(page.locator('[data-testid^="pick-mem_"]').count()))
            page.screenshot(path=str(SHOTS / 'picker-after-delete.png'), full_page=True)
            check('데모 화면 콘솔 오류 0', len(console_errors) == 0, ' | '.join(console_errors[:3]))
            context.close()
            browser.close()
    finally:
        server.terminate()

    # ---------------------------------------------------------- 라이브 읽기 검증
    if '--live' in sys.argv:
        tables = ['tasks', 'family_members', 'family_tier_events', 'family_app_settings', 'family_notes']
        before = {table: rest_count(table) for table in tables}
        sw = read_text(f'{LIVE}sw.js')
        check('라이브 서비스워커 캐시 v17', 'study-check-shell-v17' in sw,
              next((line for line in sw.splitlines() if 'CACHE_NAME' in line), ''))
        index = read_text(f'{LIVE}index.html')
        assets = re.findall(r'src="([^"]+\.js)"', index)
        served = ''
        for asset in assets:
            served += read_text(f'{LIVE}{asset.lstrip("/").removeprefix("study-check-app/")}'
                                if not asset.startswith('http') else asset)
        check('라이브 빌드에 계정 관리 화면이 포함됨',
              'accounts-section' in served and 'account-delete-confirm' in served,
              f'assets {len(assets)}개')
        live_errors: list[str] = []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=CHROME, args=['--no-sandbox'],
                env={**os.environ, 'LD_LIBRARY_PATH': CHROME_LIBS},
            )
            context = browser.new_context(
                viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                timezone_id='Asia/Seoul', locale='ko-KR', is_mobile=True, has_touch=True,
            )
            page = context.new_page()
            page.on('console', lambda message: live_errors.append(message.text) if message.type == 'error' else None)
            page.on('pageerror', lambda error: live_errors.append(str(error)))
            page.goto(f'{LIVE}?v=17')
            page.wait_for_timeout(2500)
            check('라이브: 프로필 선택 화면', page.get_by_test_id('profile-picker').count() == 1)
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(2500)
            check('라이브: 가족 화면이 그대로 열림', page.get_by_test_id('open-add').count() == 1)
            check('라이브: 가로 넘침 없음',
                  page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
            page.screenshot(path=str(SHOTS / 'live-child.png'), full_page=True)
            check('라이브 콘솔 오류 0', len(live_errors) == 0, ' | '.join(live_errors[:3]))
            browser.close()
        after = {table: rest_count(table) for table in tables}
        check('라이브 DB 행 수 그대로', before == after, f'{before} → {after}')

    print(f'\n총 {checks}개 검사 · 실패 {len(failures)}개')
    for name in failures:
        print('  ✗', name)
    raise SystemExit(1 if failures else 0)


if __name__ == '__main__':
    main()
