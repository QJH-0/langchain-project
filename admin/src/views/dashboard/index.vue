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
              <div class="stat-value">{{ stats.tasks }}</div>
              <div class="stat-label">运行任务</div>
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
            <div class="health-item">
              <div class="health-label">数据库</div>
              <el-tag type="success">正常</el-tag>
            </div>
            <div class="health-item">
              <div class="health-label">Redis</div>
              <el-tag type="success">正常</el-tag>
            </div>
            <div class="health-item">
              <div class="health-label">Elasticsearch</div>
              <el-tag type="success">正常</el-tag>
            </div>
            <div class="health-item">
              <div class="health-label">Celery</div>
              <el-tag type="success">正常</el-tag>
            </div>
            <div class="health-item">
              <div class="health-label">MinIO</div>
              <el-tag type="warning">警告</el-tag>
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
              <span>最近文章</span>
              <el-button type="primary" link @click="goToNews">查看全部</el-button>
            </div>
          </template>
          <el-table :data="recentNews" style="width: 100%">
            <el-table-column prop="title" label="标题" />
            <el-table-column prop="source" label="来源" width="120" />
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="180" />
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

const router = useRouter()
const chartRef = ref<HTMLElement>()
let chartInstance: echarts.ECharts | null = null

const stats = ref({
  blogs: 0,
  projects: 0,
  news: 0,
  tasks: 0
})

const recentNews = ref([
  {
    title: 'AI 技术最新进展',
    source: 'ArXiv',
    status: '已发布',
    created_at: '2026-07-08 10:00:00'
  },
  {
    title: 'Vue 3.4 新特性解析',
    source: 'GitHub',
    status: '处理中',
    created_at: '2026-07-08 09:30:00'
  },
  {
    title: 'TypeScript 5.4 发布',
    source: 'Hacker News',
    status: '待审核',
    created_at: '2026-07-08 09:00:00'
  }
])

const getStatusType = (status: string) => {
  const map: Record<string, any> = {
    '已发布': 'success',
    '处理中': 'warning',
    '待审核': 'info'
  }
  return map[status] || 'info'
}

const goToNews = () => {
  router.push('/news')
}

const initChart = () => {
  if (!chartRef.value) return
  
  chartInstance = echarts.init(chartRef.value)
  
  const option = {
    tooltip: {
      trigger: 'axis'
    },
    xAxis: {
      type: 'category',
      data: ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '文章数量',
        type: 'line',
        data: [120, 132, 101, 134, 90, 230, 210],
        smooth: true
      }
    ]
  }
  
  chartInstance.setOption(option)
}

const handleResize = () => {
  chartInstance?.resize()
}

onMounted(() => {
  initChart()
  window.addEventListener('resize', handleResize)
  
  // 模拟统计数据
  stats.value = {
    blogs: 42,
    projects: 15,
    news: 128,
    tasks: 8
  }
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
