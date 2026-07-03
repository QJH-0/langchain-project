# 参考项目说明

本目录包含从推荐开源项目整合列表中克隆的参考项目，用于开发参考。

## 已克隆项目

### 核心骨架/Admin 后台

#### 1. fastapi-admin (better-py/fastapi-admin)
- **地址**: https://github.com/better-py/fastapi-admin
- **用途**: Admin 后台基础骨架，RBAC 权限管理系统参考
- **可复用部分**: JWT + OAuth2 认证、用户/角色/菜单/权限管理、Vue3 + TypeScript 中后台框架
- **整合建议**: 作为 Admin 后台基础骨架，ORM 从 Tortoise 替换为 SQLAlchemy 2.0

#### 2. ruo-yi-vue3-fastapi (若依框架)
- **地址**: https://gitee.com/if-according-to-the-framework_1/ruo-yi-vue3-fast-api
- **用途**: 系统管理基础，RBAC 权限管理参考
- **可复用部分**: 动态菜单、按钮权限、字典管理、参数管理、文件上传、登录日志
- **整合建议**: 作为系统管理基础，数据库从 MySQL 换为 PostgreSQL

### 微信公众号发布模块

#### 3. wechat-publisher (penxxy)
- **地址**: https://github.com/penxxy/wechat-publisher
- **用途**: 微信公众号开发 Python SDK
- **可复用部分**: Markdown/HTML 创建草稿、图片自动上传和压缩、Token 自动缓存和刷新
- **整合建议**: 直接作为微信发布模块的 SDK 依赖使用

#### 4. wechat-publisher (jiji262)
- **地址**: https://github.com/jiji262/wechat-publisher
- **用途**: 微信发布工作流参考
- **可复用部分**: 全网素材搜索、AI 写作、AI 配图、Markdown → 微信HTML、一键发布到草稿箱
- **整合建议**: 将其 CLI 工具封装为 FastAPI Service，集成到 LangGraph Publisher Node

#### 5. wechat-ai-publisher (xiuqiang1995)
- **地址**: https://github.com/xiuqiang1995/wechat-ai-publisher
- **用途**: 微信发布工作流和样式系统参考
- **可复用部分**: 完整工作流（写作→人性化改写→配图规划→生图→回填→渲染→发布）、多样式 CSS
- **整合建议**: 提取其工作流逻辑和样式系统，作为 LangGraph 节点实现参考

#### 6. wechat-automatic-publisher (Chain813)
- **地址**: https://github.com/Chain813/wechat-automatic-publisher
- **用途**: 新闻源采集和 Web UI 控制台参考
- **可复用部分**: 12个新闻源采集、GitHub Trending 文章自动生成、Web UI 控制台
- **整合建议**: 参考其新闻源配置和 Web UI 设计，Flask 部分需重写为 FastAPI

### LangGraph Agent / AI 工作流

#### 7. agent-service-toolkit (JoshuaC215)
- **地址**: https://github.com/JoshuaC215/agent-service-toolkit
- **用途**: LangGraph 工作流引擎基础骨架
- **可复用部分**: 完整的 LangGraph Agent 服务框架、FastAPI 异步服务层、PostgreSQL 持久化
- **整合建议**: 作为 LangGraph 工作流引擎的基础骨架，前端从 Streamlit 换为 Vue3

### 新闻采集模块

#### 8. newspaper4k
- **地址**: https://github.com/AndyTheFactory/newspaper4k
- **用途**: 内容清洗与结构化模块
- **可复用部分**: 文章结构化提取、RSS/Atom feed 解析、多语言支持、NLP 关键词提取
- **整合建议**: 作为内容清洗与结构化模块的核心依赖

### 博客管理

#### 9. fastapi-vue-blog (xuqihui)
- **地址**: https://gitee.com/xuyuanlu/fastapi-vue-blog
- **用途**: 博客模块基础
- **可复用部分**: FastAPI 博客后端（文章/分类/标签/评论）、Elasticsearch 全文搜索
- **整合建议**: 作为博客模块基础，升级技术栈到 Vue3 + PostgreSQL

## 未克隆项目

以下项目因仓库不存在或访问失败而未克隆：

- fastapi-mcp (tadata-team) - 仓库不存在
- fastapi-langgraph-agent-production-ready-template (wassimelbakkaouri) - 仓库不存在

## 推荐整合路线

### 最小可行产品 (MVP) 路线

```
阶段1: 基础骨架
├── fastapi-admin 或 RuoYi-Vue3-FastAPI（Admin后台 + RBAC）
└── fastapi-vue-blog（博客前台 + 后台）

阶段2: 微信发布核心
├── wechat-publisher SDK（penxxy）— 直接依赖
├── wechat-publisher（jiji262）— 提取工作流逻辑
└── wechat-ai-publisher（xiuqiang1995）— 提取样式系统

阶段3: AI 工作流
├── agent-service-toolkit — LangGraph 骨架
└── newspaper4k — 内容提取

阶段4: 新闻采集
├── newspaper4k — 内容提取
└── Crawl4AI — 动态页面采集
```

## 使用说明

1. **参考代码结构**: 查看各项目的目录结构和代码组织方式
2. **提取功能模块**: 根据需求提取特定功能模块进行整合
3. **学习最佳实践**: 学习各项目的代码风格和最佳实践
4. **避免重复造轮子**: 复用成熟的实现，专注于业务逻辑

## 注意事项

- 所有项目仅供参考，需要根据实际需求进行修改和整合
- 注意各项目的许可证，确保合规使用
- 部分项目可能需要更新依赖版本以适配当前技术栈
- 整合时注意保持代码风格的一致性
