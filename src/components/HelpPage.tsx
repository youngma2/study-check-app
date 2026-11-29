import { useOverlayBack } from '../lib/back-guard';
import { useStudy } from '../lib/study-context';
import { APP_VERSION_LABEL } from '../lib/version';
import { ArrowLeftIcon } from './icons';

/**
 * ❓ 도움말 (사용법) — 10차 6번
 *
 * · **역할별 완전 분리**: 부모(관리자)는 관리자용 설명서만, 아이(일반)는 아이용 설명서만 봅니다.
 *   (아이용에는 관리자 기능·PIN 관리 같은 내용을 넣지 않습니다)
 * · 목차는 처음 접하는 아이의 눈높이 순서 — 프로필 → 공부 추가 → 체크·달력 → 포인트/시간.
 * · 각 항목에 **실제 앱 화면 스크린샷**(public/help/)을 넣어 한눈에 따라 할 수 있게 했습니다.
 */

interface HelpPageProps {
  onClose: () => void;
}

interface Figure {
  src: string;
  alt: string;
  caption: string;
}

interface HelpSection {
  id: string;
  emoji: string;
  title: string;
  /** 목차 칩에 쓰는 짧은 이름 */
  short: string;
  steps: string[];
  figures: Figure[];
  tip?: string;
}

const CHILD_SECTIONS: HelpSection[] = [
  {
    id: 'child-start',
    short: '처음 시작',
    emoji: '🙋',
    title: '처음 시작 · 내 프로필 고르기',
    steps: [
      '앱을 열면 가족 얼굴이 나와요. 내 얼굴(이름)을 눌러 시작해요.',
      '내 프로필에 PIN(4자리)을 정해 뒀다면 숫자 4개를 누르면 열려요.',
      '이름·학년·아이콘은 오른쪽 위 `⋮` → `프로필 관리` 에서 바꿀 수 있어요.',
    ],
    figures: [
      {
        src: 'help/child-1-profile.png',
        alt: '가족 프로필을 고르는 처음 화면',
        caption: '내 얼굴을 누르면 내 공부 화면이 열려요',
      },
    ],
    tip: '내 PIN은 나만 아는 숫자로 정해요. 잊어버리면 부모님께 말씀드려요.',
  },
  {
    id: 'child-add',
    short: '공부 추가',
    emoji: '📚',
    title: '오늘 공부 추가 — 하루만 / 기본 목록',
    steps: [
      '화면 맨 아래 `오늘 공부 추가` 를 눌러요.',
      '`📅 하루만 추가` 는 고른 날짜 하루에만 들어가요. (예: 내일만 영어 듣기)',
      '`🔁 기본 목록 편집` 은 매일·요일별로 계속 반복되는 목록이에요. 요일을 골라 넣으면 그 요일마다 다시 써요.',
      '기본 목록은 추가·수정·삭제 모두 내가 직접 할 수 있어요. 바꾼 내용은 부모님 폰에도 똑같이 보여요.',
    ],
    figures: [
      {
        src: 'help/child-2-add-once.png',
        alt: '하루만 추가 탭의 공부 입력 화면',
        caption: '① 하루만 추가 — 고른 날짜에만 들어가요',
      },
      {
        src: 'help/child-2-routine.png',
        alt: '기본 목록 편집 탭의 요일별 목록 화면',
        caption: '② 기본 목록 편집 — 요일마다 계속 반복돼요',
      },
    ],
    tip: '기본 목록을 바꿔도 지난 날짜에 이미 체크한 기록은 그대로 남아요.',
  },
  {
    id: 'child-check',
    short: '체크·달력',
    emoji: '✅',
    title: '공부 체크 · 달력 · 버스트 · 연속 달성',
    steps: [
      '공부를 끝내면 카드의 동그라미를 눌러 완료! 누른 시각이 그대로 기록돼요.',
      '달력은 `주간` / `월간` 을 눌러 바꿔 볼 수 있어요. 빨간 날짜 위에는 공휴일 이름이 함께 나와요.',
      '위쪽 `🔥 버스트 타임 진행 중` 이 뜨면 그때 체크한 공부는 경험치를 더 받아요.',
      '평일에 하루도 빠짐없이 100%를 채우면 `연속 달성` 이 이어져요. 달력에 완료 막대가 다 차면 100%!',
    ],
    figures: [
      {
        src: 'help/child-3-check.png',
        alt: '공부 카드에서 완료를 누르는 화면',
        caption: '카드를 누르면 완료 · 시간이 기록돼요',
      },
      {
        src: 'help/child-3-calendar-week.png',
        alt: '주간 달력 화면',
        caption: '주간 달력 — 요일마다 완료 막대와 공휴일 이름',
      },
      {
        src: 'help/child-3-calendar-month.png',
        alt: '월간 달력 화면',
        caption: '월간 달력 — 한 달 전체를 한눈에',
      },
    ],
    tip: '날짜가 지난 공부를 늦게 체크하면 받는 경험치가 줄어요(당일 100% · 하루 지나면 50%).',
  },
  {
    id: 'child-reward',
    short: '포인트·시간',
    emoji: '🎁',
    title: '모은 포인트 · 시간 쓰기',
    steps: [
      '`🛒 상점` 은 위쪽 머리말(내 이름 왼쪽)에 있어요. 모은 포인트로 상품을 바꿔요.',
      '`🎒 보관함` 에서는 산 상품과 뽑기로 받은 시간을 확인해요.',
      '티어가 오르면 `🎁 뽑기 상자` 가 열려요. 3개 중 하나를 골라 게임 시간이나 포인트를 받아요.',
      '쓸 수 있는 시간은 `🎒 보관함` 에 남은 시간으로 보여요. 쓰고 싶을 때 부모님께 말씀드려요.',
    ],
    figures: [
      {
        src: 'help/child-4-shop.png',
        alt: '포인트 상점 화면',
        caption: '🛒 상점 — 포인트로 상품 구매',
      },
      {
        src: 'help/child-4-inventory.png',
        alt: '보관함 화면',
        caption: '🎒 보관함 — 산 상품·남은 시간·뽑기 상자',
      },
    ],
    tip: '포인트는 부모님이 확인해 준 공부에서 쌓여요.',
  },
];

