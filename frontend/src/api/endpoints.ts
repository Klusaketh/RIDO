import { api } from './client'

export const get = <T,>(url: string, params?: Record<string, unknown>) => api.get<T>(url, { params }).then((r) => r.data)
export const post = <T,>(url: string, body?: unknown) => api.post<T>(url, body).then((r) => r.data)
export const put = <T,>(url: string, body?: unknown) => api.put<T>(url, body).then((r) => r.data)
export const del = (url: string) => api.delete(url).then((r) => r.data)

export interface Health { status: string; database: boolean; ai: { provider: string; configured: boolean; model: string | null } }
