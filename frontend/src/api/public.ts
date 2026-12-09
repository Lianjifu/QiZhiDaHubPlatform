/** 公开接口：登录页在拿到令牌之前就要用的品牌信息。 */
import { httpGetQuiet } from '@/api/client'

export interface PublicBrand {
  logo_url: string | null
  favicon_url: string | null
  primary_color: string | null
  login_bg_url: string | null
  footer_text: string | null
}

export interface DemoAccount {
  username: string
  display_name: string | null
  role_label: string | null
}

/**
 * 拉取公开品牌配置。
 *
 * 失败（未部署公开接口、网络异常）时返回 null，由调用方回落到内置品牌，
 * 登录页不能因为品牌接口挂了就进不去。
 */
export async function fetchPublicBrand(): Promise<PublicBrand | null> {
  try {
    return await httpGetQuiet<PublicBrand>('/public/brand')
  } catch {
    return null
  }
}

/**
 * 拉取演示账号列表（仅开发环境）。
 *
 * 账号来自数据库里的真实成员，不含口令；失败时返回空数组，登录页不显示
 * 「演示账号」区块。
 */
export async function fetchDemoAccounts(): Promise<DemoAccount[]> {
  try {
    const data = await httpGetQuiet<DemoAccount[]>('/public/demo-accounts')
    return Array.isArray(data) ? data : []
  } catch {
    return []
  }
}
