import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/Home.vue')
  },
  {
    path: '/blogs',
    name: 'BlogList',
    component: () => import('@/views/blog/BlogList.vue')
  },
  {
    path: '/blogs/:slug',
    name: 'BlogDetail',
    component: () => import('@/views/blog/BlogDetail.vue')
  },
  {
    path: '/projects',
    name: 'ProjectList',
    component: () => import('@/views/project/ProjectList.vue')
  },
  {
    path: '/projects/:slug',
    name: 'ProjectDetail',
    component: () => import('@/views/project/ProjectDetail.vue')
  },
  {
    path: '/search',
    name: 'Search',
    component: () => import('@/views/Search.vue')
  },
  {
    path: '/about',
    name: 'About',
    component: () => import('@/views/About.vue')
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(_to, _from, savedPosition) {
    if (savedPosition) {
      return savedPosition
    } else {
      return { top: 0 }
    }
  }
})

export default router
