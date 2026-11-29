import { useEffect, useState } from 'react';
import { cx } from '../lib/cx';
import type { PresetMeta } from '../lib/app-settings';
import { PlusIcon } from './icons';

/**
 * 📌 프리셋 목록 줄 — **옵션(관리자)** 과 **오늘 공부 추가 → 기본 목록 편집** 이 함께 씁니다.
 *
 * 11차 2번 — 두 곳의 프리셋 UI 가 따로 놀지 않도록 한 컴포넌트로 모았습니다.
 *   · 등록된 프리셋이 모두 보이고, 눌러서 그 프리셋의 목록을 봅니다(전환).
 *   · `+ 프리셋 추가` · 이름 저장 · 삭제 — 관리자도, 아이(일반) 계정도 쓸 수 있습니다.
 *     (저장은 부르는 쪽이 study.savePresetAction 으로 단일 가족 DB 에 합니다)
 *   · 지금 가족이 실제로 쓰는 프리셋에는 `사용 중`, 보고만 하는 프리셋에는 `보기` 가 붙습니다.
 *
 * testId 접두어(`idPrefix`)로 옵션 화면(`preset-…`)과 추가 창(`add-preset-…`)을 구분합니다.
 */
export interface PresetBarProps {
  presets: PresetMeta[];
  /** 지금 보고 고치는 프리셋 */
  viewKey: string;
  /** 가족이 함께 쓰는(적용 중인) 프리셋 */
  activeKey: string;
  /** 저장 중이면 버튼을 잠급니다. */
  busy?: boolean;
  onSelect: (key: string) => void;
  /** 만들었으면 true (입력칸을 닫습니다) */
  onCreate: (label: string) => Promise<boolean> | boolean;
  /** 이름을 바꿨으면 true */
  onRename: (label: string) => Promise<boolean> | boolean;
  /** 지웠으면 true */
  onDelete: () => Promise<boolean> | boolean;
  /** 관리자만 — 이 프리셋을 가족 전체에 적용 */
  onActivate?: () => void;
  /** 아래 한 줄 안내 */
  hint?: string;
  /** data-testid 접두어 (기본 `preset`) */
  idPrefix?: string;
}

