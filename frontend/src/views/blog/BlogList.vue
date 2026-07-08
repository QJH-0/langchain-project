<template>
  <div class="container py-8">
    <h1 class="text-3xl font-bold text-gray-900 dark:text-gray-100 mb-8">博客</h1>

    <!-- Filters -->
    <div class="mb-6 flex flex-wrap gap-4">
      <select
        v-model="filters.category_id"
        class="input max-w-xs"
        @change="loadBlogs"
      >
        <option value="">全部分类</option>
        <option v-for="cat in categories" :key="cat.id" :value="cat.id">
          {{ cat.name }}
        </option>
      </select>
      <select
        v-model="filters.tag"
        class="input max-w-xs"
        @change="loadBlogs"
      >
        <option value="">全部标签</option>
        <option v-for="tag in tags" :key="tag" :value="tag">
          {{ tag }}
        </option>
      </select>
    </div>

    <!-- Blog List -->
    <div v-if="loading" class="text-center py-12">
      <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
    </div>
    <div v-else-if="blogs.length > 0" class="space-y-6">
      <BlogCard
        v-for="blog in blogs"
        :key="blog.id"
        :blog="blog"
      />
    </div>
    <div v-else class="text-center py-12 text-gray-600 dark:text-gray-400">
      暂无文章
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
import { blogApi, type Blog } from '@/api/blog'
import BlogCard from '@/components/blog/BlogCard.vue'

const loading = ref(true)
const blogs = ref<Blog[]>([])
const categories = ref<{ id: string; name: string }[]>([])
const tags = ref<string[]>([])
const currentPage = ref(1)
const pageSize = ref(10)
const total = ref(0)
const filters = ref({
  category_id: '',
  tag: ''
})

const totalPages = computed(() => Math.ceil(total.value / pageSize.value))

const loadBlogs = async () => {
  loading.value = true
  try {
    const res = await blogApi.getList({
      page: currentPage.value,
      page_size: pageSize.value,
      category_id: filters.value.category_id || undefined,
      tag: filters.value.tag || undefined,
      status: 'published'
    }) as any
    blogs.value = res.items
    total.value = res.total
  } catch (error) {
    console.error('Failed to load blogs:', error)
  } finally {
    loading.value = false
  }
}

const goToPage = (page: number) => {
  currentPage.value = page
  loadBlogs()
}

onMounted(() => {
  loadBlogs()
  // TODO: 加载分类和标签
})
</script>
