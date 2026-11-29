import { useEffect, useMemo, useState, type FormEvent, type ReactNode } from 'react';
import { cx } from '../lib/cx';
import { SUBJECTS } from '../lib/theme';
import {
  itemsForDay,
  itemsForMember,
  presetMetas,
  type RoutineItem,
  type RoutineKey,
} from '../lib/app-settings';
import { noteWithNeedParent, needParentOf } from '../lib/approval';
import { fromISODate } from '../lib/date';
import { defaultItemsForDay, routineFromHistory } from '../lib/defaults';
import { useStudy, type ActionResult, type PresetAction } from '../lib/study-context';
import type { Member, NewTaskInput, Task } from '../lib/types';
import { PresetBar } from './PresetBar';
import { Sheet } from './Sheet';

interface AddTaskSheetProps {
  open: boolean;
  onClose: () => void;
  members: Member[];
  actor: Member;
  defaultDate: string;
  defaultMemberId: string;
  editing: Task | null;
  onSave: (input: NewTaskInput, editingId?: string) => Promise<ActionResult>;
}

const inputClass =
  'w-full rounded-xl border-0 bg-slate-100 px-3.5 py-2.5 text-[13px] font-semibold text-slate-900 placeholder:font-medium placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/40';

/** 월요일부터 일요일 순서 */
const DAY_ORDER = [1, 2, 3, 4, 5, 6, 0];
const WEEKDAY_LABELS = ['일', '월', '화', '수', '목', '금', '토'];

type AddMode = 'once' | 'routine';

function FieldLabel({ children }: { children: ReactNode }) {
  return <p className="mb-1.5 px-0.5 text-[11px] font-bold text-slate-500">{children}</p>;
}

/**
 * 11차 3번 — `부모 확인` 체크 + 안내 문구.
 *
 * 학부모의 검사가 필요한 과목·숙제(예: 독서록)를 표시해 둡니다.
 * 체크하고 저장하면 아이 화면에는 `[확인 요청]`, 부모 화면에는 `[확인 완료]` 가 나오고,
 * 부모가 확인해야 완료·경험치가 들어갑니다(기존 needParent 흐름 그대로).
 */
function NeedParentCheck({
  testId,
  checked,
  onChange,
  compact = false,
}: {
  testId: string;
  checked: boolean;
  onChange: (next: boolean) => void;
  compact?: boolean;
}) {
  return (
    <label
      className={cx(
        'flex cursor-pointer items-start gap-2 rounded-xl ring-1 transition',
        compact ? 'px-2 py-1.5' : 'px-3 py-2',
        checked ? 'bg-amber-50 ring-amber-200' : 'bg-slate-50 ring-slate-200/80',
      )}
    >
      <input
        type="checkbox"
        data-testid={testId}
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="mt-0.5 h-4 w-4 shrink-0 accent-amber-500"
      />
      <span className="min-w-0">
        <span className={cx('block text-[11.5px] font-extrabold', checked ? 'text-amber-800' : 'text-slate-700')}>
          부모 확인
        </span>
        <span
          className={cx(
            'mt-0.5 block text-[9.5px] font-semibold leading-relaxed',
            checked ? 'text-amber-600' : 'text-slate-400',
          )}
        >
          학부모의 검사가 필요한 과목·숙제에 체크하세요. 아이가 [확인 요청]을 누르면 부모 화면에
          [확인 완료]가 뜨고, 부모님이 확인해야 완료·경험치가 들어가요.
        </span>
      </span>
    </label>
  );
}

/**
 * 📚 `오늘 공부 추가` 창 — 10차 1·3번
 *
 * 두 가지를 **탭으로 확실히 나눠** 보여 줍니다.
 *   ① `📅 하루만 추가` — 선택한 그 날짜에만 들어가는 1회성 항목
 *   ② `🔁 기본 목록 편집` — 매일·요일별로 **계속 반복**되는 기본 목록 추가·수정·삭제
 *
 * ②는 **아이(일반) 계정도 자기 계정에 대해 그대로** 쓸 수 있습니다.
 * (아이가 바꾼 목록은 가족 DB 한 곳에 저장돼 모든 폰에 똑같이 반영됩니다 — 10차 2번)
 *
 * 11차 2번 — ②안에 옵션(관리자)과 **같은 프리셋 줄(PresetBar)** 을 넣어,
 *   등록된 프리셋을 눌러 보고 고르고, `+ 프리셋 추가`·이름 저장·삭제까지 아이도 할 수 있게 했습니다.
 * 11차 3번 — ①·② 모두에 `부모 확인` 체크와 안내 문구를 넣어 학부모 검사가 필요한 항목을 표시합니다.
 */
