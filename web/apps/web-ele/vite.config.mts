import { defineConfig } from '@vben/vite-config';

import { createReadStream, existsSync, statSync } from 'node:fs';
import type { IncomingMessage, ServerResponse } from 'node:http';
import { createRequire } from 'node:module';
import { dirname, extname, join, relative, resolve, sep } from 'node:path';
import { univerPlugin } from '@univerjs/vite-plugin';
import ElementPlus from 'unplugin-element-plus/vite';
import { createLogger, type Connect, type Plugin } from 'vite';

/**
 * Vite 会把带 Accept: text/html 的 .html（含 iframe）交给 SPA / transformIndexHtml。
 * public/mark-plugins 必须按真实静态文件输出，否则 Excalidraw 弹层会进 Vue 404。
 */
function markPluginsStaticPlugin(): Plugin {
  const urlPrefix = '/mark-plugins/';
  const mime: Record<string, string> = {
    '.css': 'text/css; charset=utf-8',
    '.excalidrawlib': 'application/json; charset=utf-8',
    '.html': 'text/html; charset=utf-8',
    '.js': 'text/javascript; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.png': 'image/png',
    '.svg': 'image/svg+xml',
    '.woff2': 'font/woff2',
  };

  function createHandler(publicDir: string): Connect.NextHandleFunction {
    const pluginsRoot = resolve(join(publicDir, 'mark-plugins'));
    return (req: IncomingMessage, res: ServerResponse, next) => {
      const method = req.method ?? 'GET';
      if (method !== 'GET' && method !== 'HEAD') {
        next();
        return;
      }
      const rawPath = (req.url ?? '').split('?')[0];
      if (!rawPath.startsWith(urlPrefix)) {
        next();
        return;
      }

      let rel: string;
      try {
        rel = decodeURIComponent(rawPath.slice(urlPrefix.length));
      } catch {
        next();
        return;
      }
      if (!rel || rel.includes('\0')) {
        next();
        return;
      }

      const filePath = resolve(join(pluginsRoot, rel));
      const relToRoot = relative(pluginsRoot, filePath);
      if (!relToRoot || relToRoot.startsWith('..') || relToRoot.startsWith(sep)) {
        next();
        return;
      }
      if (!existsSync(filePath) || !statSync(filePath).isFile()) {
        next();
        return;
      }

      const stat = statSync(filePath);
      res.setHeader(
        'Content-Type',
        mime[extname(filePath).toLowerCase()] || 'application/octet-stream',
      );
      res.setHeader('Cache-Control', 'no-cache');
      res.setHeader('Content-Length', String(stat.size));
      if (method === 'HEAD') {
        res.end();
        return;
      }
      createReadStream(filePath).pipe(res);
    };
  }

  function install(server: {
    config: { publicDir: string };
    middlewares: Connect.Server;
  }) {
    const handler = createHandler(server.config.publicDir);
    // 必须插到 transformIndexHtml / SPA fallback 之前
    server.middlewares.stack.unshift({ route: '', handle: handler });
  }

  return {
    name: 'zq-mark-plugins-static',
    configurePreviewServer(server) {
      return () => install(server);
    },
    configureServer(server) {
      return () => install(server);
    },
  };
}

/** frappe-gantt 仅通过 exports.style 暴露 CSS，直接子路径会被 Vite 拦截 */
const require = createRequire(import.meta.url);
const frappeGanttCss = join(
  dirname(require.resolve('frappe-gantt')),
  'frappe-gantt.css',
);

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
        alias: {
          // 包 exports 未声明 ./dist/*.css，用绝对路径打通样式导入
          'frappe-gantt/dist/frappe-gantt.css': frappeGanttCss,
        },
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
        markPluginsStaticPlugin(),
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
