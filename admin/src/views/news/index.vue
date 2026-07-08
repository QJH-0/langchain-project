<template>
  <div class="news">
    <el-card>
      <div class="toolbar">
        <el-button type="primary" @click="handleRefresh">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>

      <el-table :data="newsList" v-loading="loading" style="width: 100%; margin-top: 20px">
        <el-table-column prop="title" label="标题" min-width="200" />
        <el-table-column prop="source" label="来源" width="120" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="ai_progress" label="AI 处理进度" width="120">
          <template #default="{ row }">
            <el-progress :percentage="row.ai_progress || 0" :status="row.ai_progress === 100 ? 'success' : ''" />
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="handleView(row)">查看</el-button>
            <el-button type="success" link size="small" @click="handlePublish(row)" :disabled="row.status !== '待发布'">发布</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handlePageChange"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'

const loading = ref(false)
const newsList = ref<any[]>([])

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const getStatusType = (status: string) => {
  const map: Record<string, any> = {
    '已发布': 'success',
    '处理中': 'warning',
    '待发布': 'info',
    '待审核': 'warning'
  }
  return map[status] || 'info'
}

const loadNews = async () => {
  loading.value = true
  try {
    newsList.value = [
      {
        id: '1',
        title: 'AI 技术最新进展',
        source: 'ArXiv',
        status: '已发布',
        ai_progress: 100,
        created_at: '2026-07-08 10:00:00'
      },
      {
        id: '2',
        title: 'Vue 3.4 新特性解析',
        source: 'GitHub',
        status: '处理中',
        ai_progress: 75,
        created_at: '2026-07-08 09:30:00'
      },
      {
        id: '3',
        title: 'TypeScript 5.4 发布',
        source: 'Hacker News',
        status: '待发布',
        ai_progress: 100,
        created_at: '2026-07-08 09:00:00'
      }
    ]
    pagination.total = 128
  } catch (error) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

const handleView = (_row: any) => {
  ElMessage.info('查看文章详情')
}

const handlePublish = (_row: any) => {
  ElMessage.success('发布成功')
  loadNews()
}

const handleRefresh = () => {
  loadNews()
}

const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  loadNews()
}

const handlePageChange = (page: number) => {
  pagination.page = page
  loadNews()
}

onMounted(() => {
  loadNews()
})
</script>

<style scoped>
.news {
  padding: 20px;
}

.toolbar {
  display: flex;
  gap: 10px;
}
</style>
