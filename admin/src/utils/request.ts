import axios from 'axios'
import { getToken, removeToken, removeRefreshToken } from '@/utils/auth'
import errorCode from '@/utils/errorCode'
import { tansParams, blobValidate } from '@/utils/ruoyi'
import { sessionCache } from '@/utils/cache'
import { ElMessage, ElLoading } from 'element-plus'
import { saveAs } from 'file-saver'

let isRelogin = { show: false }
let downloadLoadingInstance: any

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
    const isToken = (config.headers as any)?.isToken === false
    const isRepeatSubmit = (config.headers as any)?.repeatSubmit === false

    if (getToken() && !isToken) {
      config.headers.Authorization = `Bearer ${getToken()}`
    }

    if (config.method === 'get' && config.params) {
      let url = config.url + '?' + tansParams(config.params)
      url = url.slice(0, -1)
      config.params = {}
      config.url = url
    }

    if (!isRepeatSubmit && (config.method === 'post' || config.method === 'put')) {
      const requestObj = {
        url: config.url,
        data: typeof config.data === 'object' ? JSON.stringify(config.data) : config.data,
        time: new Date().getTime()
      }
      const requestSize = Object.keys(JSON.stringify(requestObj)).length
      const limitSize = 5 * 1024 * 1024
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
        const interval = 1000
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
          ElMessage.error('登录状态已过期，请重新登录')
          removeToken()
          removeRefreshToken()
          isRelogin.show = false
          window.location.href = '/login'
        }
        return Promise.reject('无效的会话，或者会话已过期，请重新登录。')
      }
      ElMessage.error(msg)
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
        ElMessage.error(detail || '用户名或密码错误')
        return Promise.reject(new Error(detail || '用户名或密码错误'))
      }
      if (!isRelogin.show) {
        isRelogin.show = true
        ElMessage.error(detail || '登录状态已过期，请重新登录')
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
    ElMessage.error(msg)
    return Promise.reject(error)
  }
)

// 通用下载方法
export function download(url: string, params: any, filename: string, config?: any) {
  downloadLoadingInstance = ElLoading.service({
    text: '正在下载数据，请稍候',
    background: 'rgba(0, 0, 0, 0.7)'
  })
  return apiClient
    .post(url, params, {
      transformRequest: [(params) => {
        return tansParams(params)
      }],
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      responseType: 'blob',
      ...config
    })
    .then(async (data: any) => {
      const isBlob = blobValidate(data)
      if (isBlob) {
        const blob = new Blob([data])
        saveAs(blob, filename)
      } else {
        const resText = await data.text()
        const rspObj = JSON.parse(resText)
        const errMsg = errorCode[rspObj.code as keyof typeof errorCode] || rspObj.msg || errorCode['default']
        ElMessage.error(errMsg)
      }
      downloadLoadingInstance.close()
    })
    .catch((r) => {
      console.error(r)
      ElMessage.error('下载文件出现错误，请联系管理员！')
      downloadLoadingInstance.close()
    })
}

export default apiClient
