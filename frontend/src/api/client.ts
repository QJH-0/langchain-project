import axios from 'axios'
import { getToken, removeToken, removeRefreshToken } from '@/utils/auth'
import errorCode from '@/utils/errorCode'
import { tansParams } from '@/utils/ruoyi'
import { sessionCache } from '@/utils/cache'
import { message } from '@/utils/message'

let isRelogin = { show: false }

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json;charset=utf-8'
  }
})

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    // 是否需要设置 token
    const isToken = (config.headers as any)?.isToken === false
    // 是否需要防止数据重复提交
    const isRepeatSubmit = (config.headers as any)?.repeatSubmit === false

    if (getToken() && !isToken) {
      config.headers.Authorization = `Bearer ${getToken()}`
    }

    // get 请求映射 params 参数
    if (config.method === 'get' && config.params) {
      let url = config.url + '?' + tansParams(config.params)
      url = url.slice(0, -1)
      config.params = {}
      config.url = url
    }

    // 防重复提交
    if (!isRepeatSubmit && (config.method === 'post' || config.method === 'put')) {
      const requestObj = {
        url: config.url,
        data: typeof config.data === 'object' ? JSON.stringify(config.data) : config.data,
        time: new Date().getTime()
      }
      const requestSize = Object.keys(JSON.stringify(requestObj)).length
      const limitSize = 5 * 1024 * 1024 // 限制存放数据 5M
      if (requestSize >= limitSize) {
        console.warn(`[${config.url}]: 请求数据大小超出允许的5M限制，无法进行防重复提交验证。`)
        return config
      }
      const sessionObj = sessionCache.getJSON('sessionObj')
      if (sessionObj === undefined || sessionObj === null || sessionObj === '') {
        sessionCache.setJSON('sessionObj', requestObj)
      } else {
        const s_url = sessionObj.url
        const s_data = sessionObj.data
        const s_time = sessionObj.time
        const interval = 1000 // 间隔时间(ms)，小于此时间视为重复提交
        if (s_data === requestObj.data && requestObj.time - s_time < interval && s_url === requestObj.url) {
          const msg = '数据正在处理，请勿重复提交'
          console.warn(`[${s_url}]: ${msg}`)
          return Promise.reject(new Error(msg))
        } else {
          sessionCache.setJSON('sessionObj', requestObj)
        }
      }
    }
    return config
  },
  (error) => {
    console.log(error)
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  (res) => {
    // 后端直接返回数据（无 code 包装），HTTP 200 即为成功
    // 二进制数据则直接返回
    if (res.request.responseType === 'blob' || res.request.responseType === 'arraybuffer') {
      return res.data
    }
    // 兼容带 code 字段的响应格式
    const code = res.data?.code
    if (code !== undefined && code !== 200) {
      const msg = errorCode[code as keyof typeof errorCode] || res.data.msg || errorCode['default']
      if (code === 401) {
        if (!isRelogin.show) {
          isRelogin.show = true
          message.error('登录状态已过期，请重新登录')
          removeToken()
          removeRefreshToken()
          isRelogin.show = false
          window.location.href = '/login'
        }
        return Promise.reject('无效的会话，或者会话已过期，请重新登录。')
      }
      message.error(msg)
      return Promise.reject(new Error(msg))
    }
    return Promise.resolve(res.data)
  },
  (error) => {
    console.log('err' + error)
    // 处理 HTTP 错误状态码
    const status = error.response?.status
    const detail = error.response?.data?.detail

    if (status === 401) {
      // 登录接口的 401 是密码错误，不需要重定向
      const isLoginRequest = error.config?.url?.includes('/auth/login')
      if (isLoginRequest) {
        message.error(detail || '用户名或密码错误')
        return Promise.reject(new Error(detail || '用户名或密码错误'))
      }
      if (!isRelogin.show) {
        isRelogin.show = true
        message.error(detail || '登录状态已过期，请重新登录')
        removeToken()
        removeRefreshToken()
        isRelogin.show = false
        window.location.href = '/login'
      }
      return Promise.reject('无效的会话，或者会话已过期，请重新登录。')
    }

    let { message: msg } = error
    if (detail) {
      // 使用后端返回的具体错误信息
      msg = typeof detail === 'string' ? detail : JSON.stringify(detail)
    } else if (msg === 'Network Error') {
      msg = '后端接口连接异常'
    } else if (msg?.includes('timeout')) {
      msg = '系统接口请求超时'
    } else if (status) {
      msg = `请求失败 (${status})`
    }
    message.error(msg)
    return Promise.reject(error)
  }
)

export default apiClient
