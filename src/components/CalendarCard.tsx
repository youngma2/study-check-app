import { useEffect, useState } from 'react';
import {
  WEEKDAY_LABELS,
  addMonths,
  formatMonthTitle,
  formatWeekRange,
  fromISODate,
  holidayName,
  isSameMonth,
  monthGridDates,
  startOfMonth,
  toISODate,
  weekDates,
} from '../lib/date';
import { burstOnDate } from '../lib/app-settings';
import { cx } from '../lib/cx';
import { useStudy } from '../lib/study-context';
import { ChevronLeftIcon, ChevronRightIcon } from './icons';

export interface DayProgress {
  total: number;
  verified: number;
  pending: number;
}

/** 월간 달력 요일 머리글 — 주간 달력과 같은 월요일 시작(월 … 일) */
const WEEKDAY_HEADER = [...WEEKDAY_LABELS.slice(1), WEEKDAY_LABELS[0]];

type CalendarView = 'week' | 'month';

interface CalendarCardProps {
  weekStart: Date;
  selectedDate: string;
  today: string;
  /** 그 날짜의 진행률 — 주간·월간 어느 달을 봐도 같은 함수로 셈합니다. */
  progressFor: (dateIso: string) => DayProgress;
  onSelect: (dateIso: string) => void;
  onPrevWeek: () => void;
  onNextWeek: () => void;
  onToday: () => void;
}

/**
 * 📅 메인 달력 카드 — `주간` / `월간` 보기 전환 (9차 4번)
 *
 * · 위쪽 `[주간][월간]` 으로 주 단위·월 단위로 봅니다. 날짜를 누르면 그 날 공부가 열립니다.
 * · 두 보기 모두 같은 규칙으로 칠합니다 — 전체 대비 완료 막대, 🔥 버스트 타임, 공휴일·일요일 빨간 날짜.
 * · 주간은 월요일 시작 7칸, 월간은 그 달 1일이 든 주의 월요일부터 6주(42칸)입니다.
 *   앞뒤 달 날짜도 눌러 그 달로 넘어갈 수 있어 월 경계에서 끊기지 않습니다.
 * · 월간에서 보는 달(`monthCursor`)은 따로 기억하고, 날짜를 고르면 그 주가 주간 보기의 기준이 됩니다.
 */
