'use strict';
const pageLabels={overview:'概览',qq:'导出 QQ',wechat:'导出微信',agent:'Agent 接入'};
const dialog=document.getElementById('help-dialog');
const descriptions={
  about:'QQ、微信聊天归档与 Agent 接入。',
  qq:'检测连接 → 打开 QCE → 导出聊天 → 导入 JSON。同步索引用于更新群聊列表。',
  wechat:'Weport 用于图形界面导出，WeFlow 用于命令行导出。随后选择 JSON 文件夹导入。',
  agent:'点击生成接入提示词，复制给 Agent。推荐 stdio MCP。',
  data:'本机已归档的 QQ 群聊索引与微信会话数量。'
};
let toastTimer;
function announce(message){
  const toast=document.getElementById('toast');toast.textContent=message;toast.classList.add('is-on');
  clearTimeout(toastTimer);toastTimer=setTimeout(()=>toast.classList.remove('is-on'),3300);
}
function setPage(page){
  if(!pageLabels[page])return;
  document.querySelectorAll('main.page').forEach(p=>p.hidden=p.id!=='page-'+page);
  document.querySelectorAll('[data-view]').forEach(b=>{
    const active=b.dataset.view===page;b.classList.toggle('is-active',active);
    if(active)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');
  });
  document.getElementById('crumb-page').textContent=pageLabels[page];
  window.scrollTo({top:0,behavior:'instant'});
}
document.querySelectorAll('[data-view],[data-jump]').forEach(b=>b.addEventListener('click',()=>setPage(b.dataset.view||b.dataset.jump)));
document.querySelectorAll('[data-info]').forEach(b=>b.addEventListener('click',()=>{
  const x=b.dataset.info;document.getElementById('help-title').textContent=x==='about'?'使用说明':x==='qq'?'QQ 使用说明':x==='wechat'?'微信使用说明':x==='agent'?'Agent 接入说明':'归档数据说明';
  document.getElementById('help-copy').textContent=descriptions[x];dialog.showModal();
}));
document.getElementById('help-close').addEventListener('click',()=>dialog.close());
document.getElementById('help-done').addEventListener('click',()=>dialog.close());
// Real loopback operations. Never put tokens in URLs or browser storage.
let sessionToken = '';
let inFlight = false;
const q = selector => document.querySelector(selector);
const themeButton=q('#theme-toggle');
function updateThemeButton() {
  const dark=document.documentElement.dataset.theme!=='light';
  q('#theme-icon').textContent=dark?'☼':'☾';
  q('#theme-label').textContent=dark?'浅色':'深色';
  themeButton.setAttribute('aria-label',dark?'切换浅色模式':'切换深色模式');
}
themeButton.addEventListener('click',()=>{
  const next=document.documentElement.dataset.theme==='light'?'dark':'light';
  document.documentElement.dataset.theme=next;
  try{localStorage.setItem('chatarchive-theme',next)}catch{}
  updateThemeButton();
});
updateThemeButton();

