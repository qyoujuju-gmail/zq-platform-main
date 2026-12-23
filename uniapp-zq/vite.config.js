import { defineConfig } from 'vite'
import uni from '@dcloudio/vite-plugin-uni'
import UnoCSS from 'unocss/vite'

export default defineConfig({
  plugins: [
    UnoCSS(),
    uni(),
  ],
  server: {
    proxy: {
      '/basic-api': {
        changeOrigin: true,
        // 新版平台运行在 80 口（主 nginx 负责 /basic-api → 后端），不再直连 8000
        target: 'http://127.0.0.1',
        ws: true,
      },
    },
  },
})
