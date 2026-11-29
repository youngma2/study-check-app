# 📚 공부 체크 (Study Check)

가족이 함께 쓰는 **주간 공부 체크리스트** 웹앱(PWA)입니다.
아이는 공부를 추가하고 **완료**를 누르면 그 시각(`오후 8:42 완료`)이 바로 기록되고, 부모는 확인·되돌리기·삭제를 **부모 관리 PIN**으로 합니다.

- 대상: 아빠 · 엄마 · 첫째(중1) · 둘째(초4)
- 스택: **Vite + React 18 + TypeScript + Tailwind CSS**, 저장은 `localStorage`(데모) 또는 **Supabase**(클라우드)
- 모바일 우선(390×844 기준) · 한국어 UI · PWA 설치 가능(manifest + 서비스 워커)
- 💬 우리 가족 한마디 — 날짜별 알림판, 실시간 반영, **🔔 앱을 닫아도 오는 백그라운드 알림**(Web Push·무료)

---

## 1. 실행

```bash
cd study-check-app
npm install
npm run dev      # http://127.0.0.1:5174
npm run build    # 타입 검사 + 프로덕션 빌드 (dist/)
npm run preview  # 빌드 결과 미리보기 (http://127.0.0.1:4174)
```

### 🧪 뽑기 상자 체험 페이지 (demo.html)

폰에서 **3택1 뽑기 상자**를 바로 눌러 보는 체험 페이지입니다. **실제 가족 DB·기기 저장을 쓰지 않습니다.**

- 라이브: **https://youngma2.github.io/study-check-app/demo.html**
- 로컬: `npm run build` → `http://127.0.0.1:4174/study-check-app/demo.html` (preview) · `npm run dev` → `http://127.0.0.1:5174/demo.html`
- 접속하면 3택1 팝업이 **자동으로 한 번** 열리고, 닫은 뒤 **🎁 다시 뽑아보기** 로 몇 번이고 다시 해볼 수 있습니다.
  뽑은 기록(최근 5개)은 화면에만 남습니다.
- 상단에 `🧪 체험용 데모 모드 · 실제 가족 기록에는 저장되지 않습니다` 배너가 늘 보입니다.
- 실제 앱의 `RewardGiftModal` 을 그대로 쓰되, Supabase RPC(`study_open_reward` 등)·실제 DB·localStorage 로 가는 요청은 **없습니다**
  (`src/lib/demo-context.tsx` 의 화면 안 상태만 사용 · 🔊/🔇 설정도 `study-check.demo.*` 키로 분리).

> Node 18+ 가 필요합니다. 이 작업 환경에는 Node 가 없어서 `/workspace/.tools/node` 에 20.18.0 을 설치해 두었습니다:
> `export PATH=/workspace/.tools/node/bin:$PATH`

## 2. 데모 사용법 (설정 없이 바로)

첫 실행 시 샘플 가족과 이번 주(월~일) 숙제가 자동으로 채워집니다.
상단 오른쪽 **이름 버튼 → 아빠 / 엄마 / 첫째 / 둘째** 을 눌러 시점을 바꾸면 권한 차이를 바로 볼 수 있습니다.

- `http://127.0.0.1:5174/#as=mem_child2` 처럼 해시로 시작 사용자를 지정할 수 있습니다.
- **아이 시점에서도 프로필에 `아빠`·`엄마` 가 그대로 보입니다**(자물쇠 `PIN` 배지).
  누르면 **항상 PIN 화면이 먼저** 열리고, PIN 을 넣으면 **누른 그 부모 화면**으로 바뀝니다.
  취소하면 보던 아이 화면 그대로 — 잠금은 풀리지 않습니다. (부모끼리는 PIN 없이 서로 바뀝니다)
- 부모 시점(`#as=mem_dad`, `#as=mem_mom`, 또는 기본 주소)은 **부모 관리 PIN(4자리)** 을 먼저 물어봅니다.
  - Supabase 를 연결하면 PIN 은 **DB 에 bcrypt 해시로만** 저장되고 앱은 서버에 맞는지만 물어봅니다.
    (PIN 숫자는 이 저장소 어디에도 없습니다. `supabase/schema.sql` 의 6번 주석 참고)
  - Supabase 없이 이 기기에만 저장하는 데모 모드에서는, 그 기기에서 처음 부모 화면을 열 때 PIN 을 정합니다(이 기기에만 해시로 저장).
- 선택한 사용자와 데이터는 브라우저 `localStorage`(`study-check.db.v1`)에 남습니다.
- 부모 시점에서 프로필 시트 하단의 **샘플 데이터로 되돌리기** 로 초기화할 수 있습니다.
- Supabase 를 연결하면 같은 링크가 **로그인 없이** 가족 공유 링크가 됩니다(5번 참고).

## 3. 역할별 권한

| 할 수 있는 일 | 부모 (아빠·엄마) | 아이 (첫째·둘째) |
| --- | :---: | :---: |
| 공부 항목 추가 | 다른 아이에게도 추가 | 자기 것만 |
| 항목 수정 | ✅ (PIN) | ❌ |
| 항목 삭제 | ✅ (PIN) | ❌ (버튼 자체가 없음 + 상태 로직·DB 에서 차단) |
| 완료 체크 (`todo → verified`, 시각 기록) | ✅ (그날부터) | 자기 것만 (그날부터) |
| 완료 되돌리기 (`verified → todo`) | ✅ (PIN) | ❌ |
| 공부 복사(다른 날로) | ✅ | 자기 것만 |
| 기본 목록으로 그 날 한 번에 채우기 | ✅ (부모 화면) | ❌ (버튼 없음) |
| 부모 화면 열기 / 아이→부모 전환 | PIN 입력 | 프로필의 `아빠`·`엄마`(PIN 배지) → PIN 입력 |
| 💬 우리 가족 한마디 남기기 | ✅ | ✅ |
| 남의 한마디 지우기 | ✅ (PIN) | ❌ (내 글만) |
| 구성원 이름 바꾸기 | ✅ (PIN) | ❌ |
| ⚙️ 옵션 — 아이별·요일별 기본 공부 목록 · 프리셋(학기중/방학/시험기간) | ✅ (PIN) | ❌ |
| 🔥 버스트 타임(경험치 2배) 켜기/끄기 | ✅ (PIN) | ❌ (안내 배너만 봄) |
| ⏱ 뽑기 시간 나눠 쓰기 · 타이머 시작/일시 멈춤/재개/끝내기 | ✅ (PIN) | ❌ (남은 시간만 봄) |
| ⑤ 연속 달성 보너스 XP 조정 | ✅ (PIN) | ❌ |
| 📱 뒤로가기 → 앱 종료 확인 | ✅ | ✅ |

상태 흐름: **할 일(todo) → 완료(verified)** — 완료를 누른 순간 `verified_at` 에 시각이 남고 카드에 `오후 8:42 완료` 로 보입니다.
(예전 두 단계 흐름의 `pending_verification` 은 옛 데이터 호환을 위해 남아 있고, 화면에서는 '확인 대기'로 보입니다.)

**아직 안 온 날짜는 완료할 수 없습니다.** `due_date > 오늘(한국 시간)` 인 항목은 완료 버튼 대신 🔒 잠긴 버튼이 보이고
(`disabled`, 눌러도 상태가 바뀌지 않음), 그날이 되면 저절로 열립니다. 오늘·지난 날짜는 그대로 완료할 수 있어 몰아서 체크할 수 있습니다.
부모도 같습니다. 규칙은 UI(`TaskCard.tsx`)·도메인 로직(`changeTaskStatus`) 두 곳에서 막습니다.

**학년은 3월 1일에 저절로 올라갑니다.** 저장된 학년(`grade`)은 그대로 두고 화면에 보여 줄 때만 계산합니다
(`src/lib/grade.ts` · 기준 학년도 2026). 2월까지는 그대로, 3월 1일부터 한 학년 위로 — `초4→초5`, `중1→중2`, `중3→고1`,
`고3` 을 지나면 `졸업`.

권한은 UI(버튼 숨김)·도메인 로직(`src/lib/store.ts`)·DB RPC(`study_*`) 세 곳에서 검사합니다.
RLS 는 읽기만 열고 직접 INSERT/UPDATE/DELETE 는 막아 두어, 앱을 거치지 않은 쓰기는 DB 에서 거부됩니다.
부모 관리 PIN 은 DB 의 `family_secrets`(RLS 정책 없음)에 bcrypt 해시로만 있고, 되돌리기·삭제·이름 바꾸기 RPC 가 `p_pin` 을 확인합니다.

## 4. 화면 구성

- **달력 카드(주간 ↔ 월간)**: 위쪽 `[주간]`/`[월간]` 으로 같은 달을 주 단위·월 단위로 봅니다(9차 4번). 이전/다음(주·달), `오늘` 버튼. 날짜별 진행률 막대(확인 대기/진행 중/모두 완료).
  - **월간**은 그 달 1일이 든 주의 월요일부터 6주(42칸) — 앞뒤 달 날짜는 흐리게 보이고 눌러 그 달로 넘어갑니다. 날짜를 고르면 그 주가 **주간** 보기의 기준이 됩니다. 완료 일수(`완료 6일`)와 🔥 버스트 타임·공휴일 색은 주간과 같습니다.
  - 달력 아래 **상태 안내 범례는 두지 않습니다**(2026-11-27 제거) — 날짜 칸의 막대 색과 공휴일 안내 줄만으로 읽습니다.
  - **공휴일과 일요일은 빨간색**입니다. 공휴일에는 날짜 옆에 빨간 점이 붙고, 스트립 아래에 이번 주 공휴일 이름이 나옵니다.
    (2026–2027 관공서 공휴일 · 설날·부처님오신날·추석 · 대체공휴일 포함, `src/lib/date.ts`)
- **날짜 요약**: 전체·완료 수, 진행률 링. 공휴일이면 날짜 옆에 빨간 공휴일 이름 배지.
  - **부모 화면은 아이마다 카드 한 장씩** 나란히: 이름·`3 / 4개`·`75%`·진행 막대(아이 색). 그날 부모 할 일이 있으면 부모 카드도 함께 붙습니다.
  - **아이 화면은 자기 카드 한 장만** 넓게 — 남매 숫자는 보이지 않습니다.
  - 이름은 언제나 `members`(DB)에서 오고, 코드에는 아이 이름이 없습니다.
- **머리말 도구 버튼**: 프로필 바로 왼쪽(9차 5·6번) — 부모는 `⏱️ 타이머` · `⚙️ 옵션`, 아이는 `🛒 포인트 상점`(내 P) · `🎒 보관함`. 예전 본문 가운데 도구 카드는 없앴습니다.
  - **⚙️ 옵션**: 📚 공부 목록 탭에서 아이별·요일별 기본 숙제를 직접 추가·수정·삭제하고,
    `학기중`·`방학`·`시험기간` 프리셋을 **원터치**로 바꿉니다(프리셋마다 목록을 따로 가집니다).
    🔥 이벤트·보너스 탭에서 버스트 타임 ON/OFF · ⑤ 연속 달성 보너스 XP · **🎁 보상 뽑기 설정**(상자 게임 시간·승급 알림)을
    조정하고, 🔐 설정·백업 탭에서 부모 PIN 비상 복구 · 데이터 백업·복원을 다룹니다.
    여기서 정한 목록은 아래 [기본 목록] 버튼이 그 요일에 맞춰 그대로 넣습니다.
  - **🕒 타이머**: 뽑기로 받은 남은 시간에서 원하는 분을 입력해 [사용 시작] 하면 그만큼 차감되고
    카운트다운이 시작됩니다. 일시 멈춤/재개/끝내기, 시간이 다 되면 `시간이 끝났습니다!`(화면 모달 + 진동 +
    효과음 + 브라우저 알림). 끝나는 시각을 localStorage 에 남겨 새로고침해도 이어집니다.
  - **🛒 상점 · 🎒 보관함**: 아이 화면은 머리말(프로필 왼쪽)에 있습니다(9차 6번). 부모 화면은 아이 카드마다
    그 아이의 상점·보관함이 바로 열립니다.
    상품은 **가족 공용** — 부모가 한 번 등록하면 모든 학생 계정의 상점에 똑같이 보이고, 사고·쓴 기록만 사람별로 남습니다(9차 3번).
  - **🔥 버스트 타임**: 켜져 있는 동안 완료·검증하는 항목 XP 가 2배(+10 → +20)가 되고, 끈 뒤에도 그때 받은
    2배는 그대로 남습니다(켜 둔 시간대를 저장). 아이 화면 위쪽에 `🔥 버스트 타임 진행 중! 경험치 2배` 배너가 뜹니다.
  - **⑤ 연속 달성**: 아이 카드에 `🔥 3일차` 와 함께 `🐣 쪼꼬: 첫째, 3일 연속 100% 달성! 보너스 +30 XP 🎉` 가 뜹니다.
    3·7·14·30일 기준(부모 옵션에서 XP 조정). 일요일·공휴일과 할 일이 없던 날은 끊기지 않습니다.
- **📱 뒤로가기**: 메인 화면에서 안드로이드 뒤로가기를 누르면 바로 닫히지 않고 `앱을 종료하시겠습니까?` 를 묻습니다.
  [취소] 면 그대로 머물고 [종료] 때만 나갑니다. 다른 탭·모달(프로필·추가·복사·대시보드·옵션·타이머·뽑기 창)이
  열려 있으면 뒤로가기는 **그 창부터** 닫습니다.
- **복사 줄**: `이 날 공부 복사` · `어제 것 가져오기` — 날짜를 골라 여러 날에 한 번에 붙여넣습니다.
- **기본 목록 줄(부모 화면)**: 날짜 요약 바로 아래 `📋 기본 목록 · 이 날 한 번에 넣기` — 한 번 누르면 그 날 아이들이
  원래 하던 공부가 `할 일`로 한꺼번에 들어갑니다.
  - 그 아이의 지난 기록에서 **같은 요일 패턴**(토 / 월·수·금 / 화·목)의 가장 최근 하루를 그대로 가져옵니다.
    월·수·금 묶음에서는 격주 항목(제목에 `상담`)을 빼고, 그 날 이미 있는 항목은 건너뜀니다.
    지난 기록이 없으면 그 아이의 빠른 추가 항목(presets)을 씁니다. (`src/lib/defaults.ts`)
  - 일요일·공휴일에는 넣지 않고 `쉬는 날에는 기본 목록을 넣지 않아요` 안내만 보여 줍니다.
  - 가족마다 다른 항목은 코드에 적지 않습니다(DB 의 실제 기록만 보고 정합니다). SQL 도 더 필요 없습니다.
