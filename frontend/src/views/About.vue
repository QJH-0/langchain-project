<template>
  <div class="container py-8">
    <div class="max-w-4xl mx-auto">
      <h1 class="text-4xl font-bold text-gray-900 dark:text-gray-100 mb-8">关于我</h1>

      <!-- Profile Section -->
      <div class="card p-8 mb-8">
        <div class="flex flex-col md:flex-row items-center md:items-start space-y-6 md:space-y-0 md:space-x-8">
          <div class="w-32 h-32 bg-primary-600 rounded-full flex items-center justify-center text-white text-5xl font-bold flex-shrink-0">
            W
          </div>
          <div class="flex-1 text-center md:text-left">
            <h2 class="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-2">WXAI 开发者</h2>
            <p class="text-gray-600 dark:text-gray-400 mb-4">
              全栈开发者，专注于 AI 驱动的智能内容平台开发
            </p>
            <div class="flex flex-wrap justify-center md:justify-start gap-2">
              <span class="px-3 py-1 bg-primary-100 dark:bg-primary-900 text-primary-700 dark:text-primary-300 rounded-full text-sm">
                Python
              </span>
              <span class="px-3 py-1 bg-primary-100 dark:bg-primary-900 text-primary-700 dark:text-primary-300 rounded-full text-sm">
                Vue.js
              </span>
              <span class="px-3 py-1 bg-primary-100 dark:bg-primary-900 text-primary-700 dark:text-primary-300 rounded-full text-sm">
                LangChain
              </span>
              <span class="px-3 py-1 bg-primary-100 dark:bg-primary-900 text-primary-700 dark:text-primary-300 rounded-full text-sm">
                FastAPI
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Skills Section -->
      <div class="card p-8 mb-8">
        <h3 class="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">技能</h3>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <h4 class="font-semibold text-gray-900 dark:text-gray-100 mb-3">前端开发</h4>
            <div class="space-y-2">
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">Vue.js / React</span>
              </div>
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">TypeScript</span>
              </div>
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">Tailwind CSS</span>
              </div>
            </div>
          </div>
          <div>
            <h4 class="font-semibold text-gray-900 dark:text-gray-100 mb-3">后端开发</h4>
            <div class="space-y-2">
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">Python / FastAPI</span>
              </div>
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">PostgreSQL / Redis</span>
              </div>
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">Docker / Kubernetes</span>
              </div>
            </div>
          </div>
          <div>
            <h4 class="font-semibold text-gray-900 dark:text-gray-100 mb-3">AI & 机器学习</h4>
            <div class="space-y-2">
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">LangChain / LangGraph</span>
              </div>
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">OpenAI / Claude</span>
              </div>
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">RAG / 向量数据库</span>
              </div>
            </div>
          </div>
          <div>
            <h4 class="font-semibold text-gray-900 dark:text-gray-100 mb-3">工具 & DevOps</h4>
            <div class="space-y-2">
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">Git / CI/CD</span>
              </div>
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">Linux / Shell</span>
              </div>
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 bg-primary-600 rounded-full"></span>
                <span class="text-gray-700 dark:text-gray-300">监控 / 日志</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Experience Section -->
      <div class="card p-8 mb-8">
        <h3 class="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">经历</h3>
        <div class="space-y-6">
          <div class="relative pl-8 border-l-2 border-primary-600">
            <div class="absolute -left-2 top-0 w-4 h-4 bg-primary-600 rounded-full"></div>
            <div class="mb-1">
              <h4 class="font-semibold text-gray-900 dark:text-gray-100">全栈开发工程师</h4>
              <p class="text-sm text-gray-600 dark:text-gray-400">2020 - 至今</p>
            </div>
            <p class="text-gray-700 dark:text-gray-300">
              负责 AI 驱动的智能内容平台开发，包括新闻采集、AI 处理、微信发布等核心功能
            </p>
          </div>
          <div class="relative pl-8 border-l-2 border-primary-600">
            <div class="absolute -left-2 top-0 w-4 h-4 bg-primary-600 rounded-full"></div>
            <div class="mb-1">
              <h4 class="font-semibold text-gray-900 dark:text-gray-100">前端开发工程师</h4>
              <p class="text-sm text-gray-600 dark:text-gray-400">2018 - 2020</p>
            </div>
            <p class="text-gray-700 dark:text-gray-300">
              负责 Web 前端开发，使用 Vue.js 和 React 构建用户界面
            </p>
          </div>
        </div>
      </div>

      <!-- Contact Section -->
      <div class="card p-8">
        <h3 class="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">联系方式</h3>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <a
            href="mailto:contact@wxai.com"
            class="flex items-center space-x-3 p-4 rounded-lg bg-gray-50 dark:bg-gray-700 hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors"
          >
            <svg class="w-6 h-6 text-gray-600 dark:text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
            <span class="text-gray-700 dark:text-gray-300">contact@wxai.com</span>
          </a>
          <a
            href="https://github.com"
            target="_blank"
            rel="noopener noreferrer"
            class="flex items-center space-x-3 p-4 rounded-lg bg-gray-50 dark:bg-gray-700 hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors"
          >
            <svg class="w-6 h-6 text-gray-600 dark:text-gray-400" fill="currentColor" viewBox="0 0 24 24">
              <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/>
            </svg>
            <span class="text-gray-700 dark:text-gray-300">GitHub</span>
          </a>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
// About page component
</script>
