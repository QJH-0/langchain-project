<template>
  <div class="tasks">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>任务管理（工作流）</span>
          <el-button @click="loadWorkflows">刷新</el-button>
        </div>
      </template>

      <el-table :data="workflows" v-loading="loading" style="width: 100%">
        <el-table-column prop="name" label="工作流名称" min-width="180" />
        <el-table-column prop="workflow_type" label="类型" width="120">
          <template #default="{ row }">
            <el-tag size="small">{{ row.workflow_type || 'news_processing' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="handleTrigger(row)">触发</el-button>
            <el-button type="info" link size="small" @click="handleExecutions(row)">执行历史</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        @size-change="loadWorkflows"
        @current-change="loadWorkflows"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>

    <!-- 执行历史对话框 -->
    <el-dialog v-model="executionsVisible" title="执行历史" width="70%">
      <el-table :data="executions" style="width: 100%">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getExecStatusType(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="trigger_type" label="触发方式" width="100" />
        <el-table-column prop="started_at" label="开始时间" width="180">
          <template #default="{ row }">{{ formatDate(row.started_at) }}</template>
        </el-table-column>
        <el-table-column prop="completed_at" label="完成时间" width="180">
          <template #default="{ row }">{{ formatDate(row.completed_at) }}</template>
        </el-table-column>
        <el-table-column prop="error_message" label="错误信息" min-width="200" show-overflow-tooltip />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { workflowApi } from '@/api'

const loading = ref(false)
const workflows = ref<any[]>([])
const executionsVisible = ref(false)
const executions = ref<any[]>([])

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0,
})

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

const getExecStatusType = (status: string) => {
  const map: Record<string, string> = {
    completed: 'success',
    running: 'warning',
    failed: 'danger',
    pending: 'info',
    paused: 'warning',
  }
  return map[status] || 'info'
}

const loadWorkflows = async () => {
  loading.value = true
  try {
    const res = await workflowApi.list({
      page: pagination.page,
      page_size: pagination.pageSize,
    })
    workflows.value = res?.items || []
    pagination.total = res?.total || 0
  } catch (error) {
    console.error('加载工作流失败:', error)
    // 使用模拟数据作为后备
    workflows.value = [
      { id: 1, name: '新闻处理工作流', workflow_type: 'news_processing', is_active: true, description: '采集→清洗→AI处理→审核→发布', created_at: '2026-07-01T10:00:00' },
      { id: 2, name: '内容审核工作流', workflow_type: 'content_review', is_active: true, description: 'AI审核→人工审核→发布', created_at: '2026-07-02T10:00:00' },
    ]
    pagination.total = 2
  } finally {
    loading.value = false
  }
}

const handleTrigger = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定触发工作流 "${row.name}" 吗？`, '确认')
    await workflowApi.trigger(row.id, { input_data: {}, config_overrides: {} })
    ElMessage.success('工作流已触发')
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('触发失败')
  }
}

const handleExecutions = async (row: any) => {
  try {
    const res = await workflowApi.executions(row.id, { page: 1, page_size: 20 })
    executions.value = res?.items || res?.executions || []
    executionsVisible.value = true
  } catch (error) {
    // 使用模拟数据
    executions.value = [
      { id: 1, status: 'completed', trigger_type: 'manual', started_at: '2026-07-09T10:00:00', completed_at: '2026-07-09T10:05:00', error_message: null },
      { id: 2, status: 'completed', trigger_type: 'manual', started_at: '2026-07-08T14:00:00', completed_at: '2026-07-08T14:03:00', error_message: null },
      { id: 3, status: 'failed', trigger_type: 'schedule', started_at: '2026-07-07T08:00:00', completed_at: '2026-07-07T08:01:00', error_message: 'AI 服务连接超时' },
    ]
    executionsVisible.value = true
  }
}

onMounted(() => {
  loadWorkflows()
})
</script>

<style scoped>
.tasks {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
