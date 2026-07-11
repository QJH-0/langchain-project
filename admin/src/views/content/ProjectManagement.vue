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
      <el-table-column prop="title" label="项目名称" min-width="200" show-overflow-tooltip />
      <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="tech_stack" label="技术栈" width="200">
        <template #default="{ row }">
          <el-tag v-for="tech in (row.tech_stack || []).slice(0, 3)" :key="tech" size="small" style="margin-right: 4px">
            {{ tech }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="featured" label="精选" width="80">
        <template #default="{ row }">
          <el-tag :type="row.featured ? 'success' : 'info'" size="small">
            {{ row.featured ? '是' : '否' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)">{{ getStatusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="stars" label="Stars" width="80" />
      <el-table-column prop="created_at" label="创建时间" width="180">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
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
        <el-form-item label="Slug" prop="slug">
          <el-input v-model="form.slug" placeholder="URL 标识（留空自动生成）" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>
        <el-form-item label="技术栈" prop="tech_stack">
          <el-select v-model="form.tech_stack" multiple filterable allow-create default-first-option
            placeholder="请输入技术栈（回车确认）" style="width: 100%">
            <el-option label="Vue" value="Vue" />
            <el-option label="React" value="React" />
            <el-option label="Python" value="Python" />
            <el-option label="FastAPI" value="FastAPI" />
            <el-option label="PostgreSQL" value="PostgreSQL" />
            <el-option label="Redis" value="Redis" />
            <el-option label="TypeScript" value="TypeScript" />
            <el-option label="Vite" value="Vite" />
          </el-select>
        </el-form-item>
        <el-form-item label="GitHub URL" prop="github_url">
          <el-input v-model="form.github_url" placeholder="请输入 GitHub URL" />
        </el-form-item>
        <el-form-item label="Demo URL" prop="demo_url">
          <el-input v-model="form.demo_url" placeholder="请输入 Demo URL" />
        </el-form-item>
        <el-form-item label="封面 URL" prop="cover_url">
          <el-input v-model="form.cover_url" placeholder="请输入封面图片 URL" />
        </el-form-item>
        <el-form-item label="Stars" prop="stars">
          <el-input-number v-model="form.stars" :min="0" />
        </el-form-item>
        <el-form-item label="精选" prop="featured">
          <el-switch v-model="form.featured" />
        </el-form-item>
        <el-form-item label="状态" prop="status">
          <el-radio-group v-model="form.status">
            <el-radio label="draft">草稿</el-radio>
            <el-radio label="published">已发布</el-radio>
            <el-radio label="archived">已归档</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'
import { projectApi } from '@/api'

const loading = ref(false)
const submitting = ref(false)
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
  id: null as number | null,
  title: '',
  slug: '',
  description: '',
  tech_stack: [] as string[],
  github_url: '',
  demo_url: '',
  cover_url: '',
  stars: 0,
  featured: false,
  status: 'draft'
})

const rules = {
  title: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  description: [{ required: true, message: '请输入描述', trigger: 'blur' }]
}

const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    published: 'success',
    draft: 'info',
    archived: 'warning'
  }
  return map[status] || 'info'
}

const getStatusLabel = (status: string) => {
  const map: Record<string, string> = {
    published: '已发布',
    draft: '草稿',
    archived: '已归档'
  }
  return map[status] || status
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

const slugify = (text: string) => {
  return text
    .toLowerCase()
    .replace(/[^\w\s-]/g, '')
    .replace(/[\s_]+/g, '-')
    .trim() || `project-${Date.now()}`
}

const loadProjects = async () => {
  loading.value = true
  try {
    const res = await projectApi.list({
      page: pagination.page,
      page_size: pagination.pageSize,
      status: 'all',
    })
    projects.value = res?.items || []
    pagination.total = res?.total || 0
  } catch (error) {
    console.error('加载项目失败:', error)
  } finally {
    loading.value = false
  }
}

const handleCreate = () => {
  dialogTitle.value = '新建项目'
  Object.assign(form, {
    id: null,
    title: '',
    slug: '',
    description: '',
    tech_stack: [],
    github_url: '',
    demo_url: '',
    cover_url: '',
    stars: 0,
    featured: false,
    status: 'draft'
  })
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  dialogTitle.value = '编辑项目'
  Object.assign(form, {
    id: row.id,
    title: row.title || '',
    slug: row.slug || '',
    description: row.description || '',
    tech_stack: row.tech_stack || [],
    github_url: row.github_url || '',
    demo_url: row.demo_url || '',
    cover_url: row.cover_url || '',
    stars: row.stars || 0,
    featured: row.featured || false,
    status: row.status || 'draft'
  })
  dialogVisible.value = true
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除项目 "${row.title}" 吗？`, '提示', { type: 'warning' })
    await projectApi.delete(row.id)
    ElMessage.success('删除成功')
    loadProjects()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

const handleRefresh = () => {
  loadProjects()
}

const handleSubmit = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submitting.value = true
    try {
      const slug = form.slug || slugify(form.title)
      const data = {
        title: form.title,
        slug,
        description: form.description,
        tech_stack: form.tech_stack,
        github_url: form.github_url || undefined,
        demo_url: form.demo_url || undefined,
        cover_url: form.cover_url || undefined,
        stars: form.stars,
        featured: form.featured,
        status: form.status,
        visible: true,
      }
      if (form.id) {
        await projectApi.update(form.id, data)
        ElMessage.success('更新成功')
      } else {
        await projectApi.create(data)
        ElMessage.success('创建成功')
      }
      dialogVisible.value = false
      loadProjects()
    } catch (error: any) {
      ElMessage.error(error?.message || '保存失败')
    } finally {
      submitting.value = false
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
