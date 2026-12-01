import axios, { AxiosError } from 'axios'

export const TOKEN_KEY = 'fleet_token'
export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL ?? '', timeout: 45000 })

api.interceptors.request.use((cfg) => {
  const t = localStorage.getItem(TOKEN_KEY)
  if (t) cfg.headers.Authorization = `Bearer ${t}`
  return cfg
})

let onUnauthorized: (() => void) | null = null
export const setUnauthorizedHandler = (fn: () => void) => { onUnauthorized = fn }

api.interceptors.response.use(
  (r) => r,
  (err: AxiosError<{ message?: string }>) => {
    if (err.response?.status === 401 && !err.config?.url?.includes('/auth/login')) onUnauthorized?.()
    return Promise.reject(err)
  },
)

export function errorMessage(e: unknown): string {
  const err = e as AxiosError<{ message?: string }>
  if (err?.response?.data?.message) return err.response.data.message
  if (err?.code === 'ECONNABORTED') return 'The server took too long to respond. If it was idle it may be waking up; try again.'
  if (err?.message === 'Network Error') return 'Cannot reach the server. Check your connection or try again shortly.'
  return err?.message || 'Something went wrong'
}