const PARENT_SECTIONS: HelpSection[] = [
  {
    id: 'parent-start',
    short: '시작·PIN',
    emoji: '🔐',
    title: '관리자로 들어가기 · PIN',
    steps: [
      '아빠·엄마 프로필을 누르면 부모 관리 PIN(4자리)을 물어봐요.',
      'PIN은 `⚙️ 옵션 → 설정·백업` 에서 바꿀 수 있고, 비상 복구 질문·6자리 코드도 함께 정해 둘 수 있어요.',
      '아이 폰에서는 관리자 화면이 그대로 열리지 않아요. 항상 PIN부터 확인합니다.',
    ],
    figures: [
      {
        src: 'help/parent-1-main.png',
        alt: '관리자 메인 화면과 머리말 도구',
        caption: '머리말에 ⏱️ 타이머 · ⚙️ 옵션 · ❓ 도움말 · 프로필',
      },
    ],
    tip: 'PIN은 DB에 해시로만 저장돼요. 앱 화면에도 평문으로 남지 않습니다.',
  },
  {
    id: 'parent-share',
    short: '아이 기본',
    emoji: '📚',
    title: '아이와 똑같은 기본 흐름',
    steps: [
      '아이용 설명서의 ④흐름(프로필 → 공부 추가 → 체크·달력 → 포인트/시간)을 관리자도 그대로 할 수 있어요.',
      '`오늘 공부 추가` 창에서 `📅 하루만 추가` / `🔁 기본 목록 편집` 을 나눠 쓸 수 있어요.',
      '아이가 체크한 항목은 관리자 화면에 `확인 대기` 로 모여요. `확인 완료` 를 누르면 XP가 들어가요.',
    ],
    figures: [
      {
        src: 'help/parent-2-add.png',
        alt: '관리자 화면의 공부 추가 창',
        caption: '하루만 추가 / 기본 목록 편집 탭',
      },
      {
        src: 'help/parent-2-approve.png',
        alt: '부모 확인 대기 항목을 승인하는 화면',
        caption: '아이가 올린 확인 요청을 승인',
      },
    ],
  },
  {
    id: 'parent-routine',
    short: '프리셋',
    emoji: '🗂',
    title: '프리셋 · 기본 목록 관리',
    steps: [
      '`⚙️ 옵션 → 📚 공부 목록` 에서 아이별·요일별 기본 목록을 관리해요.',
      '프리셋(학기중·방학·시험기간 + 직접 만든 프리셋)을 골라 목록을 따로 둘 수 있어요.',
      '`[이 프리셋 적용]` 을 누르면 그 목록으로 채워요. `기본 목록 넣기` 로 오늘 날짜에 바로 넣을 수도 있어요.',
      '아이도 자기 폰에서 자기 기본 목록을 고칠 수 있고, 바꾼 내용은 모든 폰에 바로 반영돼요.',
    ],
    figures: [
      {
        src: 'help/parent-3-options-routine.png',
        alt: '옵션의 기본 공부 목록 화면',
        caption: '아이·요일별 기본 목록과 프리셋',
      },
    ],
  },
  {
    id: 'parent-timer',
    short: '타이머',
    emoji: '⏱',
    title: '타이머 · 시간 직접 더하기/차감',
    steps: [
      '머리말 `⏱️ 타이머` 에서 아이를 고르고 시간을 시작해요. 뽑기로 받은 남은 시간에서 차감돼요.',
      '타이머 없이 시간만 바로 빼거나, 착한 일 보너스로 시간을 더해 줄 수 있어요.',
      '진행 중인 타이머는 메인 화면 위에 남은 시간이 계속 보여요. 멈춤·재개는 관리자만 할 수 있어요.',
    ],
    figures: [
      {
        src: 'help/parent-4-timer.png',
        alt: '타이머 관리 화면',
        caption: '남은 시간에서 시작 · 직접 차감 · 시간 더하기',
      },
    ],
  },
  {
    id: 'parent-shop',
    short: '공용 상점',
    emoji: '🛒',
    title: '공용 상점 관리',
    steps: [
      '`🛒 상점 → 상품 관리` 에서 상품을 등록해요. 등록한 상품은 모든 아이 계정에 똑같이 보여요.',
      '가격은 포인트(P)로 정하고, 구매·사용 내역은 아이별로 따로 남아요.',
      '`🎒 보관함` 에서 아이가 산 상품과 사용 기록을 확인할 수 있어요.',
    ],
    figures: [
      {
        src: 'help/parent-5-shop.png',
        alt: '상점 상품 관리 화면',
        caption: '상품 등록은 한 번이면 모든 아이 화면에',
      },
    ],
  },
  {
    id: 'parent-options',
    short: '버스트·백업',
    emoji: '⚙️',
    title: '버스트 · 옵션 · 백업',
    steps: [
      '`⚙️ 옵션 → 🔥·보상` 에서 버스트 타임을 켜고 경험치 배수를 골라요.',
      '배수를 바꿔도 **이미 받은 점수에는 소급 적용되지 않아요.** 바꾼 뒤 체크부터 새 배수가 붙어요.',
      '자동 버스트(월말 며칠 전부터)와 연속 달성 보너스 XP도 여기서 정해요.',
      '`⚙️ 옵션 → 설정·백업` 에서 PIN·복구 코드, 아이 프로필·PIN 관리, 전체 백업/복원을 해요.',
    ],
    figures: [
      {
        src: 'help/parent-6-burst.png',
        alt: '버스트 타임 배수 설정 화면',
        caption: '배수 변경은 이후 체크부터 · 이미 받은 점수는 그대로',
      },
      {
        src: 'help/parent-6-backup.png',
        alt: '설정·백업 화면',
        caption: 'PIN·계정 관리와 백업',
      },
    ],
    tip: '앱 버전은 머리말 아래와 이 도움말 아래에 표시돼요.',
  },
];

