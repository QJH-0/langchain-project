# 问题与风险记录

## 已知问题

### Phase 11/12 前端代码审查发现的问题

#### 高优先级问题
1. ~~**认证存储方式不够可靠**~~ ✅ 已修复
   - **位置**：`frontend/src/utils/auth.ts`、`admin/src/utils/auth.ts`
   - **问题**：使用 localStorage 存储 token，在浏览器隐私模式下可能失效
   - **参考项目**：ruo-yi-vue3-fastapi 使用 js-cookie 存储
   - **修复**：已改用 js-cookie 存储，添加 7 天过期时间

2. ~~**前端消息提示工具未实现**~~ ✅ 已修复
   - **位置**：`frontend/src/utils/message.ts`
   - **问题**：仅 console.log，没有实际 UI 提示，用户看不到错误信息
   - **修复**：实现自定义 toast 消息提示，支持 success/warning/info/error 四种类型

3. **路由守卫缺少动态权限控制** ⏸️ 暂时跳过
   - **位置**：`admin/src/permission.ts`
   - **问题**：路由是静态的，没有根据用户权限动态生成
   - **参考项目**：使用 generateRoutes 根据权限动态添加路由
   - **说明**：需要后端配合提供权限路由接口，暂时保持现状

#### 中优先级问题
4. ~~**缺少路由切换进度提示**~~ ✅ 已修复
   - **位置**：`admin/src/permission.ts`
   - **问题**：没有 NProgress 进度条，用户体验较差
   - **修复**：已集成 NProgress，在路由切换时显示进度条

5. ~~**缺少通用文件下载方法**~~ ✅ 已修复
   - **位置**：`admin/src/utils/request.ts`
   - **问题**：没有 download 函数，文件下载功能不完整
   - **修复**：已添加 download 方法，支持 loading、blob 验证、错误处理

6. ~~**ruoyi 工具函数不完整**~~ ✅ 已修复
   - **位置**：`frontend/src/utils/ruoyi.ts`、`admin/src/utils/ruoyi.ts`
   - **问题**：只有 tansParams 和 blobValidate，缺少常用工具函数
   - **修复**：已补充 parseTime、addDateRange、handleTree、getNormalPath 等常用函数

#### 低优先级问题
7. **缓存管理实现不一致** ✅ 保持现状
   - **位置**：`frontend/src/utils/cache.ts`
   - **说明**：Cache 类有过期时间，SessionCache 没有，与参考项目不一致
   - **决定**：当前实现更好，保持

8. **错误码映射差异** ✅ 保持现状
   - **位置**：`frontend/src/utils/errorCode.ts`
   - **说明**：包含更多错误码（501、502、503、504），与参考项目不一致
   - **决定**：当前实现更好，保持

## 潜在风险
暂无

## 已修复问题

### Phase 11/12 前端代码审查修复 (2026-07-08)
- 修复认证存储方式，使用 js-cookie 替代 localStorage
- 实现前端消息提示工具，自定义 toast 组件
- 添加路由切换进度提示，集成 NProgress
- 添加通用文件下载方法，支持 loading 和错误处理
- 补充 ruoyi 工具函数，添加日期格式化、树形结构等常用函数