- **🏆 티어 스트립 (아이 카드 안)**: 아이 이름 옆에 그 달 등급 엠블럼(`방패·보석·왕관` SVG)이 붙고,
  카드 안에 `티어 이름 · XP · 다음 단계까지 게이지 · 🔥 달성률 100% N일차` 가 한눈에 들어옵니다.
  아이 화면에서는 상단 머리글 아래 **한 줄 시즌 바**(티어·XP·게이지·🔥일차·남은 🎁)가 늘 보입니다.
  티어가 오르면 이름 옆 아이콘도 그 티어로 저절로 바뀝니다.
- **🎁 보상 뽑기 상자 (아이 카드 안)**: 큰 티어가 바뀔 때마다 상자 1개. 누르면 두근거리며 열려
  `+5·10·15·20분` 게임 시간이 뽑히고, 뽑힌 내역(언제·어느 티어·몇 분)이 카드에 남습니다.
  부모는 `사용 완료` 로 처리합니다(부모 관리 PIN).
- **아이별 체크리스트**: 상태 배지(할 일 / 완료), 완료 카드에는 `오후 8:42 완료` 처럼 체크한 시각.
  항목마다 **⚖️ 받을(받은) XP 칩**이 붙습니다 — `+10 XP` / `+5 XP · 하루 지남 50%` / `+2.5 XP · 이틀 이상 25%`.
  지난 날짜에는 목록 위에 `⏱ 지난 날짜 — 지금 완료하면 항목 XP 50%`(또는 25%) 안내가 뜹니다.
  - 아직 안 온 날짜(내일·다음 주)의 항목은 `🔒 완료` 로 회색 잠금 — 누를 수 없고, 그날이 되면 `완료` 버튼이 됩니다.
  - 이름 옆 학년은 3월 1일마다 자동으로 한 학년 올라갑니다(`초4` → 이듬해 3월 `초5`). 프로필 시트도 같습니다.
- **복사 시트**: 누구 공부를(아이별) · 며칠에 붙여넣을지(이번 주 날짜·내일·모레·다른 날) 고르고 복사. 이미 있는 숙제는 건너뜁니다.
- **추가/수정 시트**: 아이 선택, 과목, 제목(+자주 쓰는 항목 프리셋), 날짜.
- **역할 전환 시트**: 부모/아이 목록, 저장 상태 표시, `관리 잠금`, (부모) 이름 바꾸기.
  아이 화면에서도 `아빠`·`엄마` 가 보이고 `PIN` 배지가 붙습니다. 누르면 PIN 화면부터 — 누른 그 부모로 바뀝니다.
- **💬 우리 가족 한마디(알림판)**: 아빠·엄마·아이 누구나 짧은 일정·전할 말을 남깁니다.
  **날짜마다 따로** 붙어서, 보고 있는 날의 한마디만 보입니다(머리에 `오늘 · 11/24 (화)` 처럼 그 날짜).
  다른 날에 남긴 글은 그 날로 가야 보이고, 빈 날은 `이 날 남긴 한마디가 아직 없어요` 로 나옵니다.
  (`src/lib/notes.ts` 의 `noteDate()` — id 에 박은 `n_2026-11-25_…` 날짜를 읽고, 예전 글은 작성일(한국 날짜)로 셉니다. 표 변경 없음)
  새 글은 다른 폰에 **실시간**으로 붙고, 아직 안 본 글은 화면 맨 위 **알림 배너**로 뜹니다.
  배너는 **아무 곳이나 눌러도 닫히고** 그 글이 붙은 날짜의 알림판으로 이동합니다(`✕` 는 날짜 그대로 닫기만).
  `🔔 알림 켜기` 를 누르면 브라우저 알림도 함께 옵니다(화면을 보고 있지 않을 때). 알림음은 아주 작게.
  내가 쓴 글은 스스로 지울 수 있고, 부모는 PIN 으로 남의 글도 지울 수 있습니다.
- **부모 할 일 보드(부모 화면)**: 그 날 아빠·엄마에게 배정된 항목(예: 토요일 `독서록 검사`)이 있으면
  아이들 보드 아래 `부모 할 일` 로 한 칸 더 보여 줍니다. 부모도 그 자리에서 `완료` 를 누를 수 있습니다.
  아이 화면에는 보이지 않습니다.
- **📞 통화 1·2 항목은 부모 화면에만**: 아이 화면에서는 통화·하교 시간 항목을 목록·날짜 요약·주간 진행률에서
  빼고 보여 줍니다(공부에만 집중). 부모 화면에서는 하교·통화 시간과 완료 체크가 그대로 보입니다.
  (`title` 에 `📞 통화` 가 들어가거나 `id` 에 `_call1`·`_call2` 가 들어간 항목)
- **부모 PIN 잠금 화면**: 부모 시점으로 열면 4자리 숫자 키패드로 잠금을 풉니다. 아래에서 아이 시점으로 바로 바꿀 수 있고,
  아이 화면에서 돌아온 경우에는 왼쪽 위 `‹ 아이 화면으로` 로 취소할 수 있습니다(취소해도 잠금은 그대로).

## 5. Supabase(가족 실시간 동기화) 연결

**로그인·매직링크를 쓰지 않습니다.** 가족 링크를 아는 기기끼리 같은 데이터를 보고,
쓰기는 DB RPC 가 `actor`(누가)와 (필요하면) 부모 관리 PIN 을 받아 권한을 검사합니다.