function FigureImage({ figure, testId }: { figure: Figure; testId: string }) {
  return (
    <figure className="mt-2">
      <img
        data-testid={testId}
        src={`${import.meta.env.BASE_URL}${figure.src}?v=${APP_VERSION_LABEL.replace('v', '')}`}
        alt={figure.alt}
        loading="lazy"
        className="w-full rounded-2xl bg-white ring-1 ring-slate-900/10"
      />
      <figcaption className="mt-1 px-1 text-[9.5px] font-semibold leading-relaxed text-slate-500">
        {figure.caption}
      </figcaption>
    </figure>
  );
}

export function HelpPage({ onClose }: HelpPageProps) {
  const study = useStudy();
  useOverlayBack(true, onClose);
  const isParent = study.isParent;
  const sections = isParent ? PARENT_SECTIONS : CHILD_SECTIONS;
  const roleLabel = isParent ? '관리자용' : '아이용';

  return (
    <div data-testid="help-page" className="fixed inset-0 z-[70] overflow-y-auto overscroll-contain bg-[#f5f6fa]">
      <header className="sticky top-0 z-10 border-b border-slate-900/5 bg-[#f5f6fa]/95 backdrop-blur-xl">
        <div className="mx-auto flex w-full max-w-md items-center gap-2 px-4 pb-2.5 pt-[calc(0.75rem+env(safe-area-inset-top))]">
          <button
            type="button"
            data-testid="help-close"
            onClick={onClose}
            aria-label="도움말 닫기"
            className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-white text-slate-600 shadow-sm ring-1 ring-slate-900/10 transition active:scale-90"
          >
            <ArrowLeftIcon className="h-4 w-4" />
          </button>
          <div className="min-w-0 flex-1">
            <h1 data-testid="help-title" className="truncate text-[15px] font-extrabold tracking-tight text-slate-900">
              ❓ 도움말 · {roleLabel}
            </h1>
            <p data-testid="help-role" className="truncate text-[10px] font-semibold text-slate-500">
              {roleLabel} · {isParent ? '부모 확인·상점·옵션까지 한 번에' : '내 공부를 스스로 하는 방법'} · {APP_VERSION_LABEL}
            </p>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-md px-4 pb-16 pt-3">
        <div className="rounded-[22px] bg-white p-3.5 shadow-card ring-1 ring-slate-900/5">
          <p className="text-[12px] font-extrabold text-slate-900">
            {isParent ? '👨‍👩‍👧‍👦 관리자용 설명서' : '🙋 아이용 설명서'}
          </p>
          <p className="mt-1 text-[10.5px] font-semibold leading-relaxed text-slate-500">
            {isParent
              ? '아이용 기본 흐름(프로필 → 공부 추가 → 체크·달력 → 포인트/시간)에 관리자 부가 기능을 더한 설명서예요. 아래 목차를 눌러 바로 이동할 수 있어요.'
              : '처음 쓰는 순서대로 적어 뒀어요. 위에서부터 하나씩 따라 해 보세요.'}
          </p>
          <nav data-testid="help-toc" className="mt-2 flex flex-wrap gap-1">
            {sections.map((section, index) => (
              <a
                key={section.id}
                href={`#${section.id}`}
                data-testid={`help-toc-${section.id}`}
                className="rounded-full bg-slate-100 px-2 py-1 text-[9.5px] font-extrabold text-slate-600 transition active:scale-95"
              >
                {index + 1}. {section.short}
              </a>
            ))}
          </nav>
        </div>

        <div className="mt-3 space-y-3">
          {sections.map((section, index) => (
            <section
              key={section.id}
              id={section.id}
              data-testid={`help-section-${section.id}`}
              className="scroll-mt-20 rounded-[22px] bg-white p-3.5 shadow-card ring-1 ring-slate-900/5"
            >
              <h2 className="flex items-start gap-1.5 text-[12.5px] font-extrabold leading-snug text-slate-900">
                <span className="grid h-5 w-5 shrink-0 place-items-center rounded-full bg-indigo-600 text-[10px] font-extrabold text-white">
                  {index + 1}
                </span>
                <span className="min-w-0">
                  <span aria-hidden className="mr-1">
                    {section.emoji}
                  </span>
                  {section.title}
                </span>
              </h2>
              <ol className="mt-2 space-y-1.5">
                {section.steps.map((step, stepIndex) => (
                  <li key={step} className="flex gap-1.5 text-[10.5px] font-semibold leading-relaxed text-slate-600">
                    <span className="mt-[1px] shrink-0 text-[9px] font-extrabold text-indigo-400">
                      {stepIndex + 1}
                    </span>
                    <span className="min-w-0">{step}</span>
                  </li>
                ))}
              </ol>
              {section.figures.map((figure, figureIndex) => (
                <FigureImage
                  key={figure.src}
                  figure={figure}
                  testId={`help-image-${section.id}-${figureIndex}`}
                />
              ))}
              {section.tip ? (
                <p className="mt-2 rounded-xl bg-amber-50 px-2.5 py-1.5 text-[9.5px] font-bold leading-relaxed text-amber-800 ring-1 ring-amber-100">
                  💡 {section.tip}
                </p>
              ) : null}
            </section>
          ))}
        </div>

        <p className="mt-4 px-2 text-center text-[9.5px] font-semibold leading-relaxed text-slate-400">
          공부 체크 {APP_VERSION_LABEL} · 이 설명서는 {roleLabel} 화면이에요
        </p>
      </main>
    </div>
  );
}
