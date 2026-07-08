<template>
  <div class="content">
    <el-card>
      <el-tabs v-model="activeTab">
        <el-tab-pane label="博客管理" name="blog">
          <BlogManagement />
        </el-tab-pane>
        <el-tab-pane label="项目管理" name="project">
          <ProjectManagement />
        </el-tab-pane>
        <el-tab-pane label="页面管理" name="page">
          <PageManagement />
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import BlogManagement from './BlogManagement.vue'
import ProjectManagement from './ProjectManagement.vue'
import PageManagement from './PageManagement.vue'

const activeTab = ref('blog')
</script>

<style scoped>
.content {
  padding: 20px;
}
</style>
