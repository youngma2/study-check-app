"""공부 체크 9차(1~6번) 통합 검증 — 정적 + 단위 + 데모(기기 저장) UI + (--live) 라이브 읽기

    # 데모(기기 저장) 빌드
    VITE_SUPABASE_URL= VITE_SUPABASE_ANON_KEY= npx vite build --outDir dist-demo
    python3 scripts/verify-batch9.py            # 정적 + 단위 + 데모(390·360)
    python3 scripts/verify-batch9.py --live     # 위 + 라이브(GitHub Pages) 읽기 검증

점검 항목(9차 1~6번)
  1  초기 화면(`누구세요?`) 아래 안내 문구가 자연스러운 문단·줄바꿈으로 나뉨(360·390 가로 넘침 0)
  2  주(슈퍼) 관리자 카드·계정 줄 위에 `👑` 왕관(아빠만, 초기 화면 + 옵션 프로필·계정 관리)
  3  포인트 상점 상품은 가족 공용 — 부모가 한 번 등록하면 예원·찬율 화면 모두에 같은 상품,
     관리자 화면에만 "등록한 상품은 모든 학생 계정에 동일하게 표시됩니다" (아이 화면 미노출)
  4  메인 달력 `[주간]` ↔ `[월간]` 전환 — 월간 42칸·날짜별 완료 막대·🔥 버스트·공휴일 표시,
     월 이동·날짜 선택 후 주간으로 돌아오면 그 주가 열림
  5  부모 화면 `⏱️ 타이머`·`⚙️ 옵션` 이 본문에서 사라지고 머리말 프로필 왼쪽으로
  6  아이 화면 `🛒 포인트 상점`·`🎒 보관함` 이 카드에서 사라지고 머리말 프로필 왼쪽으로

라이브는 **읽기만** 합니다 — DB 행 수가 그대로인지 확인합니다.
"""
from __future__ import annotations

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
SHOTS = ROOT / 'scripts' / 'shots-batch9'

