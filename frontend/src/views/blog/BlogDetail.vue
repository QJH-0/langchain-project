<template>
  <div class="container py-8">
    <div v-if="loading" class="text-center py-12">
      <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
    </div>
    <article v-else-if="blog" class="max-w-4xl mx-auto">
      <!-- Header -->
      <header class="mb-8">
        <div class="flex items-center space-x-2 mb-4">
          <span v-if="blog.category_name" class="text-sm font-medium text-primary-600 dark:text-primary-400">
            {{ blog.category_name }}
          </span>
          <span class="text-sm text-gray-500 dark:text-gray-400">
            {{ formatDate(blog.published_at || blog.created_at) }}
          </span>
          <span class="text-sm text-gray-500 dark:text-gray-400">
            {{ blog.reading_time }} 分钟阅读
          </span>
        </div>
        <h1 class="text-4xl font-bold text-gray-900 dark:text-gray-100 mb-4">
          {{ blog.title }}
        </h1>
        <div class="flex items-center space-x-4">
          <div class="flex items-center space-x-2">
            <div class="w-10 h-10 bg-primary-600 rounded-full flex items-center justify-center text-white font-bold">
              {{ blog.author_name[0] }}
            </div>
            <span class="text-gray-700 dark:text-gray-300">{{ blog.author_name }}</span>
          </div>
        </div>
      </header>

      <!-- Cover Image -->
      <div v-if="blog.cover_image" class="mb-8">
        <img
          :src="blog.cover_image"
          :alt="blog.title"
          class="w-full rounded-lg"
        />
      </div>

      <!-- Content -->
      <div
        class="prose prose-lg dark:prose-invert max-w-none"
        v-html="renderedContent"
      ></div>

      <!-- Tags -->
      <div v-if="blog.tags.length > 0" class="mt-8 flex flex-wrap gap-2">
        <span
          v-for="tag in blog.tags"
          :key="tag"
          class="px-3 py-1 text-sm bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-full"
        >
          #{{ tag }}
        </span>
      </div>

      <!-- Related Blogs -->
      <div v-if="relatedBlogs.length > 0" class="mt-12 pt-8 border-t border-gray-200 dark:border-gray-700">
        <h2 class="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">相关文章</h2>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
          <BlogCard
            v-for="related in relatedBlogs"
            :key="related.id"
            :blog="related"
          />
        </div>
      </div>
    </article>
    <div v-else class="text-center py-12 text-gray-600 dark:text-gray-400">
      文章不存在
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { blogApi, type Blog } from '@/api/blog'
import BlogCard from '@/components/blog/BlogCard.vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'

const route = useRoute()
const loading = ref(true)
const blog = ref<Blog | null>(null)
const relatedBlogs = ref<Blog[]>([])

// 配置 marked
marked.setOptions({
  breaks: true
})

const renderedContent = computed(() => {
  if (!blog.value) return ''
  const html = marked.parse(blog.value.content) as string
  return DOMPurify.sanitize(html)
})

const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

onMounted(async () => {
  const slug = route.params.slug as string
  try {
    const blogRes = await blogApi.getDetail(slug) as any
    blog.value = blogRes
    const relatedRes = await blogApi.getRelated(blogRes.id, 3) as any
    relatedBlogs.value = relatedRes
  } catch (error) {
    console.error('Failed to load blog:', error)
  } finally {
    loading.value = false
  }
})
</script>
