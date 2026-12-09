/** 公开接口：登录页在拿到令牌之前就要用的品牌信息。 */
import { httpGetQuiet } from '@/api/client'

export interface PublicBrand {
  logo_url: string | null
  favicon_url: string | null
  primary_color: string | null
  login_bg_url: string | null
  footer_text: string | null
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
