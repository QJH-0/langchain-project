import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getToken, setToken, removeToken, getRefreshToken, setRefreshToken, removeRefreshToken } from '@/utils/auth'
import apiClient from '@/utils/request'

interface UserInfo {
  id: string
  username: string
  email: string
  avatar?: string
  roles: string[]
  permissions: string[]
}

export const useUserStore = defineStore('user', () => {
  const token = ref(getToken())
  const userInfo = ref<UserInfo | null>(null)

  /**
   * 登录
   */
  const login = async (username: string, password: string) => {
    try {
      const res: any = await apiClient.post('/auth/login', {
        username,
        password
      })
      setToken(res.access_token)
      setRefreshToken(res.refresh_token)
      token.value = res.access_token
      return res
    } catch (error) {
      throw error
    }
  }

  /**
   * 获取用户信息
   */
  const getInfo = async () => {
    try {
      const res: any = await apiClient.get('/auth/me')
      userInfo.value = {
        id: res.id,
        username: res.username,
        email: res.email,
        avatar: res.avatar,
        roles: res.roles || [],
        permissions: res.permissions || []
      }
      return res
    } catch (error) {
      throw error
    }
  }

  /**
   * 退出登录
   */
  const logout = async () => {
    try {
      await apiClient.post('/auth/logout')
    } catch (error) {
      console.error('Logout error:', error)
    } finally {
      token.value = ''
      userInfo.value = null
      removeToken()
      removeRefreshToken()
    }
  }

  /**
   * 刷新 Token
   */
  const refreshToken = async () => {
    try {
      const refresh = getRefreshToken()
      if (!refresh) {
        throw new Error('No refresh token')
      }
      const res: any = await apiClient.post('/auth/refresh', {
        refresh_token: refresh
      })
      setToken(res.access_token)
      token.value = res.access_token
      return res.access_token
    } catch (error) {
      await logout()
      throw error
    }
  }

  return {
    token,
    userInfo,
    login,
    getInfo,
    logout,
    refreshToken
  }
})
