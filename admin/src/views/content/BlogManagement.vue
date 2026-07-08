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
      <el-table-column prop="title" label="标题" min-width="200" />
      <el-table-column prop="category_name" label="分类" width="120" />
      <el-table-column prop="author_name" label="作者" width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)">{{ row.status }}</el-tag>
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
        <el-form-item label="标题" prop="title">
          <el-input v-model="form.title" placeholder="请输入标题" />
        </el-form-item>
        <el-form-item label="分类" prop="category_id">
          <el-select v-model="form.category_id" placeholder="请选择分类" style="width: 100%">
            <el-option label="技术" value="1" />
            <el-option label="生活" value="2" />
            <el-option label="随笔" value="3" />
          </el-select>
        </el-form-item>
        <el-form-item label="标签" prop="tags">
          <el-select v-model="form.tags" multiple placeholder="请选择标签" style="width: 100%">
            <el-option label="Vue" value="vue" />
            <el-option label="React" value="react" />
            <el-option label="Python" value="python" />
            <el-option label="AI" value="ai" />
          </el-select>
        </el-form-item>
        <el-form-item label="摘要" prop="excerpt">
          <el-input v-model="form.excerpt" type="textarea" :rows="3" placeholder="请输入摘要" />
        </el-form-item>
        <el-form-item label="内容" prop="content">
          <el-input v-model="form.content" type="textarea" :rows="10" placeholder="请输入内容（支持 Markdown）" />
        </el-form-item>
        <el-form-item label="状态" prop="status">
          <el-radio-group v-model="form.status">
            <el-radio label="draft">草稿</el-radio>
            <el-radio label="published">已发布</el-radio>
          </el-radio-group>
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
const blogs = ref<any[]>([])
const dialogVisible = ref(false)
const dialogTitle = ref('新建博客')
const formRef = ref()

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const form = reactive({
  id: '',
  title: '',
  category_id: '',
  tags: [],
  excerpt: '',
  content: '',
  status: 'draft'
})

const rules = {
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  content: [{ required: true, message: '请输入内容', trigger: 'blur' }]
}

const getStatusType = (status: string) => {
  const map: Record<string, any> = {
    'published': 'success',
    'draft': 'info'
  }
  return map[status] || 'info'
}

const loadBlogs = async () => {
  loading.value = true
  try {
    // 模拟数据
    blogs.value = [
      {
        id: '1',
        title: 'Vue 3 组合式 API 最佳实践',
        category_name: '技术',
        author_name: 'Admin',
        status: 'published',
        created_at: '2026-07-08 10:00:00'
      },
      {
        id: '2',
        title: 'TypeScript 高级技巧',
        category_name: '技术',
        author_name: 'Admin',
        status: 'published',
        created_at: '2026-07-07 15:30:00'
      },
      {
        id: '3',
        title: 'AI 技术发展趋势',
        category_name: '随笔',
        author_name: 'Admin',
        status: 'draft',
        created_at: '2026-07-06 09:15:00'
      }
    ]
    pagination.total = 42
  } catch (error) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

const handleCreate = () => {
  dialogTitle.value = '新建博客'
  Object.assign(form, {
    id: '',
    title: '',
    category_id: '',
    tags: [],
    excerpt: '',
    content: '',
    status: 'draft'
  })
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  dialogTitle.value = '编辑博客'
  Object.assign(form, row)
  dialogVisible.value = true
}

const handleDelete = async (_row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除这篇博客吗？', '提示', {
      type: 'warning'
    })
    ElMessage.success('删除成功')
    loadBlogs()
  } catch (error) {
    // 用户取消
  }
}

const handleRefresh = () => {
  loadBlogs()
}

const handleSubmit = async () => {
  if (!formRef.value) return
  await formRef.value.validate((valid: boolean) => {
    if (valid) {
      ElMessage.success('保存成功')
      dialogVisible.value = false
      loadBlogs()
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
