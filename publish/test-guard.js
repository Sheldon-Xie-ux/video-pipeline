const fs = require('fs');
const os = require('os');
const path = require('path');
const { need, waitFor, verifyPublished } = require('./publish-guard.js');
const { assertAllowed, resolveMode } = require('./mode.js');

(async()=>{
  let threw=false; try{need(false,'x')}catch(e){threw=true}
  if(!threw) throw new Error('need 未拦截');
  let n=0;
  await waitFor(async()=>++n>=2,'模拟上传',{intervalMs:5,timeoutMs:1000});
  threw=false;
  try{await waitFor(async()=>false,'模拟超时',{intervalMs:5,timeoutMs:30})}catch(e){threw=true}
  if(!threw) throw new Error('超时未拦截');

  // 默认必须离线；上传和发布是两次明确授权，布尔字符串不能蒙混过关。
  if(!resolveMode({}).dry) throw new Error('默认模式不是离线');
  if(!resolveMode({dry:true}).dry) throw new Error('--dry 未生效');
  if(!resolveMode({upload:true}).upload) throw new Error('--upload 未生效');
  if(!resolveMode({upload:true,publish:true}).publish) throw new Error('显式发布未生效');
  for(const bad of [{publish:true},{publish:'false'},{dry:true,upload:true}]) {
    let blocked=false; try{resolveMode(bad)}catch(e){blocked=true}
    if(!blocked) throw new Error('危险参数未被拒绝：'+JSON.stringify(bad));
  }
  threw=false; try{assertAllowed({publish:false},['upload'])}catch(e){threw=true}
  if(!threw) throw new Error('未知参数未被拒绝');

  const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'video-kit-guard-'));
  try{
    const send=async(method)=>{
      if(method==='Page.captureScreenshot') return {result:{data:Buffer.from('fake').toString('base64')}};
      return {};
    };
    const ev=async()=>({titleExact:true,uniqueLinks:1,links:['https://example.local/mock-work']});
    const file=await verifyPublished(send,ev,'douyin','测试标题，仅用于模拟',{evidenceDir:tmp});
    if(!file.startsWith(tmp) || !fs.existsSync(file)) throw new Error('证据未写入隔离目录');
  }finally{
    fs.rmSync(tmp,{recursive:true,force:true});
  }
  console.log('GUARD PASS: 离线默认 / 参数阻断 / 条件等待 / 超时阻断 / 唯一链接与隔离证据');
})().catch(e=>{console.error(e);process.exit(1)});
