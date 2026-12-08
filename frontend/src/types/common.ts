/** 与后端统一响应体契约对齐的类型定义。 */

/** 后端统一响应体 `{code, message, data, request_id}`。 */
export interface ApiResponse<T> {
  code: number
  message: string
  data: T
  request_id: string | null
}

/** 分页数据体，对应后端 `PageData`。 */
export interface PageData<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

/** 分页查询参数，对应后端 `PageParams`。 */
export interface PageParams {
  page?: number
  page_size?: number
  keyword?: string
  /** 排序，格式 `字段:asc|desc`，与后端 `PageParams.sort` 对齐 */
  sort?: string
  [key: string]: unknown
}

/** 后端业务错误码。 */
export const ERROR_CODES = {
  UNAUTHORIZED: 49001,
  FORBIDDEN: 49002,
  NOT_FOUND: 49004,
  CONFLICT: 49009,
  VALIDATION: 49000,
} as const
