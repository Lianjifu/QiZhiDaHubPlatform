/** 资源型接口的通用调用（对应后端 `build_crud_router` 生成的 CRUD）。 */
import { httpDelete, httpGet, httpPage, httpPost, httpPut } from '@/api/client'
import type { PageData, PageParams } from '@/types/common'

export function fetchList<T>(
  path: string,
  params?: PageParams,
): Promise<PageData<T>> {
  return httpPage<T>(path, params)
}

export function fetchDetail<T>(path: string, id: string): Promise<T> {
  return httpGet<T>(`${path}/${id}`)
}

export function createOne<T>(path: string, data: Record<string, unknown>): Promise<T> {
  return httpPost<T>(path, data)
}

export function updateOne<T>(
  path: string,
  id: string,
  data: Record<string, unknown>,
): Promise<T> {
  return httpPut<T>(`${path}/${id}`, data)
}

export function deleteOne(path: string, id: string): Promise<unknown> {
  return httpDelete(`${path}/${id}`)
}
