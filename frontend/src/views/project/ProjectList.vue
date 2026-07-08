<template>
  <div class="container py-8">
    <h1 class="text-3xl font-bold text-gray-900 dark:text-gray-100 mb-8">项目</h1>

    <!-- Filters -->
    <div class="mb-6 flex flex-wrap gap-4">
      <select
        v-model="filters.tech_stack"
        class="input max-w-xs"
        @change="loadProjects"
      >
        <option value="">全部技术栈</option>
        <option v-for="tech in techStacks" :key="tech" :value="tech">
          {{ tech }}
        </option>
      </select>
      <label class="flex items-center space-x-2">
        <input
          v-model="filters.is_featured"
          type="checkbox"
          class="rounded"
          @change="loadProjects"
        />
        <span class="text-gray-700 dark:text-gray-300">仅显示精选</span>
      </label>
    </div>

    <!-- Project List -->
    <div v-if="loading" class="text-center py-12">
      <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
    </div>
    <div v-else-if="projects.length > 0" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      <ProjectCard
        v-for="project in projects"
        :key="project.id"
        :project="project"
      />
    </div>
    <div v-else class="text-center py-12 text-gray-600 dark:text-gray-400">
      暂无项目
    </div>

    <!-- Pagination -->
    <div v-if="total > 0" class="mt-8 flex justify-center space-x-2">
      <button
        v-for="page in totalPages"
        :key="page"
        @click="goToPage(page)"
        :class="[
          'px-4 py-2 rounded-lg',
          currentPage === page
            ? 'bg-primary-600 text-white'
            : 'bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-gray-100 hover:bg-gray-300 dark:hover:bg-gray-600'
        ]"
      >
        {{ page }}
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { projectApi, type Project } from '@/api/project'
import ProjectCard from '@/components/project/ProjectCard.vue'

const loading = ref(true)
const projects = ref<Project[]>([])
const techStacks = ref<string[]>([])
const currentPage = ref(1)
const pageSize = ref(12)
const total = ref(0)
const filters = ref({
  tech_stack: '',
  is_featured: false
})

const totalPages = computed(() => Math.ceil(total.value / pageSize.value))

const loadProjects = async () => {
  loading.value = true
  try {
    const res = await projectApi.getList({
      page: currentPage.value,
      page_size: pageSize.value,
      tech_stack: filters.value.tech_stack || undefined,
      is_featured: filters.value.is_featured || undefined
    }) as any
    projects.value = res.items
    total.value = res.total
  } catch (error) {
    console.error('Failed to load projects:', error)
  } finally {
    loading.value = false
  }
}

const goToPage = (page: number) => {
  currentPage.value = page
  loadProjects()
}

onMounted(() => {
  loadProjects()
  // TODO: 加载技术栈列表
})
</script>
