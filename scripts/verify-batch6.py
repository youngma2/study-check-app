"""공부 체크 6차(1~7번) 통합 검증 — 정적 + 단위 + 데모(기기 저장) UI + (--live) 라이브 읽기

    # 데모(기기 저장) 빌드
    VITE_SUPABASE_URL= VITE_SUPABASE_ANON_KEY= npx vite build --outDir dist-demo
    python3 scripts/verify-batch6.py            # 정적 + 단위 + 데모(390·360)
    python3 scripts/verify-batch6.py --live     # 위 + 라이브(GitHub Pages) 읽기 검증

점검 항목(6차 1~7번)
  1  아이·부모 목록 구분선 우측의 작은 `+` 공부 추가 버튼 삭제(다른 추가 버튼은 그대로)
  2  그 자리에 `🛒 상점` · `🎒 보관함` 바로가기 — 360px/390px 가로 넘침 0, 부모는 누른 아이로 열림
  3  관리자 PIN 화면에 `비밀번호 찾기` 항상 바로 노출(복구 미설정이면 안내, 설정되면 재설정 진행)
  4  백업 파일명 study-check-백업-YYYY-MM-DD-HHmmss.json — 같은 날 두 번 저장해도 이름이 다름
  5  `🎁 보상 뽑기 설정` 이 부모 프로필 창에서 `⚙️ 옵션` 안으로 이동
  6  시간 직접 추가 · 시간 직접 차감 · 타이머 세 곳 모두 +5분/+10분/+1시간 + [초기화]
  7  `➕ 시간 직접 추가` · `➖ 시간 직접 차감` · `🕒 타이머` 제목·아이콘 통일

라이브는 **읽기만** 합니다 — DB 행 수가 그대로인지 확인합니다.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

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
KST = timezone(timedelta(hours=9))
SHOTS = ROOT / 'scripts' / 'shots-batch6'
BACKUP_NAME = re.compile(r'study-check-백업-\d{4}-\d{2}-\d{2}-\d{6}\.json')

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
    board = (ROOT / 'src' / 'components' / 'ChildBoard.tsx').read_text()
    app = (ROOT / 'src' / 'App.tsx').read_text()
    gate = (ROOT / 'src' / 'components' / 'ParentPinGate.tsx').read_text()
    backup = (ROOT / 'src' / 'lib' / 'backup.ts').read_text()
    options = (ROOT / 'src' / 'components' / 'OptionsPage.tsx').read_text()
    profile = (ROOT / 'src' / 'components' / 'ProfileSheet.tsx').read_text()
    timer = (ROOT / 'src' / 'components' / 'TimerPanel.tsx').read_text()
    sw = (ROOT / 'public' / 'sw.js').read_text()

    # 1) 구분선 우측 `+` 삭제
    header = board.split('</header>')[0]
    check('1 보드 구분선 헤더에서 이날 공부 추가 + 버튼 제거',
          '이날 공부 추가`' not in header and 'PlusIcon' not in header,
          header[-160:].replace('\n', ' '))
    check('1 아이 화면의 다른 추가 경로는 그대로(빈 목록 안내 링크·맨 아래 버튼)',
          '이날 공부 추가하기' in board and 'data-testid="open-add"' in app)

    # 2) 그 자리에 상점·보관함
    check('2 구분선 우측에 🛒 상점 · 🎒 보관함 버튼 배치',
          'board-shop-' in board and 'board-inventory-' in board
          and '🛒' in header and '🎒' in header)
    check('2 App 이 보드마다 상점·보관함 열기 핸들러를 넘김',
          'onOpenShop={() => {' in app and 'onOpenInventory={() => {' in app)
    check('2 중복이던 아이 화면 큰 상점 카드·부모 4칸 도구에서 상점·보관함 제거',
          'open-shop-child' not in app and 'open-inventory-child' not in app
          and 'data-testid="open-shop"' not in app and 'data-testid="open-inventory"' not in app)
    check('2 부모 도구 줄은 타이머·옵션 2칸', 'mt-2.5 grid grid-cols-2 gap-1.5' in app)

    # 3) 비밀번호 찾기 항상 노출
    check('3 PIN 화면의 비밀번호 찾기가 복구 질문 설정 여부와 무관',
          'const canRecover = mode === \'unlock\' && Boolean(onRecover);' in gate)
    check('3 복구 미설정 안내(pin-recover-unset)가 있음', 'data-testid="pin-recover-unset"' in gate)

    # 4) 백업 파일명 시분초
    check('4 백업 파일명에 시분초가 들어감', 'HHmmss' in backup or '-${time}.json' in backup,
          backup[backup.index('export function backupFileName'):][:120].replace('\n', ' ') if 'backupFileName' in backup else '')
    check('4 옵션 안내 문구가 시분초·덮어쓰기 방지를 설명', '시분초' in options and '덮어쓰지' in options)

    # 5) 보상 뽑기 설정 이동
    check('5 부모 프로필 창에서 보상 뽑기 설정 제거', '보상 뽑기 설정' not in profile)
    check('5 옵션에 보상 뽑기 설정 섹션', 'data-testid="reward-settings"' in options
          and 'pool-' in options and 'notify-box' in options)

    # 6·7) 타이머 세 곳 통일
    check('6 세 곳 모두 같은 빠른 버튼 부품(QuickStepRow) 사용',
          timer.count('<QuickStepRow') == 3, str(timer.count('<QuickStepRow')))
    check('6 세 곳 모두 [초기화] 로 0 리셋', timer.count('onReset={() =>') == 3)
    check('7 제목·아이콘 통일(➕ 시간 직접 추가 · ➖ 시간 직접 차감 · 🕒 타이머)',
          '➕ 시간 직접 추가' in timer and '➖ 시간 직접 차감' in timer and '🕒 타이머' in timer)
    check('7 `시간만 차감` 문구가 남아 있지 않음', '시간만 차감' not in timer)

    check('서비스 워커 캐시 v16', 'study-check-shell-v16' in sw)


# ---------------------------------------------------------------- 단위 검증
def run_units() -> None:
    out = ROOT / '.tmp-b6'
    out.mkdir(exist_ok=True)
    env = os.environ.copy()
    env['PATH'] = NODE_BIN + os.pathsep + env.get('PATH', '')
    result = subprocess.run(
        [str(ROOT / 'node_modules' / '.bin' / 'esbuild'), 'src/lib/backup.ts', '--bundle', '--format=esm',
         '--platform=node', f'--outfile={out / "backup.mjs"}'],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        failures.append('단위 번들 실패(backup)')
        return

    script = out / 'run.mjs'
    script.write_text(
        r"""
