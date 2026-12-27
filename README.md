# PPDK Learning Platform — Prototype

Assignment 2 prototype for **CKS221/CSE341 Software Architecture and Design**.
It implements the architecture designed in Assignment 1 and demonstrates four
quality attributes with evidence that can be re-run, not just claimed.

---

## 1. Quick start

You need **Python 3.11 or newer** and **Node.js 18 or newer**. The script below
finds a Python that is installed but not on PATH, creates a project virtual
environment (`.venv`) and installs everything into it, so nothing global is
touched.

```powershell
# Windows, from the repository root.
# Windows blocks unsigned scripts by default; this allows them for this window only.
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

.\deploy\run-dev.ps1
```

Then open <http://127.0.0.1:5173>. The script installs what is missing, starts
both services and prints the URLs.

To get a clean demonstration state — answers, points and tests back to zero,
accounts kept, no restart needed:

```powershell
.\deploy\reset-demo.ps1
```

It reports what it cleared and prints the board, so you can see it is at zero
before you start. `.\deploy\reset-demo.ps1 -Hard` deletes the database file
instead, which does need the backend restarted.

**Demo accounts**

The sign-in screen shows one tile per child; the teacher entry is the padlock
button in the **top-left corner**.

| Account | Role | Sign-in | Credential |
|---|---|---|---|
| Adi | child | tap his picture | none — photo only |
| Mei Ling | child | tap her picture | none — photo only |
| Farah | child | tap her picture | none — photo only |
| Daniel | child | tap his picture | none — photo only |
| Kavitha | child | tap her picture | none — photo only |
| Zhi Hao | child | tap his picture | none — photo only |
| Cikgu Nurul | teacher | 🔒 **Teacher** (top-left) | **`admin` / `admin123`** |

Children sign in by tapping their photograph because they cannot read or type.
Teachers type an account name and password, because the teacher view reaches
other children's data. Both paths end in a **server-issued session token**; the
client never asserts who it is.

> **About the photographs.** They are stock portraits — Pexels License and CC0 —
> bundled in `frontend/public/avatars/` and credited in
> [`avatars/CREDITS.md`](frontend/public/avatars/CREDITS.md). The people in them
> are **not** the people the accounts describe; a real deployment would use
> photographs supplied by the school with the consent of each family. They are
> committed as files rather than loaded from a CDN because one of the
> demonstrated quality attributes is offline resilience.

> The teacher credential is seeded for the demo only. A real deployment would
> provision accounts out of band and never ship a default password.

### What it looks like

| Sign in | Count and compare | Letters and sounds | Look and answer |
|---|---|---|---|
| ![sign in](evidence/01-sign-in.png) | ![counting](evidence/13-lesson-counting.png) | ![literacy](evidence/14-lesson-literacy.png) | ![picture](evidence/18-lesson-picture.png) |

Every question carries something to look at, because our learners cannot read
the prompt: the counting task shows exactly the objects to count, the literacy
task shows a picture of the word, the picture task asks about a picture and
answers with pictures, and the shapes task draws the shapes on the buttons. A
backend test (`test_every_item_is_answerable_without_reading`) fails if a future
activity is added without a visual or glyphs.

The question text sits **above** the picture, so a teacher looking over a
shoulder reads the same words the child hears.

### The activity bank

The practice screen is organised by **chapter**, the way a teacher thinks about
the curriculum, rather than as one flat list.

| Chapter | Activity | Skill | Questions | What the child does |
|---|---|---|---|---|
| **1 · Numbers** | Count and compare | numeracy | 10 | counts objects, then says which of two groups has more or fewer |
| | Add and complete | numeracy | 8 | adds two groups, or works out how many more make a total |
| **2 · Words and sounds** | Letters and sounds | literacy | 8 | names a word's first letter, or finds the picture starting with a letter |
| | Look and answer | listening | 8 | names the picture, says where it lives, or what we do with it |
| **3 · Shapes** | Shapes | cognitive | 8 | finds a named shape, counts its sides, or picks it by property |
| | Match and sort shapes | cognitive | 8 | matches a shape, or spots the one that does not belong |

No single question may dominate an activity: a test fails if more than 60 % of
an activity's items ask the same thing, and another fails if an activity only
ever asks one question. That rule was added after the items were reported twice
for "just swapping the noun".

