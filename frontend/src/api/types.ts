/** Types shared with the FastAPI backend. */

export interface LessonSummary {
  lesson_id: string
  title: string
  skill: string
  item_count: number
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

export interface ChildRow {
  child_id: string
  name: string
  avatar: string | null
  points: number
  solved_items: number
  total_items: number
  percent: number
  per_lesson: Record<string, LessonProgress>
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
