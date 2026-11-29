"""공부 체크 8차(1~6번) 통합 검증 — 정적 + 단위 + 데모(기기 저장) UI + (--live) 라이브 읽기

    # 데모(기기 저장) 빌드
    VITE_SUPABASE_URL= VITE_SUPABASE_ANON_KEY= npx vite build --outDir dist-demo
    python3 scripts/verify-batch8.py            # 정적 + 단위 + 데모(390·360)
    python3 scripts/verify-batch8.py --live     # 위 + 라이브(GitHub Pages) 읽기 검증

점검 항목(8차 1~6번)
  1  ⚙️ 옵션 → 🔥 이벤트·보너스 의 버스트 타임 자동 설정 `[적용]`
     → 입력칸·켜기 설정이 회색 글씨(color + -webkit-text-fill-color) + disabled 로 잠기고 버튼이 `[수정]`
     → `[수정]` 을 누르면 검정 글씨로 살아나 다시 고칠 수 있음 (새로 고쳐도 잠금 유지)
  2  중복 `보상 뽑기 설정`(상자 시간 5·10·15·20분) 삭제, `큰 티어 승급 알림`·`세부 단계 승급 알림`
     스위치를 뽑기 상자 보상 목록 바로 아래로, `"오늘의 한마디에 올라갑니다"` 안내 문구 표시
  3  연속 달성 보너스 `[저장]` → 입력칸 회색 잠금 + 버튼 `[수정]` → `[수정]` 이면 다시 편집 가능
  4  부모 프로필 화면에서 `아이 프로필·PIN` 관리가 사라지고 ⚙️ 옵션 → 🔐 설정·백업 안으로 이동
     (PIN 정하기·바꾸기·초기화, 🏷 프로필 창 열기 — 추가 SQL 없이 가족 설정에 해시로 저장)
  5  아이 페이지에서 `"○○ 시점이에요"` 문구·배지가 사라짐(예원·찬율 모든 학생 페이지)
  6  아이 화면 포인트 상점 아래에 내 `구매 내역`·`사용 내역` 표시(사용 대기/사용 완료 구분)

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
SHOTS = ROOT / 'scripts' / 'shots-batch8'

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
    profile = (ROOT / 'src' / 'components' / 'ProfileSheet.tsx').read_text()
    shop_page = (ROOT / 'src' / 'components' / 'ShopPage.tsx').read_text()
    shop_lib = (ROOT / 'src' / 'lib' / 'shop.ts').read_text()
    app = (ROOT / 'src' / 'App.tsx').read_text()
    supabase = (ROOT / 'src' / 'lib' / 'supabase.ts').read_text()
    sw = (ROOT / 'public' / 'sw.js').read_text()

    check('서비스 워커 캐시 v18', 'study-check-shell-v18' in sw and 'study-check-shell-v17' not in sw,
          next((line for line in sw.splitlines() if 'CACHE_NAME' in line), ''))

    # 1) 버스트 자동 설정 잠금
    check('1 버스트 자동 설정에 [적용]/[수정] 버튼(burst-auto-toggle)', 'data-testid="burst-auto-toggle"' in options
          and "'수정' : '적용'" in options)
    check('1 적용하면 켜기·일수 입력칸을 disabled 로 잠금',
          'disabled={burstLocked}' in options and options.count('disabled={burstLocked}') >= 2)
    check('1 잠금 글씨는 회색(color + -webkit-text-fill-color)',
          'WebkitTextFillColor' in options and 'LOCKED_INPUT_STYLE' in options
          and "color: '#94a3b8'" in options)
    check('1 잠금 상태는 이 폰 화면 상태로 기억(option-locks)', "study-check.option-locks.v1" in options)
    check('1 적용 시 자동 설정(켜기·일수)을 저장', "burstAuto: burstAutoDraft, burstAutoDays: days" in options
          and 'burstAutoFrom = koreaTodayISO()' in options)

    # 2) 중복 보상 뽑기 설정 정리 + 승급 알림 이동
    check('2 중복 상자 시간(pool-5·10·15·20) 설정이 사라짐',
          'pool-${minutes}' not in options and '상자에서 나올 수 있는 게임 시간' not in options)
    check('2 승급 알림 스위치 둘은 그대로(notify-box · notify-step)',
          'data-testid="notify-box"' in options and 'data-testid="notify-step"' in options)
    check('2 "오늘의 한마디에 올라갑니다" 안내 문구', '오늘의 한마디에 올라갑니다' in options
          and 'data-testid="notify-note"' in options)
    check('2 승급 알림이 뽑기 상자 보상 목록 다음에 옴',
          options.index('data-testid="box-rewards"') < options.index('data-testid="reward-settings"')
          < options.index('streak-input-'))

    # 3) 연속 달성 보너스 저장 잠금
    check('3 연속 달성 보너스 저장 → 잠금(bonusLocked)', 'disabled={bonusLocked}' in options
          and 'setBonusLocked(true)' in options and 'unlockBonuses' in options)
    check('3 저장 버튼이 [저장] ↔ [수정] 로 바뀜', "bonusLocked ? (\n                  '수정'" in options
          or ('bonusLocked' in options and "'수정'" in options))

    # 4) 아이 프로필·PIN 이동
    check('4 부모 프로필 화면에서 아이 프로필·PIN 관리가 사라짐',
          'profile-pin-settings' not in profile and '아이 프로필 PIN' not in profile)
    check('4 부모 프로필의 PIN props 도 정리(onSetProfilePin 없음)', 'onSetProfilePin' not in profile
          and 'onResetProfilePin' not in profile and 'onManageChild' not in profile)
    check('4 옵션 설정·백업 안에 아이 프로필·PIN 관리 섹션',
          'data-testid="child-profile-pin-section"' in options and '🏷 아이 프로필 · PIN 관리' in options)
    check('4 PIN 정하기·바꾸기·초기화·프로필 창이 그대로 동작하도록 연결',
          'profile-pin-set-${child.id}' in options and 'profile-pin-reset-${child.id}' in options
          and 'profile-manage-${child.id}' in options and 'study.setProfilePin' in options
          and 'study.resetProfilePin' in options and '<ChildProfileSheet' in options)

    # 5) "○○ 시점이에요" 삭제
    check('5 아이 페이지 "○○ 시점이에요" 문구가 없음', '시점이에요' not in app)

    # 6) 아이 상점 구매·사용 내역
    check('6 아이 상점 아래 구매 내역·사용 내역 섹션',
          'data-testid="shop-purchase-history"' in shop_page and 'data-testid="shop-usage-history"' in shop_page)
    check('6 아이 화면에서만(부모 탭과 중복 없이) 보임', "!study.isParent ? (" in shop_page
          and shop_page.index('shop-purchase-history') > shop_page.index('shop-products'))
    check('6 구매·사용 내역은 shop.ts 의 순수 함수로 계산',
          'export function purchaseHistoryFor' in shop_lib and 'export function usageHistoryFor' in shop_lib
          and 'purchaseHistoryFor' in shop_page and 'usageHistoryFor' in shop_page)
    check('6 사용 완료 시각(verified_at) 표시', 'export function entryUsedAt' in shop_lib
          and 'entryUsedAt' in shop_page)

    # 추가 SQL 없음
    check('추가 SQL 없음 — Supabase 어댑터에 새 표·RPC 없음',
          'shop_history' not in supabase and 'purchase_history' not in supabase
          and 'option-lock' not in supabase)


# ---------------------------------------------------------------- 단위 검증
def run_units() -> None:
    out = ROOT / '.tmp-b8'
    out.mkdir(exist_ok=True)
    env = os.environ.copy()
    env['PATH'] = NODE_BIN + os.pathsep + env.get('PATH', '')
    result = subprocess.run(
        [str(ROOT / 'node_modules' / '.bin' / 'esbuild'), 'src/lib/shop.ts', '--bundle',
         '--format=esm', '--platform=node', '--outfile=' + str(out / 'shop.mjs')],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        failures.append('단위 번들 실패(shop)')
        return

    script = out / 'run.mjs'
    script.write_text(
        r"""