export function CalendarCard({
  weekStart,
  selectedDate,
  today,
  progressFor,
  onSelect,
  onPrevWeek,
  onNextWeek,
  onToday,
}: CalendarCardProps) {
  const study = useStudy();
  const [view, setView] = useState<CalendarView>('week');
  /** 월간에서 보고 있는 달(1일) */
  const [monthCursor, setMonthCursor] = useState<Date>(() => startOfMonth(fromISODate(selectedDate)));

  /** 고른 날짜가 바뀌면(다른 달로 이동 등) 월간도 그 달을 따라갑니다. */
  useEffect(() => {
    const month = startOfMonth(fromISODate(selectedDate));
    setMonthCursor((prev) => (isSameMonth(prev, month) ? prev : month));
  }, [selectedDate]);

  const isMonth = view === 'month';
  const days = isMonth ? monthGridDates(monthCursor) : weekDates(weekStart);
  const infoOf = (iso: string) => progressFor(iso);

  /** 주간 보기의 그 주 공휴일만 아래에 적습니다(월간은 날짜 색으로 보여 줍니다). */
  const weekHolidays = weekDates(weekStart)
    .map((day) => ({ iso: toISODate(day), name: holidayName(toISODate(day)) }))
    .filter((item): item is { iso: string; name: string } => item.name !== null);

  const doneDays = days.filter((day) => {
    if (isMonth && !isSameMonth(day, monthCursor)) return false;
    const info = infoOf(toISODate(day));
    return info.total > 0 && info.verified === info.total;
  }).length;

  /** 이전/다음 — 주간은 그대로 한 주씩, 월간은 한 달씩 */
  const stepBack = () => {
    if (isMonth) setMonthCursor((prev) => addMonths(prev, -1));
    else onPrevWeek();
  };
  const stepForward = () => {
    if (isMonth) setMonthCursor((prev) => addMonths(prev, 1));
    else onNextWeek();
  };

  return (
    <section
      data-testid="calendar-card"
      className="rounded-[26px] bg-white p-3 shadow-card ring-1 ring-slate-900/5"
    >
      <div className="flex items-center gap-1.5">
        <div className="min-w-0 flex-1 pl-1">
          <p className="text-[13px] font-extrabold tracking-tight text-slate-900">{formatMonthTitle(isMonth ? monthCursor : weekStart)}</p>
          <p data-testid="calendar-subtitle" className="truncate text-[10px] font-semibold text-slate-400">
            {isMonth ? `완료 ${doneDays}일` : formatWeekRange(weekStart)}
          </p>
        </div>

        {/* 주간 ↔ 월간 */}
        <div data-testid="calendar-view-toggle" className="flex shrink-0 rounded-full bg-slate-100 p-0.5">
          {(['week', 'month'] as const).map((value) => (
            <button
              key={value}
              type="button"
              data-testid={`calendar-view-${value}`}
              aria-pressed={view === value}
              onClick={() => setView(value)}
              className={cx(
                'rounded-full px-2 py-1 text-[10px] font-extrabold leading-none transition',
                view === value ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-400',
              )}
            >
              {value === 'week' ? '주간' : '월간'}
            </button>
          ))}
        </div>

        <div className="flex shrink-0 items-center gap-0.5">
          <button
            type="button"
            aria-label={isMonth ? '이전 달' : '이전 주'}
            onClick={stepBack}
            className="grid h-7 w-7 place-items-center rounded-full text-slate-500 ring-1 ring-slate-200 transition hover:bg-slate-50 active:scale-90"
          >
            <ChevronLeftIcon className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            data-testid="calendar-today"
            onClick={onToday}
            className="h-7 rounded-full bg-indigo-50 px-2 text-[10.5px] font-extrabold text-indigo-600 ring-1 ring-indigo-100 transition active:scale-95"
          >
            오늘
          </button>
          <button
            type="button"
            aria-label={isMonth ? '다음 달' : '다음 주'}
            onClick={stepForward}
            className="grid h-7 w-7 place-items-center rounded-full text-slate-500 ring-1 ring-slate-200 transition hover:bg-slate-50 active:scale-90"
          >
            <ChevronRightIcon className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {isMonth ? (
        <div data-testid="month-grid" className="mt-2">
          <div className="grid grid-cols-7 gap-0.5">
            {WEEKDAY_HEADER.map((label, index) => (
              <span
                key={label}
                className={cx(
                  'pb-0.5 text-center text-[9px] font-bold',
                  index === WEEKDAY_HEADER.length - 1 ? 'text-rose-400' : 'text-slate-400',
                )}
              >
                {label}
              </span>
            ))}
          </div>
          <div className="mt-0.5 grid grid-cols-7 gap-0.5">
            {days.map((day) => {
              const iso = toISODate(day);
              const info = infoOf(iso);
              const selected = iso === selectedDate;
              const inMonth = isSameMonth(day, monthCursor);
              const holiday = holidayName(iso);
              const burst = burstOnDate(iso, study.appSettings);

              return (
                <button
                  key={iso}
                  type="button"
                  data-testid={`cal-day-${iso}`}
                  onClick={() => onSelect(iso)}
                  aria-pressed={selected}
                  aria-label={`${day.getMonth() + 1}월 ${day.getDate()}일 ${WEEKDAY_LABELS[day.getDay()]}요일${
                    holiday ? ` · ${holiday}` : ''
                  }`}
                  className={cx(
                    'relative flex flex-col items-center rounded-xl pb-1 pt-0.5 transition active:scale-95',
                    selected ? 'bg-indigo-50 ring-1 ring-indigo-200' : 'hover:bg-slate-50',
                    !inMonth && 'opacity-35',
                  )}
                >
                  <span className="flex items-center gap-0.5">
                    <span
                      className={cx(
                        'grid h-5 min-w-[20px] place-items-center rounded-full px-1 text-[11px] font-extrabold leading-none tabular-nums',
                        selected
                          ? 'bg-gradient-to-br from-indigo-500 to-violet-500 text-white'
                          : iso === today
                            ? 'bg-indigo-100 text-indigo-700'
                            : holiday || day.getDay() === 0
                              ? 'text-rose-600'
                              : 'text-slate-700',
                      )}
                    >
                      {day.getDate()}
                    </span>
                    {burst ? (
                      <span
                        data-testid={`burst-badge-${iso}`}
                        aria-label={`버스트 타임 · 경험치 ${study.burstFactorText}`}
                        className="text-[8px] leading-none"
                      >
                        🔥
                      </span>
                    ) : null}
                  </span>
                  {/* 10차 7번 — 공휴일은 빨간 날짜만이 아니라 **이름**도 작게 보여 줍니다(월간) */}
                  {holiday ? (
                    <span
                      data-testid={`holiday-name-${iso}`}
                      className={cx(
                        'mt-[1px] w-full truncate px-0.5 text-center text-[7px] font-extrabold leading-none',
                        selected ? 'text-white/85' : 'text-rose-500',
                      )}
                    >
                      {holiday}
                    </span>
                  ) : null}
                  <ProgressTrack info={info} selected={selected} />
                </button>
              );
            })}
          </div>
        </div>
      ) : (
        <div className="mt-2.5 grid grid-cols-7 gap-0.5">
          {days.map((day) => {
            const iso = toISODate(day);
            const info = infoOf(iso);
            const selected = iso === selectedDate;
            const isToday = iso === today;
            const isWeekend = day.getDay() === 0 || day.getDay() === 6;
            const isSunday = day.getDay() === 0;
            const holiday = holidayName(iso);
            const burst = burstOnDate(iso, study.appSettings);

            return (
              <button
                key={iso}
                type="button"
                data-testid={`week-day-${iso}`}
                onClick={() => onSelect(iso)}
                aria-pressed={selected}
                aria-label={`${day.getMonth() + 1}월 ${day.getDate()}일 ${WEEKDAY_LABELS[day.getDay()]}요일${
                  holiday ? ` · ${holiday}` : ''
                }`}
                className={cx(
                  'relative flex flex-col items-center gap-1 rounded-2xl pb-1.5 pt-1.5 transition active:scale-95',
                  selected
                    ? 'bg-gradient-to-b from-indigo-500 to-violet-500 text-white shadow-lg shadow-indigo-500/30'
                    : isToday
                      ? 'bg-indigo-50/60 text-slate-800 ring-1 ring-indigo-200'
                      : 'text-slate-800 hover:bg-slate-50',
                )}
              >
                {holiday ? (
                  <span
                    data-testid={`holiday-dot-${iso}`}
                    aria-hidden
                    className={cx(
                      'absolute right-1.5 top-1.5 h-1.5 w-1.5 rounded-full',
                      selected ? 'bg-white' : 'bg-rose-500',
                    )}
                  />
                ) : null}
                {burst ? (
                  <span
                    data-testid={`burst-badge-${iso}`}
                    aria-label={`버스트 타임 · 경험치 ${study.burstFactorText}`}
                    className={cx(
                      'absolute left-1 top-0.5 rounded-full px-0.5 text-[8px] leading-tight',
                      selected ? 'bg-white/25' : 'bg-orange-100',
                    )}
                  >
                    🔥
                  </span>
                ) : null}
                <span
                  className={cx(
                    'text-[9.5px] font-bold leading-none',
                    selected ? 'text-white/75' : holiday ? 'text-rose-500' : isWeekend ? 'text-rose-400' : 'text-slate-400',
                  )}
                >
                  {WEEKDAY_LABELS[day.getDay()]}
                </span>
                <span
                  className={cx(
                    'text-[15px] font-extrabold leading-none',
                    selected ? 'text-white' : holiday || isSunday ? 'text-rose-600' : 'text-slate-800',
                  )}
                >
                  {day.getDate()}
                </span>
                {/* 10차 7번 — 주간 달력도 공휴일 **이름**을 날짜 아래에 작게 (예: 신정 · 설날 · 성탄절) */}
                {holiday ? (
                  <span
                    data-testid={`holiday-name-${iso}`}
                    className={cx(
                      'w-full truncate px-0.5 text-center text-[7.5px] font-extrabold leading-none',
                      selected ? 'text-white/90' : 'text-rose-500',
                    )}
                  >
                    {holiday}
                  </span>
                ) : null}
                <ProgressTrack info={info} selected={selected} showToday={isToday} />
              </button>
            );
          })}
        </div>
      )}

      {!isMonth && weekHolidays.length > 0 ? (
        <p data-testid="week-holidays" className="mt-1.5 px-1 text-[9.5px] font-bold text-rose-500">
          {weekHolidays
            .map((item) => `${Number(item.iso.slice(5, 7))}/${Number(item.iso.slice(8, 10))} ${item.name}`)
            .join(' · ')}
        </p>
      ) : null}
    </section>
  );
}

