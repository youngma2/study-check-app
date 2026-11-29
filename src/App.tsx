import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AdSlot } from './components/AdSlot';
import { AppHeader } from './components/AppHeader';
import { AddTaskSheet } from './components/AddTaskSheet';
import { ChildBoard } from './components/ChildBoard';
import { CopySheet } from './components/CopySheet';
import { DayOverview } from './components/DayOverview';
import { FamilyNotesBoard } from './components/FamilyNotesBoard';
import { ParentDashboard, ParentWeekSummary } from './components/ParentDashboard';
import { ParentPinGate } from './components/ParentPinGate';
import { ChildPinGate } from './components/ChildPinGate';
import { ProfilePicker } from './components/ProfilePicker';
import { OptionsPage } from './components/OptionsPage';
import { ShopPage } from './components/ShopPage';
import { TimerPanel } from './components/TimerPanel';
import { ProfileSheet } from './components/ProfileSheet';
import { InventoryPage } from './components/InventoryPage';
import { ChildProfileSheet } from './components/ChildProfileSheet';
import { TierFooter } from './components/TierFooter';
import { HelpPage } from './components/HelpPage';
import { CalendarCard, type DayProgress } from './components/CalendarCard';
import { LockIcon, PlusIcon, XIcon } from './components/icons';
import { closeTopOverlay, useOverlayBack } from './lib/back-guard';
import { streakBonusXp } from './lib/app-settings';
import { playNoteChime } from './lib/chime';
import { vibrateNoteAlert } from './lib/haptics';
import {
  addDays,
  formatTimeKo,
  fromISODate,
  isFutureDate,
  koreaTodayISO,
  startOfWeek,
  toISODate,
  todayISO,
  weekDates,
} from './lib/date';
import { deepLinkDate } from './lib/deeplink';
import { JJOKKO_EMOJI, formatNoteTime, noteAuthorName, noteBody, noteDate } from './lib/notes';
import { summarize } from './lib/store';
import { pointsFor } from './lib/shop';
import { formatXp, xpChangeForStatus } from './lib/season';
import { useStudy, type ActionResult } from './lib/study-context';
import { useTimer } from './lib/timer-context';
import { streakThrough } from './lib/report';
import { APP_VERSION_LABEL } from './lib/version';
import type { NewTaskInput, Task } from './lib/types';

/**
 * 📞 통화 1·2 (쪼꼬가 거는 확인 전화) 항목.
 * 아이 화면은 공부에만 집중할 수 있게 이 항목을 빼고 보여 주고,
 * 부모 화면에서는 하교·통화 시간과 완료 체크를 그대로 봅니다.
 */
function isCallTask(task: Task): boolean {
  return task.title.includes('📞 통화') || task.id.includes('_call1') || task.id.includes('_call2');
}

/** 🚪 프로필 선택을 이번 방문에서 이미 했는지 — 앱을 새로 열면 다시 프로필부터 고릅니다. */
const PROFILE_PICK_KEY = 'study-check.profile-picked.v1';
/** 이번 방문에서 고른 프로필(아이 프로필이 지워졌는지 확인용 — 7차 1번) */
const PROFILE_PICKED_MEMBER_KEY = 'study-check.profile-picked-member.v1';

function readPickedThisSession(): boolean {
  if (typeof window === 'undefined') return false;
  try {
    return window.sessionStorage.getItem(PROFILE_PICK_KEY) === '1';
  } catch {
    return false;
  }
}

function markPickedThisSession(): void {
  if (typeof window === 'undefined') return;
  try {
    window.sessionStorage.setItem(PROFILE_PICK_KEY, '1');
  } catch {
    /* 저장을 못해도 이번 화면은 그대로 진행합니다. */
  }
}

function readPickedMember(): { id: string; role: string } | null {
  if (typeof window === 'undefined') return null;
  try {
    const raw = window.sessionStorage.getItem(PROFILE_PICKED_MEMBER_KEY);
    if (!raw) return null;
    const value = JSON.parse(raw) as { id?: unknown; role?: unknown };
    if (typeof value.id !== 'string' || (value.role !== 'parent' && value.role !== 'child')) return null;
    return { id: value.id, role: value.role };
  } catch {
    return null;
  }
}

function markPickedMember(member: { id: string; role: string } | null): void {
  if (typeof window === 'undefined') return;
  try {
    if (member) window.sessionStorage.setItem(PROFILE_PICKED_MEMBER_KEY, JSON.stringify(member));
    else window.sessionStorage.removeItem(PROFILE_PICKED_MEMBER_KEY);
  } catch {
    /* 저장을 못해도 이번 화면은 그대로 진행합니다. */
  }
}

