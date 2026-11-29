import { useEffect, useRef, useState } from 'react';
import { cx } from '../lib/cx';
import { memberTheme } from '../lib/theme';
import type { Member } from '../lib/types';
import { ChevronDownIcon } from './icons';
import { TierEmblem } from './TierBadge';
import { SeasonBar } from './TierPanel';
import { useStudy } from '../lib/study-context';

interface AppHeaderProps {
  familyName: string;
  currentMember: Member;
  isParent: boolean;
  pendingCount: number;
  onOpenProfile: () => void;
  /** 4차 5번 — 아이 화면 오른쪽 위 `⋮` → 프로필 관리 (아이 전용 프로필 창) */
  onOpenChildProfile?: () => void;
  /** 9차 5번 — 부모 화면: `⏱️ 타이머` */
  onOpenTimer?: () => void;
  /** 9차 5번 — 부모 화면: `⚙️ 옵션` */
  onOpenOptions?: () => void;
  /** 10차 6번 — `❓ 도움말` (부모·아이 모두) */
  onOpenHelp?: () => void;
  /** 9차 6번 — 아이 화면: `🛒 포인트 상점` */
  onOpenShop?: () => void;
  /** 9차 6번 — 아이 화면: `🎒 보관함` */
  onOpenInventory?: () => void;
  /** 아이 화면 상점 버튼에 작게 보여 줄 내 포인트(P) */
  shopPoints?: number | null;
  /**
   * 11차 5번 — 관리자(부모 PIN을 푼 상태)가 아이 화면을 보고 있을 때 `부모 화면으로` 돌아가기.
   * 부모 PIN이 풀려 있지 않으면(아이 폰) 넘기지 않습니다.
   */
  onExitToParent?: () => void;
}

/**
 * 11차 6번 — 머리말 아래 **한 줄 바로가기 버튼**.
 *
 * 닉네임이 길어지면 머리말 글자가 잘리던 문제 때문에, 버튼을 머리말 안(제목 줄)에서 빼서
 *   · 관리자: 머리말 바로 아래   `⏱️ 타이머 · ⚙️ 옵션 · ❓ 도움말`
 *   · 일반(아이): 티어 카드(계절 바) 바로 아래   `🛒 상점 · 🎒 보관함 · ❓ 도움말`
 * 에 같은 모양으로 한 줄 배치합니다.
 */
function HeaderTool({
  testId,
  emoji,
  label,
  onClick,
  trailing,
}: {
  testId: string;
  emoji: string;
  label: string;
  onClick: () => void;
  /** 아이 상점 버튼처럼 아이콘 옆에 함께 보여 줄 짧은 값(예: `0P`) */
  trailing?: string;
}) {
  return (
    <button
      type="button"
      data-testid={testId}
      aria-label={trailing ? `${label} · ${trailing}` : label}
      title={trailing ? `${label} · ${trailing}` : label}
      onClick={onClick}
      className="flex h-9 min-w-0 flex-1 items-center justify-center gap-1 rounded-xl bg-white px-1 shadow-sm ring-1 ring-slate-900/10 transition active:scale-[0.97]"
    >
      <span aria-hidden className="text-[13px] leading-none">
        {emoji}
      </span>
      <span className="truncate text-[10.5px] font-extrabold leading-none text-slate-600">{label}</span>
      {trailing ? (
        <span
          data-testid={`${testId}-points`}
          className="shrink-0 text-[9px] font-extrabold leading-none tabular-nums text-emerald-600"
        >
          {trailing}
        </span>
      ) : null}
    </button>
  );
}

