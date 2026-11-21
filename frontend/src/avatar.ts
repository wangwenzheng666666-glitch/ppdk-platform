/**
 * Avatar URLs.
 *
 * Photographs are committed under `public/avatars/` and served locally, so a
 * sign-in screen works with the network down — offline resilience is one of the
 * demonstrated quality attributes. The database stores only the file stem.
 */
export function avatarSrc(avatar: string | null | undefined): string | null {
  return avatar ? `/avatars/${avatar}.jpg` : null
}
