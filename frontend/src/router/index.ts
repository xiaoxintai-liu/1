import { createRouter, createWebHistory } from 'vue-router'
import LandingView from '../views/LandingView.vue'
import ViewerView from '../views/ViewerView.vue'
import HelpView from '../views/HelpView.vue'
import DesignView from '../views/DesignView.vue'
import LoginView from '../views/LoginView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'landing',
      component: LandingView
    },
    {
      path: '/viewer',
      name: 'viewer',
      component: ViewerView
    },
    {
      path: '/help',
      name: 'help',
      component: HelpView
    },
    {
      path: '/design',
      name: 'design',
      component: DesignView
    },
    {
      path: '/login',
      name: 'login',
      component: LoginView
    }
  ]
})

export default router
