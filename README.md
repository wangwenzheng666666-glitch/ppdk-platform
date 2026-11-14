# PPDK Learning Platform — Prototype

Assignment 2 prototype for **CKS221/CSE341 Software Architecture and Design**.
It implements the architecture designed in Assignment 1 and demonstrates four
quality attributes with evidence that can be re-run, not just claimed.

---

## 1. Quick start

```powershell
# Windows, from the repository root
.\deploy\run-dev.ps1
```

Then open <http://127.0.0.1:5173>. The script installs what is missing, starts
both services and prints the URLs. To get a clean demonstration state:

```powershell
.\deploy\reset-demo.ps1    # removes the demo database, then restart the backend
```

**Demo accounts**

| Account | Role | Sign-in |
|---|---|---|
| Aiman | child | tap the cat picture |
| Mei Ling | child | tap the rabbit picture |
| Cikgu Nurul | teacher | "Teacher sign in" |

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

## 3. The four quality attributes and their evidence

### 3.1 Usability / Accessibility
*Decision:* one question per screen, no decoration, avatar sign-in, spoken
prompt button.

| Evidence | Where |
|---|---|
| Every answer button is **160 px tall**, default target **112 px** (adults need 44–48 px) | `src/styles.css`, asserted in `src/a11y/targets.test.ts` |
| All six colour pairs meet **WCAG AA**; body text and button labels reach **AAA** | `src/a11y/contrast.test.ts` (computed, not eyeballed) |
| `touch-action: manipulation` removes the 300 ms double-tap delay on touch panels | `src/styles.css` |
| Visible focus ring, `prefers-reduced-motion` respected, `aria-live` on feedback | `src/styles.css`, `src/pages/LessonRunnerPage.tsx` |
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
| Measured **tap → painted: 16.0 ms p95** against a 100 ms budget, 100 % of samples inside it | on-screen evidence panel, `evidence/06-evidence-panel.png` |
| Audio is **synthesised** on a pre-built audio graph: 0.1–0.2 ms to schedule, no fetch, no decode | `src/audio/audioEngine.ts` |
| The acknowledgement is painted before the request is even awaited | `src/pages/LessonRunnerPage.tsx` |
| Audio can never block the UI: `resume()` is raced against a 250 ms timeout | `src/audio/audioEngine.ts` |
| Server round trip is reported **separately** and not used to claim the budget | `src/state/perfLog.ts` |

**Demo move:** open the evidence panel, tap ten answers, read out the p95 and
the "within budget" percentage.

### 3.5 Bonus — Security (role-based access control)
Not one of the four required attributes, but implemented and tested: the client
sends who it signed in as and the **server** re-checks the role.

| Evidence | Where |
|---|---|
| A child account gets **403** on the teacher dashboard and a teacher gets **403** on submitting answers | `backend/tests/test_api.py` |
| Every endpoint requires an identity (**401** without one) | `backend/tests/test_api.py`, `backend/auth/__init__.py` |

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

- **Identity is not authenticated cryptographically.** The client sends its user
  id and the server checks the role; there is no password or token. Suitable for
  a prototype, not for deployment.
- **The retry limit is fixed** at one retry (`PPDK_MAX_RETRIES`). The Assignment 1
  report noted per-learner configuration as future work.
- **No teacher editing UI** — assignment and reward management are read-only in
  the prototype.
- **Audio cues are synthesised tones**, not recorded speech. The audio field on
  each item is already carried through the API so recorded prompts can be
  dropped in later.
- **SQLite** is used instead of a server database; the repository layer is the
  only place that would change.
