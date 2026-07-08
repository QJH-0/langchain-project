/**
 * 消息提示工具
 */
type MessageType = 'success' | 'warning' | 'info' | 'error'

class Message {
  private show(type: MessageType, message: string, duration: number = 3000): void {
    // 创建 toast 元素
    const toast = document.createElement('div')
    toast.className = `toast toast-${type}`
    toast.textContent = message
    toast.style.cssText = `
      position: fixed;
      top: 20px;
      right: 20px;
      padding: 12px 24px;
      border-radius: 4px;
      color: white;
      font-size: 14px;
      z-index: 9999;
      animation: slideIn 0.3s ease-out;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
    `

    // 根据类型设置背景色
    const colors = {
      success: '#52c41a',
      warning: '#faad14',
      info: '#1890ff',
      error: '#f5222d'
    }
    toast.style.backgroundColor = colors[type]

    // 添加动画样式
    const style = document.createElement('style')
    style.textContent = `
      @keyframes slideIn {
        from {
          transform: translateX(100%);
          opacity: 0;
        }
        to {
          transform: translateX(0);
          opacity: 1;
        }
      }
      @keyframes slideOut {
        from {
          transform: translateX(0);
          opacity: 1;
        }
        to {
          transform: translateX(100%);
          opacity: 0;
        }
      }
    `
    document.head.appendChild(style)
    document.body.appendChild(toast)

    // 自动移除
    setTimeout(() => {
      toast.style.animation = 'slideOut 0.3s ease-out'
      setTimeout(() => {
        document.body.removeChild(toast)
        document.head.removeChild(style)
      }, 300)
    }, duration)
  }

  success(message: string, duration?: number): void {
    this.show('success', message, duration)
  }

  warning(message: string, duration?: number): void {
    this.show('warning', message, duration)
  }

  info(message: string, duration?: number): void {
    this.show('info', message, duration)
  }

  error(message: string, duration?: number): void {
    this.show('error', message, duration)
  }
}

export const message = new Message()
export default message
