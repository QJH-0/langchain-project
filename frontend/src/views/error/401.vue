<template>
  <div class="min-h-screen flex items-center justify-center bg-gray-100 dark:bg-gray-900">
    <div class="text-center">
      <h1 class="text-9xl font-bold text-gray-300 dark:text-gray-700">401</h1>
      <p class="text-2xl text-gray-600 dark:text-gray-400 mt-4">未授权访问</p>
      <router-link
        to="/login"
        class="mt-8 inline-block px-6 py-3 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition"
      >
        去登录
      </router-link>
    </div>
  </div>
</template>

<script setup lang="ts">
// 401 错误页面
</script>
