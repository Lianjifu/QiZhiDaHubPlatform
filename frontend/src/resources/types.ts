/**
 * 资源配置描述符。
 *
 * 一个资源的列表页、搜索、分页、增删改表单全部由描述符驱动，
 * 与后端的 `build_crud_router` 生成器对应：新增一个标准资源只需写一份描述符。
 */

/** 表单字段类型。 */
export type FieldType =
  | 'text'
  | 'textarea'
  | 'number'
  | 'select'
  | 'switch'
  | 'date'
  | 'datetime'
  | 'json'
  | 'password'
  | 'readonly'

export interface SelectOption {
  label: string
  value: string | number | boolean
}

/** 选项既可以是数组，也可以是「取值 → {label, color}」的字典形态。 */
export type FieldOptions =
  | SelectOption[]
  | Record<string, { label: string; color?: string }>

/** 表单字段。 */
export interface FieldDef {
  name: string
  label: string
  type?: FieldType
  options?: FieldOptions
  required?: boolean
  placeholder?: string
  tip?: string
  /** 栅格占位，24 为一行 */
  span?: number
  min?: number
  max?: number
  /** 仅创建时展示 */
  createOnly?: boolean
  /** 仅编辑时展示 */
  editOnly?: boolean
  /** 编辑时禁用 */
  disabledOnEdit?: boolean
  defaultValue?: unknown
}

/** 表格列类型。 */
export type ColumnType =
  | 'text'
  | 'number'
  | 'money'
  | 'date'
  | 'datetime'
  | 'bool'
  | 'tag'
  | 'json'
  | 'duration'
  | 'percent'

export interface ColumnDef {
  prop: string
  label: string
  width?: number
  minWidth?: number
  type?: ColumnType
  /** tag 类型使用的字典 */
  dict?: Record<string, { label: string; color: string }>
  formatter?: (row: Record<string, unknown>) => string
  showOverflowTooltip?: boolean
  /** 是否允许按该列排序，默认允许 */
  sortable?: boolean
}

/** 操作执行上下文。 */
export interface ActionContext {
  row: Record<string, unknown>
  reload: () => Promise<void>
  /** 打开资源定义的额外弹窗 */
  openDialog: (key: string, row?: Record<string, unknown>) => void
  closeDialog: () => void
}

/** 行内或工具栏操作。 */
export interface ActionDef {
  label: string
  type?: 'primary' | 'success' | 'warning' | 'danger' | 'info'
  /** 需要的权限点；无权限则不渲染 */
  permission?: string
  /** 二次确认文案 */
  confirm?: string
  /** 直接执行 */
  handler?: (ctx: ActionContext) => Promise<void> | void
  /** 打开额外弹窗 */
  dialog?: string
  /** 按行隐藏 */
  hidden?: (row: Record<string, unknown>) => boolean
}

/** 额外弹窗（如邀请成员、批量导入、按用量出账）。 */
export interface DialogDef {
  key: string
  title: string
  width?: string
  fields: FieldDef[]
  submitText?: string
  /** 提交前对表单值的整理 */
  transform?: (values: Record<string, unknown>) => Record<string, unknown>
  onSubmit: (values: Record<string, unknown>, ctx: ActionContext) => Promise<void>
}

/** 一个标准资源。 */
export interface ResourceDef {
  key: string
  title: string
  /** API 路径前缀，如 '/catalog/providers' */
  path: string
  permission: {
    read: string
    write?: string
  }
  columns: ColumnDef[]
  /** 表单字段；只读资源可以不定义 */
  fields?: FieldDef[]
  searchPlaceholder?: string
  defaultSort?: string
  rowActions?: ActionDef[]
  toolbarActions?: ActionDef[]
  dialogs?: DialogDef[]
  dialogWidth?: string
  /** 是否允许新建，默认 true */
  creatable?: boolean
  /** 是否允许编辑，默认 true */
  editable?: boolean
  /** 是否允许删除，默认 true */
  deletable?: boolean
  /** 创建或保存成功后的回调（如密钥明文只返回一次，需要单独展示） */
  afterSubmit?: (result: unknown, mode: 'create' | 'edit') => void
}
