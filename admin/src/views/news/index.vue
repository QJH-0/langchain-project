<template>
  <div class="news">
    <el-card>
      <div class="toolbar">
        <el-select v-model="filter.status" placeholder="状态筛选" clearable style="width: 150px" @change="loadArticles">
          <el-option label="待处理" value="pending" />
          <el-option label="处理中" value="processing" />
          <el-option label="已处理" value="processed" />
          <el-option label="已发布" value="published" />
          <el-option label="失败" value="failed" />
        </el-select>
        <el-select v-model="filter.sourceId" placeholder="数据源" clearable style="width: 180px" @change="loadArticles">
          <el-option v-for="s in sources" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
        <el-button type="primary" @click="loadArticles">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>

      <el-table :data="articles" v-loading="loading" style="width: 100%; margin-top: 20px">
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
        <el-table-column prop="source_name" label="来源" width="120" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">{{ getStatusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="sentiment" label="情感" width="80">
          <template #default="{ row }">
            <el-tag v-if="row.sentiment" size="small" :type="row.sentiment === 'positive' ? 'success' : row.sentiment === 'negative' ? 'danger' : ''">
              {{ getSentimentLabel(row.sentiment) }}
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="ai_tags" label="AI 标签" width="200">
          <template #default="{ row }">
            <el-tag v-for="tag in (row.ai_tags || []).slice(0, 3)" :key="tag" size="small" style="margin-right: 4px">{{ tag }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="handleView(row)">查看</el-button>
            <el-button
              v-if="row.status === 'pending' || row.status === 'failed'"
              type="warning" link size="small"
              @click="handleProcess(row)"
            >AI 处理</el-button>
            <el-button
              v-if="row.status === 'processed'"
              type="success" link size="small"
              @click="handlePublish(row)"
            >发布</el-button>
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

    <!-- 文章详情对话框 -->
    <el-dialog v-model="detailVisible" title="文章详情" width="70%">
      <div v-if="currentArticle" class="article-detail">
        <h3>{{ currentArticle.title }}</h3>
        <el-descriptions :column="2" border style="margin-top: 16px">
          <el-descriptions-item label="来源">{{ currentArticle.source_name }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusType(currentArticle.status)">{{ getStatusLabel(currentArticle.status) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="情感">{{ getSentimentLabel(currentArticle.sentiment || 'neutral') }}</el-descriptions-item>
          <el-descriptions-item label="来源 URL">
            <el-link type="primary" :href="currentArticle.source_url" target="_blank">查看原文</el-link>
          </el-descriptions-item>
        </el-descriptions>

        <el-divider content-position="left">AI 摘要</el-divider>
        <p v-if="currentArticle.ai_summary">{{ currentArticle.ai_summary }}</p>
        <el-empty v-else description="暂无 AI 摘要" :image-size="60" />

        <el-divider content-position="left">AI 标题候选</el-divider>
        <div v-if="currentArticle.ai_titles?.length">
          <el-tag v-for="title in currentArticle.ai_titles" :key="title" style="margin: 4px">{{ title }}</el-tag>
        </div>
        <el-empty v-else description="暂无标题候选" :image-size="60" />

        <el-divider content-position="left">原始内容</el-divider>
        <div class="raw-content">{{ currentArticle.original_content }}</div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { newsApi } from '@/api'

const loading = ref(false)
const articles = ref<any[]>([])
const sources = ref<any[]>([])
const detailVisible = ref(false)
const currentArticle = ref<any>(null)

const filter = reactive({
  status: '',
  sourceId: '',
})

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0,
})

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

const getSentimentLabel = (sentiment: string) => {
  const map: Record<string, string> = {
    positive: '积极',
    neutral: '中立',
    negative: '消极',
  }
  return map[sentiment] || sentiment
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

const loadSources = async () => {
  try {
    const res = await newsApi.listSources({ page: 1, page_size: 100 })
    sources.value = res?.items || []
  } catch (error) {
    console.error('加载数据源失败:', error)
  }
}

const loadArticles = async () => {
  loading.value = true
  try {
    const params: any = {
      page: pagination.page,
      page_size: pagination.pageSize,
    }
    if (filter.status) params.status = filter.status
    if (filter.sourceId) params.source_id = filter.sourceId

    const res = await newsApi.listArticles(params)
    articles.value = res?.items || []
    pagination.total = res?.total || 0
  } catch (error) {
    console.error('加载文章失败:', error)
  } finally {
    loading.value = false
  }
}

const handleView = (row: any) => {
  currentArticle.value = row
  detailVisible.value = true
}

const handleProcess = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定要对文章 "${row.title}" 进行 AI 处理吗？`, '确认')
    const res = await newsApi.triggerProcess(row.id)
    ElMessage.success(res?.message || 'AI 处理完成')
    loadArticles()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error?.message || '处理失败')
    }
  }
}

const handlePublish = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定要发布文章 "${row.title}" 吗？`, '确认')
    const res = await newsApi.publishArticle(row.id)
    ElMessage.success(res?.message || '发布成功')
    loadArticles()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error?.message || '发布失败')
    }
  }
}

const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  loadArticles()
}

const handlePageChange = (page: number) => {
  pagination.page = page
  loadArticles()
}

onMounted(() => {
  loadSources()
  loadArticles()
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

.article-detail h3 {
  margin: 0;
}

.raw-content {
  max-height: 300px;
  overflow-y: auto;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 4px;
  font-size: 14px;
  line-height: 1.6;
  white-space: pre-wrap;
}
</style>
