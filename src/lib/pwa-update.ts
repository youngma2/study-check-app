import { APP_VERSION } from './version';

/**
 * 🚀 새 버전 배포 시 모든 폰을 자동으로 최신화 (11차 4번)
 *
 * 문제: 아이·부모 폰이 **옛 서비스워커 캐시**에 머물면, 그 폰만 예전 화면·예전 DB 저장 방식으로
 *       동작해 가족끼리 저장 결과가 어긋납니다.
 * 해결:
 *   1. 앱을 열 때마다 서비스워커에게 "새 판 있나?" 하고 물어봅니다(`registration.update()`).
 *   2. 새 서비스워커가 **활성화(activated)** 되거나 컨트롤러가 바뀌면 **곧바로 새로고침**합니다.
 *   3. 무한 새로고침을 막으려고 sessionStorage 에 마지막 새로고침 시각을 남기고,
 *      몇 초 안에 또 바뀌어도 다시 새로고침하지 않습니다(가드).
 *
 * 서비스워커(`public/sw.js`)는 install 에서 skipWaiting, activate 에서 clients.claim 을 하므로
 * 새 워커가 곧바로 이 페이지를 넘겨받고, 그때 `controllerchange` 가 와서 새로고침됩니다.
 */

/** 마지막 자동 새로고침 시각 — 이 시간 안에 또 새 버전이 감지되면 새로고침하지 않습니다. */
const RELOAD_AT_KEY = 'study-check.sw-reload-at.v1';
/** 마지막으로 새로고침한 뒤 실제로 떠 있던 앱 버전 (진단·검증용) */
const RELOAD_VERSION_KEY = 'study-check.sw-reload-version.v1';
const RELOAD_MIN_GAP_MS = 30000;

export function setupAutoUpdate(): void {
  if (typeof window === 'undefined' || typeof navigator === 'undefined') return;
  if (!('serviceWorker' in navigator)) return;

  let reloading = false;

  const reloadOnce = (why: string) => {
    if (reloading) return;
    try {
      const last = Number(window.sessionStorage.getItem(RELOAD_AT_KEY) ?? '0');
      if (Number.isFinite(last) && last > 0 && Date.now() - last < RELOAD_MIN_GAP_MS) {
        // 방금 새로고침했는데 또 바뀐 경우 — 무한 새로고침을 막습니다.
        return;
      }
      window.sessionStorage.setItem(RELOAD_AT_KEY, String(Date.now()));
      window.sessionStorage.setItem(RELOAD_VERSION_KEY, APP_VERSION);
    } catch {
      /* 저장을 못 하는 환경(사생활 보호 모드 등)에서는 아래에서 한 번만 새로고침합니다. */
    }
    reloading = true;
    console.info(`[study-check] 새 버전을 감지해 새로고침합니다 (${why})`);
    window.location.reload();
  };

  // 이미 활성화된 워커가 다른 워커로 바뀌면 → 새 버전이 넘겨받은 것
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (navigator.serviceWorker.controller) reloadOnce('controllerchange');
  });

  const watched = new WeakSet<ServiceWorkerRegistration>();

  const watch = (registration: ServiceWorkerRegistration) => {
    if (watched.has(registration)) return;
    watched.add(registration);

    registration.addEventListener('updatefound', () => {
      const worker = registration.installing;
      if (!worker) return;
      // 새 워커는 기다리지 말고 바로 넘겨받으라고 알려 줍니다(sw.js 도 install 에서 skipWaiting).
      try {
        worker.postMessage({ type: 'study-check-skip-waiting' });
      } catch {
        /* 메시지를 못 보내도 sw.js 가 스스로 skipWaiting 합니다. */
      }
      // 새로고침은 아래 controllerchange 한 곳에서만 합니다(두 번 새로고침되는 일이 없게).
    });

    const check = () => {
      void registration.update().catch(() => {
        /* 오프라인·느린 연결 — 다음에 앱을 열 때 다시 확인합니다. */
      });
    };

    check();
    // 앱을 다시 열 때(홈 화면에서 복귀)도 한 번 더 확인합니다.
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') check();
    });
  };

  void navigator.serviceWorker
    .getRegistration()
    .then((registration) => {
      if (registration) watch(registration);
    })
    .catch(() => {
      /* 등록 정보를 못 읽어도 ready 로 이어갑니다. */
    });

  void navigator.serviceWorker.ready
    .then((registration) => watch(registration))
    .catch(() => {
      /* 서비스 워커가 없는 브라우저 */
    });
}
