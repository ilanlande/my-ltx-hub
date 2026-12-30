/**
 * my-ltx-hub: Pages Functions 兼容的 Worker 入口。
 * 静态资源由 wrangler.jsonc 的 assets.directory 提供，/api/* 走这里。
 */
import * as api from './functions/api/[[path]].js';

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === '/api/diag') {
      return new Response(JSON.stringify({ ok: true, marker: 'worker-live-20261230', envKeys: Object.keys(env || {}) }), {
        headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
      });
    }
    if (url.pathname.startsWith('/api/')) {
      return api.onRequest({ request, env, ctx, params: {}, next: () => new Response('Not found', { status: 404 }) });
    }
    return env.ASSETS.fetch(request);
  },
};