export function AppHeader({
  familyName,
  currentMember,
  isParent,
  pendingCount,
  onOpenProfile,
  onOpenChildProfile,
  onOpenTimer,
  onOpenOptions,
  onOpenHelp,
  onOpenShop,
  onOpenInventory,
  shopPoints,
  onExitToParent,
}: AppHeaderProps) {
  const theme = memberTheme(currentMember.color);
  const study = useStudy();
  const tier = currentMember.role === 'child' ? study.seasonStatsFor(currentMember.id)?.level : null;

  /** ⋮ 메뉴 (아이 화면에만) */
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!menuOpen) return;
    const onDown = (event: MouseEvent | TouchEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) setMenuOpen(false);
    };
    document.addEventListener('mousedown', onDown);
    document.addEventListener('touchstart', onDown);
    return () => {
      document.removeEventListener('mousedown', onDown);
      document.removeEventListener('touchstart', onDown);
    };
  }, [menuOpen]);

  const parentTools = isParent && (onOpenTimer || onOpenOptions || onOpenHelp);
  const childTools = !isParent && (onOpenShop || onOpenInventory || onOpenHelp);

  return (
    <header className="sticky top-0 z-30 border-b border-slate-900/5 bg-[#f5f6fa]/85 backdrop-blur-xl">
      <div className="mx-auto flex w-full max-w-md items-center gap-2 px-4 pb-2 pt-[calc(0.75rem+env(safe-area-inset-top))]">
        {/* 10차 4·6번 — 360px 처럼 좁은 화면에서는 앱 아이콘을 접어 제목이 다 보이게 합니다. */}
        <div className="hidden h-10 w-10 shrink-0 place-items-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-500 text-[19px] shadow-lg shadow-indigo-500/25 min-[380px]:grid">
          <span aria-hidden>📚</span>
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex min-w-0 items-center gap-1.5">
            <h1 className="truncate text-[16px] font-extrabold tracking-tight text-slate-900">공부 체크</h1>
            {pendingCount > 0 ? (
              <span
                data-testid="pending-badge"
                className="rounded-full bg-amber-100 px-1.5 py-0.5 text-[9px] font-extrabold text-amber-700"
              >
                확인 {pendingCount}
              </span>
            ) : null}
          </div>
          {/* 11차 1번 — 버전 표기는 머리말에서 뺐습니다(맨 아래 푸터·옵션·도움말에만). */}
          <p data-testid="header-family" className="truncate text-[10.5px] font-semibold text-slate-500">
            {familyName}
          </p>
        </div>

        {/* 5차 7번 — 프로필 전환은 부모(관리자) 화면에서만.
            아이 화면은 다른 사람으로 넘어가는 메뉴를 없애고 이름표만 보여 줍니다(본인 ⋮ 메뉴는 유지). */}
        {isParent ? (
          <button
            type="button"
            data-testid="open-profile"
            onClick={onOpenProfile}
            className="flex min-w-0 shrink-0 items-center gap-1 rounded-full bg-white py-1 pl-1 pr-2 ring-1 ring-slate-900/10 shadow-sm transition active:scale-95"
            aria-label="프로필 · 다른 사람 화면으로 전환"
          >
            <span className={cx('relative grid h-7 w-7 shrink-0 place-items-center rounded-full text-[14px]', theme.avatar)} aria-hidden>
              {currentMember.emoji}
              {tier ? (
                <span className="absolute -bottom-1 -right-1 rounded-full bg-white p-[1px] shadow-sm ring-1 ring-slate-900/5">
                  <TierEmblem tier={tier.key} division={tier.division} size="xs" />
                </span>
              ) : null}
            </span>
            <span className="flex min-w-0 flex-col items-start leading-tight">
              <span className="max-w-[92px] truncate text-[11px] font-extrabold text-slate-800">
                {currentMember.name}
              </span>
              <span className="text-[8.5px] font-bold text-slate-400">부모</span>
            </span>
            <ChevronDownIcon className="h-3 w-3 shrink-0 text-slate-400" />
          </button>
        ) : (
          <div
            data-testid="profile-view-chip"
            aria-label={`${currentMember.name} 화면`}
            className="flex min-w-0 shrink-0 items-center gap-1 rounded-full bg-white py-1 pl-1 pr-2 ring-1 ring-slate-900/10 shadow-sm"
          >
            <span className={cx('relative grid h-7 w-7 shrink-0 place-items-center rounded-full text-[14px]', theme.avatar)} aria-hidden>
              {currentMember.emoji}
              {tier ? (
                <span className="absolute -bottom-1 -right-1 rounded-full bg-white p-[1px] shadow-sm ring-1 ring-slate-900/5">
                  <TierEmblem tier={tier.key} division={tier.division} size="xs" />
                </span>
              ) : null}
            </span>
            <span className="flex min-w-0 flex-col items-start leading-tight">
              <span className="max-w-[92px] truncate text-[11px] font-extrabold text-slate-800">
                {currentMember.name}
              </span>
              <span className="text-[8.5px] font-bold text-slate-400">아이</span>
            </span>
          </div>
        )}

        {/* 4차 5번 — 아이 화면 상단 우측 점(`⋮`) 메뉴 */}
        {!isParent && onOpenChildProfile ? (
          <div ref={menuRef} className="relative shrink-0">
            <button
              type="button"
              data-testid="header-more"
              onClick={() => setMenuOpen((prev) => !prev)}
              aria-haspopup="menu"
              aria-expanded={menuOpen}
              aria-label="더보기 메뉴"
              className="grid h-8 w-8 place-items-center rounded-full bg-white text-slate-500 shadow-sm ring-1 ring-slate-900/10 transition active:scale-90"
            >
              <span aria-hidden className="text-[15px] font-extrabold leading-none">⋮</span>
            </button>
            {menuOpen ? (
              <div
                data-testid="header-more-menu"
                role="menu"
                className="animate-toast-in absolute right-0 top-9 z-40 w-[132px] overflow-hidden rounded-2xl bg-white shadow-xl ring-1 ring-slate-900/10"
              >
                <button
                  type="button"
                  role="menuitem"
                  data-testid="menu-profile-manage"
                  onClick={() => {
                    setMenuOpen(false);
                    onOpenChildProfile();
                  }}
                  className="flex w-full items-center gap-1.5 px-3 py-2.5 text-left text-[11.5px] font-extrabold text-slate-700 transition active:bg-slate-50"
                >
                  <span aria-hidden className="text-[13px]">🏷</span>
                  프로필 관리
                </button>
                {onExitToParent ? (
                  <button
                    type="button"
                    role="menuitem"
                    data-testid="menu-exit-to-parent"
                    onClick={() => {
                      setMenuOpen(false);
                      onExitToParent();
                    }}
                    className="flex w-full items-center gap-1.5 border-t border-slate-100 px-3 py-2.5 text-left text-[11.5px] font-extrabold text-indigo-600 transition active:bg-slate-50"
                  >
                    <span aria-hidden className="text-[13px]">👨‍👩‍👧</span>
                    부모 화면으로
                  </button>
                ) : null}
              </div>
            ) : null}
          </div>
        ) : null}
      </div>

      {/* 🏆 아이의 티어 카드(계절 바) — 11차 6번: 버튼 줄은 이 카드 **바로 아래**. */}
      {currentMember.role === 'child' ? <SeasonBar memberId={currentMember.id} /> : null}

      {/* 11차 6번 — 머리말 아래 한 줄 버튼 바(닉네임이 길어도 잘리지 않게 머리말에서 분리) */}
      {parentTools ? (
        <div className="mx-auto w-full max-w-md px-4 pb-2">
          <div data-testid="header-tools" className="flex gap-1.5">
            {onOpenTimer ? <HeaderTool testId="open-timer" emoji="⏱️" label="타이머" onClick={onOpenTimer} /> : null}
            {onOpenOptions ? <HeaderTool testId="open-options" emoji="⚙️" label="옵션" onClick={onOpenOptions} /> : null}
            {onOpenHelp ? <HeaderTool testId="open-help" emoji="❓" label="도움말" onClick={onOpenHelp} /> : null}
          </div>
        </div>
      ) : null}

      {childTools ? (
        <div className="mx-auto w-full max-w-md px-4 pb-2">
          <div data-testid="header-tools" className="flex gap-1.5">
            {onOpenShop ? (
              <HeaderTool
                testId="open-shop"
                emoji="🛒"
                label="상점"
                onClick={onOpenShop}
                trailing={typeof shopPoints === 'number' ? `${shopPoints}P` : undefined}
              />
            ) : null}
            {onOpenInventory ? (
              <HeaderTool testId="open-inventory" emoji="🎒" label="보관함" onClick={onOpenInventory} />
            ) : null}
            {onOpenHelp ? <HeaderTool testId="open-help" emoji="❓" label="도움말" onClick={onOpenHelp} /> : null}
          </div>
        </div>
      ) : null}
    </header>
  );
}
