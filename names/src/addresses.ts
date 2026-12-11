// Which addresses a name may point at. Home addresses (192.168…, 10…) are allowed on
// purpose: a certificate for a name that points inside the house is how a server gets
// https at home. This machine, nowhere, and everybody-at-once are not.

export function v4(text: string): boolean {
  const parts = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(text)
  if (!parts) return false
  const [a, b, c, d] = parts.slice(1).map(Number) as [number, number, number, number]
  if ([a, b, c, d].some((n) => n > 255) || parts.slice(1).some((p) => p.length > 1 && p[0] === '0')) {
    return false
  }
  if (a === 0 || a === 127 || a >= 224) return false
  if (a === 169 && b === 254) return false
  return true
}

export function v6(text: string): boolean {
  if (text.length > 39 || !/^[0-9a-f:]+$/.test(text) || !text.includes(':')) return false
  const halves = text.split('::')
  if (halves.length > 2) return false
  const groups = halves.flatMap((half) => (half === '' ? [] : half.split(':')))
  if (groups.some((g) => g.length === 0 || g.length > 4)) return false
  if (halves.length === 1 ? groups.length !== 8 : groups.length > 7) return false
  const first = parseInt((halves[0] ?? '').split(':')[0] || '0', 16)
  if (groups.every((g) => parseInt(g, 16) === 0)) return false // ::
  if (halves[0] === '' && groups.length === 1 && parseInt(groups[0] as string, 16) === 1) return false // ::1
  if (first >= 0xff00) return false // to many at once
  if (first >= 0xfe80 && first <= 0xfebf) return false // this link only
  return true
}