import { buildBackup, backupFileName, parseBackup } from './backup.mjs';

const result = (name, cond, extra = '') => console.log(`RESULT\t${cond ? 'PASS' : 'FAIL'}\t${name}\t${extra}`);

// 4) 백업 파일 이름 — study-check-백업-YYYY-MM-DD-HHmmss.json (한국 시간)
const name = backupFileName(new Date('2026-11-29T05:12:34.000Z'));
result('4 파일 이름이 study-check-백업-YYYY-MM-DD-HHmmss.json',
  /^study-check-백업-\d{4}-\d{2}-\d{2}-\d{6}\.json$/.test(name), name);
result('4 한국 시간(UTC+9) 시분초가 들어감', name === 'study-check-백업-2026-11-29-141234.json', name);
const later = backupFileName(new Date('2026-11-29T05:12:35.000Z'));
result('4 같은 날 1초 뒤 백업은 다른 이름(덮어쓰기 없음)', name !== later, `${name} / ${later}`);
const midnight = backupFileName(new Date('2026-11-29T15:00:00.000Z'));
result('4 한국 날짜가 바뀌는 시각도 맞게(00시)', midnight === 'study-check-백업-2026-11-30-000000.json', midnight);

// 저장 → 복원 왕복은 그대로
const db = { tasks: [], members: [], family: { id: 'f', name: '우리 가족' } };
const file = buildBackup({
  db, appSettings: { version: 1 }, rewardSettings: { version: 1, boxes: [] }, notes: [], tierEvents: [],
  now: new Date('2026-11-29T05:12:34.000Z'),
});
const parsed = parseBackup(JSON.stringify(file));
result('백업 파일을 다시 읽어 복원할 수 있음', Boolean(parsed) && Array.isArray(parsed.db.tasks));
result('다른 파일은 복원하지 않음', parseBackup('{"app":"other","db":{"tasks":[]}}') === null);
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
RECOVERY_ANSWER = '제주도'
RECOVERY_CODE = '246810'


