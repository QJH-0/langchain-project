<template>
  <div class="container py-8">
    <div v-if="loading" class="text-center py-12">
      <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
    </div>
    <article v-else-if="project" class="max-w-4xl mx-auto">
      <!-- Header -->
      <header class="mb-8">
        <h1 class="text-4xl font-bold text-gray-900 dark:text-gray-100 mb-4">
          {{ project.title }}
        </h1>
        <p class="text-xl text-gray-600 dark:text-gray-400 mb-6">
          {{ project.description }}
        </p>
        <div class="flex flex-wrap gap-2 mb-6">
          <span
            v-for="tech in project.tech_stack"
            :key="tech"
            class="px-3 py-1 text-sm bg-primary-100 dark:bg-primary-900 text-primary-700 dark:text-primary-300 rounded-full"
          >
            {{ tech }}
          </span>
        </div>
        <div class="flex items-center space-x-4">
          <a
            v-if="project.github_url"
            :href="project.github_url"
            target="_blank"
            rel="noopener noreferrer"
            class="btn btn-primary flex items-center space-x-2"
          >
            <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
              <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/>
            </svg>
            <span>GitHub</span>
            <span>{{ project.stars }} stars</span>
          </a>
          <a
            v-if="project.demo_url"
            :href="project.demo_url"
            target="_blank"
            rel="noopener noreferrer"
            class="btn btn-secondary"
          >
            查看演示
          </a>
        </div>
      </header>

      <!-- Cover Image -->
      <div v-if="project.cover_image" class="mb-8">
        <img
          :src="project.cover_image"
          :alt="project.title"
          class="w-full rounded-lg"
        />
      </div>

      <!-- Additional Info -->
      <div class="grid grid-cols-2 gap-4 mb-8 text-sm text-gray-600 dark:text-gray-400">
        <div>
          <span class="font-medium">创建时间：</span>
          {{ formatDate(project.created_at) }}
        </div>
        <div>
          <span class="font-medium">更新时间：</span>
          {{ formatDate(project.updated_at) }}
        </div>
      </div>
    </article>
    <div v-else class="text-center py-12 text-gray-600 dark:text-gray-400">
      项目不存在
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { projectApi, type Project } from '@/api/project'

const route = useRoute()
const loading = ref(true)
const project = ref<Project | null>(null)

const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

onMounted(async () => {
  const slug = route.params.slug as string
  try {
    const res = await projectApi.getDetail(slug)
    project.value = res as any
  } catch (error) {
    console.error('Failed to load project:', error)
  } finally {
    loading.value = false
  }
})
</script>
