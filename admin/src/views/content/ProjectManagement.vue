<template>
  <div class="project-management">
    <div class="toolbar">
      <el-button type="primary" @click="handleCreate">
        <el-icon><Plus /></el-icon>
        新建项目
      </el-button>
      <el-button @click="handleRefresh">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <el-table :data="projects" v-loading="loading" style="width: 100%; margin-top: 20px">
      <el-table-column prop="title" label="项目名称" min-width="200" />
      <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="tech_stack" label="技术栈" width="200">
        <template #default="{ row }">
          <el-tag v-for="tech in row.tech_stack" :key="tech" size="small" style="margin-right: 4px">
            {{ tech }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="is_featured" label="精选" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_featured ? 'success' : 'info'">
            {{ row.is_featured ? '是' : '否' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="180" />
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="handleEdit(row)">编辑</el-button>
          <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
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

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="800px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="项目名称" prop="title">
          <el-input v-model="form.title" placeholder="请输入项目名称" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>
        <el-form-item label="技术栈" prop="tech_stack">
          <el-select v-model="form.tech_stack" multiple placeholder="请选择技术栈" style="width: 100%">
            <el-option label="Vue" value="vue" />
            <el-option label="React" value="react" />
            <el-option label="Python" value="python" />
            <el-option label="FastAPI" value="fastapi" />
            <el-option label="PostgreSQL" value="postgresql" />
            <el-option label="Redis" value="redis" />
          </el-select>
        </el-form-item>
        <el-form-item label="GitHub URL" prop="github_url">
          <el-input v-model="form.github_url" placeholder="请输入 GitHub URL" />
        </el-form-item>
        <el-form-item label="Demo URL" prop="demo_url">
          <el-input v-model="form.demo_url" placeholder="请输入 Demo URL" />
        </el-form-item>
        <el-form-item label="精选" prop="is_featured">
          <el-switch v-model="form.is_featured" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'

const loading = ref(false)
const projects = ref<any[]>([])
const dialogVisible = ref(false)
const dialogTitle = ref('新建项目')
const formRef = ref()

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const form = reactive({
  id: '',
  title: '',
  description: '',
  tech_stack: [],
  github_url: '',
  demo_url: '',
  is_featured: false
})

const rules = {
  title: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  description: [{ required: true, message: '请输入描述', trigger: 'blur' }]
}

const loadProjects = async () => {
  loading.value = true
  try {
    projects.value = [
      {
        id: '1',
        title: 'WXAI 智能内容平台',
        description: '基于 LangGraph 的多代理新闻聚合系统',
        tech_stack: ['Python', 'FastAPI', 'Vue', 'PostgreSQL'],
        is_featured: true,
        created_at: '2026-07-08 10:00:00'
      },
      {
        id: '2',
        title: '个人博客系统',
        description: '基于 Vue 3 的个人博客系统',
        tech_stack: ['Vue', 'TypeScript', 'Vite'],
        is_featured: true,
        created_at: '2026-07-07 15:30:00'
      }
    ]
    pagination.total = 15
  } catch (error) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

const handleCreate = () => {
  dialogTitle.value = '新建项目'
  Object.assign(form, {
    id: '',
    title: '',
    description: '',
    tech_stack: [],
    github_url: '',
    demo_url: '',
    is_featured: false
  })
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  dialogTitle.value = '编辑项目'
  Object.assign(form, row)
  dialogVisible.value = true
}

const handleDelete = async (_row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除这个项目吗？', '提示', {
      type: 'warning'
    })
    ElMessage.success('删除成功')
    loadProjects()
  } catch (error) {
    // 用户取消
  }
}

const handleRefresh = () => {
  loadProjects()
}

const handleSubmit = async () => {
  if (!formRef.value) return
  await formRef.value.validate((valid: boolean) => {
    if (valid) {
      ElMessage.success('保存成功')
      dialogVisible.value = false
      loadProjects()
    }
  })
}

const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  loadProjects()
}

const handlePageChange = (page: number) => {
  pagination.page = page
  loadProjects()
}

onMounted(() => {
  loadProjects()
})
</script>

<style scoped>
.project-management {
  padding: 20px;
}

.toolbar {
  display: flex;
  gap: 10px;
}
</style>
