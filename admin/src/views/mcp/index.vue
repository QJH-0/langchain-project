<template>
  <div class="mcp">
    <!-- Server 列表 -->
    <el-card>
      <template #header>
        <div class="card-header">
          <span>MCP 服务管理</span>
          <div>
            <el-button type="primary" @click="showImportDialog">
              <el-icon><Upload /></el-icon>
              导入 JSON 配置
            </el-button>
            <el-button @click="showAddDialog">
              <el-icon><Plus /></el-icon>
              添加 Server
            </el-button>
            <el-button @click="loadServers">刷新</el-button>
          </div>
        </div>
      </template>

      <el-table :data="servers" v-loading="loading" style="width: 100%">
        <el-table-column prop="name" label="名称" width="150" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="transport_type" label="传输方式" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ row.transport_type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_enabled" label="启用" width="80">
          <template #default="{ row }">
            <el-switch :model-value="row.is_enabled" @change="(val) => toggleServer(row, val)" />
          </template>
        </el-table-column>
        <el-table-column prop="total_tools" label="工具数" width="80" />
        <el-table-column prop="updated_at" label="更新时间" width="180">
          <template #default="{ row }">{{ formatDate(row.updated_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="handleConnect(row)" v-if="row.status !== 'active'">连接</el-button>
            <el-button type="warning" link size="small" @click="handleDisconnect(row)" v-else>断开</el-button>
            <el-button type="info" link size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button type="success" link size="small" @click="handleDiscover(row)">发现工具</el-button>
            <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 调用日志 -->
    <el-card style="margin-top: 20px">
      <template #header>
        <div class="card-header">
          <span>调用日志</span>
          <el-button @click="loadLogs">刷新</el-button>
        </div>
      </template>
      <el-table :data="logs" style="width: 100%" max-height="400">
        <el-table-column prop="tool_name" label="工具" width="150" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="latency_ms" label="耗时(ms)" width="100" />
        <el-table-column prop="created_at" label="时间" width="180">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column prop="error_message" label="错误信息" min-width="200" show-overflow-tooltip />
      </el-table>
    </el-card>

    <!-- 添加/编辑 Server 对话框 -->
    <el-dialog v-model="addDialogVisible" :title="editingId ? '编辑 Server' : '添加 Server'" width="600px">
      <el-form :model="serverForm" label-width="100px">
        <el-form-item label="名称" required>
          <el-input v-model="serverForm.name" placeholder="如: weather-server" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="serverForm.description" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="传输方式" required>
          <el-select v-model="serverForm.transport_type" style="width: 100%">
            <el-option label="StdIO" value="stdio" />
            <el-option label="HTTP" value="http" />
            <el-option label="SSE" value="sse" />
          </el-select>
        </el-form-item>
        <el-form-item label="命令" v-if="serverForm.transport_type === 'stdio'">
          <el-input v-model="serverForm.command" placeholder="如: python -m weather_server" />
        </el-form-item>
        <el-form-item label="URL" v-if="serverForm.transport_type !== 'stdio'">
          <el-input v-model="serverForm.url" placeholder="如: http://localhost:8080/sse" />
        </el-form-item>
        <el-form-item label="环境变量">
          <el-input v-model="envVarsText" type="textarea" :rows="3" placeholder='JSON 格式, 如: {"API_KEY": "xxx"}' />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>

    <!-- JSON 导入对话框 -->
    <el-dialog v-model="importDialogVisible" title="导入 MCP Server JSON 配置" width="700px">
      <el-alert type="info" :closable="false" style="margin-bottom: 16px">
        兼容 Claude Desktop / Cursor 的 mcpServers 配置格式。可直接粘贴 JSON 或上传文件。
      </el-alert>
      <el-tabs v-model="importTab">
        <el-tab-pane label="粘贴 JSON" name="text">
          <el-input
            v-model="importJsonText"
            type="textarea"
            :rows="15"
            placeholder='{
  "mcpServers": {
    "weather": {
      "command": "python",
      "args": ["-m", "weather_server"],
      "env": { "API_KEY": "xxx" }
    },
    "remote": {
      "url": "http://localhost:8080/sse",
      "transport": "sse"
    }
  }
}'
          />
        </el-tab-pane>
        <el-tab-pane label="上传文件" name="file">
          <el-upload
            drag
            accept=".json"
            :auto-upload="false"
            :on-change="handleFileChange"
            :limit="1"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">拖拽 JSON 文件到此处或<em>点击上传</em></div>
          </el-upload>
        </el-tab-pane>
      </el-tabs>
      <template #footer>
        <el-button @click="importDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleImport" :loading="importing">导入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Upload, Plus, UploadFilled } from '@element-plus/icons-vue'
import { mcpApi } from '@/api'

