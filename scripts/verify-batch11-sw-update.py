"""11차 4번 — 새 배포(sw 캐시 이름 변경) 때 앱이 스스로 새로고침되는지 확인 (수동·통합 검증 보조)

    VITE_SUPABASE_URL= VITE_SUPABASE_ANON_KEY= npx vite build --outDir dist-demo
    python3 scripts/verify-batch11-sw-update.py

`dist-demo` 를 127.0.0.1 로 서빙하고, sw.js 를 새 판(v22)으로 바꾼 뒤
페이지가 **한 번 더 스스로 새로고침**되는지(doc-loads 3)와
그 직후에는 **무한 새로고침하지 않는지**(sessionStorage 30초 가드)를 확인합니다.
끝나면 sw.js 는 원래 내용으로 되돌립니다.
"""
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
PORT = 4210
BASE = f'http://127.0.0.1:{PORT}/study-check-app/'


def wait_port(port, timeout=40.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket() as sock:
            sock.settimeout(0.5)
            if sock.connect_ex(('127.0.0.1', port)) == 0:
                return True
        time.sleep(0.3)
    return False


env = os.environ.copy()
env['PATH'] = NODE_BIN + os.pathsep + env.get('PATH', '')
server = subprocess.Popen(
    ['npx', 'vite', 'preview', '--outDir', 'dist-demo', '--port', str(PORT), '--strictPort'],
    cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
)
if not wait_port(PORT):
    server.terminate()
    raise SystemExit('서버가 뜨지 않았습니다.')

sw_path = ROOT / 'dist-demo' / 'sw.js'
original = sw_path.read_text()
failures = 0


def check(name, cond, extra=''):
    global failures
    print(f"{'PASS' if cond else 'FAIL'}  {name}{(' — ' + extra) if extra else ''}")
    if not cond:
        failures += 1


try:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=CHROME, args=['--no-sandbox'],
            env={**os.environ, 'LD_LIBRARY_PATH': CHROME_LIBS},
        )
        context = browser.new_context(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul', locale='ko-KR')
        # 문서가 새로 열릴 때마다 세션 카운터를 올려 '진짜 새로고침' 횟수를 셉니다.
        context.add_init_script(
            "sessionStorage.setItem('doc-loads', String(Number(sessionStorage.getItem('doc-loads') || 0) + 1))"
        )
        page = context.new_page()
        page.goto(f'{BASE}index.html')
        page.wait_for_timeout(2500)

        controlled = page.evaluate(
            "navigator.serviceWorker.controller ? navigator.serviceWorker.controller.scriptURL : ''"
        )
        check('서비스워커가 첫 방문에 등록·제어', 'sw.js' in controlled, controlled or '없음')

        # 새 배포 흉내 — sw.js 내용(=캐시 이름)이 바뀌면 브라우저는 새 워커로 봅니다.
        sw_path.write_text(original.replace('study-check-shell-v21', 'study-check-shell-v22'))
        page.reload()
        page.wait_for_timeout(6000)

        loads = page.evaluate("Number(sessionStorage.getItem('doc-loads') || 0)")
        check('새 판이 올라오면 앱이 스스로 새로고침', loads >= 3, f'doc-loads={loads}')
        guard = page.evaluate("sessionStorage.getItem('study-check.sw-reload-at.v1')")
        check('무한 새로고침 가드(sessionStorage) 기록', bool(guard), str(guard))
        check('새로고침 때 앱 버전 기록',
              page.evaluate("sessionStorage.getItem('study-check.sw-reload-version.v1')") == '0.91')

        before = page.evaluate("Number(sessionStorage.getItem('doc-loads') || 0)")
        page.reload()
        page.wait_for_timeout(9000)
        after = page.evaluate("Number(sessionStorage.getItem('doc-loads') || 0)")
        check('방금 새로고침했으면 또 새로고침하지 않음(무한 루프 방지)', after - before <= 1,
              f'{before} → {after}')
        browser.close()
finally:
    server.terminate()
    sw_path.write_text(original)

print(f"\n{'실패 ' + str(failures) if failures else '모두 통과'}")
raise SystemExit(1 if failures else 0)
