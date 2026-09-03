import { defineConfig } from '@vben/vite-config';

import { univerPlugin } from '@univerjs/vite-plugin';
import ElementPlus from 'unplugin-element-plus/vite';
import { createLogger } from 'vite';

/** 过滤 @univerjs/icons 等第三方包缺失 sourcemap 的无害 WARN，避免启动刷屏 */
const viteLogger = createLogger();
const viteLoggerWarn = viteLogger.warn.bind(viteLogger);
viteLogger.warn = (msg, options) => {
  if (
    typeof msg === 'string' &&
    msg.includes('Sourcemap for') &&
    (msg.includes('@univerjs/icons') || msg.includes('@univerjs+icons'))
  ) {
    return;
  }
  viteLoggerWarn(msg, options);
};

/** Univer 包不走 Vite 预构建，避免 TS interface 被当成 runtime export */
const UNIVER_OPTIMIZE_DEPS_EXCLUDE = [
  '@univerjs-pro/engine-pivot',
  '@univerjs-pro/sheets-pivot',
  '@univerjs-pro/sheets-pivot-ui',
  '@univerjs/core',
  '@univerjs/data-validation',
  '@univerjs/design',
  '@univerjs/docs',
  '@univerjs/docs-drawing',
  '@univerjs/docs-drawing-ui',
  '@univerjs/docs-ui',
  '@univerjs/drawing',
  '@univerjs/drawing-ui',
  '@univerjs/engine-formula',
  '@univerjs/engine-render',
  '@univerjs/facade',
  '@univerjs/find-replace',
  '@univerjs/protocol',
  '@univerjs/sheets',
  '@univerjs/sheets-conditional-formatting',
  '@univerjs/sheets-conditional-formatting-ui',
  '@univerjs/sheets-crosshair-highlight',
  '@univerjs/sheets-data-validation',
  '@univerjs/sheets-data-validation-ui',
  '@univerjs/sheets-drawing',
  '@univerjs/sheets-drawing-ui',
  '@univerjs/sheets-filter',
  '@univerjs/sheets-filter-ui',
  '@univerjs/sheets-find-replace',
  '@univerjs/sheets-formula',
  '@univerjs/sheets-formula-ui',
  '@univerjs/sheets-hyper-link',
  '@univerjs/sheets-hyper-link-ui',
  '@univerjs/sheets-numfmt',
  '@univerjs/sheets-numfmt-ui',
  '@univerjs/sheets-sort',
  '@univerjs/sheets-sort-ui',
  '@univerjs/sheets-thread-comment',
  '@univerjs/sheets-thread-comment-ui',
  '@univerjs/sheets-ui',
  '@univerjs/sheets-zen-editor',
  '@univerjs/thread-comment',
  '@univerjs/thread-comment-ui',
  '@univerjs/ui',
  '@univerjs/uniscript',
  '@univerjs/watermark',
];

export default defineConfig(async () => {
  return {
    application: {},
    vite: {
      customLogger: viteLogger,
      resolve: {
        dedupe: [
          '@univerjs/core',
          '@univerjs/design',
          '@univerjs/engine-render',
          '@univerjs/sheets',
          '@univerjs/sheets-ui',
          '@univerjs/ui',
          'react',
          'react-dom',
          'rxjs',
          '@tiptap/core',
          '@tiptap/pm',
          'prosemirror-model',
          'prosemirror-state',
          'prosemirror-view',
          'prosemirror-transform',
          'prosemirror-keymap',
          'prosemirror-commands',
          'prosemirror-schema-list',
          'prosemirror-inputrules',
          'prosemirror-dropcursor',
          'prosemirror-gapcursor',
          'prosemirror-history',
          'prosemirror-tables',
        ],
      },
      optimizeDeps: {
        exclude: UNIVER_OPTIMIZE_DEPS_EXCLUDE,
        // Univer UI 基于 React（@univerjs/design + @wendellhu/redi），需预构建 CJS→ESM
        include: [
          'rxjs',
          'react',
          'react-dom',
          'react/jsx-runtime',
          'react-dom/client',
          '@wendellhu/redi',
          '@wendellhu/redi/react-bindings',
          '@univerjs/icons',
        ],
      },
      plugins: [
        univerPlugin({
          css: false,
        }),
        ElementPlus({
          format: 'esm',
        }),
      ],
      server: {
        proxy: {
          '/basic-api': {
            changeOrigin: true,
            rewrite: (path) => path.replace(/^\/basic-api/, ''),
            // mock代理目标地址
            target: 'http://localhost:8000',
            ws: true,
          },
          '/ws': {
            changeOrigin: true,
            target: 'ws://localhost:8000',
            ws: true,
          },
        },
      },
    },
  };
});
