<template>
  <div class="container py-8">
    <div class="max-w-3xl mx-auto">
      <!-- Search Input -->
      <div class="mb-8">
        <div class="relative">
          <input
            v-model="query"
            type="text"
            placeholder="搜索博客、项目、新闻..."
            class="input pl-12"
            @keyup.enter="performSearch"
          />
          <svg class="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>
        <div v-if="suggestions.length > 0 && query" class="mt-2 flex flex-wrap gap-2">
          <span
            v-for="suggestion in suggestions"
            :key="suggestion"
            @click="query = suggestion; performSearch()"
            class="px-3 py-1 text-sm bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded cursor-pointer hover:bg-gray-200 dark:hover:bg-gray-600"
          >
            {{ suggestion }}
          </span>
        </div>
      </div>

      <!-- Filters -->
      <div class="mb-6 flex flex-wrap gap-4">
        <button
          v-for="type in types"
          :key="type.value"
          @click="filters.type = type.value as any; performSearch()"
          :class="[
            'px-4 py-2 rounded-lg text-sm',
            filters.type === type.value
              ? 'bg-primary-600 text-white'
              : 'bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-gray-100 hover:bg-gray-200 dark:hover:bg-gray-600'
          ]"
        >
          {{ type.label }}
        </button>
      </div>

      <!-- Results -->
      <div v-if="loading" class="text-center py-12">
        <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
      </div>
      <div v-else-if="results.length > 0">
        <p class="text-sm text-gray-600 dark:text-gray-400 mb-6">
          找到 {{ total }} 个结果
        </p>
        <div class="space-y-6">
          <div
            v-for="result in results"
            :key="result.id"
            class="card p-6 hover:shadow-md transition-shadow"
          >
            <div class="flex items-center space-x-2 mb-2">
              <span class="px-2 py-1 text-xs font-medium rounded"
                :class="{
                  'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300': result.type === 'blog',
                  'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300': result.type === 'project',
                  'bg-purple-100 text-purple-700 dark:bg-purple-900 dark:text-purple-300': result.type === 'news'
                }"
              >
                {{ typeLabels[result.type] }}
              </span>
            </div>
            <router-link :to="result.url" class="block">
              <h3
                class="text-xl font-bold text-gray-900 dark:text-gray-100 mb-2 hover:text-primary-600 dark:hover:text-primary-400"
                v-html="result.highlight?.title || result.title"
              ></h3>
              <p
                class="text-gray-600 dark:text-gray-400 line-clamp-2"
                v-html="result.highlight?.description || result.description"
              ></p>
            </router-link>
          </div>
        </div>

        <!-- Pagination -->
        <div v-if="total > pageSize" class="mt-8 flex justify-center space-x-2">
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
      <div v-else-if="query" class="text-center py-12 text-gray-600 dark:text-gray-400">
        未找到相关结果
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { searchApi, type SearchResult } from '@/api/search'

const query = ref('')
const loading = ref(false)
const results = ref<SearchResult[]>([])
const suggestions = ref<string[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)
const filters = ref({
  type: 'all' as 'all' | 'blog' | 'project' | 'news'
})

const types = [
  { label: '全部', value: 'all' },
  { label: '博客', value: 'blog' },
  { label: '项目', value: 'project' },
  { label: '新闻', value: 'news' }
]

const typeLabels: Record<string, string> = {
  blog: '博客',
  project: '项目',
  news: '新闻'
}

const totalPages = computed(() => Math.ceil(total.value / pageSize.value))

let debounceTimer: number | null = null

const loadSuggestions = async () => {
  if (debounceTimer) {
    clearTimeout(debounceTimer)
  }
  
  debounceTimer = window.setTimeout(async () => {
    if (query.value.length < 2) {
      suggestions.value = []
      return
    }
    try {
      const res = await searchApi.getSuggestions(query.value)
      suggestions.value = res as unknown as any[]
    } catch (error) {
      console.error('Failed to load suggestions:', error)
    }
  }, 300)
}

const performSearch = async () => {
  if (!query.value.trim()) return
  loading.value = true
  try {
    const res = await searchApi.search({
      query: query.value,
      page: currentPage.value,
      page_size: pageSize.value,
      type: filters.value.type === 'all' ? undefined : filters.value.type
    }) as any
    results.value = res.items
    total.value = res.total
  } catch (error) {
    console.error('Failed to search:', error)
  } finally {
    loading.value = false
  }
}

const goToPage = (page: number) => {
  currentPage.value = page
  performSearch()
}

watch(query, () => {
  loadSuggestions()
})
</script>
