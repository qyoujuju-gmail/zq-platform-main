<script setup>
import { useAppStore } from './stores/app'
import { useUserStore } from './stores/user'
import { getToken } from './utils/storage'

const appStore = useAppStore()
const userStore = useUserStore()

// 应用启动
function onLaunchHandler() {
  // 初始化主题和语言
  appStore.init()

  // 检查登录状态
  const token = getToken()
  if (token && !userStore.userInfo) {
    userStore.fetchUserInfo().catch(() => {
      // token 无效，静默处理
    })
  }
}

// 兼容 Options API 生命周期
onLaunchHandler()
</script>

<script>
export default {
  onLaunch() {
    // 主题初始化在 setup 中已处理
  },
  onShow() {},
  onHide() {},
}
</script>

<style lang="scss">
@import './styles/theme.scss';
@import './styles/common.scss';

/* 全局重置 */
page {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial,
    'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif;
  font-size: 28rpx;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
  height: 100%;
}

/* 隐藏滚动条 */
::-webkit-scrollbar {
  display: none;
  width: 0;
  height: 0;
}

/* uni-app 按钮重置 */
button {
  padding: 0;
  margin: 0;
  background-color: transparent;
  line-height: inherit;
}

button::after {
  border: none;
}
</style>