import {
  purchaseTaskInput, grantTaskInput, prizeTaskInput,
  purchaseHistoryFor, usageHistoryFor, availablePurchasesFor, pointsFor, entryUsedAt,
} from './shop.mjs';

const result = (name, cond, extra = '') => console.log(`RESULT\t${cond ? 'PASS' : 'FAIL'}\t${name}\t${extra}`);
const task = (input, created_at, status = 'todo', verified_at = null) => ({
  family_id: 'fam', created_by: 'mem_dad', ...input, status, created_at, verified_at,
});
const product = { id: 'sp_1', name: '간식 쿠폰', emoji: '🍦', desc: '편의점', price: 30, created_at: '2026-11-01T00:00:00.000Z' };

const buyA = task(purchaseTaskInput(product, 'mem_child1', new Date('2026-11-28T10:00:00Z')), '2026-11-28T10:00:00.000Z');
const buyB = task(purchaseTaskInput(product, 'mem_child1', new Date('2026-11-29T09:00:00Z')), '2026-11-29T09:00:00.000Z');
const buyOther = task(purchaseTaskInput(product, 'mem_child2', new Date('2026-11-29T08:00:00Z')), '2026-11-29T08:00:00.000Z');
const grant = task(grantTaskInput('mem_child1', 100, '칭찬'), '2026-11-27T10:00:00.000Z');
const minus = task(grantTaskInput('mem_child1', -20, '벌점'), '2026-11-27T11:00:00.000Z');
const prize = task(prizeTaskInput('mem_child1', 40, '뽑기 상자', 'ev1'), '2026-11-27T12:00:00.000Z');
const tasks = [buyA, buyB, buyOther, grant, minus, prize];
const delivered = [{ ...buyA, status: 'verified', verified_at: '2026-11-28T12:30:00.000Z' }, buyB, buyOther, grant, minus, prize];