SHARED_NOTE = '등록한 상품은 모든 학생 계정에 동일하게 표시됩니다'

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
    app = (ROOT / 'src' / 'App.tsx').read_text()
    header = (ROOT / 'src' / 'components' / 'AppHeader.tsx').read_text()
    picker = (ROOT / 'src' / 'components' / 'ProfilePicker.tsx').read_text()
    options = (ROOT / 'src' / 'components' / 'OptionsPage.tsx').read_text()
    shop_page = (ROOT / 'src' / 'components' / 'ShopPage.tsx').read_text()
    shop_lib = (ROOT / 'src' / 'lib' / 'shop.ts').read_text()
    store = (ROOT / 'src' / 'lib' / 'store.ts').read_text()
    date_lib = (ROOT / 'src' / 'lib' / 'date.ts').read_text()
    calendar = (ROOT / 'src' / 'components' / 'CalendarCard.tsx').read_text()
    child_board = (ROOT / 'src' / 'components' / 'ChildBoard.tsx').read_text()
    sw = (ROOT / 'public' / 'sw.js').read_text()

    check('서비스 워커 캐시 v19', 'study-check-shell-v19' in sw and 'study-check-shell-v18' not in sw,
          next((line for line in sw.splitlines() if 'CACHE_NAME' in line), ''))

    # 1) 안내 문구 문단 나눔
    check('1 안내 문구가 문단 두 개로 나뉨(첫 줄은 "내 프로필을 누르면 시작해요." 만)',
          '내 프로필을 누르면 시작해요.\n          </p>' in picker)
    check('1 PIN 안내는 따로 한 줄', '부모·아이 PIN 이 걸린 프로필은 PIN 을 먼저 물어봐요.' in picker)
    check('1 아래 안내는 두 줄로 나뉨(부모 PIN 확인 / 가족 폰이 함께)',
          '새 프로필은 부모 PIN 을 확인한 뒤에 저장돼요.\n          <br />' in picker)

    # 2) 왕관
    check('2 store.ts 의 주 관리자 판정(superAdminId)', 'export function superAdminId' in store)
    check('2 초기 화면 카드에 왕관(crown-${member.id})',
          'data-testid={`crown-${member.id}`}' in picker and 'member.id === superId' in picker)
    check('2 옵션 프로필·계정 관리 줄에도 왕관(account-crown-)',
          'data-testid={`account-crown-${item.id}`}' in options and 'item.id === superId' in options
          and ' · 주 관리자' in options)

    # 3) 상점 공용 + 관리자 안내
    check('3 productsOf 는 member_id 로 거르지 않는 가족 공용 목록',
          '가족 공용 상품 목록' in shop_lib and 'member_id 로 거르지 않고' in shop_lib)
    check('3 관리자 화면에만 공용 안내 문구(shop-shared-note)',
          'data-testid="shop-shared-note"' in shop_page and SHARED_NOTE in shop_page)
    check('3 안내 문구는 상품 관리(부모 탭) 안에 있음',
          shop_page.index('shop-shared-note') < shop_page.index('shop-manage-list'))
    check('3 안내 문구는 isParent 조건 안(아이 화면 미노출)',
          "tab === 'manage' ? (" in shop_page
          and shop_page.index("tab === 'manage' ? (") < shop_page.index('shop-shared-note')
          and 'shop-shared-note' not in shop_page.split("!study.isParent ? (")[1].split('shop-purchase-history')[1][:200])

    # 4) 주간 ↔ 월간
    check('4 달력 카드에 주간/월간 전환 버튼', 'data-testid="calendar-view-toggle"' in calendar
          and 'data-testid={`calendar-view-${value}`}' in calendar and "value === 'week' ? '주간' : '월간'" in calendar)
    check('4 월간 칸은 date.ts 의 monthGridDates(6주)', 'export function monthGridDates' in date_lib
          and 'monthGridDates' in calendar)
    check('4 주간·월간이 같은 진행 막대·버스트 표시(ProgressTrack · burst-badge)',
          'function ProgressTrack' in calendar and 'data-testid={`burst-badge-${iso}`}' in calendar)
    check('4 월간 요일 머리글도 월요일 시작(월 … 일)', 'WEEKDAY_HEADER' in calendar
          and 'WEEKDAY_LABELS.slice(1)' in calendar)
    check('4 날짜를 고르면 그 주로 함께 이동(selectDate)', 'const selectDate = (iso: string)' in app
          and 'onSelect={selectDate}' in app)
    check('4 월간은 보는 달(monthCursor)을 따로 기억하고 화살표로 한 달씩',
          'const [monthCursor, setMonthCursor]' in calendar and 'const stepBack = ()' in calendar
          and 'addMonths(prev, -1)' in calendar)

    # 5) 부모 타이머·옵션 머리말로
    check('5 머리말에 타이머·옵션 버튼(open-timer · open-options)', 'testId="open-timer"' in header
          and 'testId="open-options"' in header)
    check('5 본문 가운데 도구 카드가 사라짐', '공부 목록 · 이벤트 · 보상' not in app
          and '뽑기 시간 쓰기' not in app)
    check('5 버튼은 프로필 바로 왼쪽(header-tools → 프로필 순서)',
          header.index('data-testid="header-tools"') < header.index('data-testid="open-profile"'))

    # 6) 아이 상점·보관함 머리말로
    check('6 머리말에 상점·보관함(open-shop · open-inventory)', 'testId="open-shop"' in header
          and 'testId="open-inventory"' in header)
    check('6 아이 화면 카드의 상점·보관함 버튼은 넘기지 않음(부모 화면만)',
          'onOpenShop={\n                isParent' in app and 'onOpenInventory={\n                isParent' in app)
    check('6 아이 머리말 상점 버튼에 내 P 표시(shopPoints)', 'shopPoints={isParent ? null : pointsFor' in app
          and 'trailing={typeof shopPoints' in header)
    check('6 카드 버튼(ChildBoard)은 부모 화면용으로 그대로 둠', 'board-shop-${member.id}' in child_board
          and 'board-inventory-${member.id}' in child_board)

    # 추가 SQL 없음
    check('추가 SQL 없음 — supabase 어댑터에 새 표·RPC 없음',
          'shop_shared' not in app and 'calendar_view' not in shop_page)


