import dayjs from 'dayjs'

export function formatDate(value, pattern = 'YYYY-MM-DD', fallback = '—') {
  if (!value || !dayjs(value).isValid()) return fallback
  return dayjs(value).format(pattern)
}

export function formatDateTime(value, pattern = 'YYYY-MM-DD HH:mm', fallback = '—') {
  return formatDate(value, pattern, fallback)
}