const purchases = purchaseHistoryFor(tasks, 'mem_child1');
result('6 구매 내역은 내 상품 구매 2건', purchases.length === 2, purchases.map((e) => e.label).join(','));
result('6 구매 내역은 최근 것이 먼저', purchases[0].id === buyB.id && purchases[1].id === buyA.id,
  purchases.map((e) => e.created_at).join(' > '));
result('6 부모 지급·차감·뽑기 적립은 구매 내역에 없음',
  purchases.every((e) => e.kind === 'spend' && e.task.title.startsWith('🛒')) && !purchases.some((e) => e.id === grant.id || e.id === minus.id || e.id === prize.id));
result('6 다른 아이가 산 것은 내 구매 내역에 없음', !purchases.some((e) => e.id === buyOther.id));

const usages = usageHistoryFor(delivered, 'mem_child1');
result('6 사용 내역은 부모가 [사용 완료] 한 1건', usages.length === 1 && usages[0].id === buyA.id, usages.map((e) => e.label).join(','));
result('6 사용 내역은 사용 대기 구매를 넣지 않음', !usages.some((e) => e.id === buyB.id));
const empty = usageHistoryFor(tasks, 'mem_child1');
result('6 아직 사용 완료가 없으면 빈 목록', empty.length === 0, String(empty.length));

const available = availablePurchasesFor(delivered, 'mem_child1');
result('6 사용 대기 목록에는 사용 완료된 것이 빠짐', available.length === 1 && available[0].id === buyB.id);

result('6 사용 시각은 verified_at(없으면 산 시각)', entryUsedAt(usages[0]) === '2026-11-28T12:30:00.000Z'
  && entryUsedAt(purchases[0]) === '2026-11-29T09:00:00.000Z', entryUsedAt(usages[0]));

