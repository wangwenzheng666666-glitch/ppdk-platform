/** Types shared with the FastAPI backend. */

export interface LessonSummary {
  lesson_id: string
  title: string
  skill: string
  item_count: number
  chapter_id: string
  chapter_title: string
  chapter_order: number
}

/** A curriculum grouping of activities, as the practice screen shows them. */
export interface Chapter {
  chapter_id: string
  title: string
  number: number
  order: number
  item_count: number
  lessons: Array<{
    lesson_id: string
    title: string
    skill: string
    item_count: number
    lesson_order: number
  }>
}

export interface Choice {
  value: string
  label: string
  /** Big picture on the button; the label alone is unreadable to our learners. */
  glyph: string | null
  audio: string | null
  image: string | null
}

export interface Item {
  lesson_id: string
  lesson_title: string
  index: number
  item_count: number
  item_id: string
  prompt: string
  audio: string | null
  /** The stimulus: the objects to count, or a picture of the word. */
  visual: string | null
  choices: Choice[]
}

export interface AttemptOutcome {
  correct: boolean
  hint: string | null
  points_awarded: number
  reward_total: number
  attempt_no: number
  retries_left: number
  solved: boolean
}

export interface LessonProgress {
  solved: number
  total: number
  attempted: number
  percent: number
}


/** One question in the bank a teacher may put into a test. */
export interface BankQuestion {
  question_id: string
  category: string
  prompt: string
  /** the picture the child will see, when the question has one */
  visual: string | null
  answer: string
  choices: Array<{ value: string; label: string; glyph: string | null }>
}

/** A selection of bank questions, sent to one or more children. */
export interface TestView {
  test_id: string
  title: string
  created_at: string
  created_by: string
  question_count: number
  question_ids: string[]
  recipients: Array<{
    child_id: string
    assigned_at: string
    revoked_at: string | null
    active: boolean
  }>
}

export interface RewardEventView {
  points: number
  reason: string
  awarded_by: string
  awarded_at: string
}

/** Completion for one activity inside a chapter. */
export interface ChapterLessonProgress {
  lesson_id: string
  title: string
  skill: string
  solved: number
  total: number
  percent: number
}

/** Completion rolled up to the chapter the child's screen is organised by. */
export interface ChapterProgress {
  chapter_id: string
  number: number
  title: string
  solved: number
  total: number
  percent: number
  lessons: ChapterLessonProgress[]
}

export interface ChildRow {
  child_id: string
  name: string
  avatar: string | null
  points: number
  solved_items: number
  total_items: number
  percent: number
  per_lesson: Record<string, LessonProgress>
  per_chapter: ChapterProgress[]
  test_count: number
  tests_complete: number
}

export interface SummaryReport {
  children: ChildRow[]
  tests: TestView[]
  totals: {
    children: number
    tests: number
    sent: number
    points_awarded: number
  }
  recent_rewards: Array<RewardEventView & { child_id: string }>
}

export interface ChildReport {
  child_id: string
  name: string
  points: number
  solved_items: number
  total_items: number
  percent: number
  per_lesson: Record<string, LessonProgress>
  per_chapter: ChapterProgress[]
  tests: Array<{
    test_id: string
    lesson_id: string
    title: string
    solved: number
    total: number
    percent: number
    complete: boolean
  }>
  recent_items: Array<{
    lesson_id: string
    item_id: string
    prompt: string
    attempts: number
    solved: boolean
    final_answer: string | null
    updated_at: string
  }>
  reward_history: RewardEventView[]
}

export interface Me {
  user_id: string
  name: string
  role: 'child' | 'teacher'
  points: number
}

export interface PendingAttempt {
  id: string
  lesson_id: string
  item_id: string
  answer: string
  queuedAt: number
}

/** What the backend returns from either sign-in path. */
export interface SessionPayload {
  token: string
  user: {
    user_id: string
    name: string
    role: 'child' | 'teacher'
    avatar: string | null
  }
}

/** The child's own progress, from GET /api/me. */
export interface MyProgress {
  user_id: string
  name: string
  role: string
  points: number
  solved_items: number
  total_items: number
  percent: number
  chapters: ChapterProgress[]
}

