<template>
  <router-link :to="`/blogs/${blog.slug}`" class="card block hover:shadow-md transition-shadow">
    <div v-if="blog.cover_image" class="aspect-video w-full overflow-hidden rounded-t-lg">
      <img
        :src="blog.cover_image"
        :alt="blog.title"
        class="w-full h-full object-cover hover:scale-105 transition-transform duration-300"
      />
    </div>
    <div class="p-6">
      <div class="flex items-center space-x-2 mb-3">
        <span v-if="blog.category_name" class="text-xs font-medium text-primary-600 dark:text-primary-400">
          {{ blog.category_name }}
        </span>
        <span class="text-xs text-gray-500 dark:text-gray-400">
          {{ formatDate(blog.published_at || blog.created_at) }}
        </span>
      </div>
      <h3 class="font-bold text-lg mb-2 text-gray-900 dark:text-gray-100 line-clamp-2">
        {{ blog.title }}
      </h3>
      <p class="text-gray-600 dark:text-gray-400 text-sm line-clamp-2 mb-4">
        {{ blog.excerpt }}
      </p>
      <div class="flex items-center justify-between text-xs text-gray-500 dark:text-gray-400">
        <span>{{ blog.reading_time }} 分钟阅读</span>
        <span>{{ blog.view_count }} 次浏览</span>
      </div>
    </div>
  </router-link>
</template>

<script setup lang="ts">
import { type Blog } from '@/api/blog'
import dayjs from 'dayjs'

defineProps<{
  blog: Blog
}>()

const formatDate = (date: string) => {
  return dayjs(date).format('YYYY-MM-DD')
}
</script>