export function PresetBar({
  presets,
  viewKey,
  activeKey,
  busy = false,
  onSelect,
  onCreate,
  onRename,
  onDelete,
  onActivate,
  hint,
  idPrefix = 'preset',
}: PresetBarProps) {
  const viewMeta = presets.find((preset) => preset.key === viewKey) ?? presets[0];
  const activeMeta = presets.find((preset) => preset.key === activeKey) ?? presets[0];

  const [newOpen, setNewOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [nameDraft, setNameDraft] = useState(viewMeta?.label ?? '');
  const [working, setWorking] = useState(false);

  // 다른 프리셋을 보거나 이름이 바뀌면 입력칸도 그 이름으로 맞춥니다.
  useEffect(() => {
    setNameDraft(viewMeta?.label ?? '');
  }, [viewMeta?.key, viewMeta?.label]);

  const run = async (task: () => Promise<boolean> | boolean) => {
    if (working || busy) return;
    setWorking(true);
    try {
      await task();
    } finally {
      setWorking(false);
    }
  };

  const create = () =>
    run(async () => {
      const label = newName.trim();
      if (!label) return false;
      const ok = await onCreate(label);
      if (ok) {
        setNewName('');
        setNewOpen(false);
      }
      return ok;
    });

  return (
    <div data-testid={`${idPrefix}-bar`}>
      <p className="text-[10px] font-extrabold tracking-wide text-slate-400">
        프리셋 — 눌러서 보고 고치기
      </p>

      <div className="mt-1.5 grid grid-cols-3 gap-1.5">
        {presets.map((preset) => {
          const selected = preset.key === viewKey;
          return (
            <button
              key={preset.key}
              type="button"
              data-testid={`${idPrefix}-${preset.key}`}
              onClick={() => onSelect(preset.key)}
              aria-pressed={selected}
              className={cx(
                'flex flex-col items-center gap-0.5 rounded-2xl py-2 text-[10.5px] font-extrabold ring-1 transition active:scale-95',
                selected
                  ? 'bg-indigo-600 text-white ring-indigo-600 shadow-lg shadow-indigo-500/25'
                  : 'bg-slate-50 text-slate-600 ring-slate-200',
              )}
            >
              <span className="text-[15px] leading-none" aria-hidden>
                {preset.emoji}
              </span>
              <span className="line-clamp-2 leading-tight">{preset.label}</span>
              {preset.key === activeKey ? (
                <span className={cx('text-[8px] font-bold', selected ? 'text-white/80' : 'text-indigo-500')}>
                  사용 중
                </span>
              ) : (
                <span className="text-[8px] font-bold opacity-60">보기</span>
              )}
            </button>
          );
        })}
      </div>

      {newOpen ? (
        <div className="mt-1.5 flex gap-1">
          <input
            data-testid={`${idPrefix}-new-name`}
            value={newName}
            maxLength={20}
            autoFocus
            onChange={(event) => setNewName(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') void create();
              if (event.key === 'Escape') setNewOpen(false);
            }}
            placeholder="새 프리셋 이름 (예: 주말, 시험 2주 전)"
            className="min-w-0 flex-1 rounded-xl bg-slate-50 px-2.5 py-2 text-[11px] font-bold text-slate-800 outline-none ring-1 ring-slate-200 placeholder:text-slate-300 focus:ring-indigo-300"
          />
          <button
            type="button"
            data-testid={`${idPrefix}-new-save`}
            disabled={busy || working}
            onClick={() => void create()}
            className="shrink-0 rounded-xl bg-indigo-600 px-3 py-2 text-[10.5px] font-extrabold text-white transition active:scale-95 disabled:opacity-50"
          >
            추가
          </button>
          <button
            type="button"
            data-testid={`${idPrefix}-new-cancel`}
            onClick={() => setNewOpen(false)}
            className="shrink-0 rounded-xl bg-white px-2.5 py-2 text-[10.5px] font-extrabold text-slate-500 ring-1 ring-slate-200"
          >
            취소
          </button>
        </div>
      ) : (
        <button
          type="button"
          data-testid={`${idPrefix}-new`}
          onClick={() => {
            setNewName('');
            setNewOpen(true);
          }}
          className="mt-1.5 flex w-full items-center justify-center gap-1 rounded-xl border border-dashed border-indigo-200 bg-indigo-50/50 py-1.5 text-[10.5px] font-extrabold text-indigo-600 transition active:scale-[0.99]"
        >
          <PlusIcon className="h-3 w-3" strokeWidth={2.6} />
          프리셋 추가
        </button>
      )}

      {/* 기본 3개(학기중·방학·시험기간)는 이름·삭제를 바꿀 수 없습니다. */}
      {viewMeta?.custom ? (
        <div data-testid={`${idPrefix}-manage`} className="mt-1.5 flex gap-1">
          <input
            data-testid={`${idPrefix}-rename`}
            value={nameDraft}
            maxLength={20}
            onChange={(event) => setNameDraft(event.target.value)}
            className="min-w-0 flex-1 rounded-xl bg-slate-50 px-2.5 py-1.5 text-[10.5px] font-bold text-slate-800 outline-none ring-1 ring-slate-200 focus:ring-indigo-300"
          />
          <button
            type="button"
            data-testid={`${idPrefix}-rename-save`}
            disabled={busy || working}
            onClick={() => void run(() => onRename(nameDraft.trim()))}
            className="shrink-0 rounded-xl bg-slate-900 px-2.5 py-1.5 text-[10px] font-extrabold text-white transition active:scale-95 disabled:opacity-50"
          >
            이름 저장
          </button>
          <button
            type="button"
            data-testid={`${idPrefix}-delete`}
            disabled={busy || working}
            onClick={() => void run(() => onDelete())}
            className="shrink-0 rounded-xl bg-rose-50 px-2.5 py-1.5 text-[10px] font-extrabold text-rose-500 ring-1 ring-rose-100 transition active:scale-95 disabled:opacity-50"
          >
            삭제
          </button>
        </div>
      ) : null}

      <p data-testid={`${idPrefix}-active`} className="mt-2 text-[9.5px] font-bold leading-relaxed text-slate-400">
        지금 <b className="font-extrabold text-indigo-600">{viewMeta?.label}</b> 목록을 고치고 있어요.
        실제로 쓰는 목록은 <b className="font-extrabold text-slate-600">{activeMeta?.label}</b> 이에요.
        {onActivate && viewKey !== activeKey ? (
          <button
            type="button"
            data-testid={`${idPrefix}-activate`}
            disabled={busy || working}
            onClick={() => void run(() => {
              onActivate();
              return true;
            })}
            className="ml-1 rounded-full bg-indigo-600 px-2 py-0.5 text-[9px] font-extrabold text-white active:scale-95 disabled:opacity-50"
          >
            이 프리셋 적용
          </button>
        ) : null}
      </p>

      {hint ? (
        <p data-testid={`${idPrefix}-hint`} className="mt-1 text-[9px] font-semibold leading-relaxed text-slate-400">
          {hint}
        </p>
      ) : null}
    </div>
  );
}