50 questions across three chapters and six activities. These are **bank A**, and
every child sees them.

Chapters and the order inside them are declared on the lesson class
(`chapter_id`, `chapter_title`, `chapter_order`, `lesson_order`), so adding a
seventh activity is still one folder under `backend/core/lessons/` — the API,
the child's screen and the teacher's view all read the registry. The
`GET /api/lessons/chapters` endpoint returns the grouping; a test asserts every
activity appears exactly once across the chapters.

### Two banks, and who may do what

| | **Bank A · the curriculum** | **Bank B · the question bank** |
|---|---|---|
| What it is | Chapters 1–3, 50 questions | 24 questions across 7 kinds of task |
| Who put them there | shipped in code | shipped in code |
| Who can change them | a developer, with a release | a developer, with a release |
| What a child sees by default | **all of it** | **nothing** |
| How a child meets it | opens any chapter | only if a teacher put it in a test and sent that test |
| Can a teacher write questions? | no | **no — only choose from the bank** |

The separation is enforced, not just shown:

| Rule | Where it is enforced | Test |
|---|---|---|
| A child cannot browse bank B | `GET /api/dashboard/bank` is teacher-only | `test_a_child_cannot_browse_the_bank` |
| Bank B is not a chapter | hidden from `chapters()` and from `/api/lessons` | `test_the_bank_is_not_one_of_the_chapters` |
| A child sees only tests sent to them | `test-<id>` resolves through the assignment row | `test_a_child_cannot_open_someone_elses_test` |
| Nothing appears if no test was sent | the chapter is omitted entirely | `test_a_child_with_no_test_sees_only_the_curriculum` |
| **Every bank question is picture-answerable** | counting shows the objects; the rest answer with pictures | `test_every_bank_question_is_answerable_without_reading` |

That last rule was a defect caught in review: the first version of the bank was
text only — "How many cups?" with no cups on screen. A child who cannot read has
nothing to answer from, so the same rule that governs the curriculum now governs
the bank, and a test fails if a future question is added without a picture.