function displayAgentPrompt(prompt) {
  if(typeof prompt!=='string'||!prompt.trim())return;
  q('#agent-prompt-text').value=prompt;
  q('#agent-prompt-panel').hidden=false;
}
async function loadAgentPrompt() {
  const response=await fetch('/api/agent-prompt',{cache:'no-store'});
  if(response.ok){
    const result=await response.json();
    if(result.ok)displayAgentPrompt(result.prompt);
  }
}
q('#copy-agent-prompt').addEventListener('click',async()=>{
  const content=q('#agent-prompt-text').value;
  if(!content)return;
  try{
    await navigator.clipboard.writeText(content);
    announce('提示词已复制');
  }catch{
    q('#agent-prompt-text').focus();
    q('#agent-prompt-text').select();
    announce('已选中提示词，按 Ctrl+C 复制');
  }
});
function setLabel(selector, value) {
  const el=q(selector);
  if(el) el.textContent=value;
}
function setInfo(selector, value) {
  const el=q(selector);
  if(el) el.textContent=value;
}
async function readStatus() {
  const response=await fetch('/api/status',{cache:'no-store'});
  if(!response.ok) throw new Error('本地状态服务未响应');
  const state=await response.json();
  const cards=document.querySelectorAll('.status-cell');
  if(cards.length===3){
    cards[0].querySelector('.status-main strong').textContent=state.qq_qce_reachable?'QCE 可访问':'未运行';
    cards[0].querySelector('p').textContent=state.qq_qce_reachable?'QCE 接口可达，账号授权状态需在 QCE 确认':'启动 QQ 桥接后可访问 QCE';
    cards[1].querySelector('.status-main strong').textContent=state.wechat_weport_installed?'工具已内置':'未检测到工具';
    cards[1].querySelector('p').textContent=state.wechat_weport_installed?'可手动导出微信历史 JSON':'请检查本地 Weport 文件';
    cards[2].querySelector('.status-main strong').textContent=state.mcp_port_reachable?'本机服务可达':'MCP 未运行';
    cards[2].querySelector('p').textContent='Agent 是否接入需在 Agent 端验证';
    cards.forEach(card=>card.querySelector('.tag-outline').textContent='本机');
  }
  const qqCount=state.qq_groups_indexed;
  const wxCount=state.wechat_archives_indexed;
  setLabel('.data-grid > div:nth-child(1) strong',Number.isInteger(qqCount)?String(qqCount):'—');
  setLabel('.data-grid > div:nth-child(2) strong',Number.isInteger(wxCount)?String(wxCount):'—');
  setInfo('.data-grid > div:nth-child(1) small',Number.isInteger(qqCount)?'本机群聊索引数量':'尚未建立群聊索引');
  setInfo('.data-grid > div:nth-child(2) small',Number.isInteger(wxCount)?'本机微信归档数量':'尚未导入微信归档');
  document.querySelectorAll('.task-row').forEach((row,index)=>{
    if(index===0||index===2) row.querySelector('.state-text').textContent=state.qq_qce_reachable?'接口可达':'QCE 未运行';
  });
  if(state.agent_prompt_ready&&q('#agent-prompt-panel').hidden){
    loadAgentPrompt().catch(()=>{});
  }
  const header=q('.preview-indicator');
  if(header) header.textContent='本机状态 · 已读取';
  const totals=(qqCount||0)+(wxCount||0);
  if(totals>0){
    setLabel('.hero-primary h2','继续整理本地归档');
    setInfo('.hero-primary p','已有本地索引。可以继续导出、导入或连接 Agent 查询。');
  }
  return state;
}
async function token() {
  if(sessionToken) return sessionToken;
  const response=await fetch('/api/session',{cache:'no-store'});
  if(!response.ok) throw new Error('无法获取本机操作凭证');
  const data=await response.json();
  if(typeof data.token!=='string') throw new Error('本机操作凭证无效');
  sessionToken=data.token;
  return sessionToken;
}
async function executeAction(name,button) {
  if(inFlight) return;
  inFlight=true;
  button.disabled=true;
  button.setAttribute('aria-busy','true');
  const original=button.innerHTML;
  button.textContent='处理中…';
  try{
    const response=await fetch('/api/action',{
      method:'POST',
      headers:{'Content-Type':'application/json','X-ChatArchive-Token':await token()},
      body:JSON.stringify({name})
    });
    const result=await response.json();
    if(!response.ok || !result.ok) throw new Error(result.error||'操作失败');
    if(name==='config'&&result.prompt)displayAgentPrompt(result.prompt);
    announce(result.message||'操作成功');
    if(!result.cancelled) await readStatus();
  }catch(error){
    announce(error instanceof Error?error.message:'操作失败，请检查本机连接');
  }finally{
    button.innerHTML=original;
    button.disabled=false;
    button.removeAttribute('aria-busy');
    inFlight=false;
  }
}
document.querySelectorAll('[data-demo]').forEach(button=>button.addEventListener('click',async()=>{
  const name=button.dataset.demo;
  if(name==='status'){
    try{await readStatus();announce('连接状态已刷新')}catch{announce('本机服务未连接')}
    return;
  }
  await executeAction(name,button);
}));
readStatus().catch(()=>{
  const header=q('.preview-indicator');
  if(header) header.textContent='本机服务尚未连接';
  document.querySelectorAll('.tag-outline').forEach(el=>el.textContent='待验证');
  document.querySelectorAll('.status-cell').forEach(card=>{
    card.querySelector('.status-main strong').textContent='暂时无法检测';
    card.querySelector('p').textContent='打开桌面 ChatArchive，重新连接本机服务';
  });
});
// One visual system: true black with cobalt accents.
