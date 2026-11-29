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
}

export function AppHeader({
  familyName,
  currentMember,
  isParent,
  pendingCount,
  onOpenProfile,
  onOpenChildProfile,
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

  return (
    <header className="sticky top-0 z-30 border-b border-slate-900/5 bg-[#f5f6fa]/85 backdrop-blur-xl">
      <div className="mx-auto flex w-full max-w-md items-center gap-2.5 px-4 pb-2.5 pt-[calc(0.75rem+env(safe-area-inset-top))]">
        <div className="grid h-10 w-10 shrink-0 place-items-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-500 text-[19px] shadow-lg shadow-indigo-500/25">
          <span aria-hidden>📚</span>
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-1.5">
            <h1 className="text-[16px] font-extrabold tracking-tight text-slate-900">공부 체크</h1>
            {pendingCount > 0 ? (
              <span
                data-testid="pending-badge"
                className="rounded-full bg-amber-100 px-1.5 py-0.5 text-[9px] font-extrabold text-amber-700"
              >
                확인 {pendingCount}
              </span>
            ) : null}
          </div>
          <p className="truncate text-[10.5px] font-semibold text-slate-500">{familyName}</p>
        </div>

        {/* 5차 7번 — 프로필 전환은 부모(관리자) 화면에서만.
            아이 화면은 다른 사람으로 넘어가는 메뉴를 없애고 이름표만 보여 줍니다(본인 ⋮ 메뉴는 유지). */}
        {isParent ? (
          <button
            type="button"
            data-testid="open-profile"
            onClick={onOpenProfile}
            className="flex shrink-0 items-center gap-1 rounded-full bg-white py-1 pl-1 pr-2 ring-1 ring-slate-900/10 shadow-sm transition active:scale-95"
            aria-label="프로필 · 다른 사람 화면으로 전환"
          >
            <span className={cx('relative grid h-7 w-7 place-items-center rounded-full text-[14px]', theme.avatar)} aria-hidden>
              {currentMember.emoji}
              {tier ? (
                <span className="absolute -bottom-1 -right-1 rounded-full bg-white p-[1px] shadow-sm ring-1 ring-slate-900/5">
                  <TierEmblem tier={tier.key} division={tier.division} size="xs" />
                </span>
              ) : null}
            </span>
            <span className="flex flex-col items-start leading-tight">
              <span className="text-[11px] font-extrabold text-slate-800">{currentMember.name}</span>
              <span className="text-[8.5px] font-bold text-slate-400">부모</span>
            </span>
            <ChevronDownIcon className="h-3 w-3 text-slate-400" />
          </button>
        ) : (
          <div
            data-testid="profile-view-chip"
            aria-label={`${currentMember.name} 화면`}
            className="flex shrink-0 items-center gap-1 rounded-full bg-white py-1 pl-1 pr-2 ring-1 ring-slate-900/10 shadow-sm"
          >
            <span className={cx('relative grid h-7 w-7 place-items-center rounded-full text-[14px]', theme.avatar)} aria-hidden>
              {currentMember.emoji}
              {tier ? (
                <span className="absolute -bottom-1 -right-1 rounded-full bg-white p-[1px] shadow-sm ring-1 ring-slate-900/5">
                  <TierEmblem tier={tier.key} division={tier.division} size="xs" />
                </span>
              ) : null}
            </span>
            <span className="flex flex-col items-start leading-tight">
              <span className="text-[11px] font-extrabold text-slate-800">{currentMember.name}</span>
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
              </div>
            ) : null}
          </div>
        ) : null}
      </div>
      {currentMember.role === 'child' ? <SeasonBar memberId={currentMember.id} /> : null}
    </header>
  );
}
