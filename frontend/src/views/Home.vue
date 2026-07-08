<template>
  <div class="home">
    <!-- Hero Section -->
    <section class="py-20 bg-gradient-to-br from-primary-50 to-blue-50 dark:from-gray-800 dark:to-gray-900">
      <div class="container">
        <div class="max-w-3xl mx-auto text-center">
          <h1 class="text-4xl md:text-5xl font-bold text-gray-900 dark:text-gray-100 mb-6">
            欢迎来到 WXAI 智能内容平台
          </h1>
          <p class="text-xl text-gray-600 dark:text-gray-400 mb-8">
            基于 LangGraph 的多代理新闻聚合系统，探索 AI 驱动的智能内容创作与分发
          </p>
          <div class="flex justify-center space-x-4">
            <router-link to="/blogs" class="btn btn-primary">
              浏览博客
            </router-link>
            <router-link to="/projects" class="btn btn-secondary">
              查看项目
            </router-link>
          </div>
        </div>
      </div>
    </section>

    <!-- Latest Blogs -->
    <section class="py-16">
      <div class="container">
        <div class="flex justify-between items-center mb-8">
          <h2 class="text-2xl font-bold text-gray-900 dark:text-gray-100">最新文章</h2>
          <router-link to="/blogs" class="text-primary-600 dark:text-primary-400 hover:underline">
            查看全部 →
          </router-link>
        </div>
        <div v-if="loading" class="text-center py-12">
          <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
        </div>
        <div v-else-if="latestBlogs.length > 0" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <BlogCard
            v-for="blog in latestBlogs"
            :key="blog.id"
            :blog="blog"
          />
        </div>
        <div v-else class="text-center py-12 text-gray-600 dark:text-gray-400">
          暂无文章
        </div>
      </div>
    </section>

    <!-- Featured Projects -->
    <section class="py-16 bg-gray-50 dark:bg-gray-800">
      <div class="container">
        <div class="flex justify-between items-center mb-8">
          <h2 class="text-2xl font-bold text-gray-900 dark:text-gray-100">精选项目</h2>
          <router-link to="/projects" class="text-primary-600 dark:text-primary-400 hover:underline">
            查看全部 →
          </router-link>
        </div>
        <div v-if="loading" class="text-center py-12">
          <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
        </div>
        <div v-else-if="featuredProjects.length > 0" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <ProjectCard
            v-for="project in featuredProjects"
            :key="project.id"
            :project="project"
          />
        </div>
        <div v-else class="text-center py-12 text-gray-600 dark:text-gray-400">
          暂无项目
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { blogApi, type Blog } from '@/api/blog'
import { projectApi, type Project } from '@/api/project'
import BlogCard from '@/components/blog/BlogCard.vue'
import ProjectCard from '@/components/project/ProjectCard.vue'

const loading = ref(true)
const latestBlogs = ref<Blog[]>([])
const featuredProjects = ref<Project[]>([])

onMounted(async () => {
  try {
    const [blogsRes, projectsRes] = await Promise.all([
      blogApi.getLatest(6),
      projectApi.getFeatured(6)
    ])
    latestBlogs.value = blogsRes as unknown as any[]
    featuredProjects.value = projectsRes as unknown as any[]
  } catch (error) {
    console.error('Failed to load home data:', error)
  } finally {
    loading.value = false
  }
})
</script>