def recovery_record() -> dict:
    """앱이 저장하는 모양 그대로(솔트 + SHA-256) — 옵션에서 저장한 것과 같은 구조."""
    salt = 'a1b2c3d4e5f60718293a4b5c6d7e8f90'
    code_salt = '0f1e2d3c4b5a69788796a5b4c3d2e1f0'

    def digest(value: str, with_salt: str) -> str:
        return hashlib.sha256(f'{with_salt}:{value}'.encode()).hexdigest()

    return {
        'question': '가장 기억에 남는 가족 여행지는?',
        'salt': salt,
        'hash': digest(RECOVERY_ANSWER.lower(), salt),
        'codeSalt': code_salt,
        'codeHash': digest(RECOVERY_CODE, code_salt),
        'updated_at': datetime.now(timezone.utc).isoformat(),
    }


def seed_recovery(page) -> None:
    page.evaluate(
        """(recovery) => {
            const key = 'study-check.app-settings.v1';
            const raw = localStorage.getItem(key);
            const settings = raw ? JSON.parse(raw) : { version: 1 };
            settings.parentRecovery = recovery;
            localStorage.setItem(key, JSON.stringify(settings));
        }""",
        recovery_record(),
    )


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

            def fresh(page) -> None:
                page.evaluate('sessionStorage.clear()')
                page.reload()
                page.wait_for_timeout(1300)

            # ========================================================== 아이 화면 (1·2)
            for width in (390, 360):
                context, page = new_page(width)
                page.goto(f'{BASE}index.html')
                page.wait_for_timeout(1500)
                page.get_by_test_id('pick-mem_child1').click()
                page.wait_for_timeout(1000)

                check(f'{width}px 1 구분선 + 공부 추가 버튼 없음',
                      page.locator('button[aria-label$="이날 공부 추가"]').count() == 0)
                links = page.locator('[data-testid="board-links-mem_child1"] button')
                check(f'{width}px 2 구분선 우측에 상점·보관함 2버튼', links.count() == 2, str(links.count()))
                shop_text = page.get_by_test_id('board-shop-mem_child1').inner_text()
                check(f'{width}px 2 상점 버튼에 🛒 와 내 포인트', '🛒' in shop_text and shop_text.strip().endswith('P'), shop_text)
                inv_text = page.get_by_test_id('board-inventory-mem_child1').inner_text()
                check(f'{width}px 2 보관함 버튼에 🎒', '🎒' in inv_text and '보관함' in inv_text, inv_text)
                check(f'{width}px 2 보드 안쪽 가로 넘침 0', card_overflow(page, 'board-links-mem_child1') <= 0,
                      str(card_overflow(page, 'board-links-mem_child1')))
                check(f'{width}px 페이지 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
                shop_box = page.get_by_test_id('board-shop-mem_child1').bounding_box()
                inv_box = page.get_by_test_id('board-inventory-mem_child1').bounding_box()
                check(f'{width}px 2 두 버튼이 한 줄에 나란히',
                      bool(shop_box and inv_box) and abs(shop_box['y'] - inv_box['y']) < 2
                      and shop_box['x'] + shop_box['width'] <= width - 16,
                      f"{shop_box} / {inv_box}")
                page.screenshot(path=str(SHOTS / f'child-{width}.png'), full_page=True)

                page.get_by_test_id('board-shop-mem_child1').click()
                page.wait_for_timeout(800)
                check(f'{width}px 2 상점 버튼 → 포인트 상점 열림', page.get_by_test_id('shop-page').count() == 1)
                page.get_by_test_id('shop-close').click()
                page.wait_for_timeout(400)
                page.get_by_test_id('board-inventory-mem_child1').click()
                page.wait_for_timeout(700)
                check(f'{width}px 2 보관함 버튼 → 보관함 열림', page.get_by_test_id('inventory-page').count() == 1)
                page.get_by_test_id('inventory-close').click()
                page.wait_for_timeout(400)
                page.get_by_test_id('open-add').click()
                page.wait_for_timeout(600)
                check(f'{width}px 1 맨 아래 공부 추가 버튼은 그대로 동작', page.get_by_test_id('save-task').count() == 1)
                page.keyboard.press('Escape')
                page.wait_for_timeout(400)

                page.evaluate('window.scrollTo(0, 600)')
                page.wait_for_timeout(300)
                page.screenshot(path=str(SHOTS / f'child-links-{width}.png'))
                context.close()

            # ========================================================== 부모 화면 (2·3·5·6·7)
            context, page = new_page(390)
            page.goto(f'{BASE}index.html')
            page.wait_for_timeout(1500)
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(700)
            check('부모를 고르면 PIN 화면', page.get_by_test_id('parent-pin-gate').count() == 1)
            check('3 PIN 정하기(setup) 화면에는 비밀번호 찾기가 없음(아직 PIN 없음)',
                  page.get_by_test_id('pin-recover-open').count() == 0)
            enter_pin(page, 'pin-key-', '1234', wait=500)
            enter_pin(page, 'pin-key-', '1234', wait=1400)
            check('부모 화면 입장', page.get_by_test_id('open-options').count() == 1)

            # 2) 부모 화면의 구분선 우측 버튼
            check('2 부모 화면 도구 줄에 상점·보관함 타일 없음(타이머·옵션 2칸)',
                  page.get_by_test_id('open-shop').count() == 0 and page.get_by_test_id('open-timer').count() == 1)
            check('7 타이머 타일 아이콘 🕒', '🕒' in page.get_by_test_id('open-timer').inner_text(),
                  page.get_by_test_id('open-timer').inner_text().replace('\n', ' '))
            for member in ('mem_child1', 'mem_child2'):
                check(f'2 부모 화면 {member} 구분선에 상점·보관함',
                      page.get_by_test_id(f'board-shop-{member}').count() == 1
                      and page.get_by_test_id(f'board-inventory-{member}').count() == 1)
            check('2 부모 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'parent-main.png'), full_page=True)

            page.get_by_test_id('board-shop-mem_child2').click()
            page.wait_for_timeout(800)
            active = page.get_by_test_id('shop-child-mem_child2').get_attribute('class') or ''
            check('2 둘째 줄 상점 → 둘째가 선택된 상점', 'bg-slate-900' in active, active[:60])
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(400)
            page.get_by_test_id('board-inventory-mem_child2').click()
            page.wait_for_timeout(700)
            inv_summary = page.get_by_test_id('inventory-summary').inner_text()
            check('2 둘째 줄 보관함 → 둘째 보관함이 열림', '둘째 보관함' in inv_summary, inv_summary.replace('\n', ' ')[:60])
            page.get_by_test_id('inventory-close').click()
            page.wait_for_timeout(400)

            # 3) 비밀번호 찾기 — 복구 미설정 상태에서도 바로 보이고 안내가 뜹니다
            fresh(page)
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(700)
            check('3 잠금 화면(복구 미설정)에도 비밀번호 찾기 버튼이 보임',
                  page.get_by_test_id('pin-recover-open').count() == 1)
            page.get_by_test_id('pin-recover-open').click()
            page.wait_for_timeout(400)
            check('3 복구 미설정이면 안내 문구', page.get_by_test_id('pin-recover-unset').count() == 1)
            check('3 복구 미설정이면 입력칸 대신 안내만', page.get_by_test_id('pin-recover-secret').count() == 0)
            check('3 안내에 등록 위치(⚙️ 옵션 → 🔐 설정·백업) 표시',
                  '옵션' in page.get_by_test_id('pin-recover-panel').inner_text())
            page.screenshot(path=str(SHOTS / 'pin-recover-unset.png'), full_page=True)
            page.get_by_test_id('pin-recover-close').click()
            page.wait_for_timeout(300)
            check('3 안내 닫으면 PIN 화면으로 돌아옴', page.get_by_test_id('parent-pin-gate').count() == 1)

            # 복구를 등록한 뒤에는 같은 자리에서 바로 재설정
            seed_recovery(page)
            fresh(page)
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(700)
            page.get_by_test_id('pin-recover-open').click()
            page.wait_for_timeout(400)
            check('3 복구 등록 뒤에는 질문이 보임', page.get_by_test_id('pin-recover-question').count() == 1
                  and '가족 여행지' in page.get_by_test_id('pin-recover-question').inner_text())
            page.get_by_test_id('pin-recover-secret').fill(RECOVERY_CODE)
            page.get_by_test_id('pin-recover-new').fill('1234')
            page.get_by_test_id('pin-recover-again').fill('1234')
            page.screenshot(path=str(SHOTS / 'pin-recover-ready.png'), full_page=True)
            page.get_by_test_id('pin-recover-submit').click()
            page.wait_for_timeout(1600)
            check('3 복구 코드로 새 PIN 재설정 → 부모 화면 열림', page.get_by_test_id('open-options').count() == 1)

            # 5) 보상 뽑기 설정 — 옵션 안으로 이동
            page.get_by_test_id('open-options').click()
            page.wait_for_timeout(700)
            page.get_by_test_id('option-tab-events').click()
            page.wait_for_timeout(400)
            reward = page.get_by_test_id('reward-settings')
            check('5 옵션(이벤트) 탭 안에 보상 뽑기 설정', reward.count() == 1)
            check('5 상자 게임 시간 +5/+10/+15/+20분 버튼', page.locator('[data-testid^="pool-"]').count() == 4,
                  str(page.locator('[data-testid^="pool-"]').count()))
            check('5 승급 알림 스위치 2개', page.get_by_test_id('notify-box').count() == 1
                  and page.get_by_test_id('notify-step').count() == 1)
            pool_before = [
                button.get_attribute('data-testid') for button in page.locator('[data-testid^="pool-"][aria-pressed="true"]').all()
            ]
            page.get_by_test_id('pool-15').click()
            page.wait_for_timeout(700)
            raw_settings = page.evaluate("localStorage.getItem('study-check.reward-settings.v1')")
            reward_settings = json.loads(raw_settings) if raw_settings else {}
            pool_after = reward_settings.get('pool')
            pool_pressed = [
                button.get_attribute('data-testid') for button in page.locator('[data-testid^="pool-"][aria-pressed="true"]').all()
            ]
            check('5 +15분 토글이 실제로 저장됨',
                  isinstance(pool_after, list) and (len(pool_before) != len(pool_pressed)),
                  f'{pool_before} → {pool_pressed} / pool={pool_after}')
            check('5 토글 뒤 상자 시간 후보는 하나 줄고 값은 유지',
                  isinstance(pool_after, list) and len(pool_after) == 3 and 15 not in pool_after,
                  str(pool_after))
            before_pool = [int(button.split('-')[-1]) for button in
                           page.eval_on_selector_all('[data-testid^="pool-"]', 'els => els.map(e => e.dataset.testid)')]
            check('5 상자 시간 후보 버튼 4가지(+5·+10·+15·+20분)는 그대로', sorted(before_pool) == [5, 10, 15, 20], str(before_pool))
            page.get_by_test_id('notify-box').click()
            page.wait_for_timeout(700)
            raw_settings = page.evaluate("localStorage.getItem('study-check.reward-settings.v1')")
            reward_settings = json.loads(raw_settings) if raw_settings else {}
            check('5 승급 알림 스위치가 실제로 저장됨', reward_settings.get('notify_box') is False,
                  str(reward_settings.get('notify_box')))
            page.screenshot(path=str(SHOTS / 'options-reward-settings.png'), full_page=True)

            # 4) 백업 파일명 — 시분초
            page.get_by_test_id('option-tab-system').click()
            page.wait_for_timeout(400)
            location = page.get_by_test_id('backup-location').inner_text()
            check('4 백업 안내가 시분초 파일명과 덮어쓰기 방지를 설명',
                  '시분초' in location and '덮어쓰지' in location, location.replace('\n', ' ')[:110])
            shown = page.get_by_test_id('backup-filename').inner_text().strip()
            check('4 안내에 보이는 파일명이 study-check-백업-YYYY-MM-DD-HHmmss.json',
                  bool(BACKUP_NAME.fullmatch(shown)), shown)
            with page.expect_download() as first_info:
                page.get_by_test_id('backup-save').click()
            first = first_info.value
            check('4 실제 내려받는 파일명도 같음', bool(BACKUP_NAME.fullmatch(first.suggested_filename)),
                  first.suggested_filename)
            check('4 백업 파일이 만들어짐', pathlib.Path(first.path()).exists())
            page.wait_for_timeout(1200)
            with page.expect_download() as second_info:
                page.get_by_test_id('backup-save').click()
            second = second_info.value
            check('4 같은 날 두 번 백업해도 파일명이 다름(덮어쓰기 없음)',
                  first.suggested_filename != second.suggested_filename,
                  f'{first.suggested_filename} / {second.suggested_filename}')
            check('4 두 번째 파일도 날짜+시분초 형식', bool(BACKUP_NAME.fullmatch(second.suggested_filename)),
                  second.suggested_filename)
            page.screenshot(path=str(SHOTS / 'options-backup.png'), full_page=True)
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(400)

            # 5) 부모 프로필 창에는 보상 뽑기 설정이 없음
            page.get_by_test_id('open-profile').click()
            page.wait_for_timeout(600)
            check('5 부모 프로필 창에서 보상 뽑기 설정 사라짐',
                  page.locator('[data-testid="reward-settings"]').count() == 0)
            check('5 프로필 창은 그대로 열림', page.get_by_test_id('lock-parent').count() == 1)
            page.screenshot(path=str(SHOTS / 'profile-without-reward.png'), full_page=True)
            page.keyboard.press('Escape')
            page.wait_for_timeout(400)

            # 6·7) 타이머 — 세 곳 통일 · 초기화
            page.get_by_test_id('open-timer').click()
            page.wait_for_timeout(800)
            titles = page.inner_text('body')
            check('7 타이머 탭 제목·아이콘 통일',
                  '🕒 타이머' in titles and '➕ 시간 직접 추가' in titles and '➖ 시간 직접 차감' in titles)
            check('7 `시간만 차감` 문구 없음', '시간만 차감' not in titles)
            check('7 타이머 사용 버튼 이름도 통일', '시간 직접 차감하기' in titles)
            for prefix in ('timer-quick', 'grant-quick', 'deduct-quick'):
                labels = [page.get_by_test_id(f'{prefix}-{minutes}').inner_text().strip() for minutes in (5, 10, 60)]
                check(f'6 {prefix}: +5분 · +10분 · +1시간', labels == ['+5분', '+10분', '+1시간'], ' | '.join(labels))
                check(f'6 {prefix}: 바로 옆 [초기화]', page.get_by_test_id(f'{prefix}-reset').count() == 1)
            check('6 타이머의 예전 5/10/15/20분 선택 버튼은 없음(중복 정리)',
                  page.get_by_test_id('timer-quick-15').count() == 0 and page.get_by_test_id('timer-quick-20').count() == 0)

            # 누적 · 초기화 동작
            grant = page.get_by_test_id('grant-minutes')
            page.get_by_test_id('grant-quick-5').click()
            page.wait_for_timeout(150)
            page.get_by_test_id('grant-quick-10').click()
            page.wait_for_timeout(150)
            page.get_by_test_id('grant-quick-60').click()
            page.wait_for_timeout(250)
            check('6 시간 직접 추가: 누를 때마다 더해짐', grant.input_value() == '85', grant.input_value())
            page.get_by_test_id('grant-quick-reset').click()
            page.wait_for_timeout(250)
            check('6 시간 직접 추가: [초기화] → 0', grant.input_value() == '0', grant.input_value())

            deduct = page.get_by_test_id('direct-minutes')
            page.get_by_test_id('deduct-quick-5').click()
            page.wait_for_timeout(200)
            check('6 시간 직접 차감: +5분 누적', deduct.input_value() == '5', deduct.input_value())
            page.get_by_test_id('deduct-quick-reset').click()
            page.wait_for_timeout(250)
            check('6 시간 직접 차감: [초기화] → 0', deduct.input_value() == '0', deduct.input_value())

            minutes = page.get_by_test_id('timer-minutes')
            page.get_by_test_id('timer-quick-10').click()
            page.wait_for_timeout(200)
            check('6 타이머: +10분 누적', minutes.input_value() == '10', minutes.input_value())
            page.get_by_test_id('timer-quick-60').click()
            page.wait_for_timeout(200)
            check('6 타이머: +1시간 이어서 누적', minutes.input_value() == '70', minutes.input_value())
            page.get_by_test_id('timer-quick-reset').click()
            page.wait_for_timeout(250)
            check('6 타이머: [초기화] → 0', minutes.input_value() == '0', minutes.input_value())
            check('타이머 화면 가로 넘침 0', overflow(page) <= 0, str(overflow(page)))
            page.screenshot(path=str(SHOTS / 'timer-unified.png'), full_page=True)
            page.get_by_test_id('timer-close').click()
            page.wait_for_timeout(400)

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
        check('라이브 서비스워커 캐시 v16', 'study-check-shell-v16' in sw,
              next((line for line in sw.splitlines() if 'CACHE_NAME' in line), ''))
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
            page.goto(f'{LIVE}?v=16')
            page.wait_for_timeout(2500)
            check('라이브: 프로필 선택 화면', page.get_by_test_id('profile-picker').count() == 1)
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(2500)
            check('라이브 1: 구분선 + 공부 추가 없음',
                  page.locator('button[aria-label$="이날 공부 추가"]').count() == 0)
            check('라이브 2: 구분선 우측 상점·보관함 2버튼',
                  page.locator('[data-testid="board-links-mem_child1"] button').count() == 2)
            check('라이브: 가로 넘침 없음',
                  page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
            page.screenshot(path=str(SHOTS / 'live-child.png'), full_page=True)
            page.get_by_test_id('board-shop-mem_child1').click()
            page.wait_for_timeout(1500)
            check('라이브 2: 상점 버튼 → 포인트 상점', page.get_by_test_id('shop-page').count() == 1)
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(400)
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