![the child's view of both banks](evidence/16-child-home-tasks.png)

### Sending a test, and taking it back

![sending a test](evidence/21-teacher-tests.png)

A teacher picks questions from bank B, names the test, and picks recipients —
one child or several. Every send is its own test, so a child can hold more than
one, each with its own progress. **Recall** takes a test back from one child;
the assignment row keeps a `revoked_at` stamp rather than being deleted, so
"who had what, when" stays answerable.

| Feedback | Evidence panel |
|---|---|
| ![wrong answer](evidence/04-feedback-wrong.png) | ![evidence panel](evidence/06-evidence-panel.png) |

The second image is the live evidence panel: **1.2 ms p95** tap-to-paint across
44 samples, against the 100 ms budget, with 100 % of samples inside it.

### Offline behaviour, captured with a real network outage

| Network cut | Answers queued | Reconnected | Teacher sees them |
|---|---|---|---|
| ![offline detected](evidence/07-offline-detected.png) | ![two queued](evidence/09-offline-two-queued.png) | ![synced](evidence/10-back-online-synced.png) | ![teacher](evidence/11-teacher-sees-synced-progress.png) |

The second image is the important one: the tablet is offline, two answers are
held locally, and the *next question still loads* because items are prefetched.
After reconnecting, the third image shows the queue empty and the fourth shows
Mei Ling's 20 points and `shapes 2/2` on the teacher dashboard — the answers
submitted offline really arrived.

These screenshots are regenerated by `tools/capture.mjs`,
`tools/capture-lessons.mjs` and `tools/capture-offline.mjs`, which drive the
running app through a headless browser (the offline one uses CDP network
emulation to cut the connection). They are not mock-ups.

### What the child sees

![my progress](evidence/20-child-progress.png)

Assignment 1 says children "review their progress", so that view is theirs, not
only the teacher's: one ring per chapter, a star count, and a row per activity.
A child who cannot read gets the amount of colour in the ring and the tick; the
numbers are there for the adult standing next to them.

The child's screens are written for someone who cannot read:

| Instead of | The child gets |
|---|---|
| "To do / In progress / Done" | `○` / `◐` / `✓`, colour-coded, with the fraction underneath |
| "Chapter 1" | a numbered badge `1` |
| "No speech voice on this device — read the question on screen" | a crossed-out speaker button (never an instruction they cannot follow) |
| "Your teacher set you some tasks" | removed — the task card shows itself |

Every remaining label is duplicated in an `aria-label`, so nothing is lost for a
screen reader or a teacher. The interface never asks a non-reading child to read.

### What the teacher sees

The dashboard is four tabs, because it had grown into one long scroll:

| Tab | What is on it | How often a teacher needs it |
|---|---|---|
| **Children** | the class table: points, completion, tests held, chapters, and a **View** button per child | every session |
| **Tests** | pick questions from bank B, send them to children, recall or delete a test | when setting work |
| **Rewards** | give a reward (points can only be added) | now and then |
| **Reports** | recent rewards, one child's per-question record, and the data reset | when reviewing |

![teacher dashboard](evidence/12-teacher-sees-synced-progress.png)

Completion is reported **against each activity's real size**, not against the
questions a child happened to open: `Adi — 1 of 13 (8%) · counting 1/5 (20%)`.
A progress bar states the same numbers in text, so the column is readable
without relying on colour.

The page refreshes every five seconds and has a manual **Refresh** button, so a
teacher watching the dashboard sees answers arrive — including answers that were
queued on a tablet while it was offline.

**Record** on any row opens that child's answers question by question: which
activity, the question as the child saw it, how many tries, whether it ended
correct, the final answer and the time.

![one child's record](evidence/19-teacher-record.png)

### Clearing recorded data

A demonstration needs a clean slate, and a teacher fixing a mistake needs the
same for one child. **Clear recorded data** at the bottom of the dashboard
removes answers, point totals, reward records and tasks — for one child or for
everyone — after a second confirming click.

Accounts and passwords are never touched, the request must carry
`confirm: true`, and a child token is rejected. Note that the API itself allows
this; it is a deliberate teacher capability, not an oversight.

| Guard | Test |
|---|---|
| A teacher can clear one child | `test_teacher_can_clear_one_child` |
| Other children keep their records | `test_clearing_one_child_leaves_the_others_alone` |
| Clearing everyone leaves accounts intact | `test_reset_keeps_the_accounts` |
| A missing `confirm` is refused | `test_reset_requires_confirmation` |
| A child cannot clear data | `test_a_child_cannot_clear_data` |

> Fixed in review: the dashboard previously showed `solved / attempted`, which
> read as "1 of 1" for a child who had answered one question out of five. It now
> shows `solved / total` per activity plus an overall percentage.

### Moving around an activity

`← Back` leaves the activity; `◀` steps back one question (disabled on the
first) and `Next →` steps forward. Going back does not lose an answer already
submitted: re-answering replaces it, which is the same rule that governs a
retry.

**Running the services by hand**

```bash
# backend  (Python 3.11+)
pip install fastapi uvicorn
uvicorn backend.main:app --reload --port 8000

# frontend (Node 18+)
cd frontend
npm install
npm run dev
```

> Note on Windows: the placeholder named `python` that ships with Windows
> (the Microsoft Store stub) does not run. Install Python from python.org and
> tick *Add python.exe to PATH*.

---

## 2. Code organisation

This mirrors Figure 5 of the Assignment 1 report exactly — the four top-level
packages and the package boundaries inside `backend/` are the same.

```
ppdk-platform/
├── frontend/                 React + Vite single-page client
│   └── src/
│       ├── pages/            login, child home, activity, teacher dashboard
│       ├── components/       offline badge, evidence panel
│       ├── api/              REST client + offline queue
│       ├── state/            session, connection, latency log
│       ├── a11y/             WCAG contrast helpers
│       └── audio/            synthesised feedback cues
├── backend/                  FastAPI service
│   ├── api/                  HTTP endpoints (lessons, attempts, dashboard, login)
│   ├── auth/                 role-based access control
│   ├── services/             activity engine, progress, rewards
│   ├── core/
│   │   ├── contracts/        Lesson ABC and DTOs — the shared interface
│   │   ├── lessons/          one folder per activity (the plug-ins)
│   │   ├── registry/         discovery + @register
│   │   └── pipeline/         grading, framework- and database-free
│   ├── repositories/         SQLite data access
│   ├── models/               domain entities
│   └── tests/                16 tests
├── deploy/                   Dockerfiles, compose, run and reset scripts
└── tools/                    headless screenshot capture for the evidence
```

**Dependency rule** (the one Assignment 1 committed to): `api → services →
core`, and `services → repositories → models`. `core` never imports FastAPI or
SQLAlchemy, which is why the activity rules are testable without a server.

---

## Assignment 1 traceability

Everything the Assignment 1 report promises is implemented; this table is how
to check that claim quickly.

### Table 2 — logical modules → code

| A1 module | Implementation |
|---|---|
| Login UI · Activity UI · Dashboard UI | `frontend/src/pages/` — `LoginPage`, `LessonRunnerPage`, `TeacherDashboardPage` (+ `ChildHomePage`) |
| Auth | `backend/auth/` (+ `repositories/session_repo.py`) |
| **Dashboard Service** | `backend/services/dashboard_service.py` |
| **Activity Engine** | `backend/services/attempt_service.py` + `backend/core/pipeline/` |
| **Progress Tracker** | `backend/services/progress_service.py` |
| **Reward System** | `backend/services/reward_service.py` (+ `repositories/reward_event_repo.py`) |
| Database | `backend/repositories/` + `backend/models/` |

### Table 5 / Figure 1 — features and use cases

| A1 feature / use case | Implemented | Where | Tests |
|---|---|---|---|
| Login with avatar | ✅ | `api/login.py` `POST /login/child` | `test_auth.py` |
| Login with account & password | ✅ | `api/login.py` `POST /login/teacher` | `test_auth.py` |
| **Assign & track task** | ✅ | a teacher picks questions from bank B and sends a **test** to one or more children: `test_service.create`, `POST /dashboard/tests`, the **Tests** tab; the child sees it as "From your teacher" | `test_dashboard.py` |
| Complete task | ✅ | `api/attempts.py` + `attempt_service` | `test_api.py` |
| View progress | ✅ | `progress_service.summary/overall`; progress dots for the child, completion bars for the teacher | `test_dashboard.py` |
| **Manage reward** | ✅ | `dashboard_service.award_bonus` / `reward_history`; teacher **GIVE A REWARD** form | `test_dashboard.py` |
| Earn reward | ✅ | automatic points on a solved item, never twice | `test_api.py` |
| **View reports** | ✅ | `dashboard_service.report` / `summary_report`; teacher **REPORTS** section | `test_dashboard.py` |
| **View progress (child)** | ✅ | `GET /api/me` + the **My progress** screen | `test_dashboard.py` |

The database stores what Table 2 says it must: accounts, activities, **task
assignments** (`tests` + `test_questions` + `test_assignments`), latest final
results, successful progress and rewards.

> **A1 calls this "assign and track tasks"; the prototype calls it a test.** The
> model is narrower than A1 implied: a teacher does not assign a whole activity,
> because the curriculum is already available to every child, and does not write
> questions, because both banks ship with the product. What a teacher assigns is
> a selection from bank B. This is a deliberate refinement, not a gap, and it is
> the one place where the vocabulary differs between the two reports.

### Where the implementation refines Figure 5

Figure 5 draws `core/` with only `contracts` and `lessons`. The code also has:

| Addition | Why |
|---|---|
| `core/registry/` | A1's own Figure 5 note says *"registration or configuration may still need updating when a new activity is added"* — this is that registration, kept inside `core` so no outer layer is involved |
| `core/pipeline/` | the grading step, split out of `contracts` so the pure rule can be tested without a lesson instance |
| `core/lessons/lesson_bank/` | the second bank is an activity like any other, but flagged hidden so it never becomes a chapter |
| `repositories/session_repo.py`, `test_repo.py`, `reward_event_repo.py` | sessions, sent tests and reward adjustments are persistence concerns; the layered dependency rule is unchanged |
| `services/lesson_service.py` | one place that turns a `lesson_id` into a lesson, because a sent test is resolved from the database rather than the registry |

Two deliberate, documented gaps remain: the teacher dashboard is read-only for
*editing* an activity's content, and there is no password reset or account
management. Both are stated under "Known limitations".

---

## 3. The four quality attributes and their evidence

### 3.1 Usability / Accessibility
*Decision:* one question per screen, no decoration, avatar sign-in, spoken
prompt button.

Measured in a real browser at 1280×900 (`tools/measure-a11y.mjs`), not just
asserted against the stylesheet:

| Measurement | Result |
|---|---|
| Child avatar tile | **320 × 220 px** |
| Answer buttons | **586 × 168 px** |
| Speaker / back buttons | **112 × 112 px** |
| Teacher corner button (adult, top-left) | **129 × 64 px** |
| Smallest target anywhere (*Sign out*, evidence reset) | **44 px**, the WCAG 2.5.5 minimum |
| Text contrast, every element sampled | **7.03:1 – 17.85:1, all AAA** |
| Double-tap delay | removed via `touch-action: manipulation` |

| Evidence | Where |
|---|---|
| Child avatar tiles | **112 px** minimum, measured 320 × 220 | `src/styles.css`, asserted in `src/a11y/targets.test.ts` |
| Six colour pairs meet WCAG AA; body text and button labels reach AAA | `src/a11y/contrast.test.ts` (computed, not eyeballed) |
| Above measurements repeated on the rendered page | `tools/measure-a11y.mjs` → `evidence/a11y-measured.json`, printed by `tools/print-a11y.py` |
| Visible focus ring, `prefers-reduced-motion`, `aria-live` on feedback | `src/styles.css`, `src/pages/LessonRunnerPage.tsx` |
| **Every question is spoken** with the Web Speech API (slowed to rate 0.85), because these are listening tasks for children who cannot read the prompt; the 🔊 button repeats it | `src/audio/speech.ts`, `src/audio/speech.test.ts` (9 tests) |
| **Every question is also picture-answerable** — objects to count, a picture of the word, or shapes drawn on the buttons — enforced by a contract test | `test_api.py::test_every_item_is_answerable_without_reading` |
| No voice installed → the text is still shown, the 🔊 button explains it, and a tone keeps the interaction audible | `src/pages/LessonRunnerPage.tsx` |
| Wrong answers show a gentle hint, never a red cross | `evidence/04-feedback-wrong.png` |

### 3.2 Modularity / Extensibility
*Decision:* every activity implements one interface (`core/contracts/lesson.py`)
and is discovered automatically; nothing else in the backend knows any concrete
lesson.

| Evidence | Where |
|---|---|
| A new activity is **one folder**. `test_new_activity_needs_no_change_to_existing_code` writes a brand-new lesson package at run time, re-discovers, and grades it through the same contract — no existing file is edited | `backend/tests/test_extensibility.py` |
| Existing activities keep working after the new one is added (asserted in the same test) | `backend/tests/test_extensibility.py` |
| Duplicate ids fail loudly instead of silently overriding | `backend/tests/test_extensibility.py` |
| One API endpoint serves every activity, because it only sees the contract | `backend/api/lessons.py` |
| 3 shipped activities (`counting`, `literacy`, `shapes`) with different interaction models | `backend/core/lessons/` |

**Demo move:** drop a new folder into `backend/core/lessons/`, restart, and it
appears in the app with no other change. See §5.

### 3.3 Basic fault tolerance / offline resilience
*Decision:* an answer is never lost. If the tablet cannot reach the server it is
written locally and replayed when the connection returns.

| Evidence | Where |
|---|---|
| Queue replays answers **in order**, exactly once | `src/api/offlineQueue.test.ts` |
| A failure mid-replay **keeps** the unsent answers and resumes from the failed one | `src/api/offlineQueue.test.ts` |
| Corrupted storage and a **locked-down localStorage** (private mode) degrade gracefully instead of crashing | `src/api/offlineQueue.test.ts` |
| The child sees a plain-language badge (`Offline — N saved on this tablet`) | `src/components/OfflineBadge.tsx` |
| Automatic drain on the `online` event, plus a timer for devices that never fire it | `src/state/useOnline.ts` |

**Demo move:** open DevTools → Network → *Offline*, answer two questions (the
badge counts them), go back online, and watch the queue drain. The teacher
dashboard then shows the answers.

### 3.4 Performance (feedback under 100 ms)
*Decision:* the reaction to a tap is drawn on the next frame and **never waits
for the network**; correctness arrives afterwards.

| Evidence | Where |
|---|---|
| Measured **tap → painted: 1.2 ms p95** across 44 samples, 100 % inside a 100 ms budget | on-screen evidence panel, `evidence/06-evidence-panel.png` |
| Audio is **synthesised** on a pre-built audio graph: 0.1–0.2 ms to schedule, no fetch, no decode | `src/audio/audioEngine.ts` |
| The acknowledgement is painted before the request is even awaited | `src/pages/LessonRunnerPage.tsx` |
| Audio can never block the UI: `resume()` is raced against a 250 ms timeout | `src/audio/audioEngine.ts` |
| Server round trip is reported **separately** and not used to claim the budget | `src/state/perfLog.ts` |

**Demo move:** open the evidence panel, tap ten answers, read out the p95 and
the "within budget" percentage.

### 3.5 Bonus — Security (authentication and role-based access control)
Not one of the four required attributes, but implemented and tested. The client
never says who it is: both sign-in paths end in a **server-issued token**, and
every protected endpoint looks the token up and re-reads the role from the
database.

| Evidence | Where |
|---|---|
| Children sign in by avatar; teachers need an account name and password (PBKDF2-HMAC-SHA256, 120k rounds, per-user salt) | `backend/api/login.py`, `backend/repositories/db.py` |
| Wrong password → **401**; unknown account → 401 with the *same* message, so the reply does not reveal which field was wrong | `backend/tests/test_auth.py` |
| A child id cannot be used on the avatar path to obtain a teacher session | `backend/tests/test_auth.py` |
| Forged or absent token → **401**; the old `X-User-Id` header no longer works (regression guard) | `backend/tests/test_auth.py` |
| A child token on a teacher endpoint → **403**; a teacher token cannot submit answers | `backend/tests/test_auth.py` |
| Sessions live in the database, so a reload or a backend restart does not sign everyone out | `backend/repositories/session_repo.py` |

Assignment 1 already recorded the trade-off: avatar sign-in identifies a learner
but is not strong identity assurance — which is exactly why the teacher path,
the one that reaches other children's records, requires a password.

---

## 4. Running the tests

```bash
# backend — 16 tests
python -m pytest backend/tests -q

# frontend — 32 tests
cd frontend && npm test
```

Backend tests cover the retry budget, the "latest answer replaces the earlier
answer" rule, rewards never paying twice, role checks, and extensibility.
Frontend tests cover the offline queue, WCAG contrast, touch-target sizes and a
render smoke test for every screen.

---

## 5. Adding a new activity (the extensibility demonstration)

Create `backend/core/lessons/lesson_colours/__init__.py`:

```python
from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


@register
class ColoursLesson(Lesson):
    lesson_id = "colours"
    title = "Pick the colour"
    skill = "cognitive"

    _ITEMS = (("col-1", "Find the red one", "red"), ("col-2", "Find the blue one", "blue"))

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, prompt, _ = self._ITEMS[index]
        return Item(
            item_id=iid,
            prompt=prompt,
            choices=(Choice(value="red", label="Red"), Choice(value="blue", label="Blue")),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = dict((i, a) for i, _, a in self._ITEMS)[item.item_id]
        ok = answer == expected
        return GradeResult(correct=ok, hint=None if ok else "Look again", points=10 if ok else 0)
```

Restart the backend. That is the whole change: no route, no service, no
registry edit. `git status` will show exactly one new file.

---

## 6. Known limitations

Honest scope statement for the prototype:

- **The teacher credential is a seeded demo password.** Passwords are hashed with
  PBKDF2 and tokens are server-issued, but there is no account management,
  password reset or lockout, and the demo password is public in this README.
- **The retry limit is fixed** at one retry (`PPDK_MAX_RETRIES`). The Assignment 1
  report noted per-learner configuration as future work.
- **No teacher editing UI** — assignment and reward management are read-only in
  the prototype.
- **Audio cues are synthesised tones**, not recorded speech. The audio field on
  each item is already carried through the API so recorded prompts can be
  dropped in later.
- **SQLite** is used instead of a server database; the repository layer is the
  only place that would change.
