import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AxiosError, AxiosHeaders } from 'axios'
import {
  ApiError,
  TOKEN_KEY,
  clearTokens,
  getToken,
  normalizeError,
  onUnauthorized,
  setTokens,
  unwrap,
} from '@/api/client'

describe('client', () => {
  beforeEach(() => {
    localStorage.clear()
  })

  it('成功响应返回 data', () => {
    const result = unwrap({ code: 0, message: 'ok', data: { id: '1' }, request_id: null })
    expect(result).toEqual({ id: '1' })
  })

  it('业务错误抛出 ApiError 并带错误码', () => {
    expect(() =>
      unwrap({ code: 49002, message: '权限不足', data: null, request_id: 'r1' }),
    ).toThrowError(ApiError)
    try {
      unwrap({ code: 49002, message: '权限不足', data: null, request_id: 'r1' })
    } catch (error) {
      expect((error as ApiError).code).toBe(49002)
      expect((error as ApiError).message).toBe('权限不足')
      expect((error as ApiError).requestId).toBe('r1')
    }
  })

  it('401 触发未授权回调并清除令牌', () => {
    const handler = vi.fn()
    onUnauthorized(handler)
    setTokens('token-1', 'refresh-1')
    expect(getToken()).toBe('token-1')
    expect(() =>
      unwrap({ code: 49001, message: '未认证', data: null, request_id: null }),
    ).toThrow()
    expect(handler).toHaveBeenCalled()
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull()
    onUnauthorized(() => {})
  })

  it('传输错误归一为可读文案', () => {
    const timeout = new AxiosError('timeout', 'ECONNABORTED')
    expect(normalizeError(timeout).message).toBe('请求超时，请稍后重试')

    const failed = new AxiosError('bad', 'ERR_BAD_RESPONSE')
    failed.response = {
      status: 500,
      statusText: 'Internal Server Error',
      data: null,
      headers: new AxiosHeaders(),
      config: { headers: new AxiosHeaders() },
    }
    expect(normalizeError(failed).message).toBe('请求失败（500）')
  })

  it('clearTokens 清空会话', () => {
    setTokens('a', 'b')
    clearTokens()
    expect(getToken()).toBeNull()
  })
})
