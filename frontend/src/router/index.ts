import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'

/**
 * 路由元信息类型
 */
declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    icon?: string
    hidden?: boolean
    noCache?: boolean
    breadcrumb?: boolean
    activeMenu?: string
    roles?: string[]
    permissions?: string[]
    affix?: boolean
  }
}

// 公共路由
export const constantRoutes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/Home.vue'),
    meta: {
      title: '首页',
      icon: 'home',
      affix: true
    }
  },
  {
    path: '/blogs',
    name: 'BlogList',
    component: () => import('@/views/blog/BlogList.vue'),
    meta: {
      title: '博客列表',
      icon: 'document'
    }
  },
  {
    path: '/blogs/:slug',
    name: 'BlogDetail',
    component: () => import('@/views/blog/BlogDetail.vue'),
    meta: {
      title: '博客详情',
      hidden: true
    }
  },
  {
    path: '/projects',
    name: 'ProjectList',
    component: () => import('@/views/project/ProjectList.vue'),
    meta: {
      title: '项目列表',
      icon: 'folder'
    }
  },
  {
    path: '/projects/:slug',
    name: 'ProjectDetail',
    component: () => import('@/views/project/ProjectDetail.vue'),
    meta: {
      title: '项目详情',
      hidden: true
    }
  },
  {
    path: '/search',
    name: 'Search',
    component: () => import('@/views/Search.vue'),
    meta: {
      title: '搜索',
      icon: 'search'
    }
  },
  {
    path: '/about',
    name: 'About',
    component: () => import('@/views/About.vue'),
    meta: {
      title: '关于',
      icon: 'user'
    }
  },
  {
    path: '/401',
    name: 'Error401',
    component: () => import('@/views/error/401.vue'),
    meta: {
      title: '未授权',
      hidden: true
    }
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'Error404',
    component: () => import('@/views/error/404.vue'),
    meta: {
      title: '页面不存在',
      hidden: true
    }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes: constantRoutes,
  scrollBehavior(_to, _from, savedPosition) {
    if (savedPosition) {
      return savedPosition
    } else {
      return { top: 0 }
    }
  }
})

export default router