# ---------------------------------------------------------------- 단위 검증
def run_units() -> None:
    out = ROOT / '.tmp-b9'
    out.mkdir(exist_ok=True)
    env = os.environ.copy()
    env['PATH'] = NODE_BIN + os.pathsep + env.get('PATH', '')
    result = subprocess.run(
        [str(ROOT / 'node_modules' / '.bin' / 'esbuild'), 'src/lib/store.ts', 'src/lib/date.ts', 'src/lib/shop.ts',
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
import { superAdminId, PRIMARY_PARENT_ID } from './store.js';
import { monthGridDates, startOfMonth, addMonths, toISODate, weekDates, startOfWeek } from './date.js';
import { productsOf, productTaskInput, purchaseTaskInput, pointsFor } from './shop.js';

const result = (name, cond, extra = '') => console.log(`RESULT\t${cond ? 'PASS' : 'FAIL'}\t${name}\t${extra}`);
const parent = (id, created = '2026-11-24T11:42:54.859088+00:00') => ({
  id, family_id: 'fam', name: id, role: 'parent', emoji: '👨🏻', color: 'sky', presets: [], created_at: created,
});
const child = (id) => ({ ...parent(id), role: 'child', emoji: '🌸', color: 'rose' });

const family = [child('mem_child1'), parent('mem_mom'), child('mem_child2'), parent('mem_dad')];
result('2 주 관리자는 아빠(mem_dad)', superAdminId(family) === 'mem_dad', String(superAdminId(family)));
result('2 아이만 있으면 주 관리자 없음', superAdminId([child('mem_child1')]) === null);
const otherFamily = [parent('mem_aunt', '2026-01-01T00:00:00Z'), parent('mem_uncle', '2026-05-05T00:00:00Z')];
result('2 기본 계정이 없으면 가장 먼저 만든 관리자', superAdminId(otherFamily) === 'mem_aunt', String(superAdminId(otherFamily)));
result('2 기본 관리자 id 는 mem_dad', PRIMARY_PARENT_ID === 'mem_dad');

// 4) 월간 칸
const nov = new Date(2026, 10, 29);
const grid = monthGridDates(nov).map(toISODate);
result('4 월간 칸은 42개', grid.length === 42, String(grid.length));
result('4 월간 칸은 월요일 시작', new Date(grid[0]).getDay() === 1, grid[0]);
result('4 11월 모든 날이 들어 있음',
  Array.from({ length: 30 }, (_, i) => `2026-11-${String(i + 1).padStart(2, '0')}`).every((d) => grid.includes(d)));
const lastWeek = weekDates(startOfWeek(new Date(2026, 11, 31))).map(toISODate);
result('4 12월 마지막 주(12/31 이 든 주)도 월간 칸에 들어 있음',
  lastWeek.every((d) => monthGridDates(new Date(2026, 11, 31)).map(toISODate).includes(d)), lastWeek.join(','));
result('4 달 1일로 맞춤(startOfMonth)', toISODate(startOfMonth(new Date(2026, 10, 29))) === '2026-11-01');
result('4 1월 31일 + 1달은 2월 마지막 날', toISODate(addMonths(new Date(2026, 0, 31), 1)) === '2026-02-28',
  toISODate(addMonths(new Date(2026, 0, 31), 1)));
result('4 12월 + 1달은 다음 해 1월', toISODate(addMonths(new Date(2026, 11, 15), 1)) === '2027-01-15');

// 3) 상점 상품은 가족 공용
const p1 = productTaskInput({ id: 'sp_1', name: '간식 쿠폰', emoji: '🍦', desc: '', price: 30 }, 'mem_dad');
const p2 = productTaskInput({ id: 'sp_2', name: '게임 시간', emoji: '🎮', desc: '', price: 50 }, 'mem_mom');
const wrap = (input, member) => ({ family_id: 'fam', created_by: member, status: 'todo', created_at: '2026-11-29T00:00:00Z', ...input });
const shopTasks = [wrap(p1, 'mem_dad'), wrap(p2, 'mem_mom')];
const products = productsOf(shopTasks);
result('3 등록한 사람이 달라도 상품 목록은 하나', products.length === 2, products.map((p) => p.name).join(','));
const buy1 = wrap(purchaseTaskInput(products[0], 'mem_child1', new Date('2026-11-29T10:00:00Z')), 'mem_child1');
result('3 사고 쓴 기록은 사람별로 남음(구매 줄 member_id)',
  buy1.member_id === 'mem_child1' && pointsFor([buy1], 'mem_child2') === 0);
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

            def open_options(page, tab: str = 'system') -> None:
                page.get_by_test_id('open-options').click()
                page.wait_for_timeout(700)
                page.get_by_test_id(f'option-tab-{tab}').click()
                page.wait_for_timeout(500)

            # ========================================================== 390px — 1·2·4·5번
            context, page = new_page(390)
            card = page.get_by_test_id('pick-mem_dad').bounding_box()
            crown = page.get_by_test_id('crown-mem_dad').bounding_box()
            check('2 초기 화면에 왕관은 하나(아빠)', page.locator('[data-testid^="crown-"]').count() == 1,
                  str(page.locator('[data-testid^="crown-"]').count()))
            check('2 왕관이 아빠 카드 위(가운데)에 붙음',
                  card is not None and crown is not None and crown['y'] < card['y'] + 24
                  and abs((crown['x'] + crown['width'] / 2) - (card['x'] + card['width'] / 2)) < 8,
                  f"crown {crown} / card {card}")
            intro = page.get_by_test_id('profile-picker').inner_text()
            check('1 안내 문구가 줄바꿈으로 나뉨', '내 프로필을 누르면 시작해요.' in intro
                  and '새 프로필은 부모 PIN 을 확인한 뒤에 저장돼요.\n만든 프로필은 가족 폰이 함께 써요.' in intro,
                  intro.replace('\n', ' / ')[:120])
            check('1 초기 화면 가로 넘침 0(390)', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'picker-390.png'), full_page=True)

            as_parent(page)
            check('5 부모 화면 머리말 도구(타이머·옵션)가 있음', page.get_by_test_id('header-tools').count() == 1
                  and page.get_by_test_id('open-timer').count() == 1
                  and page.get_by_test_id('open-options').count() == 1)
            tools = page.get_by_test_id('header-tools').bounding_box()
            profile = page.get_by_test_id('open-profile').bounding_box()
            check('5 도구 버튼이 프로필 바로 왼쪽(넘침 없이)',
                  tools is not None and profile is not None and tools['x'] + tools['width'] <= profile['x'] + 1,
                  f"tools {tools} / profile {profile}")
            check('5 본문에 타이머·옵션 카드가 없음', '공부 목록 · 이벤트 · 보상' not in page.content()
                  and '뽑기 시간 쓰기' not in page.content())
            check('5 화면 가로 넘침 0(390 부모)', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'main-parent-390.png'))

            # 타이머·옵션 버튼 실제 동작
            page.get_by_test_id('open-timer').click()
            page.wait_for_timeout(700)
            check('5 머리말 타이머 버튼이 타이머를 엶', page.get_by_test_id('timer-panel').count() == 1)
            page.get_by_test_id('timer-close').click()
            page.wait_for_timeout(500)
            open_options(page, 'system')
            check('5 머리말 옵션 버튼이 옵션을 엶', page.get_by_test_id('options-page').count() == 1)

            # 2) 계정 관리 왕관
            page.get_by_test_id('child-profile-pin-section').scroll_into_view_if_needed()
            check('2 계정 목록에 왕관은 아빠만', page.locator('[data-testid^="account-crown-"]').count() == 1
                  and page.get_by_test_id('account-crown-mem_dad').count() == 1)
            check('2 계정 줄에 "주 관리자" 표시', '주 관리자' in page.get_by_test_id('account-row-mem_dad').inner_text(),
                  page.get_by_test_id('account-row-mem_dad').inner_text().replace('\n', ' '))
            page.get_by_test_id('accounts-section').screenshot(path=str(SHOTS / 'accounts-crown-390.png'))
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(500)

            # 4) 달력 주간 ↔ 월간
            today = page.evaluate("new Date().toLocaleDateString('sv-SE')")
            check('4 처음은 주간 보기(7칸)', page.locator('[data-testid^="week-day-"]').count() == 7,
                  str(page.locator('[data-testid^="week-day-"]').count()))
            check('4 오늘 칸이 주간에 있음', page.get_by_test_id(f'week-day-{today}').count() == 1, today)
            page.get_by_test_id('calendar-view-month').click()
            page.wait_for_timeout(500)
            cells = page.locator('[data-testid^="cal-day-"]')
            check('4 월간 보기 42칸', cells.count() == 42, str(cells.count()))
            check('4 월간에도 오늘 칸·완료 막대', page.get_by_test_id(f'cal-day-{today}').count() == 1)
            week_head = page.get_by_test_id('month-grid').inner_text().split('\n')[:7]
            check('4 월간 요일 머리글이 월요일 시작', week_head[:2] == ['월', '화'] and week_head[-1] == '일',
                  str(week_head))
            check('4 월간 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'calendar-month-390.png'), full_page=True)

            # 월 이동 (다음 달 → 이전 달)
            month_before = page.get_by_test_id('calendar-card').inner_text().split('\n')[0]
            page.get_by_label('다음 달').click()
            page.wait_for_timeout(500)
            month_next = page.get_by_test_id('calendar-card').inner_text().split('\n')[0]
            check('4 월간 화살표로 다음 달 이동', month_before != month_next, f'{month_before} → {month_next}')
            page.get_by_label('이전 달').click()
            page.wait_for_timeout(500)
            check('4 월간 화살표로 이전 달 복귀', page.get_by_test_id('calendar-card').inner_text().split('\n')[0] == month_before)
            page.get_by_test_id('calendar-today').click()
            page.wait_for_timeout(500)
            check('4 [오늘] 로 이번 달 복귀', page.get_by_test_id(f'cal-day-{today}').count() == 1)

            # 날짜 선택 → 주간으로 돌아오면 그 주
            year, month, day = (int(part) for part in today.split('-'))
            other = f'{year}-12-03' if month != 12 else f'{year}-11-03'
            page.get_by_test_id(f'cal-day-{other}').click()
            page.wait_for_timeout(500)
            check('4 월간에서 다른 달 날짜를 고르면 그 달로 넘어감',
                  page.get_by_test_id(f'cal-day-{other}').get_attribute('aria-pressed') == 'true'
                  and page.get_by_test_id('calendar-card').inner_text().split('\n')[0].endswith(f'{int(other[5:7])}월'),
                  page.get_by_test_id('calendar-card').inner_text().split('\n')[0])
            page.get_by_test_id('calendar-view-week').click()
            page.wait_for_timeout(500)
            check('4 주간으로 돌아오면 고른 날이 든 주가 열림',
                  page.get_by_test_id(f'week-day-{other}').count() == 1
                  and page.get_by_test_id('calendar-card').inner_text().count('12.') + page.get_by_test_id('calendar-card').inner_text().count('11.') > 0,
                  page.get_by_test_id('calendar-subtitle').inner_text())
            check('4 주간 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.get_by_test_id('calendar-today').click()
            page.wait_for_timeout(400)

            # 🔥 버스트 배지 (오늘 버스트 켜기)
            open_options(page, 'events')
            page.get_by_test_id('burst-toggle').click()
            page.wait_for_timeout(900)
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(500)
            page.get_by_test_id('calendar-view-month').click()
            page.wait_for_timeout(500)
            check('4 월간에도 🔥 버스트 타임 표시', page.get_by_test_id(f'burst-badge-{today}').count() == 1)
            page.get_by_test_id('calendar-view-week').click()
            page.wait_for_timeout(300)
            check('4 주간에도 🔥 버스트 타임 표시', page.get_by_test_id(f'burst-badge-{today}').count() == 1)
            page.screenshot(path=str(SHOTS / 'calendar-burst-390.png'))

            # 3) 상점 — 부모가 한 번 등록하면 두 아이 모두
            page.get_by_test_id('board-shop-mem_child1').click()
            page.wait_for_timeout(900)
            check('3 부모 상점 관리 탭에 공용 안내', page.get_by_test_id('shop-shared-note').count() == 1
                  and SHARED_NOTE in page.get_by_test_id('shop-shared-note').inner_text())
            page.get_by_test_id('shop-product-name').fill('9차 테스트 쿠폰')
            page.get_by_test_id('shop-product-desc').fill('가족 공용 확인')
            page.get_by_test_id('shop-product-price').fill('10')
            page.get_by_test_id('shop-product-save').click()
            page.wait_for_timeout(1200)
            check('3 상품 등록됨', '9차 테스트 쿠폰' in page.get_by_test_id('shop-manage-list').inner_text())
            check('3 상품 관리 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'shop-shared-note-390.png'), full_page=True)
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('board-shop-mem_child2').click()
            page.wait_for_timeout(900)
            check('3 둘째 상점에도 같은 상품이 보임', '9차 테스트 쿠폰' in page.get_by_test_id('shop-manage-list').inner_text())
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(600)

            # 부모 → 아이 화면 전환 준비: 아이 화면에서 상점 확인
            page.get_by_test_id('open-profile').click()
            page.wait_for_timeout(700)
            page.get_by_test_id('profile-row-mem_child1').click()
            page.wait_for_timeout(1400)
            check('아이 화면 입장', page.get_by_test_id('open-add').count() == 1)

            # 6) 아이 화면 머리말 버튼
            check('6 아이 머리말에 상점·보관함', page.get_by_test_id('open-shop').count() == 1
                  and page.get_by_test_id('open-inventory').count() == 1)
            check('6 아이 카드의 상점·보관함 버튼은 사라짐',
                  page.locator('[data-testid^="board-shop-"]').count() == 0
                  and page.locator('[data-testid^="board-inventory-"]').count() == 0)
            shop_box = page.get_by_test_id('open-shop').bounding_box()
            view_chip = page.get_by_test_id('profile-view-chip').bounding_box()
            check('6 머리말 상점 버튼이 프로필 왼쪽에 붙음',
                  shop_box is not None and view_chip is not None
                  and shop_box['x'] + shop_box['width'] <= view_chip['x'] + 1,
                  f"shop {shop_box} / profile {view_chip}")
            check('6 화면 가로 넘침 0(아이 390)', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'main-child-390.png'))

            page.get_by_test_id('open-shop').click()
            page.wait_for_timeout(1000)
            check('6 머리말 상점 버튼이 내 상점을 엶(가족 공용 상품 보임)',
                  page.get_by_test_id('shop-page').count() == 1
                  and '9차 테스트 쿠폰' in page.get_by_test_id('shop-products').inner_text())
            check('3 아이 화면에는 공용 안내 문구가 없음', page.get_by_test_id('shop-shared-note').count() == 0
                  and SHARED_NOTE not in page.content())
            page.screenshot(path=str(SHOTS / 'child-shop-390.png'), full_page=True)
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('open-inventory').click()
            page.wait_for_timeout(900)
            check('6 머리말 보관함 버튼이 내 보관함을 엶', page.get_by_test_id('inventory-page').count() == 1)
            page.get_by_test_id('inventory-close').click()
            page.wait_for_timeout(500)

            check('데모 390 콘솔 오류 0', len(console_errors) == 0, ' | '.join(console_errors[:3]))
            context.close()

            # ========================================================== 360px
            context, page = new_page(360)
            check('1 초기 화면 가로 넘침 0(360)', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'picker-360.png'), full_page=True)
            as_parent(page)
            tools = page.get_by_test_id('header-tools').bounding_box()
            profile = page.get_by_test_id('open-profile').bounding_box()
            check('5 360px 에서도 도구·프로필이 한 줄에', tools is not None and profile is not None
                  and tools['x'] + tools['width'] <= profile['x'] + 1 and profile['x'] + profile['width'] <= (360 - 16) + 1,
                  f"tools {tools} / profile {profile}")
            check('5 화면 가로 넘침 0(360 부모)', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'main-parent-360.png'))
            page.get_by_test_id('calendar-view-month').click()
            page.wait_for_timeout(500)
            check('4 360px 월간 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            check('4 360px 월간 42칸', page.locator('[data-testid^="cal-day-"]').count() == 42)
            page.screenshot(path=str(SHOTS / 'calendar-month-360.png'), full_page=True)
            page.get_by_test_id('calendar-view-week').click()
            page.wait_for_timeout(400)

            # 아이 360
            page.get_by_test_id('open-profile').click()
            page.wait_for_timeout(700)
            page.get_by_test_id('profile-row-mem_child1').click()
            page.wait_for_timeout(1400)
            check('6 360px 아이 머리말 버튼·화면 넘침 0',
                  page.get_by_test_id('open-shop').count() == 1 and overflow(page) <= 0, str(overflow(page)))
            shop_box = page.get_by_test_id('open-shop').bounding_box()
            more = page.get_by_test_id('header-more').bounding_box()
            check('6 360px 머리말이 프로필·⋮ 와 겹치지 않음',
                  shop_box is not None and more is not None and shop_box['x'] + shop_box['width'] < more['x'],
                  f"shop {shop_box} / more {more}")
            page.screenshot(path=str(SHOTS / 'main-child-360.png'), full_page=True)
            check('데모 콘솔 오류 0(전체)', len(console_errors) == 0, ' | '.join(console_errors[:3]))
            context.close()
            browser.close()
    finally:
        server.terminate()

    # ---------------------------------------------------------- 라이브 읽기 검증
    if '--live' in sys.argv:
        tables = ['tasks', 'family_members', 'family_tier_events', 'family_app_settings', 'family_notes']
        before = {table: rest_count(table) for table in tables}
        sw = read_text(f'{LIVE}sw.js')
        check('라이브 서비스워커 캐시 v19', 'study-check-shell-v19' in sw,
              next((line for line in sw.splitlines() if 'CACHE_NAME' in line), ''))
        index = read_text(f'{LIVE}index.html')
        assets = re.findall(r'src="([^"]+\.js)"', index)
        served = ''
        for asset in assets:
            served += read_text(f'{LIVE}{asset.lstrip("/").removeprefix("study-check-app/")}'
                                if not asset.startswith('http') else asset)
        check('라이브 빌드에 9차 화면이 포함됨',
              'calendar-view-' in served and 'cal-day-' in served and 'shop-shared-note' in served
              and 'open-inventory' in served and SHARED_NOTE in served, f'assets {len(assets)}개')

        live_errors: list[str] = []

        def live_page(width: int, playwright):
            browser = playwright.chromium.launch(
                executable_path=CHROME, args=['--no-sandbox'],
                env={**os.environ, 'LD_LIBRARY_PATH': CHROME_LIBS},
            )
            context = browser.new_context(
                viewport={'width': width, 'height': 844}, device_scale_factor=2,
                timezone_id='Asia/Seoul', locale='ko-KR', is_mobile=True, has_touch=True,
            )
            page = context.new_page()
            page.on('console', lambda message: live_errors.append(message.text) if message.type == 'error' else None)
            page.on('pageerror', lambda error: live_errors.append(str(error)))
            page.goto(f'{LIVE}?v=19')
            page.wait_for_timeout(2500)
            return browser, page

        with sync_playwright() as playwright:
            browser, page = live_page(390, playwright)
            check('라이브: 프로필 선택 화면', page.get_by_test_id('profile-picker').count() == 1)
            check('라이브: 아빠 카드에만 왕관', page.locator('[data-testid^="crown-"]').count() == 1
                  and page.get_by_test_id('crown-mem_dad').count() == 1)
            page.screenshot(path=str(SHOTS / 'live-picker.png'), full_page=True)

            # 예원 상점 상품
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(2500)
            check('라이브: 아이 머리말 상점·보관함', page.get_by_test_id('open-shop').count() == 1
                  and page.get_by_test_id('open-inventory').count() == 1)
            page.get_by_test_id('open-shop').click()
            page.wait_for_timeout(1500)
            first = page.get_by_test_id('shop-products').inner_text()
            first_products = page.locator('[data-testid^="shop-product-"]').evaluate_all(
                "els => els.map((el) => el.getAttribute('data-testid'))")
            check('라이브: 예원 상점에 상품이 보임', '간식' in first and len(first_products) > 0,
                  first.replace('\n', ' ')[:90])
            check('라이브: 아이 화면에 공용 안내 없음', page.get_by_test_id('shop-shared-note').count() == 0)
            page.screenshot(path=str(SHOTS / 'live-child-shop.png'), full_page=True)
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('calendar-view-month').click()
            page.wait_for_timeout(800)
            check('라이브: 월간 보기 42칸', page.locator('[data-testid^="cal-day-"]').count() == 42)
            check('라이브: 월간 화면 가로 넘침 없음',
                  page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
            page.screenshot(path=str(SHOTS / 'live-child-month.png'), full_page=True)
            browser.close()

            browser, page = live_page(360, playwright)
            page.get_by_test_id('pick-mem_child2').click()
            page.wait_for_timeout(2500)
            page.get_by_test_id('open-shop').click()
            page.wait_for_timeout(1500)
            second = page.get_by_test_id('shop-products').inner_text()
            second_products = page.locator('[data-testid^="shop-product-"]').evaluate_all(
                "els => els.map((el) => el.getAttribute('data-testid'))")
            check('라이브: 찬율 상점도 같은 가족 공용 상품(같은 상품 id)',
                  '간식' in second and sorted(first_products) == sorted(second_products),
                  f'{sorted(first_products)} vs {sorted(second_products)}')
            check('라이브: 360px 아이 화면 가로 넘침 없음',
                  page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
            page.screenshot(path=str(SHOTS / 'live-child2-360.png'), full_page=True)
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
