/**
 * 消息提示工具
 */
type MessageType = 'success' | 'warning' | 'info' | 'error'

class Message {
  private show(type: MessageType, message: string, duration: number = 3000): void {
    // 简单实现，后续可替换为 Element Plus 或其他 UI 库
    console.log(`[${type.toUpperCase()}] ${message} (duration: ${duration}ms)`)
    // 可以在这里添加 toast 通知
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
