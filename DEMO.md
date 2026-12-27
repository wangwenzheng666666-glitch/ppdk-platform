# Demonstration script

A recording plan for the Assignment 2 video. Target length **3 minutes**; the
marker only needs to see each quality attribute actually happen.

---

## Before you record

```powershell
# once per terminal window: Windows blocks unsigned scripts by default
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

.\deploy\reset-demo.ps1          # answers, points and tests back to zero
.\deploy\run-dev.ps1             # starts API and client
```

If you would rather not change the policy, call the script directly:

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\reset-demo.ps1
```

They print the before/after state, so you can see the board is at zero before
the camera rolls. Nothing needs restarting: the reset goes through the same
endpoint the dashboard uses, so accounts and the running server survive.

1. Wait for both URLs to print, then open <http://127.0.0.1:5173>.
2. Close every other browser tab and notification.
3. Set the browser zoom to 100 % and the window to 1280×900.
4. Do one silent rehearsal of the whole script — especially the offline segment,
   because DevTools has to be open for it.

> The evidence panel is at the bottom of every screen. Leave it collapsed until
> segment C.

---

## Segment A — what this is (10 s)

**Show:** the sign-in screen.

**Say:**

> "This is our Assignment 2 prototype for the PPDK learning platform. It
> implements the architecture from Assignment 1: a React client, a FastAPI
> service, a plug-in contract for activities, and a database behind a repository
> layer. We will show four quality attributes against the running system."

---

## Segment B — usability and accessibility (35 s)

**Do:**

1. tap the **cat** avatar ("Adi") — child signs in with one tap, no typing.
   Point out the padlock **Teacher** button in the top-left corner: that is the
   only way in for staff.
2. Tap **Count and compare**. The question is **spoken aloud** as it appears.
3. Press 🔊 to hear it again.
4. Point at the answer buttons.
5. Tap the **wrong** answer → show the gentle hint.
6. Tap the **correct** answer → show "Well done! +10 points".

**Say:**

> "The child signs in by tapping a picture, because our learners cannot type.
> The teacher entry sits in the corner and needs a password. One question per
> screen, no clutter — and the question is spoken, because these are listening
> tasks for children who cannot read it. The answer buttons are 168 pixels tall
> — the adult guideline is 44 to 48 — and every colour pair is checked against
> WCAG, so body text reaches AAA contrast. A wrong answer gets a gentle hint,
> never a red cross, and the child is allowed exactly one retry."

> If the room is noisy, press 🔊 to show it repeats the prompt.

---

## Segment C — performance (25 s)

**Do:**

1. Tap **Next**, then tap answers rapidly ~8 times.
2. Scroll to the bottom and expand **Evidence**.
3. Read out the numbers.

**Say:**

> "Every tap records the time from the touch to the painted frame. The p95 is
> about 16 milliseconds against a 100 millisecond budget, and one hundred percent
> of samples are inside it. Sound is synthesised on a pre-built audio graph, so
> there is no fetch and no decoding on the interaction path. The visual reaction
> never waits for the server — the correctness check arrives afterwards and is
> reported separately, so we are not hiding a network round trip in that number."

---

## Segment D — offline resilience (45 s) ← the strongest segment

**Do:**

1. Press **F12** → **Network** tab → set throttling to **Offline**.
2. Go back to the activity. Answer one question → show the badge
   "Offline — 1 saved on this tablet".
3. Tap **Next** — *the next question still loads.*
4. Answer it → badge shows **2 saved**.
5. Set throttling back to **No throttling** / **Online**.
6. Wait ~3 seconds — the badge turns to **Connected** and the count clears.
7. Sign out → **Teacher sign in** → type `admin` / `admin123` → sign in.
   Point at Mei Ling's row: the two answers that were queued offline are
   already counted in her chapters and points, because the dashboard refreshes
   itself every five seconds.
8. **Do not operate** "Set a task" or "Give a reward". They are on screen; say
   one sentence about them and move on. They are features from Assignment 1,
   not one of the four quality attributes, and the video has no time for them.

**Say:**

> "Now we cut the Wi-Fi. The child keeps working — answers are held on the
> tablet, and because the next question is prefetched, the activity does not
> stall. Watch the badge. Two answers saved. Now we restore the network: the
> queue drains automatically, in order, without the child doing anything.
> And here is the proof it really arrived — the teacher dashboard already shows
> Mei Ling's two answers, with her points updated.
> The teacher can also set tasks and give rewards — we built those because
> Assignment 1 specified them — but the point here is the sync."

---

## Segment E — modularity and extensibility (40 s)

**Do:**

1. Open the file explorer at `backend/core/lessons/`.
2. Show the three existing folders.
3. Create `lesson_colours/__init__.py` by pasting the class from README §5.
4. Stop and restart the backend (Ctrl+C in its window, then re-run).
5. Refresh the browser → a **fourth** activity appears.
6. Open a source file you did **not** touch and show its modification time, or
   run `git status --short` in a terminal.

**Say:**

> "Every activity implements the same contract, and the registry discovers them
> from the folder. To add an activity we create one folder, drop in a class, and
> restart. No route, no service, no registry edit — and here is git status
> showing exactly one new file and nothing else modified. That is the
> extensibility claim made checkable."

> If you are short on time, run the automated version instead:
> `python -m pytest backend/tests/test_extensibility.py -q` and show the pass.

---

## Segment F — security (25 s)

**Do:**

1. Sign out, then tap **Teacher sign in**. Point out the account-name and
   password fields. Type a **wrong** password → show the 401 message.
2. Type the real password → the dashboard opens.
3. Open the console and run:

```js
fetch('/api/dashboard/children')            // no token at all
  .then(r => console.log('no token      →', r.status))

fetch('/api/dashboard/children', { headers: { 'X-User-Id': 'admin' } })
  .then(r => console.log('forged header →', r.status))
```

**Say:**

> "Children sign in by tapping a picture, because they cannot type. Teachers need
> an account name and password, because this view reaches other children's
> records. The server issues the session token and re-checks the role on every
> call — so a request with no token, or one that just claims to be a teacher,
> gets a four-oh-one. The client cannot promote itself."

---

## Segment G — wrap (10 s)

**Show:** a terminal running both test suites.

```powershell
cd ppdk-platform
python -m pytest backend/tests -q
cd frontend; npm test
```

**Say:**

> "Forty-eight automated tests cover the contract, the retry rule, the reward
> rule, the offline queue, the contrast ratios and the touch-target sizes. The
> repository, run scripts and this script are all in the submission."

---

## If something fails on camera

| Problem | Recovery |
|---|---|
| Backend not answering | Switch to the terminal, restart `uvicorn`, say "I will restart the service" and continue |
| Offline segment: badge does not appear | Check DevTools throttling is really **Offline**; the badge reads `navigator.onLine` |
| Offline segment: no answer buttons at all | You cut the network **before** opening the activity. Enter the activity while still online (that loads the question and prefetches the next one), then cut it. A cold start offline legitimately shows "This question is not available offline yet." |
| New lesson does not appear | The backend must be restarted — discovery runs at startup |
| Evidence panel empty | It resets on reload; tap two answers before opening it |

Never fake a number. If the measurement reads differently on the day, read out
what is actually on screen — that is the point of measuring it live.
