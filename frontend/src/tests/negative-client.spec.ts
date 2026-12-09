/**
 * 负向回归测试（请求层）：后端返回畸形响应时，客户端不能崩、不能静默。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import {
  ApiError,
  clearTokens,
  httpGet,
  httpPost,
  onUnauthorized,
  setTokens,
  TOKEN_KEY,
} from '@/api/client'

vi.mock('axios', () => {
  const instance = {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    interceptors: {
      request: { use: vi.fn() },
      response: { use: vi.fn() },
    },
  }
  const creator = vi.fn(() => instance)
  return { default: { create: creator }, AxiosError: class extends Error {} }
})

const instance = (axios.create as unknown as { mock: { results: Array<{ value: unknown }> } })
  .mock.results[0].value as {
  get: ReturnType<typeof vi.fn>
  post: ReturnType<typeof vi.fn>
  interceptors: { response: { use: ReturnType<typeof vi.fn> } }
}

/** 响应拦截器在导入时注册，这里一次性抓下来（clearAllMocks 会清掉调用记录）。 */
const [fulfilled, rejected] = instance.interceptors.response.use.mock.calls[0] as unknown as [
  (r: unknown) => unknown,
  (e: unknown) => unknown,
]

describe('请求层负向', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
    sessionStorage.clear()
  })

  it('后端返回非统一结构的错误体时也能归一成 ApiError', () => {
    vi.spyOn(ElMessage, 'error').mockImplementation(() => ({}) as never)
    let thrown: unknown
    try {
      rejected({ response: { status: 404, data: { detail: 'Not Found' } }, isAxiosError: true })
    } catch (e) {
      thrown = e
    }
    expect(thrown).toBeInstanceOf(ApiError)
    expect((thrown as ApiError).message).toContain('404')
  })

  it('后端返回空响应体时不会崩，给出可读文案', () => {
    vi.spyOn(ElMessage, 'error').mockImplementation(() => ({}) as never)
    let thrown: unknown
    try {
      rejected({ response: { status: 500, data: undefined }, isAxiosError: true })
    } catch (e) {
      thrown = e
    }
    expect(thrown).toBeInstanceOf(ApiError)
    expect((thrown as ApiError).message).toContain('500')
  })

  it('401 且无响应体时同样清理令牌并触发重新登录', () => {
    vi.spyOn(ElMessage, 'error').mockImplementation(() => ({}) as never)
    const onUnauthorizedSpy = vi.fn()
    onUnauthorized(onUnauthorizedSpy)
    setTokens('token-1', 'refresh-1')

    expect(() => rejected({ response: { status: 401 }, isAxiosError: true })).toThrowError(ApiError)
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull()
    expect(onUnauthorizedSpy).toHaveBeenCalled()
    clearTokens()
  })

  it('业务码为未授权时（HTTP 200）也会清理令牌', () => {
    vi.spyOn(ElMessage, 'error').mockImplementation(() => ({}) as never)
    const onUnauthorizedSpy = vi.fn()
    onUnauthorized(onUnauthorizedSpy)
    setTokens('token-1')

    expect(() => fulfilled({ data: { code: 49001, message: '凭证已失效', data: null } })).toThrowError(
      ApiError,
    )
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull()
    expect(onUnauthorizedSpy).toHaveBeenCalled()
    clearTokens()
  })

  it('成功但 data 为 null 时原样返回 null，不抛异常', () => {
    expect(fulfilled({ data: { code: 0, message: 'ok', data: null } })).toBeNull()
  })

  it('静默请求失败时不弹提示', () => {
    const spy = vi.spyOn(ElMessage, 'error').mockImplementation(() => ({}) as never)
    expect(() =>
      rejected({
        response: { status: 500, data: { code: 10000, message: '服务内部错误' } },
        config: { silent: true },
        isAxiosError: true,
      }),
    ).toThrowError(ApiError)
    expect(spy).not.toHaveBeenCalled()
  })

  it('httpGet 的失败以 Promise 形式抛出', async () => {
    instance.get.mockRejectedValue(new ApiError(500, '服务内部错误'))
    await expect(httpGet('/demo/items')).rejects.toBeInstanceOf(ApiError)
  })

  it('httpPost 的失败以 Promise 形式抛出', async () => {
    instance.post.mockRejectedValue(new ApiError(400, '参数校验失败'))
    await expect(httpPost('/demo/items', { name: 'x' })).rejects.toBeInstanceOf(ApiError)
  })
})
