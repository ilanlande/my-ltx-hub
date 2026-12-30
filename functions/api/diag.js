export async function onRequest(context) {
  return new Response(JSON.stringify({ok:true, envKeys:Object.keys(context.env||{}), hasKV:!!(context.env&&context.env.LTX_KV), sync:'2026-12-30c'}, null, 2), {headers:{'content-type':'application/json','cache-control':'no-store'}});
}