/** 📱 뒤로가기로 앱을 닫으려 할 때 뜨는 확인 — 메인 화면과 부모 PIN 화면 양쪽에서 씁니다. */
function ExitConfirmDialog({ onCancel, onConfirm }: { onCancel: () => void; onConfirm: () => void }) {
  return (
    <div
      data-testid="exit-modal"
      role="dialog"
      aria-modal="true"
      aria-label="앱을 종료하시겠습니까?"
      className="fixed inset-0 z-[80] flex items-center justify-center bg-slate-900/60 px-6 backdrop-blur-sm"
    >
      <div className="animate-gift-in w-full max-w-[300px] rounded-[26px] bg-white p-5 text-center shadow-2xl">
        <p className="text-[30px] leading-none" aria-hidden>
          📚
        </p>
        <h2 className="mt-2 text-[15.5px] font-extrabold tracking-tight text-slate-900">앱을 종료하시겠습니까?</h2>
        <p className="mt-1 text-[10.5px] font-semibold leading-relaxed text-slate-500">
          공부 기록은 그대로 저장돼 있어요.
        </p>
        <div className="mt-4 flex gap-2">
          <button
            type="button"
            data-testid="exit-cancel"
            onClick={onCancel}
            className="flex-1 rounded-2xl bg-slate-100 py-2.5 text-[12px] font-extrabold text-slate-600 transition active:scale-[0.98]"
          >
            취소
          </button>
          <button
            type="button"
            data-testid="exit-confirm-ok"
            onClick={onConfirm}
            className="flex-1 rounded-2xl bg-slate-900 py-2.5 text-[12px] font-extrabold text-white transition active:scale-[0.98]"
          >
            종료
          </button>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const study = useStudy();
  const {
    currentMember,
    children,
    parents,
    isParent,
    parentUnlocked,
    parentPinSetupRequired,
    unlockParent,
    setParentPin,
    lockParent,
    copyTasks,
    renameMember,
    tasksFor,
    addTask,
    editTask,
    setStatus,
    removeTask,
    resetDemo,
    notes,
    notesState,
    unseenNotes,
    markNotesSeen,
    addNote,
    deleteNote,
    enablePush,
  } = study;

  // 알림을 눌러 열었으면 그 한마디가 붙은 날짜로 바로 시작합니다.
  const [weekStart, setWeekStart] = useState<Date>(() =>
    startOfWeek(fromISODate(deepLinkDate() ?? todayISO())),
  );
  const [selectedDate, setSelectedDate] = useState<string>(() => deepLinkDate() ?? todayISO());
  const [profileOpen, setProfileOpen] = useState(false);
  const [formOpen, setFormOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<Task | null>(null);
  const [formMemberId, setFormMemberId] = useState<string>(currentMember.id);
  const [copySources, setCopySources] = useState<Task[] | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  /** 아이 화면에서 부모 관리로 돌아갈 때: PIN 화면을 반드시 거치고, 취소하면 이 아이 화면으로 돌아옵니다. */
  const [parentGateForced, setParentGateForced] = useState(false);
  const [parentGateReturnTo, setParentGateReturnTo] = useState<string | null>(null);
  /** 어느 부모 화면을 열려는지 (아빠·엄마 행을 누른 경우) */
  const [parentGateTarget, setParentGateTarget] = useState<string | null>(null);
  /** 📊 부모 전용 상세 대시보드 */
  const [dashboardOpen, setDashboardOpen] = useState(false);
  /** ⚙️ 부모 전용 옵션(기본 공부 목록·버스트 타임·연속 보너스) */
  const [optionsOpen, setOptionsOpen] = useState(false);
  /** 🛒 포인트 상점 — 어느 아이 보관함을 먼저 볼지(6차 2번: 아이 목록 구분선 버튼에서 열 때) */
  const [shopOpen, setShopOpen] = useState(false);
  const [shopForMemberId, setShopForMemberId] = useState<string | null>(null);
  /** 🎒 인벤토리(보관함) */
  const [inventoryOpen, setInventoryOpen] = useState(false);
  const [inventoryForMemberId, setInventoryForMemberId] = useState<string | null>(null);
  /** 🏷 아이 전용 프로필 창 (4차 2·5번) — 열려 있으면 그 아이 id */
  const [childProfileId, setChildProfileId] = useState<string | null>(null);
  /** ⏱ 부모 전용 시간 타이머 */
  const [timerOpen, setTimerOpen] = useState(false);
  /** ❓ 도움말 (사용법) — 역할별로 다른 설명서 (10차 6번) */
  const [helpOpen, setHelpOpen] = useState(false);
  /** 📱 뒤로가기로 앱을 닫으려 할 때 띄우는 확인 */
  const [exitOpen, setExitOpen] = useState(false);
  const timer = useTimer();
  /** 브라우저 알림 권한 ('unsupported' = 이 브라우저에 알림 기능 없음) */
  const [notifyPermission, setNotifyPermission] = useState<'granted' | 'denied' | 'default' | 'unsupported'>(
    () => (typeof window !== 'undefined' && 'Notification' in window ? Notification.permission : 'unsupported'),
  );

  const notify = useCallback((message: string) => setToast(message), []);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 2600);
    return () => window.clearTimeout(timer);
  }, [toast]);

  /* ---------------------------------------------------------------- */
  /* 🚪 프로필 선택 (앱을 열면 PIN 보다 먼저) — 3번 · 12번                  */
  /* ---------------------------------------------------------------- */

  /** 이번 방문에서 프로필을 이미 골랐는지 — 아니면 프로필 선택 화면부터 */
  const [profilePicked, setProfilePicked] = useState<boolean>(() => readPickedThisSession());
  /** 이번 방문에서 고른 프로필 — 다른 폰에서 그 아이 계정이 지워졌는지 확인합니다. */
  const [pickedMember, setPickedMember] = useState<{ id: string; role: string } | null>(() => readPickedMember());
  /** 프로필 선택 화면에서 부모 프로필을 눌렀을 때 (PIN 화면) */
  const [pickerParentId, setPickerParentId] = useState<string | null>(null);
  /** 프로필 선택 화면에서 아이 PIN 화면을 띄울 아이 */
  const [pickerChildId, setPickerChildId] = useState<string | null>(null);
  /** 11차 5번 — 아이 PIN 화면의 `부모 PIN으로 열기` 를 눌렀을 때 (관리자 PIN 화면) */
  const [pickerAdminForChildId, setPickerAdminForChildId] = useState<string | null>(null);

  /** 그 프로필로 들어갑니다(이번 방문 기억). */
  const enterAs = useCallback(
    (memberId: string) => {
      const member = study.members.find((item) => item.id === memberId);
      const picked = member ? { id: member.id, role: member.role } : null;
      setPickedMember(picked);
      markPickedMember(picked);
      study.setCurrentMember(memberId);
      markPickedThisSession();
      setProfilePicked(true);
      setPickerParentId(null);
      setPickerChildId(null);
      setPickerAdminForChildId(null);
    },
    [study],
  );

  /**
   * 🗑 골라 둔 **아이** 프로필이 다른 폰에서 지워졌으면(7차 1번) —
   * 부모 화면으로 조용히 넘어가지 않고 다시 프로필 선택 화면부터 보여 줍니다.
   * (아이 폰에서 관리자 화면이 PIN 없이 열리지 않게)
   */
  const pickedChildGone =
    profilePicked &&
    pickedMember?.role === 'child' &&
    !study.members.some((member) => member.id === pickedMember.id);

  /** 프로필 카드를 눌렀을 때 — 부모·PIN 이 걸린 아이는 PIN 화면을 거집니다. */
  const handlePickProfile = (memberId: string) => {
    const member = study.members.find((item) => item.id === memberId);
    if (!member) return;
    if (member.role === 'parent') {
      setPickerParentId(memberId);
      return;
    }
    if (study.hasProfilePin(memberId)) {
      setPickerChildId(memberId);
      return;
    }
    enterAs(memberId);
  };

  /** + 새 프로필 만들기 — 부모 PIN 을 확인한 뒤 가족 설정 JSON 에 저장합니다. */
  const handleCreateProfile = async (input: {
    name: string;
    emoji: string;
    role: 'child' | 'parent';
    pin: string;
    parentPin: string;
  }): Promise<{ ok: boolean; error?: string }> => {
    const parent = study.parents[0] ?? study.members.find((member) => member.role === 'parent');
    if (!parent) return { ok: false, error: '부모 프로필이 없어 새 프로필을 만들 수 없어요.' };

    if (!study.parentPinSetupRequired) {
      if (!/^\d{4}$/.test(input.parentPin)) {
        return { ok: false, error: '부모 PIN 4자리를 넣어 주세요.' };
      }
      const unlocked = await study.unlockParent(input.parentPin);
      if (!unlocked.ok) return { ok: false, error: unlocked.error ?? '부모 PIN이 맞지 않아요.' };
    } else if (input.parentPin) {
      // 이 기기에 아직 부모 PIN 이 없으면, 여기서 정해 둘 수 있습니다.
      if (!/^\d{4}$/.test(input.parentPin)) return { ok: false, error: '부모 PIN은 4자리 숫자에요.' };
      const setup = await study.setParentPin(input.parentPin);
      if (!setup.ok) return { ok: false, error: setup.error };
    }

    const result = await study.createProfile(
      {
        name: input.name,
        emoji: input.emoji,
        role: input.role,
        pin: input.pin || undefined,
      },
      parent.id,
    );
    if (result.ok && result.memberId) enterAs(result.memberId);
    return result.ok ? { ok: true } : { ok: false, error: result.error };
  };

  /* ---------------------------------------------------------------- */
  /* 📱 안드로이드 뒤로가기 — 창을 먼저 닫고, 메인 화면이면 종료 확인       */
  /* ---------------------------------------------------------------- */

  const exitOpenRef = useRef(false);
  exitOpenRef.current = exitOpen;
  const popHandlerRef = useRef<(() => void) | null>(null);
  /** 우리가 쌓아 둔 히스토리 가드 기록 수 — [종료] 때 한 번에 되돌리는 데 씁니다. */
  const guardDepthRef = useRef(0);

  useEffect(() => {
    if (typeof window === 'undefined') return;

    /** 뒤로가기가 앱을 닫지 않고 우리가 잡을 수 있도록 기록을 하나 쌓아 둔다. */
    const pushGuard = () => {
      try {
        window.history.pushState({ studyGuard: (guardDepthRef.current += 1) }, '');
      } catch {
        /* 히스토리를 못 쓰는 환경(샌드박스·file://)에서는 그냥 두기 */
      }
    };

    pushGuard();

    const onPop = () => {
      // 뒤로가기 한 번에 가드 기록 하나가 빠집니다.
      guardDepthRef.current = Math.max(0, guardDepthRef.current - 1);
      // 1) 열려 있는 탭·모달이 있으면 그것만 먼저 닫는다.
      if (closeTopOverlay()) {
        pushGuard();
        return;
      }
      // 2) 종료 확인이 떠 있으면 다시 누를 때는 확인을 닫는다(취소).
      if (exitOpenRef.current) {
        setExitOpen(false);
        pushGuard();
        return;
      }
      // 3) 메인 화면 — 「앱을 종료하시겠습니까?」
      setExitOpen(true);
      pushGuard();
    };

    popHandlerRef.current = onPop;
    window.addEventListener('popstate', onPop);
    return () => {
      window.removeEventListener('popstate', onPop);
      popHandlerRef.current = null;
    };
  }, []);

  /**
   * [종료] — ① 팝업을 닫고 뒤로가기 가로채기를 **동기로** 해제한 뒤,
   *        ② 설치형 앱이면 창을 닫아 보고,
   *        ③ 가드로 쌓아 둔 기록 **+1칸**을 go() 한 번으로 나갑니다(depth 0 이면 back()).
   *
   * 5차 1번 — 예전엔 `setTimeout(140ms)` 안에서 history 를 건드렸는데, 안드로이드 크롬·PWA 는
   * 클릭 제스처(user activation)가 끊긴 타이머 안의 history 이동을 막아서 "[종료]를 눌러도 팝업만 닫히고
   * 앱은 그대로"가 됐습니다. 지금은 클릭 핸들러 안에서 곧바로 한 번에 나갑니다.
   * 나간 뒤 700ms 가 지나도 화면이 그대로면 브라우저가 막은 것이라 안내만 띄우고,
   * 그때는 뒤로가기를 다시 잡아 둡니다(앱이 뒤로가기 없이 열린 채 남지 않게).
   */
  const confirmExit = () => {
    setExitOpen(false);
    // ① 뒤로가기 가로채기를 먼저(동기로) 해제 — 이 클릭 안에서 바로 이동해야 브라우저가 허용합니다.
    const handler = popHandlerRef.current;
    if (handler) window.removeEventListener('popstate', handler);
    popHandlerRef.current = null;

    // ② 설치형 앱(PWA)이면 창을 실제로 닫아 봅니다.
    try {
      window.close();
    } catch {
      /* 브라우저 탭이면 close 는 막혀 있습니다 — 아래에서 이전 화면으로 나갑니다. */
    }

    // ③ 쌓아 둔 가드 기록 수 + 1칸을 한 번에 나갑니다(타이머 없이 즉시).
    const depth = guardDepthRef.current;
    guardDepthRef.current = 0;
    try {
      if (depth > 0) window.history.go(-(depth + 1));
      else window.history.back();
    } catch {
      /* 기록을 못 다루는 환경 */
    }

    // ④ 700ms 뒤에도 이 화면이 보이면 브라우저가 막은 것 — 안내하고 뒤로가기를 다시 잡아 둡니다.
    window.setTimeout(() => {
      if (document.visibilityState !== 'visible') return;
      setToast('이 창은 브라우저가 닫기를 막았어요 · 홈 버튼으로 앱을 닫아 주세요');
      if (!popHandlerRef.current && handler) {
        popHandlerRef.current = handler;
        window.addEventListener('popstate', handler);
        try {
          window.history.pushState({ studyGuard: (guardDepthRef.current += 1) }, '');
        } catch {
          /* 기록을 못 다루는 환경 */
        }
      }
    }, 700);
  };

  useOverlayBack(profileOpen, () => setProfileOpen(false));
  useOverlayBack(formOpen, () => setFormOpen(false));
  useOverlayBack(copySources !== null, () => setCopySources(null));
  useOverlayBack(dashboardOpen, () => setDashboardOpen(false));
  useOverlayBack(shopOpen, () => setShopOpen(false));
  useOverlayBack(inventoryOpen, () => setInventoryOpen(false));
  useOverlayBack(childProfileId !== null, () => setChildProfileId(null));
  useOverlayBack(helpOpen, () => setHelpOpen(false));
  // 종료 확인 창은 아래 popstate 처리(exitOpenRef)에서 직접 닫습니다.
  // 여기서 또 등록하면 [종료] 를 누를 때 "팝업만 닫히고 못 나가는" 충돌이 생깁니다(5차 1번).

  const latestUnseen = unseenNotes[0] ?? null;
  /** 자동 알림(티어 승급·부재중 전화 등)은 '쪼꼬' 로 보여 줍니다(supabase/notes-jjokko.sql). */
  const latestUnseenAuthorName = latestUnseen ? noteAuthorName(latestUnseen, study.members) : '가족';
  const latestUnseenBody = latestUnseen ? noteBody(latestUnseen) : '';

  /** 알림 배너를 누르면: 그 한마디가 붙은 날짜의 알림판으로 가면서 배너를 닫습니다. */
  const openNoteDay = (noteId: string) => {
    const note = study.notes.find((item) => item.id === noteId);
    markNotesSeen();
    if (!note) return;
    const day = noteDate(note);
    setSelectedDate(day);
    setWeekStart(startOfWeek(fromISODate(day)));
  };

  /**
   * 새 한마디가 올라오면: 알림음 + 브라우저(OS) 알림 + 짧은 진동.
   * 앱을 보고 있어도 알려 줍니다(화면 위 배너와 함께 옵니다).
   * 같은 글에는 한 번만 반응합니다.
   */
  const notifiedNoteRef = useRef<string | null>(null);
  useEffect(() => {
    if (!latestUnseen) return;
    if (notifiedNoteRef.current === latestUnseen.id) return;
    notifiedNoteRef.current = latestUnseen.id;
    playNoteChime();

    if (notifyPermission === 'granted') {
      const title = '💬 우리 가족 한마디';
      const options: NotificationOptions = {
        body: `${latestUnseenAuthorName}: ${latestUnseenBody}`,
        // 앱을 보고 있을 때 뜨는 알림도 같은 앱 아이콘·상단 바 배지를 씁니다(서비스 워커 알림과 동일).
        icon: `${import.meta.env.BASE_URL}icons/icon-192.png?v=4`,
        badge: `${import.meta.env.BASE_URL}badge-96.png?v=4`,
        tag: `study-note-${latestUnseen.id}`,
      };
      vibrateNoteAlert();

      void (async () => {
        // 안드로이드 크롬은 new Notification() 을 막습니다("Illegal constructor").
        // 서비스 워커 알림(showNotification)을 먼저 쓰고, 워커가 없을 때만 new Notification 으로 넘어갑니다.
        const sw = typeof navigator !== 'undefined' ? navigator.serviceWorker : undefined;
        if (sw) {
          try {
            // ready 는 워커가 활성화될 때까지 기다립니다. 너무 오래 걸리면 아래로 넘어갑니다.
            const registration = await Promise.race([
              sw.ready,
              new Promise<null>((resolve) => window.setTimeout(() => resolve(null), 2500)),
            ]);
            if (registration) {
              await registration.showNotification(title, {
                ...options,
                vibrate: [150, 80, 150],
                renotify: true,
              } as NotificationOptions);
              return;
            }
          } catch {
            /* 워커 알림이 안 되면 아래 new Notification 으로 넘어갑니다. */
          }
        }
        try {
          new Notification(title, options);
        } catch {
          /* 알림이 안 떠도 위쪽 배너로 알려 줍니다. */
        }
      })();
    }

    window.scrollTo({ top: 0, behavior: 'smooth' });
  }, [latestUnseen, latestUnseenAuthorName, latestUnseenBody, notifyPermission]);

  /**
   * '🔔 알림 켜기' — 브라우저 알림 권한을 받고, 이 기기를 백그라운드 알림에 등록합니다.
   * 앱을 완전히 닫아 둬도 새 한마디가 폰 알림으로 오게 됩니다.
   */
  const requestNotifyPermission = async () => {
    if (typeof window === 'undefined' || !('Notification' in window)) return;
    try {
      const result = await enablePush();
      setNotifyPermission(Notification.permission);
      if (result.ok) {
        notify('알림을 켰어요. 앱을 닫아 둬도 새 한마디가 폰 알림으로 와요.');
      } else if (Notification.permission !== 'granted') {
        notify(result.error ?? '알림을 켜지 못했어요.');
      } else {
        notify(result.error ?? '폰 알림은 아직 준비 중이에요.');
      }
    } catch {
      /* 권한 창을 띄울 수 없는 환경 */
    }
  };

  /** 폰 알림을 눌러 앱이 열리면 그 날짜 알림판으로 이동합니다(이미 열려 있을 때). */
  useEffect(() => {
    if (typeof navigator === 'undefined' || !('serviceWorker' in navigator)) return;
    const onMessage = (event: MessageEvent) => {
      const data = event.data as { type?: string; date?: string } | null;
      if (!data || data.type !== 'study-note-open') return;
      const day = data.date && /^\d{4}-\d{2}-\d{2}$/.test(data.date) ? data.date : null;
      if (day) {
        setSelectedDate(day);
        setWeekStart(startOfWeek(fromISODate(day)));
      }
      markNotesSeen();
      window.scrollTo({ top: 0, behavior: 'smooth' });
    };
    navigator.serviceWorker.addEventListener('message', onMessage);
    return () => navigator.serviceWorker.removeEventListener('message', onMessage);
  }, [markNotesSeen]);

  /** 부모는 아이들 전체를, 아이는 자기 것만 봅니다. */
  const visibleMembers = useMemo(
    () => (isParent ? children : children.filter((member) => member.id === currentMember.id)),
    [isParent, children, currentMember.id],
  );

  const showCallTasks = isParent;

  /**
   * 화면에서 보는 항목 — 아이 시점에서는 📞 통화 항목을 빼고 보여 줍니다.
   * (목록·진행률·날짜 요약·복사까지 모두 이 함수를 씁니다)
   */
  const tasksForView = useCallback(
    (memberId: string, dateIso: string) => {
      const list = tasksFor(memberId, dateIso);
      return showCallTasks ? list : list.filter((task) => !isCallTask(task));
    },
    [tasksFor, showCallTasks],
  );

  /**
   * 부모 화면에서는 그 날 부모(아빠·엄마)에게 배정된 할 일도 같이 보여 줍니다.
   * (예: 토요일 아빠의 '독서록 검사') 아이 화면은 그대로 자기 것만 봅니다.
   */
  const parentBoardMembers = useMemo(
    () => (isParent ? parents.filter((member) => tasksForView(member.id, selectedDate).length > 0) : []),
    [isParent, parents, selectedDate, tasksForView],
  );
  const dayBoardMembers = useMemo(
    () => [...visibleMembers, ...parentBoardMembers],
    [visibleMembers, parentBoardMembers],
  );

  /** 주간 진행률은 부모 화면이면 부모 할 일까지 포함해 셈합니다. */
  const progressMembers = useMemo(
    () => (isParent ? [...children, ...parents] : children.filter((member) => member.id === currentMember.id)),
    [isParent, children, parents, currentMember.id],
  );

  const weekDays = useMemo(() => weekDates(weekStart), [weekStart]);
  const weekDatesIso = useMemo(() => weekDays.map((day) => toISODate(day)), [weekDays]);

  /**
   * 📅 그 날짜의 진행률 — 주간·월간 달력이 같은 함수로 칩니다.
   * 달을 넘겨 봐도 그 달 날짜를 그때그때 세고, 한 번 센 날짜는 이 화면 안에서만 기억합니다.
   */
  const progressFor = useMemo(() => {
    const cache: Record<string, DayProgress> = {};
    return (iso: string): DayProgress => {
      if (!cache[iso]) {
        const summary = summarize(progressMembers.flatMap((member) => tasksForView(member.id, iso)));
        cache[iso] = { total: summary.total, verified: summary.verified, pending: summary.pending };
      }
      return cache[iso];
    };
  }, [progressMembers, tasksForView]);

  const dayTasks = useMemo(
    () => dayBoardMembers.flatMap((member) => tasksForView(member.id, selectedDate)),
    [dayBoardMembers, selectedDate, tasksForView],
  );
  const daySummary = useMemo(() => summarize(dayTasks), [dayTasks]);
  /** 날짜 요약을 한 사람씩 나눠 셈합니다 — 부모 화면은 아이마다 카드 한 장씩. */
  const dayMemberStats = useMemo(
    () =>
      dayBoardMembers.map((member) => ({
        member,
        summary: summarize(tasksForView(member.id, selectedDate)),
      })),
    [dayBoardMembers, selectedDate, tasksForView],
  );
  const weekPending = useMemo(
    () => weekDatesIso.reduce((sum, iso) => sum + progressFor(iso).pending, 0),
    [weekDatesIso, progressFor],
  );

  /** 날짜를 고르면 그 날이 든 주로 함께 옮깁니다 — 월간에서 고른 날을 주간으로 돌아가도 이어 보도록. */
  const selectDate = (iso: string) => {
    setSelectedDate(iso);
    setWeekStart(startOfWeek(fromISODate(iso)));
  };

  const shiftWeek = (delta: number) => {
    setWeekStart(addDays(weekStart, delta * 7));
    setSelectedDate(toISODate(addDays(fromISODate(selectedDate), delta * 7)));
  };

  const goToday = () => {
    setWeekStart(startOfWeek(new Date()));
    setSelectedDate(todayISO());
  };

  const openAdd = (memberId: string) => {
    setEditingTask(null);
    setFormMemberId(memberId);
    setFormOpen(true);
  };

  const openEdit = (task: Task) => {
    setEditingTask(task);
    setFormMemberId(task.member_id);
    setFormOpen(true);
  };

  const handleSave = async (input: NewTaskInput, editingId?: string): Promise<ActionResult> => {
    const result = editingId
      ? await editTask(editingId, {
          title: input.title,
          subject: input.subject,
          due_date: input.due_date,
          // 11차 3번 — `부모 확인` 체크를 그대로 저장합니다(빈 값이면 표시를 지웁니다).
          note: input.note ?? '',
        })
      : await addTask(input);

    if (result.ok) {
      setSelectedDate(input.due_date);
      setWeekStart(startOfWeek(fromISODate(input.due_date)));
      notify(editingId ? '수정했어요' : '공부 항목을 추가했어요');
    }
    return result;
  };

  /** 완료 체크 — 누르는 순간 완료로 기록되고, 그 시각이 카드에 남습니다.
   *  아직 오지 않은 날짜의 공부는 그날이 되기 전까지 완료할 수 없습니다(버튼도 잠겨 있어요).
   *  ⚖️ 받는 XP 는 그 날(항목 날짜)에 했는지로 정해집니다 — 당일 100% · 하루 지남 50% · 이틀 이상 25%. */
  /** ⑤ 완료로 연속 일수가 보너스 기준(3·7·14·30일)에 닿았는지 — 쪼꼬 축하 한마디에 씁니다. */
  const milestoneOnComplete = (task: Task, completedAt: string) => {
    const known = study.db.tasks.some((item) => item.id === task.id);
    const nextTasks = known
      ? study.db.tasks.map((item) =>
          item.id === task.id ? { ...item, status: 'verified' as const, verified_at: completedAt } : item,
        )
      : [...study.db.tasks, { ...task, status: 'verified' as const, verified_at: completedAt }];
    const streak = streakThrough(nextTasks, task.member_id, koreaTodayISO());
    const xp = streakBonusXp(streak, study.appSettings.streakBonuses);
    return xp > 0 ? { streak, xp } : null;
  };

  const handleComplete = async (task: Task) => {
    if (isFutureDate(task.due_date)) {
      notify('아직 날짜가 되지 않았어요 · 그날이 되면 완료할 수 있어요');
      return;
    }
    const completedAt = new Date().toISOString();
    const change = xpChangeForStatus(study.db.tasks, task, 'verified', { completedAt, rules: study.xpRules });
    const milestone = milestoneOnComplete(task, completedAt);
    const result = await setStatus(task.id, 'verified');
    if (result.ok) {
      const time = formatTimeKo(completedAt);
      const parts = [`완료! ${time}`];
      if (change.itemDelta > 0) {
        parts.push(`+${formatXp(change.itemDelta)} XP`);
        if (change.item.burst) parts.push(`🔥 버스트 ${study.burstFactorText}`);
        else if (change.item.percent < 100) parts.push(change.item.label);
      }
      // ⑤ 연속 달성 보너스는 🐣 쪼꼬 한마디로 따로 알리고, 나머지(100%·연속)만 여기에 적습니다.
      const plainBonus = Math.max(0, Math.round((change.bonusDelta - (milestone?.xp ?? 0)) * 10) / 10);
      if (plainBonus > 0) parts.push(`100% 보너스 +${formatXp(plainBonus)}`);
      if (milestone) parts.push(`🐣 쪼꼬: ${milestone.streak}일 연속 달성! +${formatXp(milestone.xp)} XP`);
      notify(parts.join(' · '));
      return;
    }
    notify(result.error ?? '완료하지 못했어요');
  };

  /** 완료 되돌리기 — 그 항목 XP 와 그날 100%·연속 보너스까지 정확히 회수됩니다. */
  const handleRevert = async (task: Task) => {
    const change = xpChangeForStatus(study.db.tasks, task, 'todo', { rules: study.xpRules });
    const result = await setStatus(task.id, 'todo');
    if (!result.ok) {
      notify(result.error ?? '되돌리지 못했어요');
      return;
    }
    const reclaimed = Math.abs(change.delta);
    if (reclaimed <= 0) {
      notify('할 일로 되돌렸어요');
      return;
    }
    notify(
      `할 일로 되돌렸어요 · ${formatXp(reclaimed)} XP 회수${change.currentSeason ? '' : ' (지난 시즌)'}`,
    );
  };

  /** ✅ 부모 확인이 필요한 항목 — 아이는 확인 요청만 */
  const handleRequestCheck = async (task: Task) => {
    const result = await setStatus(task.id, 'pending_verification');
    notify(
      result.ok
        ? '부모님께 확인 요청했어요 · 확인되면 완료되고 XP 가 들어가요'
        : result.error ?? '확인 요청을 보내지 못했어요',
    );
  };

  /** ✅ 부모 화면 — 확인 요청을 승인해 완료·XP 로 바꿉니다. */
  const handleApprove = async (task: Task) => {
    const completedAt = new Date().toISOString();
    const change = xpChangeForStatus(study.db.tasks, task, 'verified', { completedAt, rules: study.xpRules });
    const result = await setStatus(task.id, 'verified');
    notify(
      result.ok
        ? `확인 완료! +${formatXp(Math.max(0, change.itemDelta))} XP`
        : result.error ?? '확인하지 못했어요',
    );
  };

  const handleDelete = async (task: Task) => {
    if (!window.confirm(`'${task.title}' 항목을 삭제할까요?`)) return;
    const result = await removeTask(task.id);
    notify(result.ok ? '삭제했어요' : result.error ?? '삭제하지 못했어요');
  };

  const openCopyForTask = (task: Task) => setCopySources([task]);

  /**
   * 아이 화면 → 부모 관리. 프로필에서 누른 아빠·엄마를 그대로 열되,
   * 이 경우에도 항상 PIN 확인부터 시작하고 취소하면 보던 아이 화면으로 돌아갑니다(잠금은 풀리지 않음).
   */
  const handleRequestParent = (memberId: string) => {
    const target =
      study.parents.find((member) => member.id === memberId) ??
      study.members.find((member) => member.role === 'parent' && member.id === 'mem_dad') ??
      study.parents[0];
    if (!target) return;
    setProfileOpen(false);
    setParentGateTarget(target.id);
    setParentGateReturnTo(currentMember.id);
    setParentGateForced(true);
    study.setCurrentMember(target.id);
  };

  const cancelParentGate = () => {
    const back = parentGateReturnTo;
    setParentGateForced(false);
    setParentGateReturnTo(null);
    setParentGateTarget(null);
    if (back) study.setCurrentMember(back);
  };

  const parentLocked = isParent && (!parentUnlocked || parentGateForced);

  const defaultAddMemberId = isParent
    ? (visibleMembers[0]?.id ?? currentMember.id)
    : currentMember.id;

  /* 🚪 앱을 열면 프로필 선택 화면부터 — 골라 들어가기 전에는 메인을 그리지 않습니다. */
  if (!profilePicked || pickedChildGone) {
    const pickerTarget = pickerParentId ? study.members.find((member) => member.id === pickerParentId) ?? null : null;
    const pickerChild = pickerChildId ? study.members.find((member) => member.id === pickerChildId) ?? null : null;
    const pickerAdminForChild = pickerAdminForChildId
      ? study.members.find((member) => member.id === pickerAdminForChildId) ?? null
      : null;
    return (
      <div className="min-h-screen bg-[#f5f6fa]">
        <ProfilePicker
          familyName={study.familyName}
          members={study.members}
          hasPin={study.hasProfilePin}
          onPick={handlePickProfile}
          parentPinSetupRequired={study.parentPinSetupRequired}
          onCreate={handleCreateProfile}
        />

        {pickerTarget ? (
          <div data-testid="picker-parent-gate" className="fixed inset-0 z-[65] overflow-y-auto bg-[#f5f6fa]">
            <ParentPinGate
              familyName={study.familyName}
              mode={study.parentPinSetupRequired ? 'setup' : 'unlock'}
              targetName={pickerTarget.name}
              children={study.children}
              onSubmit={async (pin) => {
                const result = study.parentPinSetupRequired
                  ? await study.setParentPin(pin)
                  : await study.unlockParent(pin);
                if (result.ok) enterAs(pickerTarget.id);
                return result;
              }}
              recoveryQuestion={study.parentRecovery?.question ?? null}
              onRecover={async (secret, newPin) => {
                const result = await study.resetParentPinWithRecovery(secret, newPin);
                if (result.ok) enterAs(pickerTarget.id);
                return result;
              }}
              onSwitchChild={(memberId) => enterAs(memberId)}
              onCancel={() => setPickerParentId(null)}
            />
          </div>
        ) : null}

        {pickerChild ? (
          <div data-testid="picker-child-gate" className="fixed inset-0 z-[65] overflow-y-auto bg-[#f5f6fa]">
            <ChildPinGate
              familyName={study.familyName}
              name={pickerChild.name}
              emoji={pickerChild.emoji}
              onSubmit={async (pin) => {
                const result = await study.verifyProfilePin(pickerChild.id, pin);
                if (result.ok) enterAs(pickerChild.id);
                return result;
              }}
              onCancel={() => setPickerChildId(null)}
              /* 11차 5번 — 부모(관리자)는 아이 PIN 없이 부모 PIN으로 열 수 있습니다. */
              onUseParentPin={() => setPickerAdminForChildId(pickerChild.id)}
            />
          </div>
        ) : null}

        {/* 11차 5번 — 아이 PIN 화면에서 `부모 PIN으로 열기` → 부모 PIN만 확인하면 그 아이 화면이 열립니다. */}
        {pickerAdminForChild ? (
          <div data-testid="picker-admin-for-child" className="fixed inset-0 z-[66] overflow-y-auto bg-[#f5f6fa]">
            <ParentPinGate
              familyName={study.familyName}
              mode={study.parentPinSetupRequired ? 'setup' : 'unlock'}
              targetName={`${pickerAdminForChild.name} 화면 열기 (관리자)`}
              children={study.children}
              onSubmit={async (pin) => {
                const result = study.parentPinSetupRequired
                  ? await study.setParentPin(pin)
                  : await study.unlockParent(pin);
                if (result.ok) enterAs(pickerAdminForChild.id);
                return result;
              }}
              recoveryQuestion={study.parentRecovery?.question ?? null}
              onRecover={async (secret, newPin) => {
                const result = await study.resetParentPinWithRecovery(secret, newPin);
                if (result.ok) enterAs(pickerAdminForChild.id);
                return result;
              }}
              onSwitchChild={(memberId) => enterAs(memberId)}
              onCancel={() => setPickerAdminForChildId(null)}
            />
          </div>
        ) : null}

        {/* 📱 뒤로가기 — 프로필 선택 화면에서도 「앱을 종료하시겠습니까?」가 떠야 합니다. */}
        {exitOpen ? <ExitConfirmDialog onCancel={() => setExitOpen(false)} onConfirm={confirmExit} /> : null}

        {toast ? (
          <div className="pointer-events-none fixed inset-x-0 bottom-8 z-40 flex justify-center px-6">
            <div className="animate-toast-in max-w-full truncate rounded-full bg-slate-900/90 px-4 py-2.5 text-[11.5px] font-bold text-white shadow-lg">
              {toast}
            </div>
          </div>
        ) : null}
      </div>
    );
  }

  if (parentLocked) {
    return (
      <div className="min-h-screen bg-[#f5f6fa]">
        <ParentPinGate
          familyName={study.familyName}
          mode={parentPinSetupRequired ? 'setup' : 'unlock'}
          targetName={parentGateTarget ? study.members.find((member) => member.id === parentGateTarget)?.name : undefined}
          children={study.children}
          onSubmit={async (pin) => {
            const result = parentPinSetupRequired ? await setParentPin(pin) : await unlockParent(pin);
            if (result.ok) {
              setParentGateForced(false);
              setParentGateReturnTo(null);
              setParentGateTarget(null);
            }
            return result;
          }}
          recoveryQuestion={study.parentRecovery?.question ?? null}
          onRecover={async (secret, newPin) => {
            const result = await study.resetParentPinWithRecovery(secret, newPin);
            if (result.ok) {
              setParentGateForced(false);
              setParentGateReturnTo(null);
              setParentGateTarget(null);
              notify(
                result.deviceOnly
                  ? '복구 확인 완료 · 이 폰에서만 새 PIN으로 열려요 (가족 DB 저장은 서버 PIN을 바꾼 뒤에 돼요)'
                  : '새 PIN으로 바꿨어요',
              );
            }
            return result;
          }}
          onSwitchChild={(memberId) => {
            setParentGateForced(false);
            setParentGateReturnTo(null);
            setParentGateTarget(null);
            study.setCurrentMember(memberId);
          }}
          onCancel={parentGateReturnTo ? cancelParentGate : undefined}
        />
        {exitOpen ? <ExitConfirmDialog onCancel={() => setExitOpen(false)} onConfirm={confirmExit} /> : null}
        {toast ? (
          <div className="pointer-events-none fixed inset-x-0 bottom-8 z-40 flex justify-center px-6">
            <div className="animate-toast-in max-w-full truncate rounded-full bg-slate-900/90 px-4 py-2.5 text-[11.5px] font-bold text-white shadow-lg">
              {toast}
            </div>
          </div>
        ) : null}
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#f5f6fa]">
      <AppHeader
        familyName={study.familyName}
        currentMember={currentMember}
        isParent={isParent}
        pendingCount={isParent ? weekPending : 0}
        onOpenProfile={() => setProfileOpen(true)}
        onOpenChildProfile={() => setChildProfileId(currentMember.id)}
        onExitToParent={
          !isParent && study.parentUnlocked && parents[0]
            ? () => {
                study.setCurrentMember(parents[0].id);
              }
            : undefined
        }
        onOpenTimer={isParent ? () => setTimerOpen(true) : undefined}
        onOpenOptions={isParent ? () => setOptionsOpen(true) : undefined}
        onOpenHelp={() => setHelpOpen(true)}
        onOpenShop={
          isParent
            ? undefined
            : () => {
                setShopForMemberId(currentMember.id);
                setShopOpen(true);
              }
        }
        onOpenInventory={
          isParent
            ? undefined
            : () => {
                setInventoryForMemberId(currentMember.id);
                setInventoryOpen(true);
              }
        }
        shopPoints={isParent ? null : pointsFor(study.db.tasks, currentMember.id)}
      />

      <main className="mx-auto w-full max-w-md px-4 pb-36 pt-3">
        {/* 🔥 버스트 타임 안내 — 켜져 있는 동안 모든 아이 화면 위에 뜽니다. */}
        {study.burstActive ? (
          <div
            data-testid="burst-banner"
            className="mb-3 flex items-center gap-2 rounded-[18px] bg-gradient-to-r from-orange-500 to-amber-500 px-3 py-2 text-white shadow-lg shadow-orange-500/25"
          >
            <span aria-hidden className="animate-box-idle text-[16px]">
              🔥
            </span>
            <p className="text-[11.5px] font-extrabold leading-tight">
              버스트 타임 진행 중!
              <span className="ml-1 font-bold text-white/80">경험치 {study.burstFactorText}</span>
            </p>
          </div>
        ) : null}

        {/* ⏱ 돌고 있는 타이머 — 아이 화면에서는 남은 시간만, 조작은 부모만 */}
        {timer.session && timer.session.status !== 'done' ? (
          <div
            data-testid="timer-strip"
            className="mb-3 flex items-center gap-2 rounded-[18px] bg-slate-900 px-3 py-2 text-white shadow-lg"
          >
            <span aria-hidden className="text-[15px]">
              ⏱
            </span>
            <span className="min-w-0 truncate text-[11px] font-extrabold">{timer.session.member_name}</span>
            <span data-testid="timer-strip-clock" className="shrink-0 text-[15px] font-extrabold tabular-nums">
              {timer.clock}
            </span>
            {timer.session.status === 'paused' ? (
              <span className="shrink-0 text-[9px] font-bold text-white/60">일시 멈춤</span>
            ) : null}
            {isParent ? (
              <div className="ml-auto flex shrink-0 gap-1">
                <button
                  type="button"
                  data-testid="timer-strip-toggle"
                  onClick={timer.session?.status === 'paused' ? timer.resume : timer.pause}
                  className="rounded-full bg-white/15 px-2 py-1 text-[9.5px] font-extrabold transition active:scale-95"
                >
                  {timer.session.status === 'paused' ? '▶ 재개' : '⏸ 멈춤'}
                </button>
                <button
                  type="button"
                  onClick={() => setTimerOpen(true)}
                  className="rounded-full bg-white/15 px-2 py-1 text-[9.5px] font-extrabold transition active:scale-95"
                >
                  관리
                </button>
              </div>
            ) : null}
          </div>
        ) : null}

        {latestUnseen ? (
          <div
            data-testid="family-note-alert"
            onClick={() => openNoteDay(latestUnseen.id)}
            className="mb-3 flex w-full cursor-pointer items-start gap-2 rounded-[22px] bg-gradient-to-r from-indigo-600 to-violet-600 p-3 text-left text-white shadow-lg shadow-indigo-500/25 transition active:scale-[0.99]"
          >
            <button
              type="button"
              data-testid="open-note-alert"
              aria-label={`새 한마디: ${latestUnseenAuthorName} — ${latestUnseenBody}. 누르면 그 날 한마디로 이동해요.`}
              onClick={(event) => {
                event.stopPropagation();
                openNoteDay(latestUnseen.id);
              }}
              className="flex min-w-0 flex-1 items-start gap-2 rounded-2xl text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white/70"
            >
              <span aria-hidden className="mt-0.5 text-[16px]">
                💬
              </span>
              <span className="min-w-0 flex-1">
                <span
                  data-testid="note-alert-author"
                  className="block text-[10px] font-extrabold tracking-wide text-white/75"
                >
                  새 한마디 · {latestUnseen.author_kind === 'jjokko' ? `${JJOKKO_EMOJI} ` : ''}
                  {latestUnseenAuthorName}
                </span>
                <span className="mt-0.5 block break-words text-[12.5px] font-extrabold leading-snug">
                  {latestUnseenBody}
                </span>
                <span className="mt-1 block text-[9.5px] font-bold text-white/60">
                  {formatNoteTime(latestUnseen.created_at)}
                  <span className="ml-1 text-white/50">· 눌러서 닫기</span>
                </span>
              </span>
            </button>
            <button
              type="button"
              data-testid="dismiss-note-alert"
              aria-label="새 한마디 알림 닫기"
              onClick={(event) => {
                event.stopPropagation();
                markNotesSeen();
              }}
              className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-white/15 text-white transition active:scale-90"
            >
              <XIcon className="h-3.5 w-3.5" />
            </button>
          </div>
        ) : null}

        <CalendarCard
          weekStart={weekStart}
          selectedDate={selectedDate}
          today={todayISO()}
          progressFor={progressFor}
          onSelect={selectDate}
          onPrevWeek={() => shiftWeek(-1)}
          onNextWeek={() => shiftWeek(1)}
          onToday={goToday}
        />

        <DayOverview dateIso={selectedDate} summary={daySummary} memberSummaries={dayMemberStats} />

        {/* 📢 광고 슬롯 자리(13번) — 지금은 화면에 아무것도 보이지 않습니다(추후 상용화 때 배너). */}
        <AdSlot where="main" />

        {/* 📊 엄마·아빠 전용 — 이번 주 간단 요약(누르면 상세 대시보드). 아이 화면에는 없습니다. */}
        {isParent ? <ParentWeekSummary onOpen={() => setDashboardOpen(true)} /> : null}

        <FamilyNotesBoard
          notes={notes}
          dateIso={selectedDate}
          members={study.members}
          currentMemberId={currentMember.id}
          isParent={isParent}
          state={notesState}
          onSubmit={addNote}
          onDelete={deleteNote}
          onSeen={markNotesSeen}
          notifyPermission={notifyPermission}
          onEnableAlerts={requestNotifyPermission}
        />

        {study.syncState === 'setup' ? (
          <div
            data-testid="setup-banner"
            className="mt-3 rounded-2xl bg-sky-50 p-3 ring-1 ring-sky-200/70"
          >
            <p className="text-[11px] font-extrabold text-sky-900">가족 동기화 준비 중</p>
            <p className="mt-1 text-[10.5px] font-semibold leading-relaxed text-sky-800/90">
              Supabase에 넣을 SQL을 아직 실행하지 않았어요. 그 전까지는 이 기기에만 저장됩니다.
              {' '}SQL을 한 번 실행하면 폰끼리 실시간으로 이어져요.
            </p>
          </div>
        ) : null}

        {study.syncState === 'error' ? (
          <div className="mt-3 rounded-2xl bg-amber-50 p-3 ring-1 ring-amber-200/70">
            <p className="text-[11px] font-extrabold text-amber-900">클라우드에 연결하지 못했어요</p>
            <p className="mt-1 text-[10.5px] font-semibold leading-relaxed text-amber-800/90">
              마지막으로 받은 목록을 보여 주고 있어요. 연결되면 자동으로 다시 맞춰지고,
              그 전까지는 바꾼 내용을 저장하지 않아요.
            </p>
          </div>
        ) : null}

        {!isParent ? (
          <div className="mt-3 flex items-start gap-2 rounded-2xl bg-amber-50/80 p-3 ring-1 ring-amber-200/70">
            <LockIcon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-500" />
            <p className="text-[10.5px] font-semibold leading-relaxed text-amber-800">
              공부를 추가하고 <b className="font-extrabold">완료</b>를 누르면 바로 완료로 기록돼요. 항목{' '}
              <b className="font-extrabold">삭제·되돌리기</b>는 부모님만 할 수 있어요.
            </p>
          </div>
        ) : null}

        {/* 9차 6번 — 아이 화면의 상점·보관함은 위 머리말로 올렸고,
            부모 화면에서만 아이 카드마다 그 아이의 상점·보관함 바로가기를 둡니다. */}
        <div className="mt-3 space-y-3">
          {visibleMembers.map((member) => (
            <ChildBoard
              key={member.id}
              member={member}
              tasks={tasksForView(member.id, selectedDate)}
              canAdd={isParent || member.id === currentMember.id}
              canComplete={isParent || member.id === currentMember.id}
              canManage={isParent}
              onAdd={() => openAdd(member.id)}
              onComplete={handleComplete}
              onRevert={handleRevert}
              onEdit={openEdit}
              onDelete={handleDelete}
              onCopy={openCopyForTask}
              onRequestCheck={handleRequestCheck}
              onApprove={handleApprove}
              onOpenShop={
                isParent
                  ? () => {
                      setShopForMemberId(member.id);
                      setShopOpen(true);
                    }
                  : undefined
              }
              onOpenInventory={
                isParent
                  ? () => {
                      setInventoryForMemberId(member.id);
                      setInventoryOpen(true);
                    }
                  : undefined
              }
            />
          ))}

          {parentBoardMembers.length > 0 ? (
            <div data-testid="parent-boards" className="space-y-2 pt-1">
              <p className="px-1 text-[10px] font-extrabold tracking-wide text-slate-400">부모 할 일</p>
              {parentBoardMembers.map((member) => (
                <ChildBoard
                  key={member.id}
                  member={member}
                  tasks={tasksForView(member.id, selectedDate)}
                  canAdd
                  canComplete
                  canManage
                  onAdd={() => openAdd(member.id)}
                  onComplete={handleComplete}
                  onRevert={handleRevert}
                  onEdit={openEdit}
                  onDelete={handleDelete}
                  onCopy={openCopyForTask}
                  onRequestCheck={handleRequestCheck}
                  onApprove={handleApprove}
                />
              ))}
            </div>
          ) : null}
        </div>

        <p className="mt-5 px-2 text-center text-[10px] font-medium leading-relaxed text-slate-400">
          {isParent
            ? '완료를 누르면 그 시각이 기록돼요. 되돌리기·삭제는 부모 관리 PIN으로 잠겨 있어요.'
            : '완료를 누르면 그 시각이 바로 기록돼요. 삭제·되돌리기는 부모님만 할 수 있어요.'}
          <span data-testid="footer-version" className="mt-1 block text-[9.5px] font-bold text-slate-300">
            공부 체크 {APP_VERSION_LABEL}
          </span>
        </p>

        {/* ⑨·⑩ 티어 범례 + 최근 12개월 월말 결산 — 5차 2·3번부터는 아이 화면에만 붙습니다.
            (부모 화면은 범례를 빼고, 월말 결산은 📊 학습 대시보드 안으로 옮겼어요) */}
        <TierFooter />
      </main>

      <div className="fixed inset-x-0 bottom-0 z-30">
        <div className="pointer-events-none h-8 bg-gradient-to-t from-[#f5f6fa] to-transparent" />
        <div data-fixed-bottom className="bg-[#f5f6fa]/95 backdrop-blur-xl">
          <div className="mx-auto w-full max-w-md px-4 pb-[calc(1rem+env(safe-area-inset-bottom))]">
            {/* 10차 1·3번 — 하루만 넣을지, 매일 반복할 기본 목록에 넣을지 창 안에서 고르는 버튼.
                일반(아이)·관리자 모두 같은 문구 `오늘 공부 추가` 를 씁니다. */}
            <p
              data-testid="add-once-hint"
              className="mb-1.5 text-center text-[9px] font-bold leading-tight text-slate-400"
            >
              오늘 공부 추가 · <b className="font-extrabold text-slate-500">하루만 추가</b> 또는{' '}
              <b className="font-extrabold text-slate-500">기본 목록 편집</b>을 골라요
            </p>
            <button
              type="button"
              data-testid="open-add"
              onClick={() => openAdd(defaultAddMemberId)}
              className="flex w-full items-center justify-center gap-1.5 rounded-2xl bg-indigo-600 py-3.5 text-[13.5px] font-extrabold text-white shadow-float transition active:scale-[0.98]"
            >
              <PlusIcon className="h-4 w-4" strokeWidth={2.5} />
              오늘 공부 추가
            </button>
          </div>
        </div>
      </div>

      <AddTaskSheet
        open={formOpen}
        onClose={() => setFormOpen(false)}
        members={isParent ? children : children.filter((member) => member.id === currentMember.id)}
        actor={currentMember}
        defaultDate={selectedDate}
        defaultMemberId={formMemberId}
        editing={editingTask}
        onSave={handleSave}
      />

      <CopySheet
        open={copySources !== null}
        onClose={() => setCopySources(null)}
        sources={copySources ?? []}
        members={isParent ? children : children.filter((member) => member.id === currentMember.id)}
        dates={weekDatesIso}
        selectedDate={selectedDate}
        onCopy={copyTasks}
        onDone={notify}
      />

      <ProfileSheet
        open={profileOpen}
        onClose={() => setProfileOpen(false)}
        members={study.members}
        currentMemberId={currentMember.id}
        viewerIsParent={isParent}
        onSelect={(memberId) => {
          // 아이가 자기 프로필을 누르면 프로필 선택을 닫고 **아이 전용 프로필 창**을 엽니다(2번).
          if (!isParent && memberId === currentMember.id) {
            setProfileOpen(false);
            setChildProfileId(memberId);
            return;
          }
          study.setCurrentMember(memberId);
        }}
        onRequestParent={handleRequestParent}
        onLock={lockParent}
        onRename={renameMember}
        onSetEmoji={study.setMemberEmoji}
        onResetDemo={async () => {
          const result = await resetDemo();
          notify(result.ok ? '샘플 데이터로 되돌렸어요' : result.error ?? '초기화하지 못했어요');
        }}
        canReset={isParent && study.storageKind === 'local'}
        storageKind={study.storageKind}
        syncState={study.syncState}
        realtimeState={study.realtimeState}
      />

      {isParent && dashboardOpen ? <ParentDashboard onClose={() => setDashboardOpen(false)} /> : null}
      {isParent && optionsOpen ? (
        <OptionsPage onClose={() => setOptionsOpen(false)} onNotify={notify} />
      ) : null}
      {isParent && timerOpen ? <TimerPanel onClose={() => setTimerOpen(false)} onNotify={notify} /> : null}
      {shopOpen ? (
        <ShopPage
          initialMemberId={shopForMemberId ?? undefined}
          onClose={() => {
            setShopOpen(false);
            setShopForMemberId(null);
          }}
          onNotify={notify}
        />
      ) : null}
      {inventoryOpen ? (
        <InventoryPage
          initialMemberId={inventoryForMemberId ?? undefined}
          onClose={() => {
            setInventoryOpen(false);
            setInventoryForMemberId(null);
          }}
          onNotify={notify}
        />
      ) : null}
      {childProfileId ? (
        <ChildProfileSheet memberId={childProfileId} onClose={() => setChildProfileId(null)} onNotify={notify} />
      ) : null}
      {helpOpen ? <HelpPage onClose={() => setHelpOpen(false)} /> : null}

      {/* 📱 뒤로가기 — 메인 화면에서만 「앱을 종료하시겠습니까?」 */}
      {exitOpen ? <ExitConfirmDialog onCancel={() => setExitOpen(false)} onConfirm={confirmExit} /> : null}

      {toast ? (
        <div className="pointer-events-none fixed inset-x-0 bottom-24 z-40 flex justify-center px-6">
          <div className="animate-toast-in max-w-full truncate rounded-full bg-slate-900/90 px-4 py-2.5 text-[11.5px] font-bold text-white shadow-lg">
            {toast}
          </div>
        </div>
      ) : null}
    </div>
  );
}