export function AddTaskSheet({
  open,
  onClose,
  members,
  actor,
  defaultDate,
  defaultMemberId,
  editing,
  onSave,
}: AddTaskSheetProps) {
  const study = useStudy();
  const isChildView = actor.role === 'child';
  const [mode, setMode] = useState<AddMode>('once');
  const [memberId, setMemberId] = useState(defaultMemberId);
  const [subject, setSubject] = useState('math');
  const [title, setTitle] = useState('');
  const [date, setDate] = useState(defaultDate);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  /** 11차 3번 — 이 항목을 부모(관리자)가 확인해야 하는지 */
  const [needParent, setNeedParent] = useState(false);

  /* 🔁 기본 목록 편집 상태 */
  const [routineTitle, setRoutineTitle] = useState('');
  const [routineSubject, setRoutineSubject] = useState('etc');
  const [routineDays, setRoutineDays] = useState<number[]>([1, 2, 3, 4, 5]);
  const [routineNeedParent, setRoutineNeedParent] = useState(false);
  const [routineBusy, setRoutineBusy] = useState(false);
  const [routineNote, setRoutineNote] = useState<string | null>(null);
  const [routineError, setRoutineError] = useState<string | null>(null);
  const [inlineId, setInlineId] = useState<string | null>(null);
  const [inlineTitle, setInlineTitle] = useState('');
  /* 11차 2번 — 지금 보고 고치는 프리셋(실제 적용과는 별개) */
  const [viewPreset, setViewPreset] = useState<RoutineKey>(() => study.appSettings.activePreset);
  const [presetBusy, setPresetBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    setError(null);
    setRoutineError(null);
    setRoutineNote(null);
    setInlineId(null);
    setMode(editing ? 'once' : 'once');
    setViewPreset(study.appSettings.activePreset);
    setRoutineNeedParent(false);
    if (editing) {
      setMemberId(editing.member_id);
      setSubject(editing.subject);
      setTitle(editing.title);
      setDate(editing.due_date);
      setNeedParent(needParentOf(editing));
    } else {
      setMemberId(defaultMemberId);
      setSubject('math');
      setTitle('');
      setDate(defaultDate);
      setNeedParent(false);
    }
  }, [open, editing, defaultMemberId, defaultDate]);

  const presetList = useMemo(() => presetMetas(study.appSettings), [study.appSettings]);
  /** 지금 보고 있는 프리셋 — 다른 폰에서 지워졌으면 가족이 쓰는 프리셋으로 돌아갑니다. */
  const presetKey = presetList.some((preset) => preset.key === viewPreset)
    ? viewPreset
    : study.appSettings.activePreset;

  const selectedMember = members.find((member) => member.id === memberId) ?? members[0];
  /** 🔁 지금 보고 있는 사람의 기본 목록(지금 쓰는 프리셋) */
  const savedRoutine = useMemo(
    () => (selectedMember ? itemsForMember(study.appSettings, selectedMember.id, presetKey) : []),
    [study.appSettings, selectedMember, presetKey],
  );
  /** 아직 저장된 기본 목록이 없으면 **그동안 해 온 기록**에서 그대로 가져와 보여 줍니다. */
  const historyRoutine = useMemo(
    () => (selectedMember ? routineFromHistory(study.db.tasks, selectedMember.id) : []),
    [study.db.tasks, selectedMember],
  );
  /**
   * 11차 2번 — 지난 기록으로 채워 보여 주는 것은 **학기중** 프리셋 하나뿐입니다.
   * (방학·시험기간·직접 만든 프리셋은 '비어 있는 목록'이 그대로 보여야 합니다)
   */
  const historyForPreset = presetKey === 'semester' ? historyRoutine : [];
  const routineItems = savedRoutine.length > 0 ? savedRoutine : historyForPreset;
  const usingHistory = savedRoutine.length === 0 && historyForPreset.length > 0;

  const applyPreset = (presetTitle: string, presetSubject: string) => {
    setTitle(presetTitle);
    setSubject(presetSubject);
    setError(null);
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (saving) return;
    const trimmed = title.trim();
    if (!trimmed) {
      setError('무엇을 공부하는지 적어 주세요.');
      return;
    }
    setSaving(true);
    try {
      const note = editing
        ? noteWithNeedParent(editing.note, needParent) ?? ''
        : noteWithNeedParent(undefined, needParent);
      const result = await onSave(
        { member_id: memberId, title: trimmed, subject, due_date: date, note },
        editing?.id,
      );
      if (!result.ok) {
        setError(result.error ?? '저장하지 못했어요.');
        return;
      }
      onClose();
    } finally {
      setSaving(false);
    }
  };

  /* ------------------------------------------------ 🔁 기본 목록 저장 */

  const saveRoutine = async (items: RoutineItem[], message: string) => {
    if (!selectedMember || routineBusy) return false;
    setRoutineBusy(true);
    setRoutineError(null);
    const result = await study.saveRoutineItems(selectedMember.id, items, presetKey);
    setRoutineBusy(false);
    if (!result.ok) {
      setRoutineError(result.error ?? '기본 목록을 저장하지 못했어요.');
      return false;
    }
    setRoutineNote(
      result.localOnly
        ? '이 폰에만 저장했어요 · 가족 폰까지 함께 쓰려면 부모님이 SQL을 한 번 실행해 주세요'
        : message,
    );
    return true;
  };

  const addRoutineItem = async () => {
    const text = routineTitle.trim();
    if (!text) {
      setRoutineError('기본 목록에 넣을 공부를 적어 주세요.');
      return;
    }
    if (routineDays.length === 0) {
      setRoutineError('반복할 요일을 하나 이상 골라 주세요.');
      return;
    }
    const item: RoutineItem = {
      id: `ri_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 5)}`,
      title: text,
      subject: routineSubject,
      days: [...routineDays].sort((a, b) => a - b),
      order: routineItems.length,
      ...(routineNeedParent ? { needParent: true } : {}),
    };
    const saved = await saveRoutine([...routineItems, item], `'${text}' 을(를) 기본 목록에 넣었어요`);
    if (saved) {
      setRoutineTitle('');
      setRoutineSubject('etc');
      setRoutineNeedParent(false);
    }
  };

  const toggleRoutineDay = (item: RoutineItem, day: number) => {
    const days = item.days.includes(day) ? item.days.filter((value) => value !== day) : [...item.days, day];
    void saveRoutine(
      routineItems.map((entry) =>
        entry.id === item.id ? { ...entry, days: days.sort((a, b) => a - b) } : entry,
      ),
      `${item.title} · 반복 요일을 바꿨어요`,
    );
  };

  const changeRoutineSubject = (item: RoutineItem, next: string) => {
    if (next === item.subject) return;
    void saveRoutine(
      routineItems.map((entry) => (entry.id === item.id ? { ...entry, subject: next } : entry)),
      '과목을 바꿨어요',
    );
  };

  /** 11차 3번 — 목록의 한 줄을 `부모 확인` 항목으로 켜고 끕니다. */
  const toggleRoutineNeedParent = (item: RoutineItem) => {
    void saveRoutine(
      routineItems.map((entry) =>
        entry.id === item.id ? { ...entry, needParent: entry.needParent ? undefined : true } : entry,
      ),
      item.needParent ? `${item.title} · 부모 확인을 껐어요` : `${item.title} · 부모 확인 항목으로 바꿨어요`,
    );
  };

  /* ------------------------------------------------ 📌 프리셋 (11차 2번) */

  const runPresetAction = async (action: PresetAction, message: string): Promise<boolean> => {
    if (presetBusy) return false;
    setPresetBusy(true);
    setRoutineError(null);
    const result = await study.savePresetAction(action);
    setPresetBusy(false);
    if (!result.ok) {
      setRoutineError(result.error ?? '프리셋을 저장하지 못했어요.');
      return false;
    }
    if (result.key) setViewPreset(result.key);
    setRoutineNote(
      result.localOnly
        ? '이 폰에만 저장했어요 · 가족 폰까지 함께 쓰려면 부모님이 SQL을 한 번 실행해 주세요'
        : message,
    );
    return true;
  };

  const saveInlineTitle = async (item: RoutineItem) => {
    const text = inlineTitle.trim();
    if (!text) {
      setRoutineError('제목을 적어 주세요.');
      return;
    }
    const saved = await saveRoutine(
      routineItems.map((entry) => (entry.id === item.id ? { ...entry, title: text } : entry)),
      '제목을 바꿨어요',
    );
    if (saved) setInlineId(null);
  };

  const removeRoutineItem = (item: RoutineItem) => {
    void saveRoutine(
      routineItems.filter((entry) => entry.id !== item.id),
      `'${item.title}' 을(를) 기본 목록에서 지웠어요`,
    );
  };

  const moveRoutineItem = (item: RoutineItem, delta: number) => {
    const index = routineItems.findIndex((entry) => entry.id === item.id);
    if (index < 0) return;
    const next = [...routineItems];
    const target = index + delta;
    if (target < 0 || target >= next.length) return;
    [next[index], next[target]] = [next[target], next[index]];
    void saveRoutine(next.map((entry, order) => ({ ...entry, order })), '순서를 바꿨어요');
  };

  /** 📅 지금 보는 날짜에 이 기본 목록(그 요일)을 한 번 넣습니다. */
  const fillThisDate = async () => {
    if (!selectedMember || saving) return;
    const weekday = fromISODate(date).getDay();
    const routine =
      savedRoutine.length > 0
        ? itemsForDay(study.appSettings, selectedMember.id, weekday, presetKey)
        : historyForPreset;
    const items = defaultItemsForDay(study.db.tasks, selectedMember, date, routine, true);
    if (items.length === 0) {
      setRoutineNote(
        routine.length === 0
          ? '이 요일에 반복하기로 한 기본 목록이 없어요 · 위에서 요일을 골라 추가해 주세요'
          : '이 날짜에는 이미 기본 목록이 다 들어 있어요',
      );
      return;
    }
    setSaving(true);
    let added = 0;
    let firstError: string | undefined;
    for (const item of items) {
      const result = await onSave({
        member_id: selectedMember.id,
        title: item.title,
        subject: item.subject,
        due_date: date,
        note: item.needParent ? JSON.stringify({ needParent: true }) : undefined,
      });
      if (result.ok) added += 1;
      else firstError = firstError ?? result.error;
    }
    setSaving(false);
    setRoutineNote(
      added > 0
        ? `${Number(date.slice(5, 7))}월 ${Number(date.slice(8, 10))}일에 기본 목록 ${added}개를 넣었어요`
        : firstError ?? '기본 목록을 넣지 못했어요',
    );
  };

  return (
    <Sheet
      open={open}
      onClose={onClose}
      title={editing ? '공부 항목 수정' : '공부 추가'}
      subtitle={
        editing
          ? '이 항목의 이름·과목·날짜를 고칩니다.'
          : '하루만 넣을지, 매일 반복할 기본 목록에 넣을지 골라 주세요.'
      }
    >
      {!editing ? (
        <div data-testid="add-mode-tabs" className="mb-4 grid grid-cols-2 gap-1.5 rounded-2xl bg-slate-100 p-1">
          <button
            type="button"
            data-testid="add-mode-once"
            aria-pressed={mode === 'once'}
            onClick={() => {
              setMode('once');
              setError(null);
            }}
            className={cx(
              'flex flex-col items-center gap-0.5 rounded-xl px-2 py-2 transition active:scale-[0.98]',
              mode === 'once' ? 'bg-white shadow-sm ring-1 ring-indigo-200' : 'text-slate-500',
            )}
          >
            <span className={cx('text-[11.5px] font-extrabold', mode === 'once' ? 'text-indigo-700' : 'text-slate-500')}>
              📅 하루만 추가
            </span>
            <span className="text-[8.5px] font-bold leading-tight text-slate-400">선택한 그 날짜에만</span>
          </button>
          <button
            type="button"
            data-testid="add-mode-routine"
            aria-pressed={mode === 'routine'}
            onClick={() => {
              setMode('routine');
              setRoutineNote(null);
              setRoutineError(null);
            }}
            className={cx(
              'flex flex-col items-center gap-0.5 rounded-xl px-2 py-2 transition active:scale-[0.98]',
              mode === 'routine' ? 'bg-white shadow-sm ring-1 ring-emerald-200' : 'text-slate-500',
            )}
          >
            <span
              className={cx('text-[11.5px] font-extrabold', mode === 'routine' ? 'text-emerald-700' : 'text-slate-500')}
            >
              🔁 기본 목록 편집
            </span>
            <span className="text-[8.5px] font-bold leading-tight text-slate-400">매일·요일별 계속 반복</span>
          </button>
        </div>
      ) : null}

      {mode === 'once' ? (
        <form onSubmit={handleSubmit} className="space-y-4">
          <div data-testid="add-once-notice" className="rounded-xl bg-indigo-50 px-3 py-2 ring-1 ring-indigo-100">
            <p className="text-[11.5px] font-extrabold leading-snug text-indigo-700">
              하루만 추가 (1회성) · 고른 날짜에만 들어가요
            </p>
            <p className="mt-0.5 text-[9.5px] font-semibold leading-relaxed text-indigo-500">
              매일·요일별로 계속 반복하려면 위 <b className="font-extrabold">🔁 기본 목록 편집</b> 탭을 눌러 주세요.
            </p>
          </div>

          <div>
            <FieldLabel>누구 공부인가요?</FieldLabel>
            {isChildView ? (
              <div className="flex items-center gap-2 rounded-xl bg-slate-100 px-3 py-2.5">
                <span className="text-base" aria-hidden>
                  {actor.emoji}
                </span>
                <span className="text-[13px] font-extrabold text-slate-800">{actor.name} (내 공부)</span>
              </div>
            ) : (
              <div className="grid grid-cols-2 gap-1.5">
                {members.map((member) => (
                  <button
                    key={member.id}
                    type="button"
                    disabled={Boolean(editing)}
                    onClick={() => setMemberId(member.id)}
                    className={cx(
                      'flex items-center justify-center gap-1.5 rounded-xl px-2 py-2.5 text-[12.5px] font-extrabold transition active:scale-[0.98] disabled:opacity-60',
                      memberId === member.id
                        ? 'bg-indigo-600 text-white shadow-sm shadow-indigo-600/30'
                        : 'bg-slate-100 text-slate-600',
                    )}
                  >
                    <span aria-hidden>{member.emoji}</span>
                    {member.name}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div>
            <FieldLabel>과목</FieldLabel>
            <div className="flex flex-wrap gap-1.5">
              {SUBJECTS.map((item) => (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => setSubject(item.key)}
                  className={cx(
                    'rounded-full px-3 py-1.5 text-[11.5px] font-bold ring-1 transition active:scale-95',
                    subject === item.key
                      ? 'bg-slate-900 text-white ring-slate-900'
                      : 'bg-white text-slate-500 ring-slate-200',
                  )}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <FieldLabel>무엇을 하나요?</FieldLabel>
            <input
              value={title}
              onChange={(event) => {
                setTitle(event.target.value);
                setError(null);
              }}
              placeholder="예) 문제집과 오답 노트"
              maxLength={60}
              className={inputClass}
              autoFocus={!editing}
            />
            {selectedMember && selectedMember.presets.length > 0 ? (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {selectedMember.presets.map((preset) => (
                  <button
                    key={preset.title}
                    type="button"
                    onClick={() => applyPreset(preset.title, preset.subject)}
                    className="rounded-full bg-slate-50 px-2.5 py-1 text-[10.5px] font-bold text-slate-500 ring-1 ring-slate-200 transition hover:bg-slate-100 active:scale-95"
                  >
                    + {preset.title}
                  </button>
                ))}
              </div>
            ) : null}
          </div>

          <div>
            <FieldLabel>날짜</FieldLabel>
            <input
              type="date"
              value={date}
              onChange={(event) => setDate(event.target.value)}
              className={cx(inputClass, 'appearance-none')}
            />
          </div>

          <div>
            <FieldLabel>학부모 검사</FieldLabel>
            <NeedParentCheck testId="add-need-parent" checked={needParent} onChange={setNeedParent} />
          </div>

          {error ? (
            <p className="rounded-xl bg-rose-50 px-3 py-2 text-[11px] font-bold text-rose-600">{error}</p>
          ) : null}

          <button
            type="submit"
            data-testid="save-task"
            disabled={saving}
            className="w-full rounded-2xl bg-indigo-600 py-3.5 text-[13px] font-extrabold text-white shadow-float transition active:scale-[0.99] disabled:opacity-60"
          >
            {saving ? '저장 중…' : editing ? '수정 저장' : '이 날짜에만 추가'}
          </button>
        </form>
      ) : (
        <div data-testid="add-routine-editor" className="space-y-3">
          <div data-testid="add-routine-notice" className="rounded-xl bg-emerald-50 px-3 py-2 ring-1 ring-emerald-100">
            <p className="text-[11.5px] font-extrabold leading-snug text-emerald-800">
              기본 목록 (매일·요일별 반복)
            </p>
            <p className="mt-0.5 text-[9.5px] font-semibold leading-relaxed text-emerald-600">
              여기에 넣은 공부는 고른 요일마다 계속 다시 씁니다. 이미 지난 날짜의 기록은 바뀌지 않아요.
            </p>
          </div>

          {/* 11차 2번 — 옵션(관리자) 페이지와 같은 프리셋 줄. 아이도 추가·이름 저장·삭제할 수 있어요. */}
          <div className="rounded-2xl bg-white p-2 ring-1 ring-slate-900/5">
            <PresetBar
              idPrefix="add-preset"
              presets={presetList}
              viewKey={presetKey}
              activeKey={study.appSettings.activePreset}
              busy={presetBusy}
              onSelect={(key) => {
                setViewPreset(key);
                setInlineId(null);
                setRoutineNote(null);
                setRoutineError(null);
              }}
              onCreate={(label) => runPresetAction({ kind: 'create', label }, `'${label}' 프리셋을 만들었어요`)}
              onRename={(label) =>
                runPresetAction({ kind: 'rename', key: presetKey, label }, '프리셋 이름을 바꿨어요')
              }
              onDelete={() => {
                const target = presetList.find((preset) => preset.key === presetKey);
                if (!window.confirm(`'${target?.label ?? '이'}' 프리셋을 지울까요? 안에 넣어 둔 목록도 함께 사라져요.`)) {
                  return false;
                }
                return runPresetAction({ kind: 'delete', key: presetKey }, '프리셋을 지웠어요');
              }}
              onActivate={
                isChildView
                  ? undefined
                  : () => void runPresetAction({ kind: 'use', key: presetKey }, '이 프리셋을 가족 목록으로 적용했어요')
              }
              hint={
                isChildView
                  ? '프리셋은 가족 DB 한 곳에 저장돼 모든 폰이 함께 씁니다. 가족 전체에 적용하는 일은 부모님만 해요.'
                  : '프리셋은 가족 DB 한 곳에 저장돼 모든 폰이 함께 씁니다.'
              }
            />
          </div>

          <div>
            <FieldLabel>누구 기본 목록인가요?</FieldLabel>
            {isChildView ? (
              <div className="flex items-center gap-2 rounded-xl bg-slate-100 px-3 py-2.5">
                <span className="text-base" aria-hidden>
                  {actor.emoji}
                </span>
                <span className="text-[13px] font-extrabold text-slate-800">{actor.name} (내 기본 목록)</span>
              </div>
            ) : (
              <div className="grid grid-cols-2 gap-1.5">
                {members.map((member) => (
                  <button
                    key={member.id}
                    type="button"
                    onClick={() => setMemberId(member.id)}
                    className={cx(
                      'flex items-center justify-center gap-1.5 rounded-xl px-2 py-2.5 text-[12.5px] font-extrabold transition active:scale-[0.98]',
                      memberId === member.id
                        ? 'bg-emerald-600 text-white shadow-sm shadow-emerald-600/30'
                        : 'bg-slate-100 text-slate-600',
                    )}
                  >
                    <span aria-hidden>{member.emoji}</span>
                    {member.name}
                  </button>
                ))}
              </div>
            )}
          </div>

          {usingHistory ? (
            <p data-testid="routine-history-note" className="rounded-xl bg-amber-50 px-2.5 py-1.5 text-[9.5px] font-bold leading-relaxed text-amber-800 ring-1 ring-amber-100">
              지금까지 해 온 기록에서 가져온 목록이에요. 여기서 고치면 그대로 기본 목록으로 저장돼요.
            </p>
          ) : null}

          <div data-testid="routine-list" className="space-y-1.5">
            {routineItems.length === 0 ? (
              <p className="rounded-xl bg-slate-50 px-3 py-3 text-[10.5px] font-semibold text-slate-400">
                아직 기본 목록이 비어 있어요. 아래에서 하나씩 넣어 보세요.
              </p>
            ) : (
              routineItems.map((item) => (
                <div
                  key={item.id}
                  data-testid={`routine-item-${item.id}`}
                  className="rounded-xl bg-slate-50 px-2 py-1.5 ring-1 ring-slate-200/70"
                >
                  <div className="flex items-center gap-1">
                    {inlineId === item.id ? (
                      <>
                        <input
                          value={inlineTitle}
                          autoFocus
                          maxLength={60}
                          onChange={(event) => setInlineTitle(event.target.value)}
                          onKeyDown={(event) => {
                            if (event.key === 'Enter') void saveInlineTitle(item);
                            if (event.key === 'Escape') setInlineId(null);
                          }}
                          className="min-w-0 flex-1 rounded-lg bg-white px-2 py-1 text-[11.5px] font-bold text-slate-800 outline-none ring-1 ring-emerald-300"
                        />
                        <button
                          type="button"
                          onClick={() => void saveInlineTitle(item)}
                          className="shrink-0 rounded-full bg-emerald-600 px-2 py-1 text-[9px] font-extrabold text-white active:scale-95"
                        >
                          확인
                        </button>
                        <button
                          type="button"
                          aria-label="수정 취소"
                          onClick={() => setInlineId(null)}
                          className="grid h-5 w-5 shrink-0 place-items-center rounded-full bg-white text-slate-400 ring-1 ring-slate-200 active:scale-90"
                        >
                          ✕
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          type="button"
                          data-testid={`routine-title-${item.id}`}
                          onClick={() => {
                            setInlineId(item.id);
                            setInlineTitle(item.title);
                          }}
                          title="눌러서 바로 고치기"
                          className="min-w-0 flex-1 truncate rounded-lg py-0.5 text-left text-[11.5px] font-bold text-slate-700 active:scale-[0.99]"
                        >
                          {item.title}
                          {item.needParent ? (
                            <span className="ml-1 rounded-full bg-amber-50 px-1 py-0.5 text-[8px] font-extrabold text-amber-700 ring-1 ring-amber-200/80">
                              부모 확인
                            </span>
                          ) : null}
                        </button>
                        <button
                          type="button"
                          aria-label={`${item.title} 위로`}
                          onClick={() => moveRoutineItem(item, -1)}
                          className="grid h-5 w-5 place-items-center rounded-full bg-white text-[9px] font-extrabold text-slate-400 ring-1 ring-slate-200 active:scale-90"
                        >
                          ↑
                        </button>
                        <button
                          type="button"
                          aria-label={`${item.title} 아래로`}
                          onClick={() => moveRoutineItem(item, 1)}
                          className="grid h-5 w-5 place-items-center rounded-full bg-white text-[9px] font-extrabold text-slate-400 ring-1 ring-slate-200 active:scale-90"
                        >
                          ↓
                        </button>
                        <button
                          type="button"
                          data-testid={`routine-delete-${item.id}`}
                          aria-label={`${item.title} 삭제`}
                          onClick={() => removeRoutineItem(item)}
                          className="grid h-5 w-5 place-items-center rounded-full bg-white text-[10px] font-extrabold text-rose-400 ring-1 ring-rose-100 active:scale-90"
                        >
                          ✕
                        </button>
                      </>
                    )}
                  </div>
                  <div className="mt-1 flex flex-wrap items-center gap-0.5">
                    {DAY_ORDER.map((day) => {
                      const on = item.days.includes(day);
                      return (
                        <button
                          key={day}
                          type="button"
                          data-testid={`routine-day-${item.id}-${day}`}
                          aria-pressed={on}
                          aria-label={`${item.title} ${WEEKDAY_LABELS[day]}요일 ${on ? '끄기' : '켜기'}`}
                          onClick={() => toggleRoutineDay(item, day)}
                          className={cx(
                            'h-5 w-5 rounded-md text-[9px] font-extrabold ring-1 transition active:scale-90',
                            on ? 'bg-emerald-600 text-white ring-emerald-600' : 'bg-white text-slate-300 ring-slate-200',
                          )}
                        >
                          {WEEKDAY_LABELS[day]}
                        </button>
                      );
                    })}
                    <select
                      data-testid={`routine-subject-${item.id}`}
                      value={item.subject}
                      onChange={(event) => changeRoutineSubject(item, event.target.value)}
                      aria-label={`${item.title} 과목`}
                      className="ml-0.5 rounded-md bg-white px-1 py-0.5 text-[8.5px] font-extrabold text-slate-500 ring-1 ring-slate-200"
                    >
                      {SUBJECTS.map((entry) => (
                        <option key={entry.key} value={entry.key}>
                          {entry.label}
                        </option>
                      ))}
                    </select>
                    {/* 11차 3번 — 목록의 이 항목을 `부모 확인` 으로 켜고 끄기 */}
                    <button
                      type="button"
                      data-testid={`routine-need-${item.id}-toggle`}
                      onClick={() => toggleRoutineNeedParent(item)}
                      aria-pressed={item.needParent === true}
                      className={cx(
                        'rounded-full px-1.5 py-0.5 text-[8.5px] font-extrabold ring-1 transition active:scale-95',
                        item.needParent
                          ? 'bg-amber-100 text-amber-700 ring-amber-200'
                          : 'bg-white text-slate-400 ring-slate-200',
                      )}
                    >
                      부모 확인 {item.needParent ? '켬' : '끔'}
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="rounded-2xl bg-white p-2 ring-1 ring-emerald-200/70">
            <FieldLabel>기본 목록에 추가</FieldLabel>
            <input
              data-testid="routine-new-title"
              value={routineTitle}
              onChange={(event) => {
                setRoutineTitle(event.target.value);
                setRoutineError(null);
              }}
              placeholder="예) 영어 단어 5개 외우기"
              maxLength={60}
              className={inputClass}
            />
            <div className="mt-1.5 flex flex-wrap items-center gap-1">
              <select
                data-testid="routine-new-subject"
                value={routineSubject}
                onChange={(event) => setRoutineSubject(event.target.value)}
                aria-label="새 기본 목록 과목"
                className="rounded-lg bg-slate-100 px-1.5 py-1 text-[10px] font-extrabold text-slate-600"
              >
                {SUBJECTS.map((entry) => (
                  <option key={entry.key} value={entry.key}>
                    {entry.label}
                  </option>
                ))}
              </select>
              {DAY_ORDER.map((day) => {
                const on = routineDays.includes(day);
                return (
                  <button
                    key={day}
                    type="button"
                    data-testid={`routine-new-day-${day}`}
                    aria-pressed={on}
                    onClick={() =>
                      setRoutineDays((prev) =>
                        prev.includes(day) ? prev.filter((value) => value !== day) : [...prev, day],
                      )
                    }
                    className={cx(
                      'h-6 w-6 rounded-lg text-[10px] font-extrabold ring-1 transition active:scale-90',
                      on ? 'bg-emerald-600 text-white ring-emerald-600' : 'bg-white text-slate-400 ring-slate-200',
                    )}
                  >
                    {WEEKDAY_LABELS[day]}
                  </button>
                );
              })}
            </div>
            {/* 11차 3번 — 새로 넣을 항목도 `부모 확인` 으로 표시할 수 있습니다. */}
            <div className="mt-1.5">
              <NeedParentCheck
                testId="routine-new-need"
                compact
                checked={routineNeedParent}
                onChange={setRoutineNeedParent}
              />
            </div>
            <button
              type="button"
              data-testid="routine-add"
              disabled={routineBusy}
              onClick={() => void addRoutineItem()}
              className="mt-2 w-full rounded-xl bg-emerald-600 py-2.5 text-[12px] font-extrabold text-white shadow-sm transition active:scale-[0.99] disabled:opacity-60"
            >
              {routineBusy ? '저장 중…' : '+ 기본 목록에 계속 추가'}
            </button>
          </div>

          {routineError ? (
            <p className="rounded-xl bg-rose-50 px-3 py-2 text-[11px] font-bold text-rose-600">{routineError}</p>
          ) : null}
          {routineNote ? (
            <p data-testid="routine-note" className="rounded-xl bg-slate-100 px-3 py-2 text-[10.5px] font-bold text-slate-600">
              {routineNote}
            </p>
          ) : null}

          <div className="flex gap-1.5">
            <button
              type="button"
              data-testid="routine-fill-date"
              disabled={saving}
              onClick={() => void fillThisDate()}
              className="flex-1 rounded-2xl bg-slate-900 py-3 text-[11.5px] font-extrabold text-white transition active:scale-[0.99] disabled:opacity-60"
            >
              이 날짜에 기본 목록 넣기
            </button>
            <button
              type="button"
              data-testid="routine-close"
              onClick={onClose}
              className="rounded-2xl bg-slate-100 px-4 py-3 text-[11.5px] font-extrabold text-slate-600 transition active:scale-[0.99]"
            >
              닫기
            </button>
          </div>
        </div>
      )}
    </Sheet>
  );
}
