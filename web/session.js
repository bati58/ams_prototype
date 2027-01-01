// Per-tab navigation and idle clock. The active account always comes from the
// current directory (demo) or a validated server session (Windows).
const tabKey=ns+'session', idleLimit=30*60*1000, warningTime=2*60*1000;
const idleDialog=el('idle-warning'), stayButton=el('idle-stay'), exitButton=el('idle-logout');
const expiredMessage='Signed out after 30 minutes of inactivity. Sign in again.';
let tab=null, idleTimer, lastSaved=0;

function clearTab(){
  try{sessionStorage.removeItem(tabKey)}catch{}
}
function readTab(){
  try{
    // Discard a new window's inherited copy once. Subsequent reloads use its own login.
    if(window.opener){
      window.opener=null;
      clearTab();
      return null;
    }
    const saved=JSON.parse(sessionStorage.getItem(tabKey));
    if(!saved||typeof saved.actor!=='string'||!Number.isSafeInteger(saved.revision)||
       typeof saved.page!=='string'||typeof saved.section!=='string'||
       !['sample','example'].includes(saved.dataset)||
       !Number.isSafeInteger(saved.activeAt)||saved.activeAt>Date.now())return null;
    if(Date.now()-saved.activeAt>=idleLimit){
      el('hint').textContent=expiredMessage;
      return null;
    }
    return saved;
  }catch{return null}
}
function saveTab(){
  if(!tab||offline&&!store)return;
  try{
    sessionStorage.setItem(tabKey,JSON.stringify(tab));
  }catch{
    clearTab();
    if(!lastSaved)notify('Sign in again if you refresh. Tab storage is unavailable.');
  }
  lastSaved=tab.activeAt;
}
function rememberPage(page,dataset='sample',section=''){
  if(!tab||tab.page===page&&tab.dataset===dataset&&tab.section===section)return;
  Object.assign(tab,{page,dataset,section});
  saveTab();
}
function startActivity(last){
  tab={actor:user,revision:serverProfile.revision,activeAt:last?.activeAt??Date.now(),
    page:last?.page||'',dataset:last?.dataset||'sample',section:last?.section||''};
  if(offline)tab.passwordVersion=passwordVersion(user);
  saveTab();
  idleTimer=setInterval(checkIdle,1000);
  checkIdle();
}
function endActivity(){
  clearInterval(idleTimer);
  tab=null;
  lastSaved=0;
  clearTab();
  if(idleDialog.open)idleDialog.close();
  stopTransport();
}
function checkIdle(){
  if(!tab)return;
  const remaining=idleLimit-(Date.now()-tab.activeAt);
  if(remaining<=0){
    expireSession();
    leave(expiredMessage);
    return;
  }
  if(remaining>warningTime)return;
  const seconds=Math.ceil(remaining/1000);
  el('idle-time').textContent=Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0');
  if(!idleDialog.open){
    el('idle-error').textContent='';
    stayButton.disabled=exitButton.disabled=false;
    idleDialog.showModal();
  }
}
function activity(event){
  if(!tab||idleDialog.open)return;
  if(event.key==='F5'||(event.ctrlKey||event.metaKey)&&event.key?.toLowerCase()==='r')return;
  const time=Date.now();
  if(time-tab.activeAt>=idleLimit)return checkIdle();
  tab.activeAt=time;
  if(time-lastSaved>=1000)saveTab();
}
function attachActivity(doc){
  for(const evt of ['keydown','pointerdown','input','wheel']){
    doc.addEventListener(evt,activity,{capture:true,passive:true});
  }
}
attachActivity(document);
window.addEventListener('pagehide',saveTab);
document.addEventListener('visibilitychange',()=>{
  if(document.hidden)return saveTab();
  checkIdle();
  if(tab)verifySession();
});
idleDialog.addEventListener('cancel',event=>event.preventDefault());
exitButton.onclick=()=>signOut();
stayButton.onclick=async()=>{
  const current=tab;
  checkIdle();
  if(!tab)return;
  stayButton.disabled=exitButton.disabled=true;
  try{
    await keepSession();
    if(tab!==current)return;
    tab.activeAt=Date.now();
    saveTab();
    idleDialog.close();
  }catch(e){
    if(tab!==current)return;
    if(e.status===401||e.status===403)return leave('Session ended. Sign in again.');
    el('idle-error').textContent='Could not extend your session. Check the connection and retry.';
    stayButton.disabled=exitButton.disabled=false;
    stayButton.focus();
  }
};
