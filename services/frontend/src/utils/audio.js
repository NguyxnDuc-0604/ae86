export function audioUrl(path) {
  if (!path || typeof path !== 'string') return undefined
  // API paths already start with '/'. A second slash would become a hostname.
  return `/${path.replace(/^\/+/, '')}`
}

export function savedLanguage(value, languages) {
  const normalized = value?.trim().toLowerCase()
  const code = ['zh-cn', 'zh-hans'].includes(normalized) ? 'zh' : normalized
  return languages.some(language => language.code === code) ? code : 'en'
}
