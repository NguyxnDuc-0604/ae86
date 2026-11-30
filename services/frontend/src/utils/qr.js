export function exhibitIdentifier(text, exhibits = []) {
  text = text.trim()
  if (/^https?:\/\//i.test(text)) {
    try {
      const url = new URL(text)
      const path = url.pathname.match(/^\/exhibit\/([^/]+)\/?$/)
      return url.searchParams.get('id') || url.searchParams.get('exhibit') ||
        (path ? decodeURIComponent(path[1]) : null)
    } catch { return null }
  }
  if (/^EX-\d+$/i.test(text)) return text.toUpperCase()
  const exhibit = exhibits.find(item => item.code?.toUpperCase() === text.toUpperCase() || item.id === text)
  return exhibit?.code || exhibit?.id || null
}
