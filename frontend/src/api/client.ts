/**
 * 请求层。
 *
 * 后端统一响应体 `{code, message, data, request_id}`，这里负责：
 * 注入令牌、解包 data、把业务错误转成异常、401 清理会话并跳登录。
 */
import axios, { AxiosError, type AxiosInstance, type AxiosRequestConfig } from 'axios'
import { ElMessage } from 'element-plus'
import { ERROR_CODES, type ApiResponse, type PageData, type PageParams } from '@/types/common'

declare module 'axios' {
  export interface AxiosRequestConfig {
    /** 静默请求：失败时不弹错误提示（公开接口、品牌回落这类） */
    silent?: boolean
  }
}

const BASE_URL = import.meta.env.VITE_API_BASE || '/api/v1'

export const TOKEN_KEY = 'dahub_access_token'
export const REFRESH_TOKEN_KEY = 'dahub_refresh_token'

/** 业务错误：携带后端错误码与文案。 */
export class ApiError extends Error {
  code: number
  requestId?: string | null

  constructor(code: number, message: string, requestId?: string | null) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.requestId = requestId
  }
}

export function getToken(): string | null {
  // 持久登录的令牌在 localStorage，会话级的在 sessionStorage
  return localStorage.getItem(TOKEN_KEY) ?? sessionStorage.getItem(TOKEN_KEY)
}

/**
 * 写入令牌。
 *
 * `persist` 为 false 时只放 sessionStorage：关闭标签页即失效，
 * 对应登录页的「在本设备保持登录状态」。
 */
export function setTokens(access: string, refresh?: string, persist = true): void {
  const store = persist ? localStorage : sessionStorage
  const other = persist ? sessionStorage : localStorage
  other.removeItem(TOKEN_KEY)
  other.removeItem(REFRESH_TOKEN_KEY)
  store.setItem(TOKEN_KEY, access)
  if (refresh) store.setItem(REFRESH_TOKEN_KEY, refresh)
}

export function clearTokens(): void {
  for (const store of [localStorage, sessionStorage]) {
    store.removeItem(TOKEN_KEY)
    store.removeItem(REFRESH_TOKEN_KEY)
  }
}

/** 登录失效时的回调，由 auth store 注册，避免请求层直接依赖路由。 */
let unauthorizedHandler: (() => void) | null = null

export function onUnauthorized(handler: () => void): void {
  unauthorizedHandler = handler
}

const instance: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 20000,
})

instance.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

/** 解包统一响应体：成功返回 data，失败抛出 ApiError。 */
export function unwrap<T>(body: ApiResponse<T>): T {
  if (!body || typeof body !== 'object' || !('code' in body)) {
    return body as unknown as T
  }
  if (body.code === 0) return body.data
  if (body.code === ERROR_CODES.UNAUTHORIZED) {
    clearTokens()
    unauthorizedHandler?.()
  }
  throw new ApiError(body.code, body.message || '请求失败', body.request_id)
}

/** 把传输层错误归一为 ApiError。响应体带业务文案时优先用后端原文。 */
export function normalizeError(error: AxiosError): ApiError {
  const status = error.response?.status
  if (status === 401) {
    clearTokens()
    unauthorizedHandler?.()
    return new ApiError(ERROR_CODES.UNAUTHORIZED, '登录已失效，请重新登录')
  }
  const body = error.response?.data as ApiResponse<unknown> | undefined
  if (body && typeof body === 'object' && 'code' in body && body.code !== 0) {
    // 后端已经把业务原因写进 message，这里原样透出
    return new ApiError(body.code, body.message || '请求失败', body.request_id)
  }
  const message = error.response
    ? `请求失败（${status}）`
    : error.code === 'ECONNABORTED'
      ? '请求超时，请稍后重试'
      : '网络异常，无法连接服务'
  return new ApiError(-1, message)
}

instance.interceptors.response.use(
  (response) => {
    try {
      return unwrap(response.data as ApiResponse<unknown>) as never
    } catch (error) {
      // HTTP 200 但业务码非 0：同样要把后端文案提示出来
      if (error instanceof ApiError && !response.config?.silent) ElMessage.error(error.message)
      throw error
    }
  },
  (error: AxiosError) => {
    const apiError = normalizeError(error)
    if (!error.config?.silent) ElMessage.error(apiError.message)
    throw apiError
  },
)

/** GET 请求，返回解包后的 data。 */
export async function httpGet<T>(url: string, params?: Record<string, unknown>): Promise<T> {
  return instance.get(url, { params }) as Promise<T>
}

/** 静默 GET：失败不弹提示，用于公开接口这类「拿不到就用默认值」的请求。 */
export async function httpGetQuiet<T>(url: string): Promise<T> {
  return instance.get(url, { silent: true }) as Promise<T>
}

/** POST 请求，返回解包后的 data。 */
export async function httpPost<T>(
  url: string,
  data?: unknown,
  config?: AxiosRequestConfig,
): Promise<T> {
  return instance.post(url, data, config) as Promise<T>
}

/** PUT 请求，返回解包后的 data。 */
export async function httpPut<T>(url: string, data?: unknown): Promise<T> {
  return instance.put(url, data) as Promise<T>
}

/** DELETE 请求，返回解包后的 data。 */
export async function httpDelete<T>(url: string): Promise<T> {
  return instance.delete(url) as Promise<T>
}

/** 分页列表请求。 */
export async function httpPage<T>(url: string, params?: PageParams): Promise<PageData<T>> {
  // 后端异常时 data 可能为 null，这里补齐默认值，
  // 免得调用方直接取 data.items 抛 TypeError。
  const data = await httpGet<PageData<T> | null>(url, params as Record<string, unknown>)
  return {
    items: data?.items ?? [],
    total: data?.total ?? 0,
    page: data?.page ?? 1,
    page_size: data?.page_size ?? 20,
  }
}