1. Supabase 프로젝트 → **SQL Editor** 에서 [`supabase/schema.sql`](supabase/schema.sql) 전체 실행 (한 번, 여러 번 실행해도 안전)
   - 공부 목록 표와 함께 **💬 우리 가족 한마디** 알림판 표(`family_notes`)와 🔔 알림용 트리거·표도 이 SQL 로 만들어집니다.
   - 🔔 **앱을 닫아도 오는 알림**까지 쓰려면 Edge Function `send-note-push` 를 한 번 올려야 합니다 → 아래 [백그라운드 알림](#-백그라운드-알림web-push--앱을-완전히-닫아도-오는-알림) 참고.
   - 배포 페이지에 복사 버튼이 있는 안내 페이지도 있습니다: **https://youngma2.github.io/study-check-app/setup.html**
2. **부모 관리 PIN 정하기** — SQL Editor 에서 한 번만 (PIN 숫자는 저장소에 적지 않습니다):
   ```sql
   select public.study_set_parent_pin('fam_our_home', '네자리PIN');
   ```
   - 나중에 바꿀 때: `select public.study_set_parent_pin('fam_our_home', '새PIN', '지금PIN');`
   - PIN 은 `family_secrets` 에 bcrypt 해시(`crypt` + `gen_salt('bf')`)로만 저장되고, 그 표는 anon 키로 읽을 수 없습니다(RLS 정책 없음).
3. **Project Settings → API** 의 Project URL / **Publishable key** 를 `.env.local` 에 넣기 (`.env.example` 복사)
   ```
   VITE_SUPABASE_URL=https://xxxx.supabase.co
   VITE_SUPABASE_ANON_KEY=sb_publishable_...
   ```
   > publishable(anon) 키는 브라우저 번들에 들어가는 **공개 키**입니다. `service_role` / `sb_secret_` 키는 절대 넣지 마세요.
4. `npm run build` → 폰끼리 실시간 동기화가 켜집니다.

SQL 을 실행하면 가족과 이번 주 샘플이 함께 들어가고, 아래 링크가 바로 동작합니다.

| 누구 | 링크 |
| --- | --- |
| 아빠 | `https://youngma2.github.io/study-check-app/#as=mem_dad` |
| 엄마 | `https://youngma2.github.io/study-check-app/#as=mem_mom` |
| 첫째 | `https://youngma2.github.io/study-check-app/#as=mem_child1` |
| 둘째 | `https://youngma2.github.io/study-check-app/#as=mem_child2` |

**SQL 실행 전(표가 없을 때)** 앱은 죽지 않고 이 기기 저장(localStorage)으로 계속 동작하며,
목록 위에 `가족 동기화 준비 중` 안내를 보여 줍니다. SQL 을 실행하면 새로고침만 하면 연결됩니다.

### 동기화 방식

- **읽기**: `families` / `family_members` / `tasks` / `family_notes` 를 RLS(`select` 허용)로 읽습니다.
- **쓰기**: 표를 직접 고치지 않고 아래 RPC 만 사용합니다(RLS 는 직접 쓰기를 막음).

| RPC | 하는 일 | 허용 |
| --- | --- | --- |
| `study_add_task` | 숙제 추가 (복사도 이 RPC 로 한 건씩) | 부모: 아무 아이, 아이: 자기 것만 |
| `study_update_task` | 제목·과목·날짜 수정 | 부모만 |
| `study_set_task_status` | 완료 체크(시각 기록) / 되돌리기 | 완료: 부모 모두 · 아이 자기 것 / 되돌리기: 부모 + `p_pin` |
| `study_delete_task` | 삭제 | 부모 + `p_pin` |
| `study_verify_parent_pin` | 부모 관리 PIN 확인 | 누구나(맞는지 boolean 만) |
| `study_set_parent_pin` | 부모 관리 PIN 정하기/바꾸기 | 처음 정할 때만 PIN 없이, 이후에는 지금 PIN 필요 |
| `study_rename_member` | 구성원 이름 바꾸기 | 부모 + `p_pin` |
| `study_update_member_presets` | 구성원 '빠른 추가' 항목(presets)을 `[{"title":"...","subject":"..."}]` 배열로 바꾸기 | 부모 + `p_pin` |
| `study_add_note` | 💬 한마디 남기기 | 가족이면 누구나(부모·아이) |
| `study_delete_note` | 💬 한마디 지우기 | 내 글은 누구나 / 남의 글은 부모 + `p_pin` |
| `study_register_push` | 🔔 이 기기를 백그라운드 알림 대상으로 등록/갱신 | 가족이면 누구나(자기 기기) |
| `study_delete_push` | 🔔 이 기기를 알림 대상에서 빼기 | 같은 가족의 기기만 |
| `study_set_app_settings` | ⚙️ 가족 설정(기본 목록·프리셋·버스트 타임·연속 보너스·타이머 기록) 저장 | 부모 + `p_pin` |

- `study_verify_parent_pin` 은 **틀린 횟수 제한이 없는 4자리 확인**이라, 가족 링크를 공개된 곳에 두면 안 됩니다.
  필요하면 시도 제한(lock-out)이나 더 긴 PIN 으로 바꿀 수 있습니다.

- **실시간**: `tasks` · `family_members` · `families` · `family_notes` 를 `supabase_realtime` publication 에 넣고
  앱이 `postgres_changes` 를 구독합니다. 아이가 완료 요청을 누르면 부모 폰에 **새로고침 없이** 반영됩니다.
  - 삭제까지 실시간으로 보내려면 `replica identity full` 이 필요합니다(schema.sql 에 포함).
  - 알림판은 채널을 따로 둡니다. `family_notes` 표가 아직 없어도(설정 전) 공부 목록 구독은 그대로 동작하고,
    알림판만 `알림판 준비 중` 안내가 됩니다.
  - 앱을 다시 열거나 화면에 돌아오면 최신 목록을 한 번 받아 와서, 백그라운드 중 놓친 변경도 맞춥니다.
- 앱은 화면을 먼저 바꾸고(낙관적 반영) RPC 결과를 기다립니다. 서버가 거부하면 원래 상태로 되돌리고 이유를 보여 줍니다.

> 가족 링크(`#as=...`)를 아는 사람은 그 사람 시점으로 열 수 있습니다. 링크를 공개된 곳에 올리지 마세요.
> 부모 화면과 되돌리기·삭제는 **부모 관리 PIN** 으로 잠겨 있습니다(위 2번).

### 데이터 모델

```
families(id text, name)
  ├ family_members(id text, family_id, name, role['parent'|'child'], grade?, emoji, color, presets)
  ├ tasks(id text, family_id, member_id, title, subject, due_date, status, note?, created_by, verified_by?, verified_at?)
  ├ family_notes(id text, family_id, author_id, author_kind['member'|'jjokko'], content, created_at, push_sent_at?)
  │                                                                    ← 💬 우리 가족 한마디 (jjokko = 🐣 쪼꼬 자동 알림)
  ├ family_secrets(family_id text primary key, parent_pin_hash text)   ← 부모 관리 PIN 해시 (anon 접근 불가)
  ├ push_subscriptions(endpoint text primary key, family_id, member_id, p256dh, auth, ...) ← 🔔 기기별 구독 (anon 접근 불가)
  ├ push_config(key text primary key, value text)                      ← 🔔 함수 주소·훅 비밀값·VAPID 키 (공개키 한 줄만 anon 읽기)
  ├ family_tier_events(id text, family_id, member_id, season, tier, tier_rank, level, division,
  │                    box_minutes?, created_at, opened_at?, used_at?, used_by?)  ← 🏆 승급 기록 + 🎁 상자
  ├ family_reward_settings(family_id text primary key, pool int[], notify_box, notify_step)  ← 🎁 뽑기 설정
  └ family_app_settings(family_id text primary key, settings jsonb, updated_at)  ← ⚙️ 옵션 설정 한 줄
                                                      (프리셋별 아이·요일별 기본 목록 · 버스트 타임 시간대 ·
                                                       ⑤ 연속 보너스 XP · 타이머로 나눠 쓴 기록)
```

- ⚙️ `family_app_settings` 표가 아직 없으면(SQL 실행 전) 앱은 **에러 없이 이 기기(localStorage) 설정**으로 동작하고,
  옵션 화면에 `지금은 이 폰에만 저장돼요` 라고 알려 줍니다. 가족 폰이 같은 설정을 함께 쓰려면
  [`supabase/app-settings.sql`](supabase/app-settings.sql)(= `schema.sql` 9번)을 한 번 실행하세요.
  읽기는 열려 있고(아이 폰도 버스트 배너를 봐야 하므로) 쓰기는 `study_set_app_settings`(부모 + PIN)로만 합니다.

- 아이디는 사람이 읽을 수 있는 text 입니다(`fam_our_home`, `mem_dad`, `t_mem_child1_2026-11-23_0`).
  그래서 링크(`#as=mem_dad`)와 시드 데이터가 그대로 맞물립니다.
- `verified_at` 이 곧 **완료 체크한 시각**입니다(카드의 `오후 8:42 완료`).
- `StorageAdapter`(`src/lib/storage.ts`)만 갈아끼우면 저장소가 바뀝니다.
  Supabase 어댑터는 스냅샷 덮어쓰기가 아니라 **한 건씩 RPC** 로 보내고, Realtime 으로 받습니다.

### 🔔 백그라운드 알림(Web Push) — 앱을 완전히 닫아도 오는 알림

새 한마디가 올라오면 **그 폰에서 앱·브라우저를 완전히 닫아 둬도** OS 알림으로 옵니다.
서버는 따로 두지 않습니다. Supabase 무료 쿼터(Edge Functions **월 50만 회**)로 충분합니다 — 한마디 1건 = 호출 1회.

```
[보내는 폰] study_add_note → family_notes INSERT
     └─ 트리거 study_push_note_alert()  (pg_net, 비동기라 저장을 막지 않음)
          └─ POST /functions/v1/send-note-push  { note_id }   + x-study-hook: <비밀값>
               └─ Edge Function(send-note-push)
                    · push_sent_at 로 '이 한마디는 한 번만' 표시
                    · 글쓴이 기기는 빼고, 같은 가족의 구독으로
                    · RFC 8291(aes128gcm) 암호화 + RFC 8292(VAPID ES256) 서명 → push 서비스(FCM·Mozilla·Apple)
[받는 폰] 서비스 워커 push → showNotification  →  누르면 notificationclick: 알림 닫고 그 날짜 알림판으로
```

**준비(두 번만, 사람이 직접)**

1. **SQL 한 번** — `supabase/schema.sql` 전체 실행(이미 했다면 다시 실행해도 됩니다).
   트리거·`push_subscriptions`·`push_config`·`pg_net` 이 함께 준비됩니다.
2. **Edge Function 한 번** — Supabase 대시보드 → **Edge Functions** → *Deploy a new function* → **Via Editor** →
   이름 `send-note-push` → 편집기의 기본 코드를 지우고 [`supabase/functions/send-note-push/`](supabase/functions/send-note-push)
   코드를 붙여넣고 **Deploy**. (한 파일로 합친 코드가 **setup.html** 의 `함수 코드 복사` 버튼에 있습니다.)
   - **비밀값을 넣을 필요가 없습니다.** VAPID 키는 함수가 처음 불릴 때 스스로 만들어 `push_config` 에 저장합니다
     (공개키만 앱이 읽고, 개인키는 `service_role` 만 읽습니다).
   - `Verify JWT` 는 기본값 그대로 두면 됩니다. 알림이 안 오면 이 옵션을 꺼 보세요(요청 검증은 함수가 `x-study-hook` 으로 합니다).
3. 각자 폰에서 앱을 열고 **💬 우리 가족 한마디 → 🔔 알림 켜기** 를 한 번 누릅니다.
   - 이미 알림을 허용해 둔 기기는 앱을 열 때마다 **조용히 다시 등록**됩니다(구독이 바뀌어도 스스로 회복).
   - 아이폰은 **홈 화면에 추가한 뒤** 연 앱에서만 백그라운드 알림이 됩니다(iOS 16.4+).

**설계에서 지킨 것**

- 비밀값은 저장소·브라우저 번들에 넣지 않습니다. 트리거와 함수 사이는 SQL 이 만든 무작위 `hook_secret` 으로 확인합니다.
- `push_config` 는 RLS 정책으로 **`vapid_public_key` 한 줄만** anon 이 읽습니다. 구독 표(`push_subscriptions`)는 anon 에게 아예 닫혀 있습니다.
- 암호화는 외부 라이브러리 없이 WebCrypto 만 씁니다(`supabase/functions/send-note-push/webpush.ts`). `npm run test:push` 로
  브라우저가 하는 복호화를 그대로 재현해 검사합니다.
- 알림 실패가 한마디 저장을 막지 않습니다(트리거가 예외를 삼킴). 같은 한마디는 `push_sent_at` 으로 두 번 울리지 않습니다.
- 410/404(사라진 기기)·401/403(키가 바뀐 구독)은 함수가 구독 표에서 지웁니다.
- 알림 그림은 서비스 워커가 정합니다: `icon: icons/icon-192.png`(앱 아이콘, 알림 카드의 큰 그림) ·
  `badge: badge-96.png`(안드로이드 상단 바용 — **투명 배경 + 흰색(#FFFFFF) 실루엣**). payload 에 아이콘이
  없어도 이 기본값을 쓰므로 함수를 다시 배포하지 않아도 됩니다. 배지는 앱 아이콘(그라데이션 배경 + 흰 달력)을
  그대로 줄이면 흰 네모가 되므로, 같은 심볼(달력+체크)을 도형으로 다시 그립니다 — `python3 scripts/make-badge.py`
  (`public/badge-96.png` · `public/badge-192.png`, 미리보기 `.tmp/badge-preview.png`).

**확인·문제 찾기**

```sql
select * from net._http_response order by created desc limit 5;   -- 트리거가 함수를 불렀는지
select endpoint, member_id, last_seen_at from push_subscriptions; -- 등록된 기기
select key, left(value, 12) from push_config;                     -- 설정(개인키는 앞 12자만)
```

함수 상태는 브라우저에서 `https://<프로젝트>.supabase.co/functions/v1/send-note-push?action=health` 로도 볼 수 있습니다
(구독 수·설정 키 목록).

### 🏆 월간 시즌 티어 · 🎁 보상 뽑기 상자

아이가 그 달에 **부모가 확인 완료(verified)한 공부**로 XP 를 모아 등급을 올립니다. 달이 바뀌면 새 시즌(1일 초기화)입니다.

| 무엇 | 규칙 |
| --- | --- |
| XP | 확인 완료 1건 **+10** (⚖️ 완료 시점에 따라 당일 **100%** · 하루 지남 **50%** · 이틀 이상 **25%**) · 그 날 할 일 100%면 **+20** · **3일 이상 연속 100%**면 그 뒤로 매일 **+10** |
| 티어 | 🥉브론즈 0–99 · 🥈실버 100–249 · 🥇골드 250–449 · 💠플래티넘 450–699 · 💎다이아 700–999 · 👑마스터 1000+ |
| 세부 단계 | 마스터를 뺀 5단계는 **III → II → I** 로 3등분 (총 16칸) → 하루이틀마다 한 칸씩 오릅니다 |
| 🔥 연속 100% | **평일(월~금, 공휴일 제외)** 만 셉니다. 토·일·공휴일은 일수에 넣지도, 못 했다고 끊지도 않습니다. 평일에 100%를 못 채우면 0일차로 돌아갑니다 |
| 지난달 | 지난달 최고 티어를 배지로 함께 보여 줍니다 |
| 🎁 상자 | **큰 티어가 바뀔 때만** 1개 — 브론즈→실버, 실버→골드, 골드→플래티넘, 플래티넘→다이아, 다이아→마스터 |
| 보상 | `+5·10·15·20분` 게임 시간에서 뽑기(플래티넘부터 큰 보상 확률 ↑). 부모가 `사용 완료` 처리 |

**승급 알림(폰 푸시)** — 부모가 확인 완료를 눌러 티어가 오르면, 가족 알림판에 축하 한마디
(`🎉 찬율이가 [실버 III] 티어로 승급했어요! 🎁 뽑기 상자가 열렸어요!`)가 올라가고
기존 `family_notes` 트리거가 그대로 **폰 알림**을 보냅니다. 한 승급 = 한 줄(`family_tier_events`)이라
폰이 여러 대여도 같은 승급을 두 번 알리지 않습니다. 알림은 `⚙️ 옵션 → 🔥 이벤트·보너스` 의 `🎁 보상 뽑기 설정` 에서 끕니다(6차 5번).

**⚖️ 완료 시점별 XP 차등 · 취소 회수** (§영민님 요청 2026-11-26)

| 언제 완료했나 (한국 날짜) | 그 항목 XP |
| --- | --- |
| 항목 날짜 **당일** | **10 XP** (100%) |
| **하루 지남** | **5 XP** (50%) |
| **이틀 이상 지남** | **2.5 XP** (25%) |

- 기준은 **완료 체크한 시각(`verified_at`)의 한국 날짜 − 항목 날짜(`due_date`)** 입니다. 기기 시간대와 상관없이 `Asia/Seoul` 로 셉니다.
  (예: 11/24 23:50 완료 = 당일 100%, 11/25 00:10 완료 = 하루 지남 50%)
- 예전 행 호환: `verified_at` 이 비어 있으면 `updated_at`, 둘 다 없으면 `due_date`(당일 100%)로 봅니다. `tasks` 표는 바꾸지 않았습니다.
- 그 날 **100% 보너스(+20)·연속 보너스(+10)** 는 그대로 **그 날 항목을 다 채웠는지**로 줍니다(지연 감점은 항목 XP 에만).
  그래서 어제 것을 오늘 다 채우면 항목은 25%씩이지만 그날 100% 보너스·연속은 이어집니다.
- **취소(되돌리기)하면 정확히 회수** — XP 는 저장값이 아니라 항목 목록에서 매번 다시 세므로, 되돌린 항목 XP(10/5/2.5)와 그 날 100% 보너스,
  연속 100% 가 끊겨 다음 날 잃는 보너스까지 그대로 사라집니다. 앱은 그 차이를 미리 계산해 토스트에 `22.5 XP 회수` 처럼 보여 줍니다(`xpChangeForStatus`).
- 이미 받은 🎁 뽑기 상자(`family_tier_events`)는 회수하지 않습니다. 티어가 내려가도 승급 기록·상자는 남고, 같은 칸을 다시 올라와도 새 상자를 또 주지 않습니다(칸마다 같은 id).
- 화면: 항목 카드에 `+10 XP` · `+5 XP · 하루 지남 50%` · `+2.5 XP · 이틀 이상 25%` 칩, 지난 날짜에는
  `⏱ 지난 날짜 — 지금 완료하면 항목 XP 50%` 안내, 티어 패널에는 `⚖️ 완료 XP` 안내와 `이번 달 지연 N개` 배지.

**저장 위치** — `family_tier_events`(승급·상자·사용 완료)와 `family_reward_settings`(뽑기 풀·알림)는
`supabase/schema.sql` 7번에 들어 있고, 이미 라이브 DB(`trhcatbuoslyjdhezobz`)에 적용했습니다.
쓰기는 RPC 로만 됩니다 — `study_tier_promotion`(승급 기록+상자+축하 한마디) · `study_open_reward`(상자 열기) ·
`study_use_reward`(부모+PIN 사용 완료) · `study_set_reward_settings`(부모+PIN 설정).
Supabase 없이 이 기기에만 저장하는 데모 모드에서는 같은 규칙으로 `localStorage` 에 남습니다.

## 6. 폴더 구조

```
src/
  App.tsx                 화면 조립, 주간/일자 상태, 토스트
  main.tsx                엔트리 (StudyProvider)
  demo-main.tsx           🧪 체험 페이지 엔트리 (뽑기 상자만 — 서버 요청·기기 저장 없음)
  index.css               Tailwind + 기본 스타일
  components/
    AppHeader.tsx         로고·가족명·프로필 전환
    WeekStrip.tsx         주간 달력 스트립
    DayOverview.tsx       날짜 요약 + 사람별 완료율 카드(이름·n/m개·%·막대) + 진행률 링
    ChildBoard.tsx        아이별 보드
    TaskCard.tsx          항목 카드 (완료 체크·시각·부모 메뉴)
    StatusBadge.tsx       상태 배지
    AddTaskSheet.tsx      추가/수정 시트
    CopySheet.tsx         공부 복사 시트 (아이별 · 날짜별 붙여넣기)
    ParentPinGate.tsx     부모 관리 PIN 잠금 화면 (숫자 키패드)
    ProfileSheet.tsx      역할 전환 시트 (아빠·엄마 + PIN 배지 · 관리 잠금 · 이름 바꾸기)
    FamilyNotesBoard.tsx  💬 우리 가족 한마디 (날짜별 알림판 · 실시간 · 안 읽은 글 배너)
    TierBadge.tsx         🏆 티어 엠블럼 SVG (방패·보석·왕관) + 이름 옆 배지
    TierPanel.tsx         🏆 시즌 스트립·상단 시즌 바·🎁 뽑기 상자(3택1 팝업 열기·사용 완료)
    RewardGiftModal.tsx   🎁 3택1 뽑기 팝업 (상자 3개·진동·Web Audio 효과음·폭죽/반짝이 연출)
    DemoGiftPage.tsx      🧪 demo.html 화면 (체험 배너·다시 뽑아보기·화면에만 남는 기록)
    ParentDashboard.tsx   📊 이번 주 요약 카드 + 주별/월별 상세 대시보드 (부모 전용)
    OptionsPage.tsx       ⚙️ 옵션 — 아이·요일별 기본 목록 편집 · 프리셋 원터치 · 버스트 타임 · 연속 보너스
    TimerPanel.tsx        ⏱ 뽑기 시간 나눠 쓰기 · 카운트다운 타이머 (부모 전용)
    Sheet.tsx             바텀시트 공통
    icons.tsx             인라인 SVG 아이콘
  lib/
    types.ts              도메인 타입
    date.ts               로컬 날짜 유틸 (월요일 시작) · 공휴일 표
    seed.ts               샘플 가족/이번 주 숙제
    store.ts              상태 전이·권한 검사·localStorage
    storage.ts            StorageAdapter (local | supabase), 변경 1건 단위 저장 타입
    supabase.ts           Supabase 클라이언트 · 행 매핑 · RPC 쓰기 · Realtime 구독
    app-settings.ts       ⚙️ 가족 설정(프리셋별 기본 목록·버스트 타임·연속 보너스·타이머 기록) 정규화·저장
    back-guard.ts         📱 뒤로가기 — 열린 창을 먼저 닫는 목록
    timer.ts              ⏱ 타이머 상태(localStorage: ends_at · remaining_sec)
    timer-context.tsx     ⏱ 타이머 Provider (카운트다운·일시정지·종료 알림)
    pin.ts                부모 관리 PIN (세션 보관 · 데모 모드 해시)
    defaults.ts           '기본 목록' — 같은 요일 패턴의 지난 기록으로 그 날 채우기
    notes.ts              💬 한마디 날짜(noteDate)·기기 저장·안 읽은 시각·시간 표기
    chime.ts              새 한마디 알림음 (아주 작은 두 음)
    reward-sound.ts       🎁 상자 효과음 (Web Audio — 틱틱·두근두근·팡파레, 음소거 기억)
    report.ts             📊 기간(주·월) 집계 — 진행도·연속 100%·보너스 시간 합산·취합용 텍스트
    push.ts               🔔 백그라운드 알림 등록(권한·구독·서버 등록·자동 회복)
    deeplink.ts           알림을 눌러 열 때의 날짜 링크(#date=2026-11-25&note=…) 해석
    study-context.tsx     React 상태/액션 훅 (낙관적 반영 + 실시간 병합 + 복사)
    demo-context.tsx      🧪 체험용 StudyContext (화면 안 상태만 — Supabase·localStorage 없음)
    theme.ts, cx.ts       색상 테마·className 유틸
demo.html                 🧪 뽑기 상자 체험 페이지 (Vite 멀티페이지 · src/demo-main.tsx)
supabase/schema.sql       테이블 + RLS + study_* RPC + Realtime + 가족/이번 주 시드 + 🔔 알림 트리거
supabase/functions/send-note-push/
  index.ts                🔔 Edge Function — 새 한마디를 가족 폰으로 push (DB·구독·발송)
  webpush.ts              RFC 8291(aes128gcm) 암호화 + RFC 8292(VAPID) 서명 — WebCrypto 만 사용
scripts/gen-setup.mjs     schema.sql·함수 → public/setup.html (SQL·함수 코드 복사 버튼 페이지)
scripts/test-webpush.mjs  암호화 라운드트립·VAPID 검증 (npm run test:push)
scripts/make-icons.py     홈 화면 아이콘 생성 — 둥근 모서리 안쪽 크롭(흰 모서리 없음) · maskable 여백 12%
scripts/verify-sync.py    동기화 전/후 화면 자동 검증
scripts/verify-live-sync.py  라이브 사이트에서 두 사람 시점 실시간 검증(테스트 항목 자동 정리)
scripts/verify-child-parent-defaults.py  프로필 아빠·엄마 PIN 전환 · 기본 목록 1탭 채우기 검증(데모 빌드)
scripts/verify-family-board.py  프로필 PIN 전환 · 부모 할 일 보드 · 💬 한마디 검증(데모 빌드)
scripts/verify-day-split.py  날짜 요약 완료율이 아이별로 나뉘는지 검증 — 카드 수·이름·개수·퍼센트·막대·나란히(데모 빌드)
scripts/verify-note-alert.py  💬 새 한마디 알림 경로 검증 — 서비스 워커 알림·진동·배너 닫기(데모 빌드)
scripts/verify-live-note-dates.py  라이브 사이트에서 💬 한마디가 날짜마다 따로 보이는지 · 배너 닫기 검증
scripts/verify-tier-ui.py  🏆 티어·🔥 연속 100%·🎁 3택1 뽑기 팝업(진동·효과음·나머지 상자 공개·기기 저장) 검증(데모 빌드)
scripts/verify-dashboard.py  📊 부모 요약 카드 → 상세 대시보드(주별/월별·기간 이동·보너스 합산·취합용 복사·아이 화면 미노출) 검증(데모 빌드)
scripts/verify-live-reward-dashboard.py  라이브 사이트에서 부모 대시보드 · (응답 스텁) 3택1 팝업 · DB 무변경 확인
scripts/verify-demo-gift.py  🧪 체험 페이지 검증 — 배너·자동 팝업·다시 뽑기·요청 0건·DB 무변경(로컬/라이브)
scripts/verify-season.mjs  🏆 티어·XP 구간·연속 100%·⚖️ 완료 시점별 XP 차등/취소 회수 계산 검증
scripts/verify-xp-delay-ui.py  ⚖️ XP 칩·지난 날짜 안내·완료/되돌리기 토스트와 회수 금액 검증(데모 빌드)
scripts/verify-night-features.py  📱 뒤로가기 종료 확인 · ⏱ 타이머 · 🔥 버스트 타임 · ⚙️ 옵션/프리셋 · ⑤ 연속 보너스 검증(데모 빌드)
scripts/verify-live-xp.py  라이브 사이트에서 XP 칩·안내·서비스 워커 v7 확인(읽기만)
public/manifest.json      PWA 매니페스트
public/sw.js              서비스 워커(앱 셸 캐시·오프라인 폴백·🔔 push 알림·알림 클릭 딥링크)
public/icons/             앱 아이콘(192/512/maskable/apple)
```

## 7. 배포

정적 호스팅이면 그대로 됩니다. `npm run build` → `dist/` 업로드 (Vercel/Netlify/Cloudflare Pages).

- 라이브: **https://youngma2.github.io/study-check-app/** (GitHub Pages, `gh-pages` 브랜치)
- 🧪 뽑기 상자 체험(같은 빌드의 두 번째 페이지): **https://youngma2.github.io/study-check-app/demo.html**
- SQL 복사 페이지: **https://youngma2.github.io/study-check-app/setup.html**
- 이 저장소용 배포 스크립트: `/workspace/deploy-study-check-app.sh`
  - `dist` 에서 **`sb_secret_` / service_role JWT** 만 검사해 막고, 공개용 `sb_publishable_` 키는 통과시킵니다.
  - `.env.local` 은 git 에 올라가지 않고, 빌드 시 값만 번들에 인라인됩니다.
- HTTPS + `manifest.json` + `sw.js`(서비스 워커)가 갖춰져 있어 Chrome/Android 에서 **앱처럼 설치**할 수 있습니다.
  주소창 오른쪽 설치 아이콘 또는 메뉴 → `앱 설치`. (iOS: 공유 → 홈 화면에 추가)
- 서비스 워커는 **네트워크 우선**이라 새 배포가 바로 반영되고, 네트워크가 없을 때만 캐시된 앱 셸을 씁니다.

## 8. 검증 기록

- **11차 1~6번 일괄 반영 (v0.91)** (2026-11-29 · 서비스워커 캐시 `study-check-shell-v21`)
  - `python3 scripts/verify-batch11.py --live` — **145개 통과** (390×844·360×844 헤드리스 Chrome · 정적 34 + 단위 18 + SQL(PGlite) 23 + 데모 UI 60 + 라이브 읽기 10 · 콘솔 오류 0 · 가로 넘침 0 · DB 행 수 그대로) · 새 배포 자동 새로고침은 `scripts/verify-batch11-sw-update.py` 로 따로 확인
    - ① 상단 좌측 헤더의 버전 표기를 없애고 맨 아래 푸터(`공부 체크 v0.91`)·옵션·도움말에만 남김
    - ② `오늘 공부 추가 → 기본 목록 편집` 에 **옵션과 같은 프리셋 줄**(`PresetBar` 공용 컴포넌트) — 등록된 프리셋을 눌러 확인·전환, `+ 프리셋 추가`·이름 저장·삭제를 **아이·관리자 모두** 사용
      · 프리셋 변경은 **단일 가족 DB**(`family_app_settings`)에 저장 — 아이는 `study_set_self_settings` 의 `p_preset_op`(create/rename/delete)로 저장(기본 3개는 이름·삭제 금지, 최대 12개)
      · **이번 배포 뒤 SQL 한 번 재실행 필요**(새 `p_preset_op`·`p_preset_label` 인자) — 안 하면 아이가 만든 프리셋은 그 폰에만 저장됩니다
    - ③ `오늘 공부 추가`(1회성)와 기본 목록 추가·편집 모두에 **`부모 확인` 체크 + 안내 문구** — 저장은 기존 `needParent`(note JSON)로 이어져 아이는 `[확인 요청]` → 부모 `[확인 완료]` 승인 흐름 그대로
    - ④ 새 배포 시 전 기기 자동 최신화 — `sw.js` 는 install 에서 `skipWaiting`, activate 에서 `clients.claim`, 화면(HTML)은 `no-store` 로 받고, 앱은 부팅·복귀 때 `registration.update()` 로 새 버전을 확인해 **활성화되면 곧바로 새로고침**(sessionStorage 8초 가드로 무한 새로고침 방지)
    - ⑤ 아이에게 개인 PIN 이 걸려 있어도 **관리자는 부모 PIN 만으로** 그 아이 화면·상점·보관함을 열람 — 아이 PIN 화면의 `부모(관리자) PIN으로 열기` → 부모 PIN → 아이 화면, ⋮ 메뉴에 `부모 화면으로`(초기 화면에서 아이 프로필을 직접 누를 때는 예전처럼 아이 PIN 유지)
    - ⑥ 360·390px 에서 **닉네임이 길어도 머리말 글자가 잘리지 않게** 관리자 `⏱️ 타이머 · ⚙️ 옵션 · ❓ 도움말` 은 머리말 바로 아래, 아이 `🛒 상점 · 🎒 보관함 · ❓ 도움말` 은 티어(계절 바) 카드 바로 아래 한 줄 버튼 바로 이동
  - 화면: `scripts/shots-batch11/` (`v-child-390` · `v-parent-longname-390` · `v-add-preset-390` · `v-options-presets-390` · `v-child-360` · `v-parent-360`)

- **9차 1~6번 일괄 반영** (2026-11-29 · 서비스워커 캐시 `v19`)
  - `python3 scripts/verify-batch9.py --live` — **98개 통과** (390×844·360×844 헤드리스 Chrome · 정적 + 단위 + 데모 + 라이브 읽기 · 콘솔 오류 0 · 가로 넘침 0 · DB 행 수 그대로)
    - ① 초기 화면(`누구세요?`) 안내를 짧은 문단·줄바꿈으로 나눠 모바일에서 읽기 좋게
    - ② 주(슈퍼) 관리자(아빠) 카드·계정 줄 위에 `👑` 왕관 + `관리자 · 주 관리자` 표시
    - ③ 포인트 상점 상품을 **가족 공용**으로 정리(등록한 사람과 상관없이 모든 학생에게 동일) · 관리자 화면에만 `등록한 상품은 모든 학생 계정에 동일하게 표시됩니다`
    - ④ 메인 달력 `[주간]` ↔ `[월간]`(42칸) 전환 — 완료 막대·🔥 버스트·공휴일 색 동일, 월 이동·날짜 선택 연동
    - ⑤ 부모 `⏱️ 타이머`·`⚙️ 옵션` 을 본문에서 머리말 프로필 왼쪽으로 (360px 한 줄)
    - ⑥ 아이 `🛒 포인트 상점`(내 P)·`🎒 보관함` 도 머리말로 (카드 안 버튼 제거, 360px 넘침 없음)

- **6차 1~7번 일괄 반영** (2026-11-29 · 서비스워커 캐시 `v16`)
  - `python3 scripts/verify-batch6.py --live` — **102개 통과** (390×844·360×844 헤드리스 Chrome · 정적 17 + 단위 6 + 데모 71 + 라이브 8 · 콘솔 오류 0 · 가로 넘침 0 · DB 행 수 그대로)
    - ① 아이·부모 목록 **구분선 우측의 작은 `+` 공부 추가 버튼 삭제** (맨 아래 [이날 공부 추가] · 빈 목록 안내는 그대로)
    - ② 그 자리에 **`🛒 상점`(아이 화면은 내 P 표시) · `🎒 보관함`** — 중복이던 아이 화면 큰 상점 카드와 부모 도구 4칸의 상점·보관함 타일을 없애 버튼이 한 곳으로 모였습니다. 부모가 카드의 버튼을 누르면 **그 아이의** 상점·보관함이 열립니다. 360px 에서도 한 줄에 들어갑니다.
    - ③ 관리자 PIN 화면의 **`🔑 비밀번호 찾기` 항상 표시** — 복구 질문이 없으면 등록 위치(⚙️ 옵션 → 🔐 설정·백업)를 안내하고, 있으면 바로 질문·6자리 코드로 재설정합니다.
    - ④ 백업 파일명 **`study-check-백업-YYYY-MM-DD-HHmmss.json`**(한국 시간) — 같은 날 두 번 저장해도 이름이 달라 덮어쓰지 않습니다(안내 문구도 갱신).
    - ⑤ **`🎁 보상 뽑기 설정` 을 부모 프로필 창에서 `⚙️ 옵션 → 🔥 이벤트·보너스` 로 이동** — 상자 게임 시간(+5·10·15·20분) · 큰 티어/세부 단계 승급 알림.
    - ⑥ **시간 직접 추가 · 시간 직접 차감 · 타이머 세 곳 모두 `+5분` · `+10분` · `+1시간` + `[초기화]`(0으로)** 로 통일(타이머의 5·10·15·20분 선택 버튼은 중복이라 정리).
    - ⑦ **`➕ 시간 직접 추가` · `➖ 시간 직접 차감` · `🕒 타이머`** 로 제목·아이콘 통일(`시간만 차감` 문구 제거, 사용 버튼도 `시간 직접 차감하기`).

- **5차 1~7번 일괄 반영** (2026-11-29 · 서비스워커 캐시 `v15`)
  - `python3 scripts/verify-batch5.py --live` — **79개 통과** (390×844 헤드리스 Chrome · 정적 9 + 단위 4 + 데모 53 + 라이브 13 · 콘솔 오류 0 · DB 행 수 그대로)
    - ① **[종료] 수정**: 클릭 핸들러 안에서(동기로) `popstate` 해제 → `window.close()` → `history.go(-(depth+1))`(depth 0 이면 `back()`) 한 번. 타이머 안의 history 이동은 안드로이드 크롬이 사용자 제스처가 끊겼다고 보고 막아서 “팝업만 닫히고 앱은 그대로”가 됐습니다. 700ms 뒤에도 화면이 보이면 안내 토스트 + 뒤로가기를 다시 잡아 둡니다.
    - ② 부모(관리자) 메인에서 **티어 범례 삭제** — 범례는 아이 화면에만
    - ③ 부모 메인의 **월말 결산 → `📊 학습 대시보드` 안으로 이동** (아이 화면 맨 아래에는 그대로)
    - ④ 옵션 → 비상 복구 질문 **기본 선택지 5개**(칩) + 직접 입력 유지
    - ⑤ 옵션 → 데이터 백업·복원에 **저장 위치 안내**(폰 `내 파일 → 다운로드(Download)` · `study-check-백업-YYYY-MM-DD.json`)
    - ⑥ `이날 공부 추가` 버튼 위·추가 창 상단에 **“선택한 날에만 적용되는 1회성 등록”** 안내(고정 목록은 옵션에서)
    - ⑦ 아이 화면 우측 상단 **프로필 전환 메뉴 제거** — 다른 사람 화면으로는 부모/관리자 화면에서만 전환, 본인 `⋮ → 프로필 관리` 는 유지

- **4차 1~12번 일괄 반영** (2026-11-29 · 서비스워커 캐시 `v14`)
  - `python3 scripts/verify-batch4.py --live` — **89개 통과** (390×844 헤드리스 Chrome · 단위 21 + 데모 57 + 라이브 11 · 콘솔 오류 0)
    - ① **부모 PIN 비상 복구**: 옵션 `설정·백업` 에서 복구 질문·답 + 1회용 6자리 코드를 솔트+해시로 저장 → PIN 화면 `비밀번호 찾기` 로 새 PIN 재설정 (이 기기 저장 모드는 즉시, 가족 DB 모드는 이 폰에서만 먼저)
    - ② ⑤ **아이 전용 프로필 창**: 아이 화면 상단 우측 `⋮` → `프로필 관리` (닉네임·학년·아이콘·아이 PIN 만, 생일·연락처 없음) · 아이가 자기 프로필을 눌러도 열립니다
    - ③ ⑨ **문구 통일**: `선물 상자` → **`뽑기 상자`**, 시간 보상은 부모·아이 모두 **`적립 완료`**
    - ④ ⑪ **상점 사용 처리**: 부모가 `[사용 완료]` 하면 보유 목록에서 빠지고 `구매·사용 내역` 에 **`사용 완료`** 로 남음(중복 사용 금지)
    - ⑥ **학습 대시보드 주별 게이지** 폭을 줄여 `완료/전체 · 100%` 가 한 줄(`whitespace-nowrap`)
    - ⑦ **데이터 백업·복원**: `[폰에 백업 저장(.json)]` · `[백업 파일로 복원]` (이 기기 저장 모드=전체, 가족 DB=옵션만)
    - ⑧ ⑫ **직접 시간 추가** (`시간만 차감` 바로 위) + `+5분` · `+10분` · `+1시간` 누적 버튼(추가·차감 입력란) · `+N분` 내역
    - ⑩ 보관함 하단 검은 안내 문구(`다 쓴 것은…`) 삭제
  - 추후 `.apk` + 구글 로그인 때는 **구글 드라이브 백업 / 폰 로컬 저장 중 선택**으로 넓힙니다(노션 `🔮 추후 계획`)

- **3차 1~13번 일괄 반영** (2026-11-28 · 서비스워커 캐시 `v13`)
  - `python3 scripts/verify-batch3.py` — **94개 통과** (390×844 헤드리스 Chrome · 데모 빌드 + 단위 + `--live` 라이브 읽기)
    - ① 월말 결산 기본 **3개월** → `[자세히]` 면 **12개월**, `[접기]` 로 다시 3개월
    - ② 관리자 화면 뽑기 상자 시간 보상 문구를 **`적립 완료`** 로 통일(인벤토리·티어 카드·뽑기 팝업·대시보드)
    - ③④ 앱을 열면 **프로필 선택 화면**이 먼저(4개 카드 + `+ 새 프로필 만들기`) · 새 프로필은 가족 설정 JSON 에 저장(추가 SQL 없음)
    - ④ 보관함 상단에 **P 와 남은 시간(분)** 을 함께, 총 적립 분 · 사용 분 · 남은 분 + **시간 적립·사용 내역**(기본 3개 · `[자세히]`)
    - ⑤ 선물 상자에서 뽑은 내역은 기본 **3개**, `[자세히]` 로 전부(보관함 · 티어 카드)
    - ⑥ 공부 목록 **줄에서 바로 수정** → 오른쪽 `[확인]` → `저장되었습니다` 팝업 / 맨 아래는 `+ 추가` 전용 + `[이 프리셋 저장]`
    - ⑦ `+ 프리셋 추가`(이름 붙이기 · 이름 바꾸기 · 삭제, 기본 3개는 그대로)
    - ⑧ 항목별 **과목 드롭다운** 인라인 수정 + `📥 다른 프리셋` 으로 바로 넣기(같은 항목은 요일만 합침)
    - ⑨ 버스트 타임 배수 **+25% · +50% · +75% · +100%** 버튼 — 배너·배지·완료 XP 까지 같은 배수(단위 검사로 1.5배 = 15 XP 확인)
    - ⑩ 보너스 XP 저장이 실제로 저장되고(`streakBonuses`) **`저장되었습니다` 팝업**
    - ⑪ 뒤로가기 종료 확인 `[종료]` — 쌓인 히스토리 칸 수를 세어 `go(-n)` 한 번 + 마지막 `back()` → **한 번에** 앱을 벗어남
    - ⑫ 프로필 선택 우선 진입 · **아이 개인 PIN**(솔트+해시로 가족 설정 JSON) · 부모가 **아이 PIN 초기화/다시 정하기**
    - ⑬ 중간 **광고 슬롯 자리**(`AdSlot`) — `ADS_ENABLED=false` 동안 화면에 보이지 않음(높이 0), 상용화 때 배너·`광고 지우기` 결제를 붙일 자리
  - 새 프로필의 공부 항목까지 가족 DB 에 저장하려면 `supabase/schema.sql` 의 `study_add_member` 함수가 있으면 됩니다(없어도 앱은 설정 JSON 으로 동작)

## 9. 다음에 붙이면 좋은 것
- **①~⑤ 새벽 수정사항 — 뒤로가기 종료 확인 · 타이머 · 버스트 타임 · 옵션/프리셋 · 연속 보너스** (2026-11-28)
  - ① **뒤로가기 종료 확인**: `App.tsx` 에서 히스토리 가드(`pushState` + `popstate`)를 두고, 메인 화면이면
    `앱을 종료하시겠습니까?` 모달. [취소] 는 그대로, [종료] 때만 `history.back()` 으로 앱을 떠납니다.
    열려 있는 창은 `back-guard.ts` 목록으로 관리해 뒤로가기가 **그 창부터** 닫습니다.
  - ② **뽑기 시간 나눠 쓰기 + 타이머**: `TimerPanel`(부모 전용) → `timer-context` → 뽑기 남은 시간에서 분 차감
    (`appSettings.timeUsage`) + 카운트다운. 일시 멈춤/재개/끝내기, 종료 시 모달·진동·효과음·브라우저 알림.
    `localStorage` 에 `ends_at`·`remaining_sec` 을 남겨 새로고침해도 유지.
  - ③ **버스트 타임**: 옵션에서 ON/OFF, 켜 둔 시간대(`burstWindows`)를 저장해 그때 완료한 항목은 끈 뒤에도 XP 2배.
    아이 화면 상단 배너. 설정은 `family_app_settings` 로 가족 폰이 함께 쓰고, 표가 없으면 이 폰에만.
  - ④ **옵션(공부 목록)**: 아이별·요일별 기본 목록 추가·수정·삭제, `학기중`·`방학`·`시험기간` 프리셋 원터치 전환.
    `기본 목록` 버튼이 옵션의 목록을 먼저 쓰고, 없으면 예전처럼 지난 기록/빠른 추가로 넘어갑니다.
  - ⑤ **연속 달성 보너스**: 3·7·14·30일 기준 보너스 XP(기본 30·70·140·300) + 🐣 쪼꼬 축하 한마디.
    토·일·공휴일과 할 일이 없던 날은 끊기지 않습니다. XP 계산은 `season.ts`(`XpRules`)에서 하고,
    부모 옵션에서 일수별 XP 를 바꿀 수 있습니다.
  - 검증: `python3 scripts/verify-night-features.py` — **48개 통과**(데모 빌드 390×844)
    - ① 뒤로가기 → 종료 확인 / 앱 유지 / [취소] / 창 먼저 닫기 / 부모 PIN 화면에서도 / [종료] 로 떠나기
    - ② 20분 중 7분 차감 → 13분 남음 · 07:00 카운트다운 · 새로고침 유지 · 일시 멈춤 유지 · 재개 ·
      `시간이 끝났습니다!` 알림 · 아이 화면은 남은 시간만(조작 버튼 없음)
    - ③ 버스트 ON/OFF·시간대 저장 · 아이 화면 배너 · 완료 토스트 `🔥 버스트 2배` · 카드 `+20 XP 🔥×2`
    - ④ 목록 추가·수정 · 프리셋 전환(학기중↔방학) · [기본 목록]이 그 목록을 넣음 · 설정 저장 위치 안내
    - ⑤ 3일 연속 = 130 XP(항목 30 + 100% 60 + 연속 10 + 보너스 30) · 주말 낀 5일 연속 = 210 XP ·
      보너스 30→50 조정 시 150 XP · 🐣 쪼꼬 축하 한마디
    - JS/콘솔 오류 0
  - 진동(`haptics.ts`): 사용자가 화면을 한 번도 만지지 않은 상태에서는 브라우저가 진동을 막고 콘솔 경고를 남기므로,
    그때는 조용히 건너뜁니다(막힌 진동과 결과는 같고 경고만 없음). `verify-note-alert.py` 도 '만지기 전엔 부르지 않음 +
    만진 뒤 새 글엔 진동' 으로 확인합니다.
  - 기존 검증도 그대로 통과: `verify-season.mjs`(144) · `verify-xp-delay-ui.py`(25) · `verify-tier-ui.py`(40) ·
    `verify-parent-pin.py` · `verify-dashboard.py`(34) · `verify-child-parent-defaults.py` · `verify-family-board.py` ·
    `verify-demo-gift.py`(28) · `verify-no-legend.py`(23) · `verify-future-lock-grade.py`
  - SQL: [`supabase/app-settings.sql`](supabase/app-settings.sql) (= `schema.sql` 9번, 여러 번 실행해도 안전) ·
    `setup.html` 자동 재생성 · 서비스 워커 캐시 `v9` → `v10`
  - 라이브 확인: `python3 scripts/verify-live-night.py` — **12개 통과**(https://youngma2.github.io/study-check-app/ · 실제 Supabase)
    - 서비스 워커 `study-check-shell-v10` · 라이브 번들에 ①~⑤ 코드 · `setup.html` 에 `study_set_app_settings`/`family_app_settings`
    - 아이 화면: 옵션·타이머 버튼 없음 · 동기화 정상 · 뒤로가기 → `앱을 종료하시겠습니까?` → [취소] 면 그대로
    - **DB 무변경**: `tasks` 498 → 498 · `family_tier_events` 9 → 9
    - 남은 것: 라이브 DB 에 `family_app_settings` 표를 아직 만들지 않아, 앱이 읽을 때 **네트워크 404 한 줄**이 콘솔에 남습니다
      (앱은 조용히 이 폰 저장으로 넘어가고 화면 오류는 없습니다). `supabase/app-settings.sql` 을 한 번 실행하면 사라지고,
      그때부터 옵션·버스트 타임·타이머 기록이 가족 폰에 함께 적용됩니다.
  - 화면: `downloads/study-night-parent.png` · `study-night-child.png` · `study-night-live-child.png`

- **📅 달력 하단 상태 안내 범례 제거** (2026-11-27)
  - 왜: 달력 카드 아래 `확인 대기 · 진행 중 · 모두 완료 · 공휴일` 범례 줄이 화면을 어지럽힌다는 영민님 요청.
  - 어떻게: `src/components/WeekStrip.tsx` 에서 범례 `<div>` 블록만 삭제. 날짜 칸 진행 막대·공휴일 점·`week-holidays` 공휴일 이름 줄은 그대로. 서비스 워커 캐시 `v8` → `v9`.
  - 검증: `python3 scripts/verify-no-legend.py` — **23개 통과**(390px 데모 빌드)
    - 달력 카드 안에 `확인 대기`·`진행 중`·`모두 완료`·`공휴일` 문구와 범례 색 점 없음
    - 기존 기능 그대로: 날짜 7칸 · 날짜 선택 · 다음 주 이동 · 공휴일(12/25 성탄절) 안내 줄·빨간 점 · 체크리스트 완료/되돌리기 · 한마디 등록 · 통계 대시보드 · 가로 오버플로 0px · JS 오류 0
  - 화면: `downloads/study_no_legend.png`
  - 라이브 확인: `python3 scripts/verify-live-no-legend.py` — **9개 통과** (아이 화면, 읽기 전용 · DB 무변경)
    - 라이브 달력 카드에 범례 문구·색 점 없음 · 날짜 7칸 · 서비스 워커 `study-check-shell-v9` 활성 · JS 오류 0
    - 화면: `downloads/study_no_legend_live.png`

- **🐣 자동 알림(티어 승급 · 부재중 전화)은 '쪼꼬' 명의로** (2026-11-26)
  - 왜: 승급 축하 한마디가 `family_notes.author_id = mem_dad` 로 들어가 화면·푸시에 **아빠**로 보였습니다.
    쪼꼬가 남긴 부재중 전화 기록도 본문만 `🐣 쪼꼬: …` 이고 작성자 배지는 아빠였습니다(영민님 지시로 전부 쪼꼬 명의로 변경).
  - 어떻게: `family_notes.author_kind`(`'member'` | `'jjokko'`) 한 칸을 더했습니다.
    - 글쓴이(`author_id`)는 그대로 부모입니다 — 그래야 아이 폰까지 푸시가 갑니다. **화면 표시만** 쪼꼬로 바꿉니다.
    - `study_tier_promotion` 은 한마디를 넣을 때 `author_kind = 'jjokko'`.
    - 새 RPC `study_add_jjokko_note(p_actor_id, p_content, p_id?)` — 부재중 전화처럼 쪼꼬가 남기는 글.
    - BEFORE INSERT 트리거 `study_note_before_insert_jjokko` — 본문이 `🐣 쪼꼬: …` 로 시작하면 자동으로 쪼꼬 글로 바꾸고 접두사를 덜어 냅니다(예전 방식으로 올리는 자동화도 그대로 동작).
    - 이미 올라간 글도 정리(8-5): 티어 승급 id(`n_…_tier_…`)·`🐣 쪼꼬:` 본문 → `jjokko`, 접두사 제거. **오늘 17:33 찬율 실버 III 승급 글과 17:49 통화 2 부재중 글 포함**(현재 쪼꼬 글 5건).
  - 앱: 알림판 행에 `🐣 쪼꼬` + `자동 알림` 배지(보라색), 새 글 배너·앱 안 OS 알림 제목도 `🐣 쪼꼬`, 푸시 함수(`send-note-push`) 본문도 `🐣 쪼꼬: …`.
  - SQL: `supabase/notes-jjokko.sql` (= `schema.sql` 8번, 여러 번 실행해도 안전). `setup.html` 도 자동 재생성.
  - 검증: `python3 scripts/verify-live-jjokko.py` — **22개 통과**(라이브 · 실제 DB)
    - DB: 쪼꼬 글 5건(티어 4 · 부재중 1) · 본문에 `🐣 쪼꼬:` 접두사 남지 않음
    - 오늘 알림판: 쪼꼬 행 4/4 · 작성자 전부 `쪼꼬` · `자동 알림` 배지 · 🐣 아바타 · 가족이 쓴 글은 그대로 `아빠`
    - 어제(11/25) 알림판: 지난 티어 승급 글도 `쪼꼬` 1/1
    - 새 글 배너: `새 한마디 · 🐣 쪼꼬` (본문 접두사 겹침 없음)
    - JS 오류 0 · 서비스 워커 `study-check-shell-v8`
  - 기존 화면 검증 그대로 통과: `verify-family-board.py` **23개 통과**(데모 · 엄마 글은 그대로 '엄마')
  - 라이브 DB RPC 실호출(트랜잭션 롤백으로 DB 무변경): `study_add_jjokko_note` → `jjokko` · `study_add_note('🐣 쪼꼬: …')` → `jjokko`+접두사 제거 · 사람 글 → `member` · `study_tier_promotion` → 승급 기록 + `jjokko` 한마디
  - 푸시 함수(`send-note-push`) 는 대시보드에서 두 줄 수정 후 재배포(`author_kind` 조회 + `🐣 쪼꼬` 이름) — `action: health` 응답 `ok · subscriptions 4 · serviceKeyPresent true` 로 배포 확인.
    **폰 상단바에 실제로 뜬 화면은 기기 화면이라 확인하지 못했습니다**(발송 경로·문구 코드까지만 검증).
  - 화면: `downloads/study_jjokko_today.png` · `study_jjokko_yesterday.png` · `study_jjokko_banner.png`

- **⚖️ 지연 완료 XP 차등 · 취소 회수** (2026-11-26)
  - 계산: `node scripts/verify-season.mjs` (**144개 통과**) — 당일 100%(10) · 하루 지남 50%(5) · 이틀+ 25%(2.5),
    한국 시간 자정 경계(UTC 로 저장된 시각 14:30Z = 당일 / 15:30Z = 하루 지남), 예전 행(`verified_at` 없음 → `updated_at` → `due_date`) 호환,
    섞인 날(10+5+2.5+100% 20 = 37.5), 되돌리기 회수(-30 · -5 · 연속 끊김 -40), 다시 완료(+22.5), 지난 시즌 회수(-30), 소수 XP 티어 계산
  - 화면: `python3 scripts/verify-xp-delay-ui.py` (**25개 통과**, 데모 빌드 390×844) — 카드 칩 `+10 XP` · `+5 XP · 하루 지남 50%` · `+2.5 XP · 이틀 이상 25%`,
    지난 날짜 안내(50%·25%), `⚖️ 완료 XP` 안내, 오늘 완료 토스트(`+10 XP · 100% 보너스 +20`), 늦게 완료(`+2.5 XP · 이틀 이상 25%`),
    되돌리기 토스트 `22.5 XP 회수` → XP 72.5 → 50 원복, JS 오류 0
  - 화면: `downloads/study_xp_child_today.png` · `study_xp_child_yesterday.png` · `study_xp_child_two_ago.png` ·
    `study_xp_notice_50.png` · `study_xp_notice_25.png` · `study_xp_parent_late_complete.png` · `study_xp_revert_toast.png`
  - `tsc --noEmit` 0 · `npm run build` 성공 · 서비스 워커 캐시 `study-check-shell-v7`
  - **라이브**(https://youngma2.github.io/study-check-app/ · 실제 Supabase `trhcatbuoslyjdhezobz`) `python3 scripts/verify-live-xp.py` **16개 통과**
    - `sw.js` = `study-check-shell-v7`
    - 화면 XP 가 DB 를 같은 규칙으로 다시 센 값과 일치 — 예원 **20 XP**(11/25 당일 완료 2건) · 찬율 **50 XP**(11/25 당일 완료 5건, 전화 항목 제외)
    - 오늘 항목 카드 7개 모두 `+10 XP` · 어제(11/25) 안내 `지금 완료하면 항목 XP 50%` · 남은 항목 `+5 XP · 하루 지남 50%` · 완료 항목 `+10 XP` · 그제(11/24) 안내 `XP 25%`
    - JS 오류 0 · **DB 무변경**: `tasks` 497 → 497 · `family_tier_events` 1 → 1 · 완료 상태 그대로
    - 화면: `downloads/study_xp_live_child1.png` · `study_xp_live_child2_yesterday.png` · `study_xp_live_notice.png`
  - 기존 화면 검증도 그대로 통과(실패 0): `verify-tier-ui.py`(40) · `verify-dashboard.py`(34) · `verify-parent-pin.py` ·
    `verify-family-board.py` · `verify-child-parent-defaults.py` · `verify-day-split.py` · `verify-demo-gift.py`
    - 이 중 날짜·요일이 박혀 있던 검사는 `page.clock.set_fixed_time(...)` 으로 '오늘'을 고정해, 시간이 지나도 같은 결과가 나오게 했습니다
      (2026-11-25 수요일 기준). 통화 항목 카드 수도 샘플 주간 목록에서 세어 비교하도록 바꿨습니다.
    - 샘플(데모) 숙제의 완료 시각도 `T20:40:00Z` → `T11:40:00Z`(한국 시간 20:40)로 바로잡아,
      샘플에서도 '그 날 완료 = XP 100%' 로 보입니다.

- **🧪 뽑기 상자 체험 페이지(demo.html) — 실제 팝업 그대로 · Supabase·기기 저장 없음** (2026-11-25)
  - **라이브**: **https://youngma2.github.io/study-check-app/demo.html** (HTTP 200 · 같은 `gh-pages` 배포의 두 번째 페이지)
  - `python3 scripts/verify-demo-gift.py --live` — 실제 사이트 + 실제 Supabase DB, 390×844 헤드리스 Chrome **30개 검사 통과**
    - 접속하자마자 3택1 팝업 자동 열림 · 상자 3개 · 고르기 전 숫자 숨김 → `+15분` 당첨 · 나머지 두 상자 `+10분, +5분` 공개
    - 진동 `15 → [20,40,20,40,50] → [40,30,80] → 10` · 효과음 Oscillator 26개 · 🔊/🔇 토글 · `사용 완료`(화면에만)
    - 닫으면 버튼이 `🎁 다시 뽑아보기` 로 바뀌고 기록 1건 → 다시 뽑으면 고르기부터(`+10분`) → 기록 2건
    - Supabase 요청 0건 · RPC 0건 · 실제 앱 키(`study-check.db`·`tier-events`·`reward-opens`) 없음(`study-check.demo.reward-sound.v1` 만)
    - DB: `tasks` **497 → 497** · `family_tier_events` **0 → 0** (아무것도 쓰지 않음) · JS·콘솔 오류 0
    - 화면: `/workspace/downloads/study_demo_live_choose.png` · `study_demo_live_result.png` · `study_demo_live_closed.png` · `study_demo_live_second.png`
  - `python3 scripts/verify-demo-gift.py` — 로컬 `dist` 빌드 **28개 검사 통과**(같은 항목 · 스크린샷 `study_demo_local_*.png`)
  - 구조: `demo.html`(Vite 멀티페이지 엔트리) + `src/demo-main.tsx` + `src/components/DemoGiftPage.tsx` + `src/lib/demo-context.tsx`
    — 실제 `RewardGiftModal` 을 한 줄도 고치지 않고 그대로 쓰고, RPC(`study_open_reward` 등)·DB·localStorage 는 체험용 컨텍스트가 아예 부르지 않습니다.
  - `tsc --noEmit` 0 · `npm run build` 성공 (다른 화면·검증은 그대로)

- **🎁 3택1 뽑기 상자 팝업 · 📊 부모 대시보드** (2026-11-25)
  - `python3 scripts/verify-tier-ui.py` — 390×844 헤드리스 Chrome(데모 빌드) **40개 검사 통과**
    - 카드의 `🎁 눌러서 열기` → 화면 가운데 개별 팝업 · 상자 3개 · 고르기 전 숫자 숨김
    - 고르면 흔들리며 여는 중 → 당첨 시간이 크게(`+15분 게임 시간`) · 나머지 두 상자 값 공개(`다른 상자엔 +5분, +20분이 있었어요!`)
    - 진동 순서 `15` → `[20,40,20,40,50]` → `[40,30,80]` · 효과음 Oscillator 24개(외부 mp3 없음) · 음소거 버튼
    - 뽑은 값이 카드·`localStorage(study-check.reward-opens.v1)` 에 남고, 새로고침해도 그대로(중복 없음)
    - 부모 팝업에서는 당첨 뒤 바로 `사용 완료` → 카드 배지도 `사용 완료`
  - `python3 scripts/verify-dashboard.py` — 같은 데모 빌드 **34개 검사 통과**
    - 부모 화면 위쪽 `이번 주 요약` 카드: 아이별 완료율·🔥연속·🎁남은 시간 / 아이 화면에는 카드도 대시보드도 없음
    - 카드를 누르면 상세 대시보드: 주별(이번 주 89%·75%) · 연속 2일차·1일차 · 보너스 `받음 30분 · 사용 20분 · 남음 10분` + 전체 미사용
    - 주별 일별 막대 7칸 · 월별 캘린더(30칸)+주차별 요약표 · 이전 주/다음 주·이전 달/다음 달·이번 주 돌아오기
    - `📋 취합용 복사`: 주간/월간 텍스트(진행도·연속·보너스 내역·일별 달성률·합계)가 클립보드로
  - **라이브 검증** (실제 사이트 + 실제 Supabase DB, 390×844) `python3 scripts/verify-live-reward-dashboard.py` **31개 검사 통과**
    - 부모 PIN → 이번 주 요약 카드(실제 DB 기준 예원·찬율) → 상세 대시보드(2026.11.23–11.29, 아이 카드 2장, 0%) · 월별 2026년 11월 · 지난달 이동 · 취합용 복사
    - 아이 화면(`#as=mem_child2`)에는 요약 카드·대시보드·복사 버튼 없음 · JS 오류 0
    - 3택1 팝업은 라이브 DB 에 상자가 없어 **응답만 가짜 1건으로 바꿔**(서비스 워커 끈 창) 확인: 팝업·상자 3개·`+15분`·나머지 공개·진동 3단·효과음 26개·RPC `study_open_reward(p_event_id=ev_verify_…)` 호출·기기 저장
    - 확인 전/후 `family_tier_events` 가 **빈 상태 그대로**(DB 에 아무것도 쓰지 않음)
  - 화면: `downloads/study_gift_choose.png` · `study_gift_result.png` · `study_gift_parent.png` · `study_dashboard_summary.png` · `study_dashboard_week.png` · `study_dashboard_month.png` · `study_dashboard_child_hidden.png` · `study_live_summary.png` · `study_live_dashboard_week.png` · `study_live_dashboard_month.png` · `study_live_gift_choose.png` · `study_live_gift_result.png` · `study_live_child.png`
  - 캐시: 서비스 워커 셸 `study-check-shell-v5` · `tsc --noEmit` 0 · `npm run build` 성공
  - 참고: `verify-family-board.py` 는 이번 라이브 정리 커밋(`6b169f9`) 상태에서도 2개(통화 항목 아이 날짜 요약·보드 카드 수)가 실패합니다(변경 전 커밋에서도 동일 — 이 작업과 무관한 기존 실패).

- **🔔 백그라운드 알림(Web Push) 구조 · 코드 · 검사** (2026-11-25)
  - 암호화: `npm run test:push` (17개 통과) — '폰'이 만든 구독 키로 암호문을 실제로 복호화해 원문 일치 확인
    - 한국어 JSON 라운드트립 · 매번 다른 salt/일회용 키 · 다른 기기 키로는 안 열림 · 한글 300자(1,003바이트) 한 레코드
    - VAPID JWT: ES256 서명을 공개키로 검증 · `aud`=push 서비스 origin · `exp` 12시간(Apple 24시간 제한 이내) · 변조 서명 거부
  - DB: `node .tmp/pgtest/test-push-sql.mjs` (PGlite, 31개 통과) — `net.http_post` 스텁으로 트리거 호출까지 확인
    - SQL 1회·2회 실행 모두 안전(훅 비밀값·구독 유지) · `family_notes.push_sent_at` 추가 · 트리거 URL/헤더(note_id·x-study-hook)
    - 함수 호출이 실패해도 한마디 저장은 성공 · anon 은 `push_config` 공개키 한 줄만/`push_subscriptions` 접근 불가
    - `study_register_push` 업서트·actor 검증(42501)·빈 주소(22023)·120일 정리 · 다른 가족 구독 삭제 불가
  - 함수: `node .tmp/pgtest/test-push-function.mjs` (26개 통과) — DB·push 서비스를 가짜로 두고 실제 요청 검사
    - `action=config` VAPID 키 자동 생성(두 번째 호출은 같은 키) · 훅 없음/틀림 403
    - 글쓴이(아빠) 기기 제외 2대 발송 · 410 기기 삭제 · `push_sent_at` 기록 · 같은 글 재호출은 `already-sent` · 15분 지난 글 `stale`
    - 폰이 복호화한 알림: 제목 `💬 우리 가족 한마디` · `아빠: …` · 날짜 `2026-11-25` · 링크 `#date=2026-11-25&note=…`
    - 날짜 계산: id 의 날짜 우선 · 없으면 KST(UTC 15:30 → 다음 날, 14:59 → 같은 날)
  - 서비스 워커: `node .tmp/pgtest/test-sw.mjs` (15개 통과) — `self` 를 흉내 내 push/클릭 처리 검사
    - push → 제목·본문·tag·아이콘(절대 주소)·진동·한국어 · JSON 이 아니어도 뜸
    - 클릭 → **알림 즉시 닫기** + 열린 앱 창 포커스하며 `{type:'study-note-open', date}` 전달 / 창이 없으면 그 날짜 URL 로 열기
  - 로컬 빌드 화면: `python3 .tmp/pgtest/verify_deeplink.py` — `#date=2026-11-27` 로 열면 알림판이 그 날짜(`11/27 (금)`)
    - 서비스 워커 등록(`sw.js`)·셸 캐시 `study-check-shell-v3` · 딥링크 없으면 오늘 · 알림 권한 허용 기기는 자동 등록 시도에도 오류 0
  - 아직 라이브 검증 전: Supabase 에 SQL·함수를 올린 뒤 실제 폰(안드로이드 크롬·아이폰 홈 화면)에서 확인해야 합니다.

- **아이별 완료율 카드 · 홈 화면 아이콘 교체** (2026-11-25)
  - `python3 scripts/verify-day-split.py` — 390×844 헤드리스 Chrome(데모 빌드) 29개 검사 전부 통과
    - 아이 화면: 카드 1장(자기 것) · 이름·`3 / 4개`·`75%`·막대 75% · 동생 이름 없음 · 머리 요약 `전체 4개 · 완료 3개`
    - 부모 화면: 아이마다 카드 2장이 같은 줄에 176px씩 나란히 · `3 / 4개` 75% · `1 / 3개` 33% · 머리 요약 `전체 7개 · 완료 4개`
    - 항목이 없는 아이는 `0 / 0개` 0%(막대 없음) · JS 오류 0
  - 기존 검증도 그대로 통과(실패 0): `verify-parent-pin.py` · `verify-family-board.py` · `verify-child-parent-defaults.py` · `verify-note-alert.py` · `node scripts/verify-grade-math.mjs`(34)
    - `verify-future-lock-grade.py` 는 검사가 보는 날짜(2026-11-24)에 브라우저 시계를 고정해, 실제 날짜가 지나도 같은 결과가 나오게 했습니다(32개 통과)
  - **라이브 검증** (실제 사이트 + 실제 Supabase DB, 390×844 헤드리스 Chrome) — 부모 화면 PIN 을 풀고 확인
    - 부모 화면 오늘(11/25): 아이 카드 두 장이 나란히 `0 / 9개` `0%` 씩 · 머리 요약 `전체 18개 · 완료 0개` (오늘은 아직 완료가 없어 둘 다 0%) · 이름은 DB 에서 온 그대로
    - `manifest.json` 이 `icons/icon-192.png?v=2`·`icon-512.png?v=2`·`icon-maskable-512.png?v=2` 를 가리키고 셋 다 HTTP 200(192·512·512) · JS 오류 0
    - 화면: `/workspace/downloads/study_live_split_overview.png` · 완료율이 다른 예시(데모): `study_split_progress_example.png` (첫째 75% · 둘째 33%)
  - 아이콘: 원본 `downloads/study_app_icon_raw.png` 에서 둥근 모서리 안쪽으로 8.5% 크롭 → 흰 모서리 0 · maskable 은 같은 그라데이션을 2차 곡면으로 이어 그린 여백 12%(안전 영역) · `apple-touch-icon.png`(180)도 함께 교체
  - 캐시: `manifest.json`·`index.html` 아이콘 URL `?v=2` · 서비스 워커 셸 캐시 `study-check-shell-v2` · `tsc --noEmit` 0 · `npm run build` 성공

- **💬 우리 가족 한마디 날짜별 분리 · 알림 배너 터치 닫기** (2026-11-24)
  - `python3 scripts/verify-family-board.py` — 390×844 헤드리스 Chrome(데모 빌드) 69개 검사 전부 통과
    - 알림판 머리에 보고 있는 날짜(`11/28 (토)`) · 남긴 글 id 에 그 날짜(`n_2026-11-28_…`) · 빈 날 안내
    - 날짜 분리: 토요일에 남긴 글이 오늘·내일에 안 보임 · 내일에 남긴 글은 내일 알림판에만 · 돌아오면 그대로
    - 배너: 다른 날을 봐도 남아 있음 · 본문을 누르면 닫히고 그 글이 붙은 날(오늘)로 이동 · `✕` 는 보던 날짜 그대로 닫기만
    - 지운 글만 그 날 알림판에서 빠지고 다른 날 글은 그대로 · JS 오류 0
  - `python3 scripts/verify-note-alert.py` — 같은 데모 빌드 23개 검사 전부 통과
    - 서비스 워커 알림 경로·태그·진동 그대로 · 알림판을 눌러도 배너는 그대로
    - 배너 본문 누르기 → 닫힘 + 그 날 알림판 · 다시 열어도 울리지 않음 · `✕` → 닫힘 + 날짜 그대로
  - **라이브 검증** (실제 사이트 + 실제 Supabase DB) 17개 검사 전부 통과 — `python3 scripts/verify-live-note-dates.py`
    - 라이브 번들에 새 문구 반영 · DB 한마디 4건이 모두 `2026-11-24` 로 묶임 · `2026-11-25` 는 0건
    - 아이(`#as=mem_child1`) 오늘 알림판 `오늘 · 11/24 (화)` 에 4건 모두 보임 · 내일 알림판 `내일 · 11/25 (수)` 는
      `이 날 남긴 한마디가 아직 없어요` 로 따로 비어 있고 오늘 글이 새지 않음 · 배너를 누르면 오늘로 이동하며 닫힘 · JS 오류 0
    - 화면: `/workspace/downloads/study_live_notes_today.png` · `study_live_notes_tomorrow.png`
  - 기존 검증도 그대로 통과: `verify-parent-pin.py` · `verify-child-parent-defaults.py` · `verify-future-lock-grade.py` (실패 0)
  - `supabase/schema.sql`·`setup.html` 은 **바뀐 것 없음** (`study_add_note` 가 이미 `p_id text` 를 받음) · `tsc --noEmit` 0 · `npm run build` 성공

- **미래 날짜 완료 잠금 · 매년 3월 학년 자동 진급** (2026-11-24)
  - `node scripts/verify-grade-math.mjs` — 계산 로직 34개 검사 전부 통과
    - 학년도 경계: 2026-11-24 → 2026 · 2027-02-28 → 2026 · 2027-03-01 → 2027 (UTC 로 2/28 이어도 한국이 3/1 이면 2027)
    - `초4`·`중1` → 2026-11-24 그대로 / 2027-02-28 그대로 / 2027-03-01 `초5`·`중2` / 2029-03-01 `중1`·`고1`
    - 3/1 00:00 에 오르고 2/28 23:59:59 에는 안 오름 · `고3` → `졸업` · 학년 형태가 아니면(`유치원`·빈 값·`중4`) 그대로
    - 한국 오늘: UTC 15:30 = 한국 다음 날 00:30 → `2026-11-25`
    - store: 아이·부모 모두 미래 날짜 완료 거부(이유 문구 포함) · 상태·`verified_at` 그대로 / 오늘·지난 날은 완료 · 그날이 되면 완료
  - `python3 scripts/verify-future-lock-grade.py` — 390×844 헤드리스 Chrome(데모 빌드) 32개 검사 전부 통과
    - 오늘(11/24): `완료` 버튼 3개 · 잠긴 버튼 0개 → 완료하면 시각이 남고 DB 에도 `verified`
    - 내일(11/25): 카드 4개 = 잠긴 버튼 4개 · `disabled` + 자물쇠 + `그날이 되어야 완료할 수 있어요` · 완료 버튼 0개
      스크립트로 눌러도 완료가 생기지 않고(DB 0) 여전히 `할 일`
    - 다음 주(12/1): 새로 넣은 항목도 잠김 · 지난 날(11/23) 확인 대기 항목은 몰아서 완료됨
    - 부모 화면: 미래(11/26) 카드 7개 모두 잠김 · 오늘은 완료 가능
    - 학년: 2026-11-24 `중1`·`초4` (보드·프로필) / 2027-02-28 23:30 그대로 / 2027-03-01 00:30 `중2`·`초5` /
      2029-03-01 `고1`·`중1` / 2030-01-15 그대로 / 2032-03-01 첫째 `졸업` · JS 오류 0
    - 화면: `/workspace/downloads/study_app_future_lock.png`
  - **라이브 검증** (실제 사이트 + 실제 Supabase DB, 390×844 헤드리스 Chrome) 14개 검사 전부 통과 — `python3 scripts/verify-live-lock-grade.py`
    - 둘째(`#as=mem_child2`) `초4` · 오늘은 완료 버튼이 살아 있고 잠금 0개
    - 내일(11/25) 화면 카드 11개(= DB 13 - 아이 화면에서 숨는 📞 통화 2개) 전부 잠김 · `disabled`
      스크립트로 눌러도 DB `verified` 0건 그대로 · 다음 주(12/1)도 전부 잠김
    - 첫째(`#as=mem_child1`) `중1` · 첫째 화면의 12/1 8개도 모두 잠김 · JS 오류 0
  - 기존 검증도 다시 통과: `verify-parent-pin.py` 31개 · `verify-child-parent-defaults.py` 34개 · `verify-note-alert.py` 19개
    (복사·기본 목록으로 넣은 미래 날짜 항목은 이제 `잠긴 완료`로 세도록 검사를 맞췄습니다)

- **불필요한 파일 정리** (2026-11-24): 추적되지 않던 `supabase/migration_presets_rpc.sql` 은 앱에서 쓰지 않아 저장소에서 뺐습니다
  (내용은 `handoffs/🔒-미래-날짜-완료-잠금-🎓-매년-3월-학년-자동-진급/archive/` 에 보관). 개인정보(옛 PIN 숫자·실제 아이 이름) 흔적 0건.

- **프로필 PIN 전환 · 부모 할 일 · 💬 우리 가족 한마디** (2026-11-24)
  - `supabase/schema.sql` (PGlite) — 49개 검사 전부 통과 + 알림판 25개 검사 전부 통과
    - `family_notes` 열 구성·RLS·`replica identity full`·realtime publication(4개) 포함
    - anon 은 읽기만 / 직접 INSERT·UPDATE·DELETE 차단 · RPC 로만 쓰기
    - 아이·부모 모두 한마디 남기기 · 빈 글/300자 초과/없는 사용자 거부
    - 내 글은 스스로 삭제 · 아이는 남의 글 삭제 불가 · 부모는 PIN(맞는 PIN)일 때만 남의 글 삭제
    - 두 번 실행해도 표·한마디·숙제(39개) 그대로 · PIN 은 해시로만 저장
  - `python3 scripts/verify-family-board.py` — 390×844 헤드리스 Chrome(데모 빌드) 51개 검사 전부 통과
    - 아이 프로필에 아빠·엄마 + `PIN` 배지 · 아빠를 누르면 PIN 화면(목록은 아직 안 보임) · 취소하면 보던 아이 화면
    - PIN 을 정하면 **누른 아빠** 화면 · 부모끼리는 PIN 없이 · 아이로 갔다가 엄마를 누르면 다시 PIN · 틀린 PIN 거부 ·
      맞는 PIN 이면 **누른 엄마**(아빠 아님) · 새로고침 뒤에도 PIN 으로 열림
    - 부모 화면 토요일에 `부모 할 일` 보드(아빠 · `독서록 검사`) + 그 자리에서 `완료` 가능 · 아이 화면에는 안 보임
    - 알림판: 처음엔 빈 안내 → 남기면 글·글쓴이 표시 → 다른 사람 새 글은 위쪽 배너(누가·내용) → 닫으면 사라지고
      다시 열어도 울리지 않음 → 내 글 삭제해도 남의 글은 그대로
    - 📞 통화 1·2: 아이 화면에서는 목록·날짜 요약에서 빠짐(카드 1개만) · 부모 화면에서는 통화 1·2·하교 시간이 그대로 보임 · JS 오류 0
  - `python3 scripts/verify-child-parent-defaults.py` — 같은 데모 빌드 34개 검사 전부 통과 (프로필 흐름을 새 방식으로 갱신)
  - 부모 PIN 숫자와 아이 실제 이름을 저장소 전체에서 검색(node_modules·dist·dist-demo·.git 제외) → **0건**
- **라이브 검증 — 프로필 PIN 전환 · 부모 할 일 · 📞 통화 부모 전용 · 알림판 준비 상태** (실제 사이트 + 실제 Supabase, 390×844)
  - 32개 검사 전부 통과 · 읽기만 하고 가족 데이터는 바꾸지 않음
  - `setup.html` HTTP 200 · `family_notes`·`study_add_note`·`study_delete_note` 포함 · 메인 번들 HTTP 200
  - 아이(`#as=mem_child1`, 11/25): DB 12건 중 통화 2건이 빠져 카드 10개 · 날짜 요약 `전체 10개` · `통화`·`하교` 문구 없음
  - 아이 프로필: `아빠`·`엄마` + `PIN` 배지 · 아빠를 누르면 PIN 화면(목록 안 보임) · 취소하면 보던 아이 화면 그대로
  - 알림판: 표가 없을 때 `준비 중` 안내 + 입력 잠김, **공부 카드는 그대로 10개**
  - 부모(`#as=mem_dad`): PIN 으로 열림 · 11/25 에 `통화 1`·`통화 2`·`하교` 가 그대로 보임 · 11/28 토요일 `부모 할 일` 에
    아빠의 토요일 검사 항목 + 그 자리에서 `완료` 가능 · JS 오류 0
  - **남은 한 단계:** `setup.html` 의 SQL 을 한 번 실행하면 알림판이 켜집니다(그 전까지는 `준비 중` 안내).

- `npx tsc --noEmit` — 타입 오류 0 · `npm run build` 성공 (`dist/`, `setup.html` 자동 생성)
- `supabase/schema.sql` — 로컬 PostgreSQL(PGlite) 49개 검사 전부 통과
  - 시드(가족 1 · 구성원 4 · 이번 주 숙제 39개, 공개 시드는 `첫째`·`둘째`) · 두 번 실행해도 중복 없음 · Realtime publication 3개
  - anon: 읽기만 허용 / 직접 INSERT·UPDATE·DELETE 차단 / `family_secrets` 조회·쓰기 불가
  - 예전 3-인자 `study_set_task_status`·`study_delete_task` 는 남지 않음(PIN 우회 방지)
  - 아이: 자기 숙제 추가·바로 완료(시각 기록) 가능 / 남의 숙제 완료·되돌리기·수정·삭제 차단
  - 부모: 완료·되돌리기(PIN)·삭제(PIN)·이름 바꾸기(PIN) / PIN 없거나 틀리면 거부
  - PIN 은 평문이 아니라 해시로만 저장, 4자리만 허용, 이미 정한 PIN 은 지금 PIN 없이 못 바꿈
- `python3 scripts/verify-parent-pin.py` — 390×844 헤드리스 Chrome(데모 빌드) 31개 검사 전부 통과
  - 아이 시점: PIN 화면 없음 · 프로필에 부모 항목 없음 · 완료를 누르면 `오후 9:20 완료` 처럼 시각 기록 ·
    삭제·되돌리기 없음 · 이 날 공부를 내일로 복사(복사본은 `할 일`) · 12/25 성탄절 빨간 점·빨간 날짜·배지
  - 부모 시점: PIN 잠금이 먼저 · 잠금 전 목록 안 보임 · 두 번 입력 불일치 오류 · 관리 잠금 · 틀린 PIN 거부 ·
    맞는 PIN 으로 열림 · 삭제·완료·되돌리기 · JS 오류 0
- `python3 scripts/verify-child-parent-defaults.py` — 390×844 헤드리스 Chrome(데모 빌드) 34개 검사 전부 통과
  - 아이 프로필 맨 아래 `🔒 부모 관리로 돌아가기 (PIN 필요)` → PIN 화면이 먼저 · 취소하면 보던 아이 화면 그대로(잠금 유지)
  - 맞는 PIN 이면 부모(아빠) 화면 · 틀린 PIN 거부 · 부모가 아이 시점으로 바꾼 뒤에도 복귀는 PIN 부터 · JS 오류 0
  - 기본 목록: 일요일·공휴일(12/25)은 `쉬는 날에는 기본 목록을 넣지 않아요` 안내만 ·
    빈 다음 주 월요일에 월·수·금 패턴 7개(첫째 3 · 둘째 4)를 `할 일`로 채움 ·
    금요일에 둔 격주 `상담` 항목은 빠짐 · 두 번 눌러도 중복 없음 · 지난 기록이 없는 날은 프리셋으로 채움
- **라이브 검증 — 아이 화면 PIN 복귀 · 기본 목록** (실제 사이트 + 실제 Supabase DB, 390×844 헤드리스 Chrome) 22개 검사 전부 통과
  - 아이(`#as=mem_child2`): 프로필에 `🔒 부모 관리로 돌아가기 (PIN 필요)` 하나만(아빠·엄마 항목 없음) · 누르면 PIN 화면 ·
    `‹ 아이 화면으로` 취소하면 보던 아이 화면 · 틀린 PIN 거부 · 맞는 PIN 으로 아빠 화면
  - 부모→아이 시점으로 바꾼 뒤 복귀도 PIN 부터(세션이 풀려 있어도) · JS 오류 0
  - 기본 목록: 일요일·공휴일은 안내만 · 비어 있던 2027-01-05 에 17개 추가(토스트 17 = DB 17건, 모두 `todo`) ·
    두 번 눌러도 늘지 않음 · 검증에 쓴 17건은 모두 삭제해 그 날짜를 원래(0건)로 되돌리고, 옆 날짜(11/30) 가족 일정도 그대로임을 확인
- **라이브 검증** (실제 사이트 + 실제 Supabase DB, 390×844 헤드리스 Chrome) 28개 검사 전부 통과
  - DB: 구성원 표시 이름이 실제 아이 이름으로 바뀜 · `study_verify_parent_pin` 이 맞는 PIN 에 true, 틀린 PIN 에 false
  - 아이(`#as=mem_child2`): PIN 화면 없음, 프로필에 `아빠`·`엄마` 없음, 완료를 누르면 그 자리에서 완료 +
    시각이 DB(`verified_at`)에 저장, 삭제 버튼 없음
  - 부모(`#as=mem_dad`): PIN 잠금이 먼저, 틀린 PIN 거부, 맞는 PIN 으로만 열림, 아이 이름이 실제 이름으로 표시,
    되돌리기가 DB 에 반영, 삭제는 PIN, `관리 잠금` 으로 다시 잠금
  - 복사: 부모 화면에서 한 항목을 내일로 복사 → 내일 날짜에 같은 숙제가 `할 일`(완료 기록 없음)로 생김
  - 공휴일: 12/25 성탄절 빨간 점·주간 목록·날짜 제목 배지
  - 실시간: 부모가 추가한 숙제가 아이 화면에 새로고침 없이 등장
  - 검증용 숙제는 모두 삭제, 숙제 수 39개 원복
- `python3 scripts/verify-note-alert.py` — 390×844 헤드리스 Chrome(데모 빌드) 19개 검사 전부 통과 (그때 기준 · 지금은 위 23개로 늘었습니다)
  - 앱을 보고 있어도(`visibilityState=visible`) 알림이 나감 · 안드로이드 크롬용 `ServiceWorkerRegistration.showNotification`
    경로(태그 · `renotify` · 진동 `[150,80,150]`) · `new Notification` 은 서비스 워커가 없을 때만(2.5초 기다린 뒤)
  - 알림판을 눌러도 배너는 그대로 · 닫기 버튼으로만 사라짐 · 닫은 뒤 다시 열어도 울리지 않음 · JS 오류 0
- 라이브 DB 적용 SQL(비공개)을 예전 스키마 위에서 그대로 실행하는 마이그레이션 검사 — 21개 통과
  (PIN 해시 저장 · 아이 이름 변경 · 옛 확인 대기 → 완료 이전 · 두 번 실행 안전)

> `scripts/verify-sync.py` · `scripts/verify-live-sync.py` · `scripts/capture.py` 는 **예전 두 단계(완료 요청 → 확인 완료) 흐름** 기준의 기록용 스크립트입니다.
> 지금 흐름(바로 완료 + PIN)의 검증은 위 `verify-parent-pin.py` 와 라이브 검증이 담당합니다.

스크린샷: `/workspace/downloads/study_app_child_completed.png`(아이 완료 시각), `study_app_parent_pin.png`(PIN 잠금),
`study_app_parent_unlocked.png`(부모 화면), `study_app_copy_sheet.png`(복사 시트), `study_app_holiday.png`(성탄절 빨간 표시)

- **🏆 월간 티어 · 🔥 연속 100% · 🎁 뽑기 상자 · PIN 진동** (2026-11-25)
  - 계산: `node scripts/verify-season.mjs` (**86개 통과**) — XP 구간 28경계·16칸 왕복·연속 100%(주말/공휴일 제외,
    평일 미달 시 0일차, 오늘 진행 중이면 어제까지 유지)·📞 통화 항목 제외·월 경계·지난달 티어·뽑기 분포
  - 화면: `python3 scripts/verify-tier-ui.py` (**25개 통과**, 데모 빌드) — 티어 이름/XP/게이지, `🔥 7일차`,
    이름 옆·머리글·상단 바 엠블럼, 상자 2개(실버·골드), 눌러서 열기 연출 뒤 보상 표시, 새로고침 중복 없음,
    부모 PIN 화면 → 사용 완료 · 보상 설정 저장
  - PIN 진동: `python3 scripts/verify-pin-vibrate.py` (**8개 통과**) — 숫자·지우기 15ms, 틀린 PIN `[30,50,30]`,
    vibrate 없는 기기에서도 오류 0
  - 라이브 화면: `python3 scripts/verify-tier-live.py` (**9개 통과**) — 상단 시즌 바·이름 옆 엠블럼·
    Supabase 승급 기록을 읽어 🎁 상자 표시·상자 열기·JS 오류 0·서비스 워커 v4·부모 PIN 화면·키패드 11개
    (스크린샷 `downloads/study_tier_live_child.png` · `study_tier_live_box.png` · `study_tier_live_pin.png`)
  - 라이브 DB(`trhcatbuoslyjdhezobz`): `family_tier_events`·`family_reward_settings` 생성, RPC 4개 실호출 —
    중복 호출은 `created:false`, 세부 단계(4·5)는 상자 없음 / 큰 티어(3·6)만 상자, 아이가 설정 변경 42501,
    부모 PIN 없이 사용 완료 42501. 승급 한마디 → `push_sent_at` 1초 뒤 채워짐(= 트리거·함수 실제 발송)

- **🔔 알림 앱 아이콘 · 상단 바 배지** (2026-11-25)
  - 아이콘: `python3 scripts/make-badge.py` — `public/badge-96.png`(2494B)·`badge-192.png`,
    모서리 알파 0 · 불투명 부분은 순수 `#FFFFFF` 뿐 · 불투명 18.7% + 가장자리 안티에일리어싱 21.6%
  - 서비스 워커: `showNotification` 이 `icon: icons/icon-192.png` · `badge: badge-96.png` 를 항상 넣음
    (payload 에 값이 있으면 그것, 없거나 비면 기본값) `CACHE_NAME = study-check-shell-v6`
  - 라이브(https://youngma2.github.io/study-check-app/): `badge-96.png`·`icons/icon-192.png`·`sw.js` 모두 HTTP 200,
    `sw.js` 에 `study-check-shell-v6` · `badge-96.png` 포함, 받은 배지 PNG 실측 96×96 RGBA
    (모서리 알파 0 · 불투명 색 `(255,255,255)` 만)
  - 브라우저: 서비스 워커 v6 `activated`·구 캐시(v5) 삭제·`.../badge-96.png?v=4` 캐시 완료,
    scope `https://youngma2.github.io/study-check-app/` 기준 배지 주소 정상 해석
  - 실제 가족 알림은 보내지 않았습니다(테스트 푸시로 남긴 한마디·`push_sent_at` 없음)

- **①~⑨ 수정 대기 일괄 반영** (2026-11-28 · 서비스워커 캐시 `v11` · 커밋 `25867d7`)
  - `python3 scripts/verify-batch.py` — 통합 검증 **68개 통과** (390×844 헤드리스 Chrome · 데모 빌드 + 라이브 읽기)
    - ① 뽑기 시간 차감을 `⏱ 시간 타이머` / `⏳ 시간만 차감` 으로 분리, 아래에 **시간 사용 로그**(일시·아이·분·방식/사유, 최근 30건)
    - ② 종료 확인 `[종료]` — 창 닫기가 되는 창(설치형 앱)은 실제로 닫히고, 막히는 브라우저 탭에서는 쌓아 둔 기록을 한 칸씩 걷어 이전 화면으로 나감
    - ③ 옵션 공부 목록: 저장된 목록이 없으면 **지난 기록(DB)** 에서 같은 요일 최근 하루를 그대로 불러와 표시(`기존 기록에서 불러옴` 배지), 수정·삭제하면 저장
    - ④ 프리셋 버튼 → `○○ 프리셋을 적용할까요?` `[취소]`/`[적용]`
    - ⑤ 이벤트·보너스 탭에 **상자 보상 목록(분·P)** 추가·수정·삭제. 상자를 열 때 그 순간 보상을 확정(포인트면 장부에 적립, 목록을 나중에 고쳐도 이미 연 상자는 그대로)
    - ⑥ 당일분 100% 달성 시 **🐣 쪼꼬 축하 한마디**(하루·아이당 1회, 지난 날짜 이월분·부모 전화 항목 제외)
    - ⑦ **포인트 상점** — 아이: 잔액·상품·구매(포인트 즉시 차감) / 부모: 상품 등록·수정·삭제 · 구매 내역 · 지급 완료 · 포인트 지급
    - ⑧ 버스트 타임 **수동/자동**(월말 며칠 전부터 · 기본 7일)/**중복 적용**(4배) + 달력·날짜 요약 🔥 배지, 완료 XP `+40`(4배)까지 확인
    - ⑨ 메인 `[기본 목록]`·`[어제 것 가져오기]` → **옵션 → 공부 목록** 안(날짜 선택)으로 이동
  - 저장: 추가 SQL 없이 `family_app_settings` JSON + 이 폰 폴백. 상점 상품·포인트 장부는 숙제 표의 **상점 줄**(id `sp_…`/`pt_…`, 날짜 `2000-01-01`, 화면 목록에서는 걸러 냄)로 저장해 **아이도 자기 폰에서 구매**할 수 있습니다
  - 라이브: 서비스워커 `v11` · 콘솔 오류 0 · 숙제 498건 그대로 · 상점 장부 줄 0건 · 100% 축하 한마디 0건 (읽기만 했습니다)

## 9. 다음에 붙이면 좋을 것

- 부모에게 확인 대기 알림(Web Push / 카카오 알림톡)
- 매일 반복 숙제 템플릿(요일별 자동 생성)
- 주간 완료율 리포트, 아이별 보상(스티커)
- 가족 초대 링크(부모가 자녀 계정 연결)
