/**
 * '기본 목록' — 고른 날짜에 그 아이가 원래 하던 공부를 한 번에 넣습니다.
 *
 * 요일마다 하는 공부가 다르므로, 그 아이의 지난 기록에서 **같은 요일 패턴**의 가장 최근 하루를 찾아
 * 그날 항목을 그대로 가져옵니다. 가족마다 다른 항목을 코드에 적어 두지 않아도 되고,
 * 아이가 실제로 해 온 목록이 기준이 됩니다.
 *
 *   · 토요일        → 지난 토요일
 *   · 월·수·금      → 지난 월·수·금 중 가장 최근 날 (격주인 '상담' 같은 항목은 빼고)
 *   · 화·목         → 지난 화·목 중 가장 최근 날
 *   · 지난 기록이 없으면 → 그 아이의 빠른 추가 항목(presets)
 *
 * 일요일·공휴일(쉬는 날)은 호출하는 쪽에서 먼저 걸러 냅니다.
 */

import { fromISODate, koreaTodayISO } from './date';
import { mergeRoutineItems, type RoutineItem } from './app-settings';
import { isXpHiddenTask } from './season';
import { isShopTask } from './shop';
import type { Member, Task } from './types';

/** 요일 패턴에 따라 다시 넣지 않는 항목 (격주로 하는 것) — 제목에 이 말이 들어가면 건너뜁니다. */
const BIWEEKLY_HINTS = ['상담'];

export interface DefaultListItem {
  title: string;
  subject: string;
  /** 부모(관리자) 확인이 필요한 항목인지 */
  needParent?: boolean;
}

/** 그 날짜가 어떤 요일 묶음에 속하는지. 일요일은 빈 배열(쉬는 날). */
export function patternDaysFor(iso: string): number[] {
  const day = fromISODate(iso).getDay();
  if (day === 6) return [6];
  if (day === 1 || day === 3 || day === 5) return [1, 3, 5];
  if (day === 2 || day === 4) return [2, 4];
  return [];
}

function keyOf(item: { title: string; subject: string }): string {
  return `${item.title.trim()}::${item.subject}`;
}

function isBiweekly(title: string): boolean {
  return BIWEEKLY_HINTS.some((hint) => title.includes(hint));
}

/**
 * 그 아이의 지난 기록에서 같은 요일 패턴의 가장 최근 하루 항목을 고릅니다.
 * (대상 날짜에 이미 있는 항목은 빼고 돌려줍니다)
 *
 * ⚙️ 옵션에서 그 아이·그 요일의 '기본 공부 목록'을 정해 두었으면 그것을 먼저 씁니다(④).
 *    프리셋 항목은 적용 요일(days)과 순서(order)를 가집니다.
 *    정해 둔 목록이 없고 예전처럼 지난 기록을 쓰도록 허용했을 때만 기록·빠른 추가 항목으로 넘어갑니다.
 */
export function defaultItemsForDay(
  tasks: Task[],
  member: Member,
  targetIso: string,
  routineItems?: RoutineItem[],
  allowHistoryFallback = true,
): DefaultListItem[] {
  const pattern = patternDaysFor(targetIso);
  // 상점 장부(상품·포인트)는 공부 목록이 아니므로 처음부터 뺍니다.
  const mine = tasks.filter((task) => task.member_id === member.id && !isShopTask(task));

  const taken = new Set(
    mine.filter((task) => task.due_date === targetIso).map((task) => keyOf(task)),
  );

  if (routineItems && routineItems.length > 0) {
    return routineItems
      .filter((item) => item.days.length === 0 || item.days.includes(fromISODate(targetIso).getDay()))
      .sort((a, b) => a.order - b.order)
      .map((item) => ({ title: item.title, subject: item.subject, ...(item.needParent ? { needParent: true } : {}) }))
      .filter((item) => !taken.has(keyOf(item)));
  }
  if (!allowHistoryFallback) return [];

  const picked: DefaultListItem[] = [];
  const seen = new Set<string>();

  const historyDates = Array.from(
    new Set(
      mine
        .filter((task) => task.due_date < targetIso && pattern.includes(fromISODate(task.due_date).getDay()))
        .map((task) => task.due_date),
    ),
  ).sort();
  const latest = historyDates[historyDates.length - 1];

  if (latest) {
    // 월·수·금 묶음에는 격주 항목이 섞여 있으므로 빼고 가져옵니다.
    const dropBiweekly = pattern.length === 3;
    for (const task of mine.filter((task) => task.due_date === latest)) {
      if (dropBiweekly && isBiweekly(task.title)) continue;
      const key = keyOf(task);
      if (seen.has(key)) continue;
      seen.add(key);
      picked.push({ title: task.title, subject: task.subject });
    }
  }

  if (picked.length === 0) {
    for (const preset of member.presets ?? []) {
      const key = keyOf(preset);
      if (seen.has(key)) continue;
      seen.add(key);
      picked.push({ title: preset.title, subject: preset.subject });
    }
  }

  return picked.filter((item) => !taken.has(keyOf(item)));
}


/* ------------------------------------------------------------------ */
/* 📚 지난 기록에서 기본 목록 만들기                                     */
/* ------------------------------------------------------------------ */

/** 월요일부터 일요일 순서 */
const DAY_ORDER = [1, 2, 3, 4, 5, 6, 0];

/** 그 요일(0=일 … 6=토)에 실제로 해 온 가장 최근 하루의 항목들 */
export function itemsFromHistory(tasks: Task[], memberId: string, weekday: number): RoutineItem[] {
  const today = koreaTodayISO();
  const mine = tasks.filter(
    (task) =>
      task.member_id === memberId &&
      !isXpHiddenTask(task) &&
      task.due_date <= today &&
      fromISODate(task.due_date).getDay() === weekday,
  );
  if (mine.length === 0) return [];
  const latest = mine.map((task) => task.due_date).sort()[mine.length - 1];
  const seen = new Set<string>();
  const items: RoutineItem[] = [];
  for (const task of mine.filter((item) => item.due_date === latest)) {
    const key = `${task.title}::${task.subject}`;
    if (seen.has(key)) continue;
    seen.add(key);
    items.push({
      id: `hi_${task.id}`,
      title: task.title,
      subject: task.subject,
      days: [weekday],
      order: items.length,
    });
  }
  return items;
}

/** 요일별 지난 기록을 하나로 합친 기본 목록(적용 요일은 기록에서 그대로) */
export function routineFromHistory(tasks: Task[], memberId: string): RoutineItem[] {
  let merged: RoutineItem[] = [];
  for (const weekday of DAY_ORDER) {
    const list = itemsFromHistory(tasks, memberId, weekday);
    if (list.length > 0) merged = mergeRoutineItems(merged, list);
  }
  return merged;
}
