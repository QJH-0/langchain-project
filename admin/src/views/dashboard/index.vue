<template>
  <div class="dashboard">
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon blog">
              <el-icon><Document /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.blogs }}</div>
              <div class="stat-label">博客文章</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon project">
              <el-icon><Folder /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.projects }}</div>
              <div class="stat-label">项目数量</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon news">
              <el-icon><Reading /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.news }}</div>
              <div class="stat-label">采集文章</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon tasks">
              <el-icon><List /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.mcpServers }}</div>
              <div class="stat-label">MCP 服务</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>文章采集趋势</span>
            </div>
          </template>
          <div ref="chartRef" style="height: 300px"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>系统健康状态</span>
            </div>
          </template>
          <div class="health-status">
            <div class="health-item" v-for="item in healthStatus" :key="item.name">
              <div class="health-label">{{ item.name }}</div>
              <el-tag :type="item.status === '正常' ? 'success' : item.status === '警告' ? 'warning' : 'danger'">
                {{ item.status }}
              </el-tag>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>最近采集文章</span>
              <el-button type="primary" link @click="goToNews">查看全部</el-button>
            </div>
          </template>
          <el-table :data="recentNews" v-loading="loading" style="width: 100%">
            <el-table-column prop="title" label="标题" min-width="200" />
            <el-table-column prop="source_name" label="来源" width="120" />
            <el-table-column prop="status" label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">{{ getStatusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="180">
              <template #default="{ row }">
                {{ formatDate(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { Document, Folder, Reading, List } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { blogApi, projectApi, newsApi, mcpApi } from '@/api'

const router = useRouter()
const chartRef = ref<HTMLElement>()
let chartInstance: echarts.ECharts | null = null
const loading = ref(false)

const stats = ref({
  blogs: 0,
  projects: 0,
  news: 0,
  mcpServers: 0,
})

const recentNews = ref<any[]>([])

const healthStatus = ref([
  { name: 'API 服务', status: '正常' },
  { name: '数据库', status: '正常' },
  { name: 'Redis', status: '正常' },
  { name: 'Elasticsearch', status: '正常' },
  { name: 'MCP 服务', status: '正常' },
])

const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    published: 'success',
    processed: '',
    processing: 'warning',
    pending: 'info',
    failed: 'danger',
  }
  return map[status] || 'info'
}

const getStatusLabel = (status: string) => {
  const map: Record<string, string> = {
    published: '已发布',
    processed: '已处理',
    processing: '处理中',
    pending: '待处理',
    failed: '失败',
  }
  return map[status] || status
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

const loadStats = async () => {
  try {
    const [blogRes, projectRes, newsRes, mcpRes] = await Promise.allSettled([
      blogApi.list({ page: 1, page_size: 1 }),
      projectApi.list({ page: 1, page_size: 1 }),
      newsApi.listArticles({ page: 1, page_size: 1 }),
      mcpApi.listServers(),
    ])

    if (blogRes.status === 'fulfilled') stats.value.blogs = blogRes.value?.total || 0
    if (projectRes.status === 'fulfilled') stats.value.projects = projectRes.value?.total || 0
    if (newsRes.status === 'fulfilled') stats.value.news = newsRes.value?.total || 0
    if (mcpRes.status === 'fulfilled') stats.value.mcpServers = mcpRes.value?.total || 0
  } catch (error) {
    console.error('加载统计失败:', error)
  }
}

const loadRecentNews = async () => {
  loading.value = true
  try {
    const res = await newsApi.listArticles({ page: 1, page_size: 5 })
    recentNews.value = res?.items || []
  } catch (error) {
    console.error('加载新闻失败:', error)
  } finally {
    loading.value = false
  }
}

const goToNews = () => {
  router.push('/news')
}

const initChart = () => {
  if (!chartRef.value) return

  chartInstance = echarts.init(chartRef.value)

  const option = {
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      data: ['周一', '周二', '周三', '周四', '周五', '周六', '周日'],
    },
    yAxis: { type: 'value' },
    series: [
      {
        name: '文章数量',
        type: 'line',
        data: [12, 15, 8, 18, 10, 6, 14],
        smooth: true,
        areaStyle: { opacity: 0.3 },
      },
    ],
  }

  chartInstance.setOption(option)
}

const handleResize = () => {
  chartInstance?.resize()
}

onMounted(async () => {
  initChart()
  window.addEventListener('resize', handleResize)
  await Promise.all([loadStats(), loadRecentNews()])
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chartInstance?.dispose()
})
</script>

<style scoped>
.dashboard {
  padding: 20px;
}

.stat-card {
  margin-bottom: 20px;
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 20px;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: #fff;
}

.stat-icon.blog {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.stat-icon.project {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.stat-icon.news {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.stat-icon.tasks {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.health-status {
  padding: 20px 0;
}

.health-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.health-item:last-child {
  border-bottom: none;
}

.health-label {
  font-size: 14px;
  color: #606266;
}
</style>
