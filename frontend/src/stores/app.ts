/** 界面状态：侧边栏折叠。 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useAppStore = defineStore('app', () => {
  const collapsed = ref(false)

  function toggleSidebar(): void {
    collapsed.value = !collapsed.value
  }

  return { collapsed, toggleSidebar }
})
