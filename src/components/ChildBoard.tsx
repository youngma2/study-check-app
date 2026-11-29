import { cx } from '../lib/cx';
import { displayGrade } from '../lib/grade';
import { memberTheme } from '../lib/theme';
import { summarize } from '../lib/store';
import type { Member, Task } from '../lib/types';
import { TaskCard } from './TaskCard';
import { TierEmblemFor } from './TierBadge';
import { TierPanel } from './TierPanel';

interface ChildBoardProps {
  member: Member;
  tasks: Task[];
  canAdd: boolean;
  canComplete: boolean;
  canManage: boolean;
  onAdd: () => void;
  onComplete: (task: Task) => void;
  onRevert: (task: Task) => void;
  onEdit: (task: Task) => void;
  onDelete: (task: Task) => void;
  onCopy: (task: Task) => void;
  onRequestCheck: (task: Task) => void;
  onApprove: (task: Task) => void;
  /** 6차 2번 — 구분선(+ 를 빼 둔 자리) 우측의 🛒 포인트 상점 바로가기 */
  onOpenShop?: () => void;
  /** 6차 2번 — 구분선 우측의 🎒 보관함 바로가기 */
  onOpenInventory?: () => void;
  /** 이 아이의 지금 포인트 — 아이 화면에서 상점 버튼 옆에 작게 보여 줍니다 */
  shopPoints?: number | null;
}

export function ChildBoard({
  member,
  tasks,
  canAdd,
  canComplete,
  canManage,
  onAdd,
  onComplete,
  onRevert,
  onEdit,
  onDelete,
  onCopy,
  onRequestCheck,
  onApprove,
  onOpenShop,
  onOpenInventory,
  shopPoints,
}: ChildBoardProps) {
  const theme = memberTheme(member.color);
  const summary = summarize(tasks);

  return (
    <section
      data-testid={`board-${member.id}`}
      className="rounded-[26px] bg-white p-3 shadow-card ring-1 ring-slate-900/5"
    >
      <header className="flex items-center gap-2 px-0.5 pb-2.5">
        <span
          className={cx('grid h-9 w-9 shrink-0 place-items-center rounded-2xl text-[17px]', theme.soft)}
          aria-hidden
        >
          {member.emoji}
        </span>
        <div className="min-w-0 flex-1">
          <p className="flex items-center gap-1 text-[13.5px] font-extrabold text-slate-900">
            {member.role === 'child' ? <TierEmblemFor memberId={member.id} size="sm" /> : null}
            {member.name}
            {member.grade ? (
              <span data-testid={`member-grade-${member.id}`} className="text-[9.5px] font-bold text-slate-400">
                {displayGrade(member.grade)}
              </span>
            ) : null}
            {member.role === 'parent' ? (
              <span className="rounded-full bg-slate-100 px-1.5 py-0.5 text-[9px] font-bold text-slate-500">
                부모
              </span>
            ) : null}
          </p>
          <div className="mt-1 flex items-center gap-1.5">
            <span className="h-1 w-16 overflow-hidden rounded-full bg-slate-100">
              <span
                className={cx('block h-full rounded-full transition-all', summary.ratio === 1 ? 'bg-emerald-400' : theme.bar)}
                style={{ width: `${Math.max(summary.ratio * 100, summary.total === 0 ? 0 : 8)}%` }}
              />
            </span>
            <span className="text-[9.5px] font-semibold text-slate-400">
              {summary.verified}/{summary.total} 완료
              {summary.pending > 0 ? (
                <span className="ml-1 font-bold text-amber-600">· 확인 대기 {summary.pending}</span>
              ) : null}
            </span>
          </div>
        </div>
        {/* 6차 2번 — 1번에서 뺀 `+` 자리에 🛒 포인트 상점 · 🎒 보관함 바로가기를 놓았습니다.
            360px 화면에서도 줄이 깨지지 않게 작은 알약 버튼 두 개로 붙입니다. */}
        {onOpenShop || onOpenInventory ? (
          <div data-testid={`board-links-${member.id}`} className="flex shrink-0 items-center gap-1">
            {onOpenShop ? (
              <button
                type="button"
                data-testid={`board-shop-${member.id}`}
                aria-label={`${member.name} 포인트 상점`}
                title={`${member.name} 포인트 상점`}
                onClick={onOpenShop}
                className="flex items-center gap-0.5 rounded-full bg-emerald-50 px-1.5 py-1 text-[9.5px] font-extrabold text-emerald-700 ring-1 ring-emerald-200/80 transition active:scale-95"
              >
                <span aria-hidden>🛒</span>
                포인트 상점
                {typeof shopPoints === 'number' ? (
                  <span data-testid={`board-shop-points-${member.id}`} className="tabular-nums text-emerald-600">
                    {shopPoints}P
                  </span>
                ) : null}
              </button>
            ) : null}
            {onOpenInventory ? (
              <button
                type="button"
                data-testid={`board-inventory-${member.id}`}
                aria-label={`${member.name} 보관함`}
                title={`${member.name} 보관함`}
                onClick={onOpenInventory}
                className="flex items-center gap-0.5 rounded-full bg-slate-100 px-1.5 py-1 text-[9.5px] font-extrabold text-slate-600 ring-1 ring-slate-200 transition active:scale-95"
              >
                <span aria-hidden>🎒</span>
                보관함
              </button>
            ) : null}
          </div>
        ) : null}
      </header>

      {member.role === 'child' ? <TierPanel member={member} /> : null}

      {tasks.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-5 text-center">
          <p className="text-[11px] font-semibold text-slate-400">이 날은 등록된 공부가 없어요</p>
          {canAdd ? (
            <button
              type="button"
              onClick={onAdd}
              className="mt-1.5 text-[11px] font-extrabold text-indigo-600 active:opacity-70"
            >
              + 오늘 공부 추가하기
            </button>
          ) : null}
          {/* 10차 1·3번 — 이제 추가 창 안에서 '하루만'과 '기본 목록 편집'을 골라요. */}
          <p className="mt-1 text-[8.5px] font-bold leading-tight text-slate-300">
            하루만 추가 · 기본 목록(매일·요일별) 편집을 여기서 골라요
          </p>
        </div>
      ) : (
        <ul className="space-y-1.5">
          {tasks.map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              canComplete={canComplete && task.member_id === member.id}
              canManage={canManage && task.member_id === member.id}
              onComplete={onComplete}
              onRevert={onRevert}
              onEdit={onEdit}
              onDelete={onDelete}
              onCopy={onCopy}
              onRequestCheck={onRequestCheck}
              onApprove={onApprove}
            />
          ))}
        </ul>
      )}
    </section>
  );
}
