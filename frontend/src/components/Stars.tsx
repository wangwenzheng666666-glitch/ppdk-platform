/**
 * Points as stars.
 *
 * A number means nothing to a child who cannot read it; a row of stars does.
 * One star per ten points, and only the stars that have been earned are drawn:
 * a row of empty slots would read as "you are short of something" to the
 * children this is for, so the row simply grows.
 */

const POINTS_PER_STAR = 10

interface Props {
  points: number
  /** stars drawn before switching to a "+N" chip, so the row cannot explode */
  max?: number
}

export function Stars({ points, max = 12 }: Props) {
  const earned = Math.max(0, Math.floor(points / POINTS_PER_STAR))
  const shown = Math.min(earned, max)

  return (
    <span className="stars" role="img" aria-label={`${points} points`}>
      {Array.from({ length: shown }).map((_, i) => (
        <span key={i} className="star" aria-hidden="true">
          {'\u2605'}
        </span>
      ))}
      {earned > max && (
        <span className="star-more" aria-hidden="true">
          +{earned - max}
        </span>
      )}
      <span className="star-total">{points}</span>
    </span>
  )
}