/** 날짜 칸 아래 진행 막대 — 전체 대비 완료를 채우고, 100% 면 초록. */
function ProgressTrack({
  info,
  selected,
  showToday = false,
}: {
  info: DayProgress;
  selected: boolean;
  /** 주간 칸: 할 일이 없어도 오늘은 점을 찍습니다. */
  showToday?: boolean;
}) {
  const ratio = info.total === 0 ? 0 : info.verified / info.total;
  const started = info.total > 0 && info.verified > 0;
  const complete = info.total > 0 && info.verified === info.total;

  return (
    <span className="mt-0.5 flex h-1.5 w-5 items-center">
      {info.total > 0 ? (
        <span className={cx('h-1 w-full overflow-hidden rounded-full', selected ? 'bg-white/30' : 'bg-slate-200/80')}>
          <span
            className={cx(
              'block h-full rounded-full',
              selected
                ? started
                  ? 'bg-white'
                  : 'bg-white/50'
                : complete
                  ? 'bg-emerald-400'
                  : started
                    ? 'bg-indigo-400'
                    : 'bg-slate-300',
            )}
            style={{ width: started ? `${Math.max(ratio * 100, 18)}%` : '18%' }}
          />
        </span>
      ) : showToday ? (
        <span className={cx('mx-auto h-1 w-1 rounded-full', selected ? 'bg-white' : 'bg-indigo-300')} />
      ) : null}
    </span>
  );
}
