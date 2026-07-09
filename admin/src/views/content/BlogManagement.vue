<template>
  <div class="blog-management">
    <div class="toolbar">
      <el-button type="primary" @click="handleCreate">
        <el-icon><Plus /></el-icon>
        新建博客
      </el-button>
      <el-button @click="handleRefresh">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <el-table :data="blogs" v-loading="loading" style="width: 100%; margin-top: 20px">
      <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
      <el-table-column prop="category_name" label="分类" width="120">
        <template #default="{ row }">{{ row.category_name || '-' }}</template>
      </el-table-column>
      <el-table-column prop="tags" label="标签" width="200">
        <template #default="{ row }">
          <el-tag v-for="tag in (row.tags || []).slice(0, 3)" :key="tag" size="small" style="margin-right: 4px">{{ tag }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)">{{ getStatusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="view_count" label="浏览量" width="80" />
      <el-table-column prop="created_at" label="创建时间" width="180">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="250" fixed="right">
        <template #default="{ row }">
          <el-button type="success" link size="small" v-if="row.status === 'draft'" @click="handlePublish(row)">发布</el-button>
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
        <el-form-item label="标题" prop="title">
          <el-input v-model="form.title" placeholder="请输入标题" />
        </el-form-item>
        <el-form-item label="Slug" prop="slug">
          <el-input v-model="form.slug" placeholder="URL 标识（留空自动生成）" />
        </el-form-item>
        <el-form-item label="分类" prop="category_id">
          <el-select v-model="form.category_id" placeholder="请选择分类" clearable style="width: 100%">
            <el-option v-for="cat in categories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="标签" prop="tags">
          <el-select v-model="form.tags" multiple filterable allow-create default-first-option
            placeholder="请输入标签（回车确认）" style="width: 100%">
            <el-option v-for="tag in allTags" :key="tag" :label="tag" :value="tag" />
          </el-select>
        </el-form-item>
        <el-form-item label="摘要" prop="summary">
          <el-input v-model="form.summary" type="textarea" :rows="3" placeholder="请输入摘要" />
        </el-form-item>
        <el-form-item label="封面 URL" prop="cover_url">
          <el-input v-model="form.cover_url" placeholder="请输入封面图片 URL" />
        </el-form-item>
        <el-form-item label="内容" prop="content">
          <el-input v-model="form.content" type="textarea" :rows="10" placeholder="请输入内容（支持 Markdown）" />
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
import { blogApi, categoryApi, tagApi } from '@/api'

const loading = ref(false)
const submitting = ref(false)
const blogs = ref<any[]>([])
const categories = ref<any[]>([])
const allTags = ref<string[]>([])
const dialogVisible = ref(false)
const dialogTitle = ref('新建博客')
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
  category_id: null as number | null,
  tags: [] as string[],
  summary: '',
  cover_url: '',
  content: '',
  status: 'draft'
})

const rules = {
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  content: [{ required: true, message: '请输入内容', trigger: 'blur' }]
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

const loadBlogs = async () => {
  loading.value = true
  try {
    const res = await blogApi.list({
      page: pagination.page,
      page_size: pagination.pageSize,
      status: undefined,
    })
    blogs.value = res?.items || []
    pagination.total = res?.total || 0
  } catch (error) {
    console.error('加载博客失败:', error)
  } finally {
    loading.value = false
  }
}

const loadCategories = async () => {
  try {
    const res = await categoryApi.list({ page: 1, page_size: 100 })
    categories.value = res?.items || []
  } catch (error) {
    console.error('加载分类失败:', error)
  }
}

const loadTags = async () => {
  try {
    const res = await tagApi.popular(50)
    allTags.value = (res?.items || res || []).map((t: any) => t.name || t)
  } catch (error) {
    console.error('加载标签失败:', error)
  }
}

const slugify = (text: string) => {
  return text
    .toLowerCase()
    .replace(/[^\w\s-]/g, '')
    .replace(/[\s_]+/g, '-')
    .trim() || `blog-${Date.now()}`
}

const handleCreate = () => {
  dialogTitle.value = '新建博客'
  Object.assign(form, {
    id: null,
    title: '',
    slug: '',
    category_id: null,
    tags: [],
    summary: '',
    cover_url: '',
    content: '',
    status: 'draft'
  })
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  dialogTitle.value = '编辑博客'
  Object.assign(form, {
    id: row.id,
    title: row.title || '',
    slug: row.slug || '',
    category_id: row.category_id || null,
    tags: row.tags || [],
    summary: row.summary || '',
    cover_url: row.cover_url || '',
    content: row.content || '',
    status: row.status || 'draft'
  })
  dialogVisible.value = true
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除博客 "${row.title}" 吗？`, '提示', { type: 'warning' })
    await blogApi.delete(row.id)
    ElMessage.success('删除成功')
    loadBlogs()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

const handlePublish = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定要发布博客 "${row.title}" 吗？`, '确认')
    await blogApi.updateStatus(row.id, 'published')
    ElMessage.success('发布成功')
    loadBlogs()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('发布失败')
  }
}

const handleRefresh = () => {
  loadBlogs()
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
        summary: form.summary || undefined,
        content: form.content,
        category_id: form.category_id || undefined,
        tags: form.tags,
        cover_url: form.cover_url || undefined,
        status: form.status,
        visible: true,
      }
      if (form.id) {
        await blogApi.update(form.id, data)
        ElMessage.success('更新成功')
      } else {
        await blogApi.create(data)
        ElMessage.success('创建成功')
      }
      dialogVisible.value = false
      loadBlogs()
    } catch (error: any) {
      ElMessage.error(error?.message || '保存失败')
    } finally {
      submitting.value = false
    }
  })
}

const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  loadBlogs()
}

const handlePageChange = (page: number) => {
  pagination.page = page
  loadBlogs()
}

onMounted(() => {
  loadBlogs()
  loadCategories()
  loadTags()
})
</script>

<style scoped>
.blog-management {
  padding: 20px;
}

.toolbar {
  display: flex;
  gap: 10px;
}
</style>
