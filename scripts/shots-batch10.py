"""공부 체크 10차 — 도움말용 실제 앱 스크린샷 촬영 + 360/390 화면 점검

    VITE_SUPABASE_URL= VITE_SUPABASE_ANON_KEY= npx vite build --outDir dist-demo
    python3 scripts/shots-batch10.py

· 데모(기기 저장) 빌드를 로컬에서 띄워, 10차 1~5·7번이 반영된 **실제 화면**을 찍습니다.
· public/help/ 에 도움말 페이지가 쓰는 그림을 만들고, scripts/shots-batch10/ 에 사본을 둡니다.
· 라이브 가족 DB 는 건드리지 않습니다(데모는 화면 안 저장만).
"""
from __future__ import annotations

import os
import pathlib
import socket
import subprocess
import time

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = '/workspace/.tools/chrome/chrome-headless-shell-linux64/chrome-headless-shell'
CHROME_LIBS = '/workspace/.tools/chrome/lib'
NODE_BIN = '/workspace/.tools/node/bin'
PORT = 4196
BASE = f'http://127.0.0.1:{PORT}/study-check-app/'
HELP = ROOT / 'public' / 'help'
SHOTS = ROOT / 'scripts' / 'shots-batch10'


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


def main() -> None:
    HELP.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    server = start_server()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=CHROME, args=['--no-sandbox'],
                env={**os.environ, 'LD_LIBRARY_PATH': CHROME_LIBS},
            )

            def save(target: pathlib.Path, shot) -> None:
                shot(target)

            def new_page(width: int = 390):
                context = browser.new_context(
                    viewport={'width': width, 'height': 900}, device_scale_factor=2,
                    timezone_id='Asia/Seoul', locale='ko-KR', is_mobile=True, has_touch=True,
                )
                page = context.new_page()
                page.goto(f'{BASE}index.html')
                page.wait_for_timeout(1600)
                return context, page

            def enter_pin(page, pin: str, wait: int = 700) -> None:
                for key in pin:
                    page.get_by_test_id(f'pin-key-{key}').click()
                    page.wait_for_timeout(90)
                page.wait_for_timeout(wait)

            def as_parent(page) -> None:
                page.get_by_test_id('pick-mem_dad').click()
                page.wait_for_timeout(600)
                enter_pin(page, '1234')
                enter_pin(page, '1234', wait=1400)

            def shot_element(page, testid: str, name: str, pad: int = 0):
                box = page.get_by_test_id(testid).bounding_box()
                if box is None:
                    page.screenshot(path=str(SHOTS / f'{name}.png'))
                    return
                page.screenshot(
                    path=str(HELP / f'{name}.png'),
                    clip={
                        'x': max(box['x'] - pad, 0), 'y': max(box['y'] - pad, 0),
                        'width': min(box['width'] + pad * 2, page.viewport_size['width']),
                        'height': box['height'] + pad * 2,
                    },
                )
                (SHOTS / f'{name}.png').write_bytes((HELP / f'{name}.png').read_bytes())

            def shot_board(page, testid: str, name: str):
                """카드 그림 — 화면 위쪽으로 올려 고정 하단 버튼에 가리지 않게 찍습니다."""
                el = page.get_by_test_id(testid)
                handle = el.element_handle()
                page.evaluate("(node) => node.scrollIntoView({block: 'start'})", handle)
                page.wait_for_timeout(400)
                box = el.bounding_box()
                clip = {
                    'x': max(box['x'] - 8, 0), 'y': max(box['y'] - 8, 0),
                    'width': min(box['width'] + 16, page.viewport_size['width']),
                    'height': min(box['height'] + 16, page.viewport_size['height'] - box['y'] + 8),
                }
                page.screenshot(path=str(HELP / f'{name}.png'), clip=clip)
                (SHOTS / f'{name}.png').write_bytes((HELP / f'{name}.png').read_bytes())

            def shot_cards(page, testid: str, name: str, height: int = 430):
                """그 카드 안의 첫 공부 카드를 화면 가운데로 올려, 위아래 여백을 살짝 두고 찍습니다."""
                board = page.get_by_test_id(testid)
                card = board.locator('[data-testid="task-card"]').first
                handle = card.element_handle()
                page.evaluate("(node) => node.scrollIntoView({block: 'center'})", handle)
                page.wait_for_timeout(400)
                box = card.bounding_box()
                width = min(page.viewport_size['width'] - 16, 374)
                clip = {
                    'x': 8, 'y': max(box['y'] - 84, 0), 'width': width, 'height': height,
                }
                page.screenshot(path=str(HELP / f'{name}.png'), clip=clip)
                (SHOTS / f'{name}.png').write_bytes((HELP / f'{name}.png').read_bytes())

            def shot_viewport(page, name: str):
                page.screenshot(path=str(HELP / f'{name}.png'))
                (SHOTS / f'{name}.png').write_bytes((HELP / f'{name}.png').read_bytes())

            # ------------------------------------------------ 아이 화면
            context, page = new_page(390)
            shot_viewport(page, 'child-1-profile')

            page.get_by_test_id('pick-mem_child1').click()
            page.wait_for_timeout(1600)
            page.screenshot(path=str(SHOTS / 'child-main-390.png'), full_page=True)

            # 오늘 공부 추가 → 하루만 추가 / 기본 목록 편집
            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(700)
            shot_element(page, 'add-mode-tabs', '../shots-batch10/_noop') if False else None
            shot_element(page, 'add-mode-once', 'child-2-add-once', pad=0) if False else None
            page.screenshot(path=str(SHOTS / 'add-once-dialog-390.png'))
            # 시트 전체(입력창 포함)를 담기 위해 시트 상단부터 높이를 조금 크게
            sheet = page.locator('[role="dialog"]').first
            box = sheet.bounding_box()
            page.screenshot(
                path=str(HELP / 'child-2-add-once.png'),
                clip={'x': max(box['x'] - 12, 0), 'y': max(box['y'] - 6, 0),
                      'width': min(box['width'] + 24, 390), 'height': min(box['height'] + 12, 900)},
            )
            (SHOTS / 'child-2-add-once.png').write_bytes((HELP / 'child-2-add-once.png').read_bytes())

            page.get_by_test_id('add-mode-routine').click()
            page.wait_for_timeout(600)
            page.screenshot(path=str(SHOTS / 'add-routine-dialog-390.png'))
            sheet = page.locator('[role="dialog"]').first
            box = sheet.bounding_box()
            page.screenshot(
                path=str(HELP / 'child-2-routine.png'),
                clip={'x': max(box['x'] - 12, 0), 'y': max(box['y'] - 6, 0),
                      'width': min(box['width'] + 24, 390), 'height': min(box['height'] + 12, 900)},
            )
            (SHOTS / 'child-2-routine.png').write_bytes((HELP / 'child-2-routine.png').read_bytes())
            page.get_by_test_id('routine-close').click()
            page.wait_for_timeout(500)

            # 체크 카드 · 달력
            shot_element(page, 'calendar-card', 'child-3-calendar-week', pad=8)
            page.get_by_test_id('calendar-view-month').click()
            page.wait_for_timeout(600)
            page.screenshot(path=str(SHOTS / 'child-month-390.png'), full_page=True)
            shot_element(page, 'calendar-card', 'child-3-calendar-month', pad=8)
            page.get_by_test_id('calendar-view-week').click()
            page.wait_for_timeout(500)

            weekday_iso = page.evaluate("""() => {
              const now = new Date(new Date().toLocaleString('en-US', { timeZone: 'Asia/Seoul' }));
              const offset = (now.getDay() + 6) % 7;          // 월요일 = 0
              const monday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - offset);
              const friday = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + 4);
              const iso = `${friday.getFullYear()}-${String(friday.getMonth() + 1).padStart(2, '0')}-${String(friday.getDate()).padStart(2, '0')}`;
              return iso;
            }""")
            page.get_by_test_id(f'week-day-{weekday_iso}').click()
            page.wait_for_timeout(600)
            shot_cards(page, 'board-mem_child1', 'child-3-check')
            page.get_by_test_id('calendar-today').click()
            page.wait_for_timeout(400)

            # 상점 · 보관함
            page.get_by_test_id('open-shop').click()
            page.wait_for_timeout(1000)
            shot_viewport(page, 'child-4-shop')
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('open-inventory').click()
            page.wait_for_timeout(900)
            shot_viewport(page, 'child-4-inventory')
            page.get_by_test_id('inventory-close').click()
            page.wait_for_timeout(500)

            # 도움말(아이용)
            page.get_by_test_id('open-help').click()
            page.wait_for_timeout(1200)
            page.screenshot(path=str(SHOTS / 'help-child-390.png'), full_page=True)
            page.get_by_test_id('help-close').click()
            page.wait_for_timeout(400)
            context.close()

            # ------------------------------------------------ 관리자 화면
            context, page = new_page(390)
            as_parent(page)
            page.screenshot(path=str(SHOTS / 'parent-main-390.png'), full_page=True)
            shot_viewport(page, 'parent-1-main')

            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(700)
            page.screenshot(path=str(SHOTS / 'parent-add-390.png'))
            sheet = page.locator('[role="dialog"]').first
            box = sheet.bounding_box()
            page.screenshot(
                path=str(HELP / 'parent-2-add.png'),
                clip={'x': max(box['x'] - 12, 0), 'y': max(box['y'] - 6, 0),
                      'width': min(box['width'] + 24, 390), 'height': min(box['height'] + 12, 900)},
            )
            (SHOTS / 'parent-2-add.png').write_bytes((HELP / 'parent-2-add.png').read_bytes())
            page.get_by_test_id('add-mode-routine').click()
            page.wait_for_timeout(600)
            page.screenshot(path=str(SHOTS / 'parent-add-routine-390.png'))
            page.keyboard.press('Escape')
            page.wait_for_timeout(500)

            # 부모 확인 승인 카드
            # 어제(토요일)에는 아이가 올린 `확인 대기` 항목이 있어 승인 화면을 찍기 좋습니다.
            yesterday_iso = page.evaluate("""() => {
              const now = new Date(new Date().toLocaleString('en-US', { timeZone: 'Asia/Seoul' }));
              const y = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
              return `${y.getFullYear()}-${String(y.getMonth() + 1).padStart(2, '0')}-${String(y.getDate()).padStart(2, '0')}`;
            }""")
            page.get_by_test_id(f'week-day-{yesterday_iso}').click()
            page.wait_for_timeout(600)
            shot_cards(page, 'board-mem_child1', 'parent-2-approve')
            page.get_by_test_id('calendar-today').click()
            page.wait_for_timeout(400)

            # 옵션 — 공부 목록
            page.get_by_test_id('open-options').click()
            page.wait_for_timeout(800)
            shot_viewport(page, 'parent-3-options-routine')
            page.screenshot(path=str(SHOTS / 'options-routine-390.png'), full_page=True)
            # 옵션 — 버스트 배수
            page.get_by_test_id('option-tab-events').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('burst-percent-notice').scroll_into_view_if_needed()
            page.wait_for_timeout(400)
            page.screenshot(path=str(SHOTS / 'options-events-390.png'), full_page=True)
            box = page.get_by_test_id('burst-percent-notice').bounding_box()
            page.screenshot(
                path=str(HELP / 'parent-6-burst.png'),
                clip={'x': 8, 'y': max(box['y'] - 170, 0), 'width': 374, 'height': 250},
            )
            (SHOTS / 'parent-6-burst.png').write_bytes((HELP / 'parent-6-burst.png').read_bytes())
            # 옵션 — 설정·백업
            page.get_by_test_id('option-tab-system').click()
            page.wait_for_timeout(600)
            page.screenshot(path=str(SHOTS / 'options-system-390.png'), full_page=True)
            page.get_by_test_id('backup-section').scroll_into_view_if_needed()
            page.wait_for_timeout(400)
            shot_element(page, 'backup-section', 'parent-6-backup', pad=8)
            page.get_by_test_id('options-close').click()
            page.wait_for_timeout(500)

            # 타이머
            page.get_by_test_id('open-timer').click()
            page.wait_for_timeout(800)
            shot_viewport(page, 'parent-4-timer')
            page.get_by_test_id('timer-close').click()
            page.wait_for_timeout(500)

            # 상점 관리
            page.get_by_test_id('board-shop-mem_child1').click()
            page.wait_for_timeout(900)
            page.get_by_test_id('shop-tab-manage').click()
            page.wait_for_timeout(500)
            shot_viewport(page, 'parent-5-shop')
            page.get_by_test_id('shop-close').click()
            page.wait_for_timeout(500)

            # 도움말(관리자용)
            page.get_by_test_id('open-help').click()
            page.wait_for_timeout(1200)
            page.screenshot(path=str(SHOTS / 'help-parent-390.png'), full_page=True)
            page.get_by_test_id('help-close').click()
            page.wait_for_timeout(400)
            context.close()

            # ------------------------------------------------ 360px 점검용
            context, page = new_page(360)
            as_parent(page)
            page.screenshot(path=str(SHOTS / 'parent-main-360.png'))
            page.get_by_test_id('open-profile').click()
            page.wait_for_timeout(600)
            page.get_by_test_id('profile-row-mem_child1').click()
            page.wait_for_timeout(1400)
            page.screenshot(path=str(SHOTS / 'child-main-360.png'))
            page.get_by_test_id('open-add').click()
            page.wait_for_timeout(600)
            page.screenshot(path=str(SHOTS / 'child-add-360.png'))
            page.get_by_test_id('add-mode-routine').click()
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOTS / 'child-add-routine-360.png'))
            page.keyboard.press('Escape')
            page.wait_for_timeout(400)
            page.get_by_test_id('calendar-view-month').click()
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOTS / 'child-month-360.png'))
            context.close()

            browser.close()
    finally:
        server.terminate()

    print('스크린샷 완료:', len(list(HELP.glob('*.png'))), '장 →', HELP)


if __name__ == '__main__':
    main()
