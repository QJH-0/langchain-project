/**
 * 缓存管理
 */
const DEFAULT_CACHE_TIME = 60 * 60 * 24 * 7 // 7天

class Cache {
  private prefix = 'wxai_'

  private getKey(key: string): string {
    return this.prefix + key
  }

  set(key: string, value: any, time: number = DEFAULT_CACHE_TIME): void {
    const data = {
      value,
      expire: Date.now() + time * 1000
    }
    localStorage.setItem(this.getKey(key), JSON.stringify(data))
  }

  get(key: string): any {
    const item = localStorage.getItem(this.getKey(key))
    if (!item) return null
    const data = JSON.parse(item)
    if (Date.now() > data.expire) {
      this.remove(key)
      return null
    }
    return data.value
  }

  remove(key: string): void {
    localStorage.removeItem(this.getKey(key))
  }

  clear(): void {
    Object.keys(localStorage).forEach(key => {
      if (key.startsWith(this.prefix)) {
        localStorage.removeItem(key)
      }
    })
  }
}

class SessionCache {
  private prefix = 'wxai_session_'

  private getKey(key: string): string {
    return this.prefix + key
  }

  set(key: string, value: any): void {
    sessionStorage.setItem(this.getKey(key), JSON.stringify(value))
  }

  get(key: string): any {
    const item = sessionStorage.getItem(this.getKey(key))
    if (!item) return null
    return JSON.parse(item)
  }

  setJSON(key: string, value: any): void {
    this.set(key, value)
  }

  getJSON(key: string): any {
    return this.get(key)
  }

  remove(key: string): void {
    sessionStorage.removeItem(this.getKey(key))
  }

  clear(): void {
    Object.keys(sessionStorage).forEach(key => {
      if (key.startsWith(this.prefix)) {
        sessionStorage.removeItem(key)
      }
    })
  }
}

export const cache = new Cache()
export const sessionCache = new SessionCache()
export default cache
