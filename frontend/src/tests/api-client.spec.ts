/** 请求层：响应解包与错误提示。 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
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

/** axios 实例在导入 client 时创建，这里一次性抓下来。 */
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

describe('请求层', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('成功响应解包出 data', async () => {
    const result = fulfilled({ data: { code: 0, message: 'ok', data: { id: '1' }, request_id: 'r1' } })
    expect(result).toEqual({ id: '1' })
  })

  it('HTTP 200 但业务码非 0 时抛出 ApiError 并提示后端文案', () => {
    const spy = vi.spyOn(ElMessage, 'error').mockImplementation(() => ({}) as never)
    expect(() =>
      fulfilled({ data: { code: 10002, message: '仅待审批状态的申请可以审批', data: null, request_id: 'r2' } }),
    ).toThrowError(ApiError)
    expect(spy).toHaveBeenCalledWith('仅待审批状态的申请可以审批')
  })

  it('HTTP 400 时用后端响应体里的文案作为错误信息', () => {
    const spy = vi.spyOn(ElMessage, 'error').mockImplementation(() => ({}) as never)
    const error = {
      response: {
        status: 400,
        data: { code: 10002, message: '路由规则受变更管控，修改请通过变更申请流程', data: null, request_id: 'r3' },
      },
      isAxiosError: true,
    }
    let thrown: unknown
    try {
      rejected(error)
    } catch (e) {
      thrown = e
    }
    expect(thrown).toBeInstanceOf(ApiError)
    expect((thrown as ApiError).code).toBe(10002)
    expect((thrown as ApiError).message).toBe('路由规则受变更管控，修改请通过变更申请流程')
    expect(spy).toHaveBeenCalledWith('路由规则受变更管控，修改请通过变更申请流程')
  })

  it('401 清理令牌并触发重新登录回调', () => {
    vi.spyOn(ElMessage, 'error').mockImplementation(() => ({}) as never)
    const onUnauthorizedSpy = vi.fn()
    onUnauthorized(onUnauthorizedSpy)
    setTokens('token-1', 'refresh-1')
    expect(localStorage.getItem(TOKEN_KEY)).toBe('token-1')

    expect(() =>
      rejected({ response: { status: 401, data: { code: 49001, message: '未登录', data: null } } }),
    ).toThrowError(ApiError)
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull()
    expect(onUnauthorizedSpy).toHaveBeenCalled()
    clearTokens()
  })

  it('网络异常给出可读提示', () => {
    const spy = vi.spyOn(ElMessage, 'error').mockImplementation(() => ({}) as never)
    let thrown: unknown
    try {
      rejected({ code: 'ECONNABORTED', isAxiosError: true })
    } catch (e) {
      thrown = e
    }
    expect((thrown as ApiError).message).toBe('请求超时，请稍后重试')
    expect(spy).toHaveBeenCalledWith('请求超时，请稍后重试')
  })

  it('httpGet / httpPost 走 axios 实例', async () => {
    instance.get.mockResolvedValue({ id: '7' })
    instance.post.mockResolvedValue({ id: '8' })
    await expect(httpGet('/demo/items/1')).resolves.toEqual({ id: '7' })
    await expect(httpPost('/demo/items', { name: 'x' })).resolves.toEqual({ id: '8' })
  })
})