const loading = ref(false)
const servers = ref<any[]>([])
const logs = ref<any[]>([])
const addDialogVisible = ref(false)
const editingId = ref<number | null>(null)
const importDialogVisible = ref(false)
const importTab = ref('text')
const importJsonText = ref('')
const importFile = ref<File | null>(null)
const importing = ref(false)
const envVarsText = ref('{}')

const serverForm = reactive({
  name: '',
  description: '',
  transport_type: 'stdio',
  command: '',
  url: '',
  env_vars: {} as any,
})

const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    active: 'success',
    inactive: 'info',
    error: 'danger',
    connecting: 'warning',
  }
  return map[status] || 'info'
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

const loadServers = async () => {
  loading.value = true
  try {
    const res = await mcpApi.listServers()
    servers.value = res?.servers || []
  } catch (error) {
    console.error('加载 Servers 失败:', error)
  } finally {
    loading.value = false
  }
}

const loadLogs = async () => {
  try {
    const res = await mcpApi.listLogs({ limit: 20 })
    logs.value = res?.logs || []
  } catch (error) {
    console.error('加载日志失败:', error)
  }
}

const toggleServer = async (row: any, enabled: boolean) => {
  try {
    if (enabled) {
      await mcpApi.enableServer(row.id)
      ElMessage.success('已启用')
    } else {
      await mcpApi.disableServer(row.id)
      ElMessage.success('已禁用')
    }
    loadServers()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleConnect = async (row: any) => {
  try {
    await mcpApi.connectServer(row.id)
    ElMessage.success('连接成功')
    loadServers()
  } catch (error) {
    ElMessage.error('连接失败')
  }
}

const handleDisconnect = async (row: any) => {
  try {
    await mcpApi.disconnectServer(row.id)
    ElMessage.success('已断开')
    loadServers()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleEdit = (row: any) => {
  editingId.value = row.id
  serverForm.name = row.name
  serverForm.description = row.description || ''
  serverForm.transport_type = row.transport_type
  serverForm.command = row.command || ''
  serverForm.url = row.url || ''
  envVarsText.value = JSON.stringify(row.env_vars || {}, null, 2)
  addDialogVisible.value = true
}

const showAddDialog = () => {
  editingId.value = null
  serverForm.name = ''
  serverForm.description = ''
  serverForm.transport_type = 'stdio'
  serverForm.command = ''
  serverForm.url = ''
  envVarsText.value = '{}'
  addDialogVisible.value = true
}

const handleSave = async () => {
  try {
    const envVars = JSON.parse(envVarsText.value || '{}')
    const data: any = {
      name: serverForm.name,
      description: serverForm.description,
      transport_type: serverForm.transport_type,
      env_vars: envVars,
    }
    if (serverForm.transport_type === 'stdio') {
      data.command = serverForm.command
    } else {
      data.url = serverForm.url
    }

    if (editingId.value) {
      await mcpApi.updateServer(editingId.value, data)
      ElMessage.success('更新成功')
    } else {
      await mcpApi.createServer(data)
      ElMessage.success('添加成功')
    }
    addDialogVisible.value = false
    loadServers()
  } catch (error: any) {
    ElMessage.error(error?.message || '保存失败')
  }
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定删除 Server "${row.name}" 吗？`, '确认')
    await mcpApi.deleteServer(row.id)
    ElMessage.success('删除成功')
    loadServers()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

const handleDiscover = async (row: any) => {
  try {
    const res = await mcpApi.discoverTools(row.id)
    ElMessage.success(`发现 ${res?.total || 0} 个工具`)
    loadServers()
  } catch (error) {
    ElMessage.error('发现工具失败')
  }
}

const showImportDialog = () => {
  importDialogVisible.value = true
  importJsonText.value = ''
  importFile.value = null
  importTab.value = 'text'
}

const handleFileChange = (file: any) => {
  importFile.value = file.raw
}

const handleImport = async () => {
  importing.value = true
  try {
    if (importTab.value === 'text') {
      const config = JSON.parse(importJsonText.value)
      if (!config.mcpServers) {
        ElMessage.error('JSON 配置必须包含 mcpServers 字段')
        return
      }
      const res = await mcpApi.importServers(config)
      ElMessage.success(`导入完成: 成功 ${res.success} 个, 失败 ${res.failed} 个`)
    } else {
      if (!importFile.value) {
        ElMessage.error('请选择文件')
        return
      }
      const res = await mcpApi.importServersFile(importFile.value)
      ElMessage.success(`导入完成: 成功 ${res.success} 个, 失败 ${res.failed} 个`)
    }
    importDialogVisible.value = false
    loadServers()
  } catch (error: any) {
    if (error instanceof SyntaxError) {
      ElMessage.error('JSON 格式错误')
    } else {
      ElMessage.error(error?.message || '导入失败')
    }
  } finally {
    importing.value = false
  }
}

onMounted(() => {
  loadServers()
  loadLogs()
})
</script>

<style scoped>
.mcp {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
