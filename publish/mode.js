#!/usr/bin/env node
/**
 * 发布动作的唯一状态机：默认离线预检；显式上传与发布分开授权。
 * 所有入口共用，避免“--publish false”被当成真值或 dry-run 仍上传。
 */
class ModeError extends Error {}

function booleanFlag(opt, name) {
  const value = opt[name];
  if (value === undefined) return false;
  if (value !== true) {
    throw new ModeError(`--${name} 是独立开关，不接受值；不要写 --${name} false`);
  }
  return true;
}

function assertAllowed(opt, allowed) {
  const unknown = Object.keys(opt).filter(key => !allowed.includes(key));
  if (unknown.length) {
    throw new ModeError(`未知参数：${unknown.map(key => '--' + key).join('、')}`);
  }
}

function resolveMode(opt) {
  const dry = booleanFlag(opt, 'dry');
  const upload = booleanFlag(opt, 'upload');
  const publish = booleanFlag(opt, 'publish');
  if (dry && (upload || publish)) {
    throw new ModeError('--dry 不能与 --upload / --publish 同用');
  }
  if (publish && !upload) {
    throw new ModeError('发布必须同时显式写 --upload --publish；不会沿用旧上传状态');
  }
  return {
    dry: !upload && !publish,
    upload,
    publish,
  };
}

function printOfflinePlan(platform, opt) {
  const title = opt.title || opt.short || '';
  console.log(`OFFLINE DRY-RUN | ${platform} | 只完成本地预检`);
  console.log(`标题：${title}`);
  console.log(`视频：${opt.video || ''}`);
  console.log('未连接浏览器、未上传素材、未发布。需要上传时显式加 --upload；发布须同时加 --upload --publish。');
}

module.exports = { ModeError, assertAllowed, resolveMode, printOfflinePlan };
