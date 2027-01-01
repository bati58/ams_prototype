// All durable decisions are checked by the local Python service.
let csrf='', heartbeat, lastTouch=0;
const bus=typeof BroadcastChannel==='function'?new BroadcastChannel('ams.auth.'+location.port):null;
if(bus)bus.onmessage=()=>{
  if(user)leave('Your session changed in another tab. Sign in to continue.');
};
function headers(){
  return {'Content-Type':'application/json','X-AMS-Client':'portal','X-AMS-CSRF':csrf};
}
async function post(action,values={}){
  const response=await fetch('/auth/'+action,{method:'POST',headers:headers(),body:JSON.stringify(values),cache:'no-store'});
  const value=await response.json();
  if(!response.ok)throw Object.assign(new Error(value.error),{status:response.status});
  return value;
}
const api=async(path,options)=>{
  const key=csrf;
  const result=await fetch(path,{...options,headers:headers()});
  if(key!==csrf)throw Error('Session changed.');
  if(result.status===401||result.status===403&&/session changed/i.test((await result.clone().json()).error)){
    leave('Session ended. Sign in again.');
    throw Error('Session ended.');
  }
  if(result.ok)lastTouch=Date.now();
  return result;
};
function stopTransport(){
  clearInterval(heartbeat);
  csrf='';
}
function expireSession(){
  // Clear the local portal immediately even if the service is unreachable.
  post('logout').then(()=>bus?.postMessage('ended')).catch(()=>{});
}
async function verifySession(){
  const key=csrf;
  if(!user)return;
  try{
    const response=await fetch('/session',{cache:'no-store'});
    const current=await response.json();
    if(key===csrf&&(!current.actor||current.actor!==user||current.csrf!==key)){
      leave('Session ended. Sign in again.');
    }
  }catch{if(user)notify('Server unavailable. Check your local connection.')}
}
async function keepSession(){
  const key=csrf;
  await post('active');
  if(csrf===key)lastTouch=Date.now();
}
function accepted(reply,last=null){
  serverProfile=reply.profile;
  csrf=reply.csrf;
  lastTouch=Date.now()-idleLimit+reply.idleSeconds*1000;
  if(last)last.activeAt=Math.min(last.activeAt,lastTouch);
  enter(reply.actor,last);
  if(!tab)return;
  heartbeat=setInterval(async()=>{
    const current=tab;
    if(!current)return;
    if(!idleDialog.open&&current.activeAt>lastTouch&&Date.now()-lastTouch>30000){
      try{await keepSession()}
      catch(e){if(current===tab&&(e.status===401||e.status===403))leave('Session ended. Sign in again.')}
    }else if(document.visibilityState==='visible'){
      await verifySession();
    }
  },10000);
}
// A link can also be pasted over the current portal's URL.
window.addEventListener('hashchange',()=>{if(location.hash.startsWith('#reset='))location.reload()});
async function initialize(last){
  const response=await fetch('/session',{cache:'no-store'});
  if(!response.ok)throw Error('Cannot read session.');
  const session=await response.json();
  actors=session.actors||[];
  resetToken=new URLSearchParams(location.hash.slice(1)).get('reset')||'';
  if(resetToken){
    history.replaceState(null,'',location.pathname);
    csrf=session.csrf||'';
    setupMode(true);
  }else{
    setupMode(session.setup&&!session.upgrade,session.upgrade);
    if(session.actor&&session.actor===last?.actor&&session.profile.revision===last.revision){
      accepted(session,last);
    }
  }
}
async function authenticateActor(id){
  const result=await post('actor',{id});
  bus?.postMessage('changed');
  accepted(result);
}
async function authenticate(id,password){
  if(settingUp){
    if(resetToken){
      await post('recover',{token:resetToken,password});
      if(csrf){
        try{await post('logout')}catch{}
        bus?.postMessage('ended');
        endActivity();
      }
      resetToken='';
      setupMode(false);
      el('signin').reset();showPassword(false);
      el('hint').textContent='Password saved. Sign in with your new password.';
      el('user-id').focus();
      return;
    }
    const upgrade=upgrading;
    await post('setup',{password,current:el('upgrade-key').value});
    upgrading=false;
    setupMode(false);
    el('signin').reset();showPassword(false);
    el('hint').textContent=upgrade?'Staff accounts added. Sign in with the new password.':'Accounts created. Sign in with your new password.';
    el('user-id').value=upgrade?'A01':'S01';
    el('entry-key').focus();
    return;
  }
  const result=await post('login',{id,password});
  bus?.postMessage('changed');
  accepted(result);
}
async function signOut(){
  const current=tab;
  const confirm=idleDialog.open?exitButton:panel.querySelector('[data-account="confirm"]');
  confirm.disabled=true;
  stayButton.disabled=true;
  try{
    await post('logout');
    if(current!==tab)return;
    bus?.postMessage('ended');
    leave();
  }catch(e){
    if(current!==tab)return;
    if(e.status===401||e.status===403)return leave('Your session has ended.');
    const note=idleDialog.open?el('idle-error'):panel.querySelector('.muted');
    if(note)note.textContent='Could not confirm logout. Check the server and retry.';
    stayButton.disabled=confirm.disabled=false;
  }
}
async function updatePassword(old,password){
  const session=csrf;
  await post('password',{old,password});
  if(session===csrf)bus?.postMessage('ended');
}
