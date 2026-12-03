const http = require('http');
const WebSocket = globalThis.WebSocket;
if (!WebSocket) throw new Error('需要 Node.js 22+ 内置 WebSocket；请升级 Node，不要安装旧版 ws 替代');

const PORT = Number(process.env.CDP_PORT || 9222);
const get = path => new Promise((resolve, reject) => {
  const request = http.get({ host: '127.0.0.1', port: PORT, path }, response => {
    let data = '';
    response.on('data', chunk => data += chunk);
    response.on('end', () => resolve(data));
  });
  request.on('error', reject);
});

function hostname(value) {
  try { return new URL(value).hostname; } catch (_) { return ''; }
}

async function connect(expectedHost) {
  if (!expectedHost) throw new Error('connect 必须指定目标平台域名，禁止默认抓第一个页面');
  const list = JSON.parse(await get('/json/list'));
  const pages = list.filter(target => target.type === 'page');
  const exact = pages.find(target => hostname(target.url) === expectedHost);
  const blank = pages.find(target => target.url === 'about:blank');
  const page = exact || blank;
  if (!page) {
    throw new Error(`没有找到 ${expectedHost} 页面或空白页；为避免误操作其他标签页，已停止`);
  }
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  let id = 0;
  const pending = {};
  ws.addEventListener('message', event => {
    const data = JSON.parse(event.data);
    if (data.id && pending[data.id]) {
      pending[data.id](data);
      delete pending[data.id];
    }
  });
  await new Promise(resolve => ws.addEventListener('open', resolve, { once: true }));
  const send = (method, params = {}) => new Promise(resolve => {
    const callId = ++id;
    pending[callId] = resolve;
    ws.send(JSON.stringify({ id: callId, method, params }));
  });
  const ev = async expression => {
    const result = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    return result.result && result.result.result ? result.result.result.value : (result.result || {}).value;
  };
  return { ws, send, ev, targetId: page.id, port: PORT };
}

module.exports = { connect };
