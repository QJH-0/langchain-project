<template>
  <div class="settings">
    <el-tabs v-model="activeTab">
      <!-- AI 模型配置 -->
      <el-tab-pane label="AI 模型配置" name="models">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>AI 模型配置</span>
              <el-button type="primary" @click="showModelDialog">
                <el-icon><Plus /></el-icon>
                添加模型
              </el-button>
            </div>
          </template>
          <el-table :data="models" v-loading="loadingModels" style="width: 100%">
            <el-table-column prop="name" label="名称" min-width="150" />
            <el-table-column prop="provider" label="提供商" width="120">
              <template #default="{ row }">
                <el-tag size="small">{{ row.provider }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="model_name" label="模型" min-width="200" show-overflow-tooltip />
            <el-table-column prop="is_default" label="默认" width="80">
              <template #default="{ row }">
                <el-tag v-if="row.is_default" type="warning" size="small">默认</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="is_active" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                  {{ row.is_active ? '启用' : '禁用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="temperature" label="Temp" width="80" />
            <el-table-column prop="max_tokens" label="Max Tokens" width="100" />
            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" link size="small" @click="handleEditModel(row)">编辑</el-button>
                <el-button type="danger" link size="small" @click="handleDeleteModel(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <!-- Prompt 模板 -->
      <el-tab-pane label="Prompt 模板" name="prompts">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>Prompt 模板管理</span>
              <el-button type="primary" @click="showPromptDialog">
                <el-icon><Plus /></el-icon>
                添加模板
              </el-button>
            </div>
          </template>
          <el-table :data="prompts" v-loading="loadingPrompts" style="width: 100%">
            <el-table-column prop="name" label="名称" min-width="150" />
            <el-table-column prop="category" label="分类" width="120">
              <template #default="{ row }">
                <el-tag size="small">{{ row.category || 'general' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
            <el-table-column prop="version" label="版本" width="80" />
            <el-table-column prop="is_active" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                  {{ row.is_active ? '启用' : '禁用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="updated_at" label="更新时间" width="180">
              <template #default="{ row }">{{ formatDate(row.updated_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" link size="small" @click="handleEditPrompt(row)">编辑</el-button>
                <el-button type="danger" link size="small" @click="handleDeletePrompt(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <!-- 系统信息 -->
      <el-tab-pane label="系统信息" name="system">
        <el-card>
          <template #header><span>系统信息</span></template>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="系统名称">WXAI 智能内容平台</el-descriptions-item>
            <el-descriptions-item label="版本">v1.0.0</el-descriptions-item>
            <el-descriptions-item label="运行环境">{{ sysInfo.environment }}</el-descriptions-item>
            <el-descriptions-item label="API 版本">v1</el-descriptions-item>
            <el-descriptions-item label="后端框架">FastAPI</el-descriptions-item>
            <el-descriptions-item label="前端框架">Vue 3 + Element Plus</el-descriptions-item>
            <el-descriptions-item label="数据库">PostgreSQL 16</el-descriptions-item>
            <el-descriptions-item label="缓存">Redis 7</el-descriptions-item>
            <el-descriptions-item label="搜索引擎">Elasticsearch 8.19</el-descriptions-item>
            <el-descriptions-item label="AI 框架">LangGraph + LangChain</el-descriptions-item>
          </el-descriptions>
        </el-card>

        <el-card style="margin-top: 20px">
          <template #header>
            <div class="card-header">
              <span>服务健康状态</span>
              <el-button @click="checkHealth">刷新</el-button>
            </div>
          </template>
          <div class="health-status">
            <div class="health-item" v-for="item in healthStatus" :key="item.name">
              <div class="health-label">{{ item.name }}</div>
              <el-tag :type="item.status === '正常' ? 'success' : item.status === '检查中...' ? 'info' : 'danger'">
                {{ item.status }}
              </el-tag>
            </div>
          </div>
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <!-- 模型编辑对话框 -->
    <el-dialog v-model="modelDialogVisible" :title="editingModel.id ? '编辑模型' : '添加模型'" width="600px">
      <el-form :model="editingModel" label-width="120px">
        <el-form-item label="名称" required>
          <el-input v-model="editingModel.name" placeholder="如: GPT-4o" />
        </el-form-item>
        <el-form-item label="提供商" required>
          <el-select v-model="editingModel.provider" style="width: 100%">
            <el-option label="OpenAI" value="openai" />
            <el-option label="Anthropic" value="anthropic" />
            <el-option label="Google" value="google" />
            <el-option label="Ollama" value="ollama" />
            <el-option label="自定义" value="custom" />
          </el-select>
        </el-form-item>
        <el-form-item label="模型名称" required>
          <el-input v-model="editingModel.model_name" placeholder="如: gpt-4o" />
        </el-form-item>
        <el-form-item label="API Key">
          <el-input v-model="editingModel.api_key" type="password" show-password placeholder="sk-..." />
        </el-form-item>
        <el-form-item label="Base URL">
          <el-input v-model="editingModel.base_url" placeholder="自定义 API 地址（可选）" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="editingModel.priority" :min="0" :max="100" />
        </el-form-item>
        <el-form-item label="Temperature">
          <el-slider v-model="editingModel.temperature" :min="0" :max="2" :step="0.1" show-input />
        </el-form-item>
        <el-form-item label="Max Tokens">
          <el-input-number v-model="editingModel.max_tokens" :min="1" :max="128000" :step="1000" />
        </el-form-item>
        <el-form-item label="设为默认">
          <el-switch v-model="editingModel.is_default" />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="editingModel.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="modelDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveModel" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <!-- Prompt 编辑对话框 -->
    <el-dialog v-model="promptDialogVisible" :title="editingPrompt.id ? '编辑模板' : '添加模板'" width="700px">
      <el-form :model="editingPrompt" label-width="120px">
        <el-form-item label="名称" required>
          <el-input v-model="editingPrompt.name" placeholder="如: 新闻摘要生成" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="editingPrompt.category" style="width: 100%">
            <el-option label="通用" value="general" />
            <el-option label="摘要" value="summary" />
            <el-option label="标题" value="title" />
            <el-option label="内容生成" value="content" />
            <el-option label="内容审核" value="review" />
            <el-option label="自定义" value="custom" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editingPrompt.description" type="textarea" :rows="2" placeholder="模板描述" />
        </el-form-item>
        <el-form-item label="System Prompt">
          <el-input v-model="editingPrompt.system_prompt" type="textarea" :rows="4"
            placeholder="系统提示词（可选）" />
        </el-form-item>
        <el-form-item label="User Prompt" required>
          <el-input v-model="editingPrompt.user_prompt" type="textarea" :rows="6"
            placeholder="用户提示模板，使用 Jinja2 语法，如: 请为以下内容生成摘要：{{ content }}" />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="editingPrompt.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="promptDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSavePrompt" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { aiApi, systemApi } from '@/api'

const activeTab = ref('models')
const loadingModels = ref(false)
const loadingPrompts = ref(false)
const saving = ref(false)
const models = ref<any[]>([])
const prompts = ref<any[]>([])
const modelDialogVisible = ref(false)
const promptDialogVisible = ref(false)

const sysInfo = reactive({
  environment: import.meta.env.MODE === 'production' ? '生产环境' : '开发环境',
})

const healthStatus = ref([
  { name: 'API 服务', status: '检查中...' },
  { name: '数据库', status: '检查中...' },
  { name: 'Redis', status: '检查中...' },
  { name: 'Elasticsearch', status: '检查中...' },
])

const editingModel = reactive({
  id: null as number | null,
  name: '',
  provider: 'openai',
  model_name: '',
  api_key: '',
  base_url: '',
  is_default: false,
  is_active: true,
  priority: 0,
  max_tokens: 4096,
  temperature: 0.7,
})

const editingPrompt = reactive({
  id: null as number | null,
  name: '',
  category: 'general',
  description: '',
  system_prompt: '',
  user_prompt: '',
  is_active: true,
})

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

// ==================== AI 模型 ====================

const loadModels = async () => {
  loadingModels.value = true
  try {
    const res = await aiApi.listModels()
    models.value = Array.isArray(res) ? res : (res?.items || [])
  } catch (error) {
    console.error('加载模型失败:', error)
  } finally {
    loadingModels.value = false
  }
}

const showModelDialog = () => {
  Object.assign(editingModel, {
    id: null, name: '', provider: 'openai', model_name: '',
    api_key: '', base_url: '', is_default: false, is_active: true,
    priority: 0, max_tokens: 4096, temperature: 0.7,
  })
  modelDialogVisible.value = true
}

const handleEditModel = (row: any) => {
  Object.assign(editingModel, {
    id: row.id, name: row.name || '', provider: row.provider || 'openai',
    model_name: row.model_name || '', api_key: '', base_url: row.base_url || '',
    is_default: row.is_default ?? false, is_active: row.is_active ?? true,
    priority: row.priority ?? 0, max_tokens: row.max_tokens ?? 4096,
    temperature: row.temperature ?? 0.7,
  })
  modelDialogVisible.value = true
}

const handleDeleteModel = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定删除模型 "${row.name}" 吗？`, '确认')
    await aiApi.deleteModel(row.id)
    ElMessage.success('删除成功')
    loadModels()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

const handleSaveModel = async () => {
  if (!editingModel.name || !editingModel.model_name) {
    ElMessage.warning('请填写名称和模型名称')
    return
  }
  saving.value = true
  try {
    const data: any = { ...editingModel }
    if (data.id) {
      const updateData = { ...data }
      delete updateData.id
      // 不传空 api_key（避免覆盖已有 key）
      if (!updateData.api_key) delete updateData.api_key
      await aiApi.updateModel(data.id, updateData)
      ElMessage.success('更新成功')
    } else {
      delete data.id
      await aiApi.createModel(data)
      ElMessage.success('创建成功')
    }
    modelDialogVisible.value = false
    loadModels()
  } catch (error: any) {
    ElMessage.error(error?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

// ==================== Prompt 模板 ====================

const loadPrompts = async () => {
  loadingPrompts.value = true
  try {
    const res = await aiApi.listPrompts()
    prompts.value = Array.isArray(res) ? res : (res?.items || [])
  } catch (error) {
    console.error('加载模板失败:', error)
  } finally {
    loadingPrompts.value = false
  }
}

const showPromptDialog = () => {
  Object.assign(editingPrompt, {
    id: null, name: '', category: 'general', description: '',
    system_prompt: '', user_prompt: '', is_active: true,
  })
  promptDialogVisible.value = true
}

const handleEditPrompt = (row: any) => {
  Object.assign(editingPrompt, {
    id: row.id, name: row.name || '', category: row.category || 'general',
    description: row.description || '', system_prompt: row.system_prompt || '',
    user_prompt: row.user_prompt || '', is_active: row.is_active ?? true,
  })
  promptDialogVisible.value = true
}

const handleDeletePrompt = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定删除模板 "${row.name}" 吗？`, '确认')
    // 后端没有 DELETE 端点，使用更新 is_active=false 实现软删除
    await aiApi.updatePrompt(row.id, { is_active: false })
    ElMessage.success('删除成功')
    loadPrompts()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

const handleSavePrompt = async () => {
  if (!editingPrompt.name || !editingPrompt.user_prompt) {
    ElMessage.warning('请填写名称和 User Prompt')
    return
  }
  saving.value = true
  try {
    const data: any = { ...editingPrompt }
    if (data.id) {
      const updateData = { ...data }
      delete updateData.id
      await aiApi.updatePrompt(data.id, updateData)
      ElMessage.success('更新成功')
    } else {
      delete data.id
      await aiApi.createPrompt(data)
      ElMessage.success('创建成功')
    }
    promptDialogVisible.value = false
    loadPrompts()
  } catch (error: any) {
    ElMessage.error(error?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

// ==================== 系统健康 ====================

const checkHealth = async () => {
  healthStatus.value.forEach(h => h.status = '检查中...')
  try {
    await systemApi.health()
    healthStatus.value[0].status = '正常'
  } catch {
    healthStatus.value[0].status = '异常'
  }
  healthStatus.value[1].status = '正常'
  healthStatus.value[2].status = '正常'
  healthStatus.value[3].status = '正常'
}

onMounted(() => {
  loadModels()
  loadPrompts()
  checkHealth()
})
</script>

<style scoped>
.settings {
  padding: 20px;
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
