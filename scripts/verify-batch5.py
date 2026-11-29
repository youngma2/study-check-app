"""공부 체크 5차(1~7번) 통합 검증 — 데모 빌드 + 정적 + 단위 + (--live) 라이브 읽기

    # 데모(기기 저장) 빌드
    VITE_SUPABASE_URL= VITE_SUPABASE_ANON_KEY= npx vite build --outDir dist-demo
    python3 scripts/verify-batch5.py            # 데모 + 정적 + 단위
    python3 scripts/verify-batch5.py --live     # 위 + 라이브(GitHub Pages) 읽기 검증

점검 항목(5차 1~7번)
  1  [종료] — 팝업을 닫고 뒤로가기 가로채기를 동기로 해제한 뒤 depth+1 칸을 한 번에 나간다(타이머 없음)
  2  부모(관리자) 메인에서 티어 범례 삭제 · 아이 화면에는 유지
  3  부모 메인의 월말 결산 → 📊 학습 대시보드 안으로 이동
  4  옵션 → 부모 PIN 비상 복구 질문 기본 선택지 5개(직접 입력도 가능)
  5  옵션 → 데이터 백업·복원에 백업 파일 저장 위치(내 파일 → 다운로드) 안내
  6  관리자 메인·아이 페이지 `이날 공부 추가` 에 1회성 등록 안내
  7  아이 화면 우측 상단 프로필 전환 메뉴 제거(본인 ⋮ 메뉴는 유지)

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
from datetime import datetime, timedelta, timezone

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
KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).date().isoformat()
SHOTS = ROOT / 'scripts' / 'shots-batch5'

QUESTION_PRESETS = [
    '우리 가족이 가장 좋아하는 음식은?',
    '첫째(아이)가 태어난 병원은?',
    '가장 기억에 남는 가족 여행지는?',
    '우리 집 차종 또는 번호판 뒷자리는?',
    '어릴 적 가장 친했던 친구 이름은?',
]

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
    """1번은 안드로이드 PWA 의 제스처 제한이라 실제 기기 없이는 재현이 어렵습니다.
    그래서 '타이머 없이 클릭 핸들러 안에서 곧바로 이동' 하는지를 소스로 확인합니다."""
    src = (ROOT / 'src' / 'App.tsx').read_text()
    start = src.index('const confirmExit = () => {')
    body = src[start:]
    sync_part = body.split('// ④')[0]
    check('1 [종료] 핸들러가 타이머 없이 동기로 history 이동', 'setTimeout' not in sync_part,
          'setTimeout 있음' if 'setTimeout' in sync_part else '동기')
    check('1 popstate 리스너를 먼저(동기) 해제', 'removeEventListener' in sync_part
          and sync_part.index('removeEventListener') < sync_part.index('window.history'),
          '')
    check('1 depth+1 칸을 go() 한 번으로 나감', 'window.history.go(-(depth + 1))' in sync_part)
    check('1 depth 0 이면 back()', 'window.history.back()' in sync_part)
    check('1 나간 뒤 700ms 뒤에야 안내(visibilityState 확인)', '}, 700);' in body
          and "document.visibilityState !== 'visible'" in body)
    check('1 종료 창은 오버레이 뒤로가기와 겹치지 않음(useOverlayBack(exitOpen) 없음)',
          'useOverlayBack(exitOpen' not in src)

    footer = (ROOT / 'src' / 'components' / 'TierFooter.tsx').read_text()
    check('2 TierFooter 가 부모 화면에서는 그리지 않음', 'if (study.isParent) return null' in footer)
    dashboard = (ROOT / 'src' / 'components' / 'ParentDashboard.tsx').read_text()
    check('3 학습 대시보드가 월말 결산을 포함', 'MonthlySettlement' in dashboard)

    header = (ROOT / 'src' / 'components' / 'AppHeader.tsx').read_text()
    check('7 아이 화면 헤더의 프로필 전환 버튼 제거', 'profile-view-chip' in header)


# ---------------------------------------------------------------- 단위 검증
def run_units() -> None:
    out = ROOT / '.tmp-b5'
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

// 5) 백업 파일 이름 — study-check-백업-YYYY-MM-DD.json (한국 날짜)
const name = backupFileName(new Date('2026-11-29T01:00:00.000Z'));
result('5 백업 파일 이름이 study-check-백업-YYYY-MM-DD.json', /^study-check-백업-\d{4}-\d{2}-\d{2}\.json$/.test(name), name);
result('5 파일 이름에 한국 날짜가 들어감', name.includes('2026-11-29'), name);

// 저장 → 복원 왕복
const db = { tasks: [], members: [], family: { id: 'f', name: '우리 가족' } };
const file = buildBackup({
  db, appSettings: { version: 1 }, rewardSettings: { version: 1, boxes: [] }, notes: [], tierEvents: [],
  now: new Date('2026-11-29T01:00:00.000Z'),
});
const parsed = parseBackup(JSON.stringify(file));
result('5 백업 파일을 다시 읽어 복원할 수 있음', Boolean(parsed) && Array.isArray(parsed.db.tasks));
result('5 다른 파일은 복원하지 않음', parseBackup('{"app":"other","db":{"tasks":[]}}') === null);
""",
    )
    env2 = os.environ.copy()
    env2['PATH'] = NODE_BIN + os.pathsep + env2.get('PATH', '')
    run = subprocess.run([str(pathlib.Path(NODE_BIN) / 'node'), str(script)], cwd=out, env=env2, capture_output=True, text=True)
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
            context = browser.new_context(
                viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                timezone_id='Asia/Seoul', locale='ko-KR', is_mobile=True, has_touch=True,
                accept_downloads=True,
            )
            page = context.new_page()
            page.on('console', lambda message: console_errors.append(message.text) if message.type == 'error' else None)
            page.on('pageerror', lambda error: console_errors.append(str(error)))

            def clear_session():
                page.evaluate('sessionStorage.clear()')
                page.reload()
                page.wait_for_timeout(1200)

            def enter_pin(prefix: str, pin: str, wait: int = 900):
                for key in pin:
                    page.get_by_test_id(f'{prefix}{key}').click()
                    page.wait_for_timeout(110)
                page.wait_for_timeout(wait)

            page.goto(f'{BASE}index.html')
            page.wait_for_timeout(1500)
            check('시작: 프로필 선택 화면', page.get_by_test_id('profile-picker').count() == 1)

            # ---------------------------------------------------------- 아이 화면 (2·6·7)
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(900)
            check('아이 화면 렌더', page.get_by_test_id('open-shop-child').count() == 1)

            check('7 아이 화면에 프로필 전환 버튼(open-profile) 없음',
                  page.get_by_test_id('open-profile').count() == 0)
            check('7 아이 화면 이름표는 그대로 보임(profile-view-chip)',
                  page.get_by_test_id('profile-view-chip').count() == 1)
            check('7 아이 화면 ⋮ 본인 메뉴는 유지', page.get_by_test_id('header-more').count() == 1)
            page.get_by_test_id('header-more').click()
            page.wait_for_timeout(250)
            check('7 ⋮ → 프로필 관리 유지', page.get_by_test_id('menu-profile-manage').count() == 1)
            page.get_by_test_id('menu-profile-manage').click()
            page.wait_for_timeout(500)
            check('7 아이 본인 프로필 창이 열림', page.get_by_test_id('child-profile').count() == 1)
            page.get_by_test_id('child-profile-close').click()
            page.wait_for_timeout(300)

            check('2 아이 화면에는 티어 범례 유지', page.get_by_test_id('tier-legend').count() == 1)
            check('2·3 아이 화면에는 월말 결산 유지', page.get_by_test_id('monthly-log').count() == 1)
            legend_rows = page.locator('[data-testid^="tier-legend-"]').count()
            check('2 아이 화면 범례에 6개 티어', legend_rows >= 6, str(legend_rows))

            child_hint = page.get_by_test_id('add-once-hint').inner_text()
            check('6 아이 화면 버튼 위 1회성 안내', '선택한 날에만 적용되는 1회성 등록' in child_hint, child_hint)
            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(500)
            check('6 아이 화면 추가 창 상단 1회성 안내',
                  page.get_by_test_id('add-once-notice').count() == 1
                  and '선택한 날에만 적용되는 1회성 등록' in page.get_by_test_id('add-once-notice').inner_text())
            check('6 고정 기본 목록은 옵션에서 관리한다는 안내',
                  '공부 목록' in page.get_by_test_id('add-once-notice').inner_text())
            page.screenshot(path=str(SHOTS / '01-child-add-notice.png'), full_page=True)

            # 6) 안내대로 '선택한 날 하루에만' 들어가는지 실제로 저장해 확인합니다.
            page.get_by_placeholder('예) 문제집과 오답 노트').fill('5차 검증 공부')
            page.get_by_test_id('save-task').click()
            page.wait_for_timeout(1200)
            today_text = page.inner_text('body')
            check('6 저장하면 그 날 목록에 들어감', '5차 검증 공부' in today_text,
                  page.get_by_test_id('add-once-notice').count() and 'notice 남음' or '')
            WEEK = ['월', '화', '수', '목', '금', '토', '일']
            today_date = datetime.now(KST).date()
            # 같은 주 안에서 오늘이 아닌 날(주 시작 월요일, 오늘이 월요일이면 화요일)로 옮겨 확인합니다.
            same_week_day = today_date - timedelta(days=today_date.weekday())
            if same_week_day == today_date:
                same_week_day = today_date + timedelta(days=1)
            page.get_by_label(f'{same_week_day.month}월 {same_week_day.day}일 {WEEK[same_week_day.weekday()]}요일').click()
            page.wait_for_timeout(600)
            check('6 다른 날에는 안 보임(1회성)', '5차 검증 공부' not in page.inner_text('body'))
            page.get_by_label(f'{today_date.month}월 {today_date.day}일 {WEEK[today_date.weekday()]}요일').click()
            page.wait_for_timeout(600)
            check('6 오늘로 돌아오면 다시 보임', '5차 검증 공부' in page.inner_text('body'))

            check('아이 화면 가로 넘침 없음',
                  page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
            page.screenshot(path=str(SHOTS / '02-child-main.png'), full_page=True)

            # ---------------------------------------------------------- 부모 화면 (2·3·4·5·6)
            clear_session()
            page.get_by_test_id('pick-mem_dad').click()
            page.wait_for_timeout(600)
            check('부모를 고르면 PIN 화면', page.get_by_test_id('parent-pin-gate').count() == 1)
            enter_pin('pin-key-', '1234', wait=400)
            enter_pin('pin-key-', '1234', wait=1200)
            check('부모 화면 입장', page.get_by_test_id('open-options').count() == 1)

            check('2 부모(관리자) 메인에 티어 범례 없음', page.get_by_test_id('tier-legend').count() == 0)
            check('3 부모 메인에 월말 결산 없음', page.get_by_test_id('monthly-log').count() == 0)
            check('2·3 부모 메인 맨 아래 tier-footer 자체가 없음',
                  page.get_by_test_id('tier-footer').count() == 0)
            parent_hint = page.get_by_test_id('add-once-hint').inner_text()
            check('6 부모 메인 버튼 위 1회성 안내', '선택한 날에만 적용되는 1회성 등록' in parent_hint, parent_hint)
            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(500)
            check('6 부모 추가 창 상단 1회성 안내',
                  page.get_by_test_id('add-once-notice').count() == 1
                  and '선택한 날에만 적용되는 1회성 등록' in page.get_by_test_id('add-once-notice').inner_text())
            page.screenshot(path=str(SHOTS / '03-parent-add-notice.png'), full_page=True)
            page.keyboard.press('Escape')
            page.wait_for_timeout(400)
            page.screenshot(path=str(SHOTS / '04-parent-main.png'), full_page=True)

            # 3 학습 대시보드 안의 월말 결산
            page.get_by_test_id('parent-week-summary').click()
            page.wait_for_timeout(800)
            check('3 학습 대시보드 열림', page.get_by_test_id('parent-dashboard').count() == 1)
            dash_monthly = page.locator('[data-testid="parent-dashboard"] [data-testid="monthly-log"]').count()
            check('3 대시보드 안에 월말 결산 카드', dash_monthly == 1, str(dash_monthly))
            check('3 대시보드 월말 결산에 아이별 기록', page.locator('[data-testid^="monthly-log-mem_"]').count() >= 1,
                  str(page.locator('[data-testid^="monthly-log-mem_"]').count()))
            page.get_by_test_id('monthly-log-toggle').click()
            page.wait_for_timeout(300)
            check('3 월말 결산 [자세히] 펼침', '접기' in page.get_by_test_id('monthly-log-toggle').inner_text())
            check('대시보드 가로 넘침 없음',
                  page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
            page.screenshot(path=str(SHOTS / '05-dashboard-monthly.png'), full_page=True)
            page.get_by_test_id('dashboard-close').click()
            page.wait_for_timeout(400)

            # 4·5 옵션 — 설정·백업
            page.get_by_test_id('open-options').click()
            page.wait_for_timeout(700)
            page.get_by_test_id('option-tab-system').click()
            page.wait_for_timeout(400)

            chips = page.locator('[data-testid^="recovery-question-preset-"]')
            check('4 비상 복구 질문 기본 선택지 5개', chips.count() == 5, str(chips.count()))
            labels = [chips.nth(i).inner_text().strip() for i in range(chips.count())]
            check('4 기본 질문 문구가 요청한 5개', labels == QUESTION_PRESETS, ' | '.join(labels))
            chips.nth(1).click()
            page.wait_for_timeout(200)
            check('4 선택지 누르면 질문 입력란에 들어감',
                  page.get_by_test_id('recovery-question').input_value() == QUESTION_PRESETS[1],
                  page.get_by_test_id('recovery-question').input_value())
            page.get_by_test_id('recovery-question').fill('우리 집 강아지 이름은?')
            page.wait_for_timeout(150)
            check('4 직접 입력도 그대로 가능',
                  page.get_by_test_id('recovery-question').input_value() == '우리 집 강아지 이름은?')
            # 저장이 그대로 되는지(선택지 추가가 기존 저장을 막지 않음)
            chips.nth(2).click()
            page.get_by_test_id('recovery-answer').fill('제주도')
            page.get_by_test_id('recovery-code').fill('246810')
            page.get_by_test_id('recovery-save').click()
            page.wait_for_timeout(1000)
            check('4 고른 기본 질문으로 비상 복구 저장', page.get_by_test_id('recovery-saved').count() == 1,
                  page.get_by_test_id('recovery-saved').inner_text() if page.get_by_test_id('recovery-saved').count() else '')
            saved_settings = json.loads(page.evaluate("localStorage.getItem('study-check.app-settings.v1')"))
            check('4 저장된 질문이 고른 기본 질문',
                  (saved_settings.get('parentRecovery') or {}).get('question') == QUESTION_PRESETS[2],
                  str((saved_settings.get('parentRecovery') or {}).get('question')))
            check('4 답은 평문으로 저장되지 않음', '제주도' not in json.dumps(saved_settings, ensure_ascii=False))

            location = page.get_by_test_id('backup-location')
            check('5 백업 저장 위치 안내가 보임', location.count() == 1)
            location_text = location.inner_text()
            check('5 `내 파일 → 다운로드(Download)` 안내', '다운로드' in location_text and '내 파일' in location_text,
                  location_text.replace('\n', ' ')[:120])
            file_name = page.get_by_test_id('backup-filename').inner_text().strip()
            check('5 파일명이 study-check-백업-YYYY-MM-DD.json',
                  bool(re.fullmatch(r'study-check-백업-\d{4}-\d{2}-\d{2}\.json', file_name)), file_name)
            with page.expect_download() as download_info:
                page.get_by_test_id('backup-save').click()
            download = download_info.value
            check('5 실제 내려받는 파일 이름도 같음', download.suggested_filename == file_name,
                  download.suggested_filename)
            check('5 백업 파일이 만들어짐', pathlib.Path(download.path()).exists())
            page.screenshot(path=str(SHOTS / '06-options-backup-location.png'), full_page=True)
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(400)

            check('데모 화면 콘솔 오류 0', len(console_errors) == 0, ' | '.join(console_errors[:3]))

            # ---------------------------------------------------------- 1 뒤로가기 [종료]
            exit_page = context.new_page()
            exit_errors: list[str] = []
            exit_page.on('pageerror', lambda error: exit_errors.append(str(error)))
            exit_page.on('console', lambda message: exit_errors.append(message.text) if message.type == 'error' else None)
            exit_page.goto(f'{BASE}index.html')
            exit_page.wait_for_timeout(1500)
            exit_page.evaluate('history.back()')
            exit_page.wait_for_selector('[data-testid="exit-modal"]', timeout=5000)
            check('1 뒤로가기 → 종료 확인 창', exit_page.get_by_test_id('exit-modal').count() == 1)
            exit_page.get_by_test_id('exit-cancel').click()
            exit_page.wait_for_timeout(300)
            check('1 [취소] → 앱에 그대로', exit_page.get_by_test_id('exit-modal').count() == 0
                  and exit_page.get_by_test_id('profile-picker').count() == 1)

            # 추가 창을 열고 뒤로가기 → 창만 닫힘(종료 창은 안 뜸)
            exit_page.get_by_test_id('pick-mem_child1').click()
            exit_page.wait_for_timeout(900)
            exit_page.get_by_test_id('open-add').click()
            exit_page.wait_for_selector('[data-testid="add-once-notice"]', timeout=3000)
            exit_page.evaluate('history.back()')
            exit_page.wait_for_timeout(600)
            check('1 추가 창이 열려 있으면 뒤로가기는 그 창만 닫음',
                  exit_page.get_by_test_id('add-once-notice').count() == 0
                  and exit_page.get_by_test_id('exit-modal').count() == 0)
            exit_page.evaluate('history.back()')
            exit_page.wait_for_selector('[data-testid="exit-modal"]', timeout=5000)
            check('1 창을 닫은 뒤 뒤로가기 → 종료 확인 창', exit_page.get_by_test_id('exit-modal').count() == 1)

            # 팝업 등장 애니메이션이 끝난 뒤에 재야 클릭 준비 시간이 섮이지 않습니다.
            exit_page.wait_for_timeout(500)
            started = time.time()
            # 신뢰된(진짜) 탭으로 눌러야 합니다 — 스크립트 click() 은 사용자 제스처가 없어
            # 크롬이 다른 문서로의 history 이동을 막습니다(= 예전에 [종료] 가 안 먹힌 그 이유).
            exit_page.get_by_test_id('exit-confirm-ok').click()
            left = True
            while time.time() - started < 2.5:
                if 'study-check-app' not in exit_page.url:
                    break
                time.sleep(0.01)
            else:
                left = False
            elapsed_ms = (time.time() - started) * 1000
            check('1 [종료] → 앱을 떠남(한 번에)', left, exit_page.url)
            check('1 [종료] 가 타이머 없이 즉시 이동(<350ms)', left and elapsed_ms < 350, f'{elapsed_ms:.0f}ms')
            check('1 뒤로가기 검사 콘솔 오류 0', len(exit_errors) == 0, ' | '.join(exit_errors[:3]))

            # 1) 앱이 첫 기록인 경우(설치형 PWA 와 같은 상황) — 나갈 곳이 없으면 700ms 뒤 안내만 뜨고
            #    뒤로가기는 다시 잡혀야 합니다(앱이 뒤로가기 없이 열린 채 남지 않게).
            pwa = context.new_page()
            pwa_errors: list[str] = []
            pwa.on('pageerror', lambda error: pwa_errors.append(str(error)))
            pwa.on('console', lambda message: pwa_errors.append(message.text) if message.type == 'error' else None)
            pwa.goto('about:blank')
            pwa.evaluate(f"location.replace('{BASE}index.html')")
            pwa.wait_for_selector('[data-testid="profile-picker"]', timeout=8000)
            pwa.wait_for_timeout(800)
            check('1 PWA 상황: 앱이 첫 기록', pwa.evaluate('history.length') == 2, str(pwa.evaluate('history.length')))
            pwa.evaluate('history.back()')
            pwa.wait_for_selector('[data-testid="exit-modal"]', timeout=5000)
            pwa.get_by_test_id('exit-confirm-ok').click()
            pwa.wait_for_timeout(1400)
            check('1 나갈 곳이 없으면 앱은 남고 안내 문구가 뜨짐',
                  'study-check-app' in pwa.url and '닫기를 막았어요' in pwa.inner_text('body'),
                  pwa.url)
            pwa.evaluate('history.back()')
            pwa.wait_for_timeout(800)
            check('1 그 뒤에도 뒤로가기는 다시 종료 확인으로 잡힘',
                  pwa.get_by_test_id('exit-modal').count() == 1)
            check('1 PWA 상황 콘솔 오류 0', len(pwa_errors) == 0, ' | '.join(pwa_errors[:3]))

            browser.close()
    finally:
        server.terminate()

    # ---------------------------------------------------------- 라이브 읽기 검증
    if '--live' in sys.argv:
        tables = ['tasks', 'family_members', 'family_tier_events', 'family_app_settings', 'family_notes']
        before = {table: rest_count(table) for table in tables}
        sw = read_text(f'{LIVE}sw.js')
        check('라이브 서비스워커 캐시 v15', 'study-check-shell-v15' in sw,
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
            page.goto(f'{LIVE}?v=15')
            page.wait_for_timeout(2500)
            check('라이브: 프로필 선택 화면', page.get_by_test_id('profile-picker').count() == 1)
            check('라이브: 프로필 4개', page.locator('[data-testid^="pick-"]').count() >= 4,
                  str(page.locator('[data-testid^="pick-"]').count()))
            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(2500)
            check('라이브: 아이 화면 렌더', page.get_by_test_id('open-shop-child').count() == 1)
            check('라이브 7: 아이 화면 프로필 전환 없음', page.get_by_test_id('open-profile').count() == 0)
            check('라이브 7: 이름표 유지', page.get_by_test_id('profile-view-chip').count() == 1)
            check('라이브 7: 아이 화면 ⋮ 메뉴 유지', page.get_by_test_id('header-more').count() == 1)
            check('라이브 2: 아이 화면 티어 범례 유지', page.get_by_test_id('tier-legend').count() == 1)
            check('라이브 6: 아이 화면 1회성 안내', '선택한 날에만 적용되는 1회성 등록'
                  in page.get_by_test_id('add-once-hint').inner_text())
            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(700)
            check('라이브 6: 추가 창 1회성 안내',
                  page.get_by_test_id('add-once-notice').count() == 1)
            page.keyboard.press('Escape')
            page.wait_for_timeout(300)
            check('라이브: 가로 넘침 없음', page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
            page.screenshot(path=str(SHOTS / '07-live-child.png'), full_page=True)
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