result('6 포인트 잔액 계산은 그대로(지급+적립-구매-차감)',
  pointsFor(tasks, 'mem_child1') === 100 + 40 - 20 - 60, String(pointsFor(tasks, 'mem_child1')));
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

            def enter_pin(page, pin: str, wait: int = 900) -> None:
                for key in pin:
                    page.get_by_test_id(f'pin-key-{key}').click()
                    page.wait_for_timeout(110)
                page.wait_for_timeout(wait)

            def local_settings(page) -> dict:
                raw = page.evaluate("localStorage.getItem('study-check.app-settings.v1')")
                return json.loads(raw) if raw else {}

            def open_events(page) -> None:
                page.get_by_test_id('open-options').click()
                page.wait_for_timeout(700)
                page.get_by_test_id('option-tab-events').click()
                page.wait_for_timeout(500)

            def input_style(page, testid: str):
                return page.get_by_test_id(testid).evaluate(
                    "el => ({disabled: el.disabled, color: getComputedStyle(el).color, fill: getComputedStyle(el).webkitTextFillColor})"
                )

            GREY = 'rgb(148, 163, 184)'

            # ========================================================== 390px — 1·2·3·4번
            context, page = new_page(390)
            page.goto(f'{BASE}index.html')
            page.wait_for_timeout(1500)
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(700)
            enter_pin(page, '1234', wait=500)
            enter_pin(page, '1234', wait=1500)
            check('부모 화면 입장', page.get_by_test_id('open-options').count() == 1)
            open_events(page)

            # ---- 1번: 버스트 자동 설정 적용 → 회색 잠금
            check('1 버스트 자동 설정 블록과 [적용] 버튼', page.get_by_test_id('burst-auto-block').count() == 1
                  and page.get_by_test_id('burst-auto-toggle').inner_text().strip() == '적용')
            check('1 적용 전에는 일수 입력칸을 고칠 수 있음',
                  page.get_by_test_id('burst-auto-days').is_enabled())
            page.get_by_test_id('burst-auto').check()
            page.get_by_test_id('burst-auto-days').fill('9')
            page.get_by_test_id('burst-auto-toggle').click()
            page.wait_for_timeout(1000)
            check('1 [적용] 뒤 버튼이 [수정]', page.get_by_test_id('burst-auto-toggle').inner_text().strip() == '수정')
            days_style = input_style(page, 'burst-auto-days')
            check('1 [적용] 뒤 일수 입력칸 disabled', days_style['disabled'] is True, str(days_style))
            check('1 [적용] 뒤 일수 글씨가 회색(color + fill)', days_style['color'] == GREY and days_style['fill'] == GREY,
                  f"{days_style['color']} / {days_style['fill']}")
            check('1 [적용] 뒤 켜기 체크박스도 잠금(disabled)', page.get_by_test_id('burst-auto').is_disabled())
            saved = local_settings(page)
            check('1 적용한 자동 설정이 저장됨(켜기·9일)',
                  saved.get('burstAuto') is True and saved.get('burstAutoDays') == 9,
                  f"burstAuto={saved.get('burstAuto')} · burstAutoDays={saved.get('burstAutoDays')}")
            check('1 적용한 화면 상태가 기억됨(option-locks)',
                  'true' in (page.evaluate("localStorage.getItem('study-check.option-locks.v1')") or ''),
                  str(page.evaluate("localStorage.getItem('study-check.option-locks.v1')")))
            check('1 화면 가로 넘침 0(버스트 카드)', card_overflow(page, 'burst-auto-block') <= 0,
                  str(card_overflow(page, 'burst-auto-block')))
            page.get_by_test_id('burst-auto-block').screenshot(path=str(SHOTS / 'burst-auto-locked-390.png'))

            # 새로 고쳐도 잠금이 유지되는지 (PIN 다시 넣고 옵션으로)
            page.reload()
            page.wait_for_timeout(1500)
            if page.get_by_test_id('parent-pin-gate').count():
                enter_pin(page, '1234', wait=1500)
            open_events(page)
            check('1 새로 고친 뒤에도 [수정] 잠금 유지',
                  page.get_by_test_id('burst-auto-toggle').count() == 1
                  and page.get_by_test_id('burst-auto-toggle').inner_text().strip() == '수정'
                  and page.get_by_test_id('burst-auto-days').is_disabled())

            # [수정] → 다시 살아남
            page.get_by_test_id('burst-auto-toggle').click()
            page.wait_for_timeout(600)
            check('1 [수정] 을 누르면 버튼이 [적용] 으로', page.get_by_test_id('burst-auto-toggle').inner_text().strip() == '적용')
            edit_style = input_style(page, 'burst-auto-days')
            check('1 [수정] 이면 입력칸이 다시 살아남(disabled 아님)', edit_style['disabled'] is False, str(edit_style))
            check('1 [수정] 이면 글씨가 검정으로 돌아옴', edit_style['color'] != GREY and edit_style['fill'] != GREY,
                  f"{edit_style['color']} / {edit_style['fill']}")
            page.get_by_test_id('burst-auto-days').fill('5')
            page.get_by_test_id('burst-auto-toggle').click()
            page.wait_for_timeout(900)
            saved = local_settings(page)
            check('1 [수정] 뒤 다시 적용한 5일이 저장됨', saved.get('burstAutoDays') == 5, str(saved.get('burstAutoDays')))

            # ---- 2번: 중복 설정 정리 + 승급 알림 위치·문구
            check('2 중복 상자 시간 토글(pool-*)이 없음', page.locator('[data-testid^="pool-"]').count() == 0,
                  str(page.locator('[data-testid^="pool-"]').count()))
            reward_text = page.get_by_test_id('reward-settings').inner_text()
            check('2 승급 알림 카드에 "오늘의 한마디에 올라갑니다"', '오늘의 한마디에 올라갑니다' in reward_text,
                  reward_text.replace('\n', ' ')[:90])
            check('2 큰 티어·세부 단계 승급 알림 스위치가 카드 안에', '큰 티어 승급 알림' in reward_text
                  and '세부 단계 승급 알림' in reward_text)
            check('2 "상자에서 나올 수 있는 게임 시간" 문구가 사라짐', '상자에서 나올 수 있는 게임 시간' not in page.content())
            box_box = page.get_by_test_id('box-rewards').bounding_box()
            reward_box = page.get_by_test_id('reward-settings').bounding_box()
            streak_box = page.get_by_test_id('streak-input-3').bounding_box()
            check('2 승급 알림이 뽑기 상자 보상 목록 바로 아래',
                  box_box is not None and reward_box is not None and reward_box['y'] >= box_box['y'] + box_box['height'] - 2
                  and reward_box['y'] - (box_box['y'] + box_box['height']) < 40,
                  f"box {box_box and round(box_box['y'] + box_box['height'])} → reward {reward_box and round(reward_box['y'])}")
            check('2 승급 알림이 연속 달성 보너스보다 위',
                  reward_box is not None and streak_box is not None and reward_box['y'] < streak_box['y'])
            check('2 승급 알림 카드 가로 넘침 0', card_overflow(page, 'reward-settings') <= 0,
                  str(card_overflow(page, 'reward-settings')))
            page.get_by_test_id('reward-settings').screenshot(path=str(SHOTS / 'reward-settings-390.png'))

            # ---- 3번: 연속 달성 보너스 저장 → 잠금
            check('3 저장 전에는 입력칸을 고칠 수 있음', page.get_by_test_id('streak-input-3').is_enabled()
                  and page.get_by_test_id('streak-save').inner_text().strip() == '보너스 XP 저장')
            page.get_by_test_id('streak-save').click()
            page.wait_for_timeout(1000)
            check('3 [저장] 뒤 버튼이 [수정]', page.get_by_test_id('streak-save').inner_text().strip() == '수정')
            streak_style = input_style(page, 'streak-input-3')
            check('3 [저장] 뒤 입력칸 disabled + 회색 글씨',
                  streak_style['disabled'] is True and streak_style['color'] == GREY and streak_style['fill'] == GREY,
                  str(streak_style))
            check('3 [저장] 뒤 다른 보너스 입력칸도 모두 잠금',
                  page.get_by_test_id('streak-input-7').is_disabled() and page.get_by_test_id('streak-input-30').is_disabled())
            check('3 잠금 안내 문구', page.get_by_test_id('streak-lock-note').count() == 1)
            page.get_by_test_id('streak-input-3').scroll_into_view_if_needed()
            page.wait_for_timeout(200)
            page.screenshot(path=str(SHOTS / 'streak-locked-390.png'))
            page.get_by_test_id('streak-save').click()
            page.wait_for_timeout(600)
            check('3 [수정] 을 누르면 다시 고칠 수 있음',
                  page.get_by_test_id('streak-input-3').is_enabled()
                  and page.get_by_test_id('streak-save').inner_text().strip() == '보너스 XP 저장')
            page.get_by_test_id('streak-input-3').fill('50')
            page.get_by_test_id('streak-save').click()
            page.wait_for_timeout(900)
            bonuses = local_settings(page).get('streakBonuses') or []
            check('3 고친 보너스 XP 가 저장됨(3일 50)', any(b.get('day') == 3 and b.get('xp') == 50 for b in bonuses),
                  str(bonuses[:2]))
            check('3 화면 가로 넘침 0(이벤트 탭)', overflow(page) <= 0, str(overflow(page)))

            # ---- 4번: 아이 프로필·PIN 이 설정·백업으로 이동
            page.get_by_test_id('option-tab-system').click()
            page.wait_for_timeout(600)
            check('4 설정·백업 탭에 🏷 아이 프로필 · PIN 관리', page.get_by_test_id('child-profile-pin-section').count() == 1)
            rows = page.locator('[data-testid^="profile-pin-row-"]')
            check('4 아이마다 PIN 줄이 있음', rows.count() == 2, str(rows.count()))
            check('4 처음에는 PIN 없음', 'PIN 없음' in page.get_by_test_id('profile-pin-state-mem_child1').inner_text())
            page.get_by_test_id('profile-pin-set-mem_child1').click()
            page.wait_for_timeout(300)
            page.get_by_test_id('profile-pin-input-mem_child1').fill('2580')
            page.get_by_test_id('profile-pin-save-mem_child1').click()
            page.wait_for_timeout(1000)
            check('4 PIN 정하기 → PIN 있음', 'PIN 있음' in page.get_by_test_id('profile-pin-state-mem_child1').inner_text())
            pins = local_settings(page).get('profilePins') or {}
            check('4 가족 설정에 해시로만 저장(평문 없음)', 'mem_child1' in pins
                  and 'hash' in pins.get('mem_child1', {}) and '2580' not in json.dumps(pins),
                  ','.join(pins.keys()))
            check('4 PIN 칸 가로 넘침 0', card_overflow(page, 'child-profile-pin-section') <= 0,
                  str(card_overflow(page, 'child-profile-pin-section')))
            page.get_by_test_id('child-profile-pin-section').screenshot(path=str(SHOTS / 'child-pin-390.png'))

            # 🏷 프로필 창이 옵션 위로 열리고 닫히면 옵션으로 돌아옴
            page.get_by_test_id('profile-manage-mem_child1').click()
            page.wait_for_timeout(700)
            check('4 🏷 프로필 → 아이 프로필 창이 열림', page.get_by_test_id('child-profile').count() == 1)
            check('4 아이 프로필 창에서 이름·학년·아이콘·PIN 을 다룸',
                  page.get_by_test_id('child-profile-name').count() == 1)
            page.get_by_test_id('child-profile-close').click()
            page.wait_for_timeout(500)
            check('4 프로필 창을 닫으면 옵션 화면 그대로', page.get_by_test_id('options-page').count() == 1
                  and page.get_by_test_id('child-profile-pin-section').count() == 1)

            # 초기화 → PIN 없음 (확인창 수락)
            page.once('dialog', lambda dialog: dialog.accept())
            page.get_by_test_id('profile-pin-reset-mem_child1').click()
            page.wait_for_timeout(1000)
            check('4 초기화 → PIN 없음', 'PIN 없음' in page.get_by_test_id('profile-pin-state-mem_child1').inner_text()
                  and 'mem_child1' not in (local_settings(page).get('profilePins') or {}))
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(500)

            # 부모 프로필 화면이 깔끔해졌는지
            page.get_by_test_id('open-profile').click()
            page.wait_for_timeout(700)
            sheet_text = page.locator('[role="dialog"]').inner_text()
            check('4 부모 프로필 화면에 아이 프로필·PIN 관리가 없음',
                  '아이 프로필 PIN' not in sheet_text and page.get_by_test_id('profile-pin-settings').count() == 0,
                  sheet_text.replace('\n', ' ')[:80])
            page.screenshot(path=str(SHOTS / 'profile-sheet-clean-390.png'))
            page.locator('[role="dialog"]').get_by_label('닫기').first.click()
            page.wait_for_timeout(400)
            context.close()

            # ========================================================== 360px — 5번 + 6번 전체 흐름
            context, page = new_page(360)
            page.goto(f'{BASE}index.html')
            page.wait_for_timeout(1500)
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(700)
            enter_pin(page, '1234', wait=500)
            enter_pin(page, '1234', wait=1500)

            # 아이 상점에 상품 하나 등록 + 포인트 지급
            page.get_by_test_id('board-shop-mem_child1').click()
            page.wait_for_timeout(900)
            check('부모 상점 화면(상품 관리 탭)', page.get_by_test_id('shop-tab-manage').count() == 1)
            page.get_by_test_id('shop-product-name').fill('간식 쿠폰')
            page.get_by_test_id('shop-product-desc').fill('편의점에서 하나')
            page.get_by_test_id('shop-product-price').fill('30')
            page.get_by_test_id('shop-product-save').click()
            page.wait_for_timeout(1200)
            check('상품 등록됨', '간식 쿠폰' in page.get_by_test_id('shop-manage-list').inner_text())
            page.get_by_test_id('shop-grant-points').fill('100')
            page.get_by_test_id('shop-grant-label').fill('칭찬')
            page.get_by_test_id('shop-grant-save').click()
            page.wait_for_timeout(1000)
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(600)

            # 아이 화면으로 전환
            page.get_by_test_id('open-profile').click()
            page.wait_for_timeout(700)
            page.get_by_test_id('profile-row-mem_child1').click()
            page.wait_for_timeout(1400)
            check('아이 화면 입장', page.get_by_test_id('board-shop-mem_child1').count() == 1)

            # ---- 5번: "○○ 시점이에요" 문구 삭제
            body_text = page.locator('body').inner_text()
            check('5 아이 페이지에 "시점이에요" 문구가 없음', '시점이에요' not in body_text)
            check('5 아이 이름 옆/위 배지에도 "시점" 없음', '시점' not in body_text,
                  [line for line in body_text.splitlines() if '시점' in line][:2])
            check('5 아이 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'child-page-360.png'), full_page=True)

            # ---- 6번: 아이 상점 구매 내역 · 사용 내역
            page.get_by_test_id('board-shop-mem_child1').click()
            page.wait_for_timeout(1000)
            check('6 아이 상점에 구매 내역·사용 내역 섹션',
                  page.get_by_test_id('shop-purchase-history').count() == 1
                  and page.get_by_test_id('shop-usage-history').count() == 1)
            check('6 산 것이 없으면 구매 내역이 비어 있음',
                  '아직 산 것이 없어요' in page.get_by_test_id('shop-purchase-history').inner_text())
            check('6 사용한 것이 없으면 사용 내역이 비어 있음',
                  '아직 사용한 것이 없어요' in page.get_by_test_id('shop-usage-history').inner_text())
            purchase_box = page.get_by_test_id('shop-purchase-history').bounding_box()
            products_box = page.get_by_test_id('shop-products').bounding_box()
            check('6 구매 내역이 상품 목록 아래에 있음',
                  purchase_box is not None and products_box is not None and purchase_box['y'] > products_box['y'])

            page.locator('[data-testid^="shop-buy-"]').first.click()
            page.wait_for_timeout(500)
            check('구매 확인 창', page.get_by_test_id('shop-buy-confirm').count() == 1)
            page.get_by_test_id('shop-buy-ok').click()
            page.wait_for_timeout(1300)
            purchases_text = page.get_by_test_id('shop-purchase-history').inner_text()
            check('6 사면 내 구매 내역에 상품과 사용 대기가 뜸',
                  '간식 쿠폰' in purchases_text and '사용 대기' in purchases_text,
                  purchases_text.replace('\n', ' ')[:90])
            check('6 사용 내역에는 아직 안 들어감',
                  '아직 사용한 것이 없어요' in page.get_by_test_id('shop-usage-history').inner_text())
            check('6 사고 나면 잔액 70P', '70P' in page.get_by_test_id('shop-balance').inner_text(),
                  page.get_by_test_id('shop-balance').inner_text().replace('\n', ' '))
            page.screenshot(path=str(SHOTS / 'child-shop-bought-360.png'), full_page=True)
            check('6 아이 상점 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            check('6 구매 내역 카드 가로 넘침 0', card_overflow(page, 'shop-purchase-history') <= 0,
                  str(card_overflow(page, 'shop-purchase-history')))
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(600)

            # 같은 기기(저장)에서 부모로 돌아가 [사용 완료] → 아이 사용 내역까지 확인
            page.evaluate('sessionStorage.clear()')
            page.reload()
            page.wait_for_timeout(1500)
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(700)
            enter_pin(page, '1234', wait=1500)
            check('6 부모로 다시 들어감(PIN 1회)', page.get_by_test_id('board-shop-mem_child1').count() == 1)
            page.get_by_test_id('board-shop-mem_child1').click()
            page.wait_for_timeout(900)
            page.get_by_test_id('shop-tab-orders').click()
            page.wait_for_timeout(500)
            check('6 부모 구매·사용 내역에 아이 구매가 보임',
                  '간식 쿠폰' in page.get_by_test_id('shop-orders').inner_text())
            page.locator('[data-testid^="shop-deliver-"]').first.click()
            page.wait_for_timeout(1200)
            check('6 부모가 [사용 완료] 를 누름',
                  '사용 완료' in page.get_by_test_id('shop-orders').inner_text(),
                  page.get_by_test_id('shop-orders').inner_text().replace('\n', ' ')[:90])
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(600)

            # 다시 아이로 → 사용 내역에 남는지
            page.evaluate('sessionStorage.clear()')
            page.reload()
            page.wait_for_timeout(1500)
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(1500)
            page.get_by_test_id('board-shop-mem_child1').click()
            page.wait_for_timeout(1000)
            usage_text = page.get_by_test_id('shop-usage-history').inner_text()
            check('6 사용 완료 뒤 아이 사용 내역에 남음', '간식 쿠폰' in usage_text and '사용 · 30P' in usage_text,
                  usage_text.replace('\n', ' ')[:90])
            check('6 구매 내역에도 사용 완료로 표시',
                  '사용 완료' in page.get_by_test_id('shop-purchase-history').inner_text())
            page.screenshot(path=str(SHOTS / 'child-shop-used-390.png'), full_page=True)
            check('6 화면 가로 넘침 0(사용 완료 뒤)', overflow(page) <= 0, str(overflow(page)))
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(500)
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
        check('라이브 서비스워커 캐시 v18', 'study-check-shell-v18' in sw,
              next((line for line in sw.splitlines() if 'CACHE_NAME' in line), ''))
        index = read_text(f'{LIVE}index.html')
        assets = re.findall(r'src="([^"]+\.js)"', index)
        served = ''
        for asset in assets:
            served += read_text(f'{LIVE}{asset.lstrip("/").removeprefix("study-check-app/")}'
                                if not asset.startswith('http') else asset)
        check('라이브 빌드에 8차 화면이 포함됨',
              'burst-auto-toggle' in served and 'shop-purchase-history' in served
              and 'child-profile-pin-section' in served and '오늘의 한마디에 올라갑니다' in served,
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
            page.goto(f'{LIVE}?v=18')
            page.wait_for_timeout(2500)
            check('라이브: 프로필 선택 화면', page.get_by_test_id('profile-picker').count() == 1)
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(2500)
            check('라이브: 아이 화면이 그대로 열림', page.get_by_test_id('open-add').count() == 1)
            check('라이브: "시점이에요" 문구가 없음', '시점이에요' not in page.locator('body').inner_text())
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
