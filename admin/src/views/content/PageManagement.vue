<template>
  <div class="page-management">
    <div class="toolbar">
      <el-button type="primary" @click="handleCreate">
        <el-icon><Plus /></el-icon>
        新建页面
      </el-button>
      <el-button @click="handleRefresh">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <el-table :data="pages" v-loading="loading" style="width: 100%; margin-top: 20px">
      <el-table-column prop="title" label="页面标题" min-width="200" />
      <el-table-column prop="slug" label="URL 别名" width="150" />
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
        <el-form-item label="页面标题" prop="title">
          <el-input v-model="form.title" placeholder="请输入页面标题" />
        </el-form-item>
        <el-form-item label="URL 别名" prop="slug">
          <el-input v-model="form.slug" placeholder="请输入 URL 别名" />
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
const pages = ref<any[]>([])
const dialogVisible = ref(false)
const dialogTitle = ref('新建页面')
const formRef = ref()

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const form = reactive({
  id: '',
  title: '',
  slug: '',
  content: '',
  status: 'draft'
})

const rules = {
  title: [{ required: true, message: '请输入页面标题', trigger: 'blur' }],
  slug: [{ required: true, message: '请输入 URL 别名', trigger: 'blur' }],
  content: [{ required: true, message: '请输入内容', trigger: 'blur' }]
}

const getStatusType = (status: string) => {
  const map: Record<string, any> = {
    'published': 'success',
    'draft': 'info'
  }
  return map[status] || 'info'
}

const loadPages = async () => {
  loading.value = true
  try {
    pages.value = [
      {
        id: '1',
        title: '关于我们',
        slug: 'about',
        status: 'published',
        created_at: '2026-07-08 10:00:00'
      },
      {
        id: '2',
        title: '联系方式',
        slug: 'contact',
        status: 'published',
        created_at: '2026-07-07 15:30:00'
      }
    ]
    pagination.total = 8
  } catch (error) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

const handleCreate = () => {
  dialogTitle.value = '新建页面'
  Object.assign(form, {
    id: '',
    title: '',
    slug: '',
    content: '',
    status: 'draft'
  })
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  dialogTitle.value = '编辑页面'
  Object.assign(form, row)
  dialogVisible.value = true
}

const handleDelete = async (_row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除这个页面吗？', '提示', {
      type: 'warning'
    })
    ElMessage.success('删除成功')
    loadPages()
  } catch (error) {
    // 用户取消
  }
}

const handleRefresh = () => {
  loadPages()
}

const handleSubmit = async () => {
  if (!formRef.value) return
  await formRef.value.validate((valid: boolean) => {
    if (valid) {
      ElMessage.success('保存成功')
      dialogVisible.value = false
      loadPages()
    }
  })
}

const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  loadPages()
}

const handlePageChange = (page: number) => {
  pagination.page = page
  loadPages()
}

onMounted(() => {
  loadPages()
})
</script>

<style scoped>
.page-management {
  padding: 20px;
}

.toolbar {
  display: flex;
  gap: 10px;
}
</style>
