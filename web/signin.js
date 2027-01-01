let settingUp=false,submitting=false;
function rememberPage(page,params){
  if(offline||!user)return;
  try{
    sessionStorage.setItem(ns+'page',JSON.stringify({page,actor:user,query:'dataset='+(params.get('dataset')==='example'?'example':'sample')}));
  }catch{}
}
function restorePage(id){
  if(offline)return null;
  try{
    const last=JSON.parse(sessionStorage.getItem(ns+'page'));
    if(last?.actor===id&&['index.html','support.html'].includes(last.page))return last;
  }catch{}
  return null;
}
const submitLabel=()=>resetToken?'Save password':upgrading?'Add staff accounts':settingUp?'Create local accounts':'Sign in';
const shortcuts=el('shortcut-list');
let actors=[];
function showShortcuts(){
  el('login-shortcuts').hidden=settingUp||!actors.length;
  el('login-shortcuts').open=false;
  shortcuts.replaceChildren();
  if(settingUp)return;
  for(const {id,name,role} of actors){
    const button=document.createElement('button');
    button.type='button';
    button.dataset.loginId=id;
    const initials=name.split(/\s+/).slice(0,2).map(part=>part[0]).join('');
    button.innerHTML='<b aria-hidden="true" class="portrait '+id[0]+'">'+clean(initials)+'</b>'+
      '<span>'+clean(name)+'<small>'+clean(role)+'</small></span>'+icon('arrow');
    shortcuts.append(button);
  }
}
shortcuts.onclick=e=>{
  const button=e.target.closest('button[data-login-id]');
  if(!button||settingUp||user||submitting)return;
  el('signin').reset();
  showPassword(false);
  submitLogin(button.dataset.loginId);
};
function setupMode(setup,needsUpgrade=false){
  settingUp=!!setup;
  el('auth-title').hidden=el('auth-copy').hidden=!settingUp;
  el('auth-title').textContent=resetToken?'Set a new password':upgrading?'Add staff accounts':setup?'Set up local accounts':'Sign in';
  el('auth-copy').textContent=resetToken?'Choose at least 8 characters. The link works once and expires after 15 minutes.'
    :upgrading?'Enter the R01 password chosen during local setup. Choose a new starting password for A01, H01 and H02. Existing passwords stay the same.'
    :setup?'Choose one starting password for the eight sample accounts on this computer. Use at least 8 characters. Each user can change it under My account.'
    :'';
  el('login-note').textContent=settingUp||actors.length?'':'For a password reset, contact your administrator.';
  if(offline)el('practice-note').textContent='Offline practice · Initial password '+demoPassword;
  showShortcuts();
  if(!offline&&actors.length){
    document.querySelector('label[for="user-id"]').textContent='Email address';
    el('user-id').type='email';
    el('user-id').placeholder='Enter your email address';
  }
  el('upgrade-link').hidden=settingUp||!needsUpgrade;
  el('back-login').hidden=!resetToken&&!upgrading;
  el('upgrade-fields').hidden=!upgrading||!!resetToken;
  el('upgrade-key').disabled=el('upgrade-fields').hidden;
  document.querySelector('label[for="entry-key"]').textContent=setup?'New password':'Password';
  el('id-fields').hidden=settingUp;
  el('user-id').disabled=settingUp;
  el('register-fields').hidden=!settingUp;
  el('confirm-key').disabled=!settingUp;
  el('entry-key').placeholder=setup?'Choose a password':'Enter your password';
  el('entry-key').autocomplete=offline?'off':settingUp?'new-password':'current-password';
  el('user-id').autocomplete=offline?'off':'username';
  el('submit-label').textContent=submitLabel();
  el('entry').hidden=false;
}
el('upgrade-link').onclick=()=>{
  if(offline||submitting||user)return;
  upgrading=true;
  el('signin').reset();
  clearError();
  showPassword(false);
  setupMode(true);
  el('upgrade-key').focus();
};
el('signin').onsubmit=e=>{
  e.preventDefault();
  submitLogin();
};
async function submitLogin(actorId){
  if(user||submitting)return;
  clearError();
  const id=el('user-id').value.trim().toUpperCase();
  const pass=el('entry-key').value;
  if(!settingUp&&!actorId){
    if(!offline&&actors.length&&(!id||!el('user-id').validity.valid))return loginError('Enter your email address.','user-id');
    if(!id)return loginError('Enter your account ID.','user-id');
  }
  if(upgrading&&!resetToken&&!el('upgrade-key').value)return loginError('Enter the current Registrar password.','upgrade-key');
  if(!actorId&&!pass)return loginError('Enter your password.','entry-key');
  if(settingUp&&pass.trim().length<8)return loginError('Choose at least 8 characters.','entry-key');
  if(settingUp&&pass!==el('confirm-key').value)return loginError('Passwords must match.','confirm-key');
  submitting=true;
  for(const button of shortcuts.children)button.disabled=true;
  el('submit-login').disabled=true;
  el('submit-label').textContent=resetToken?'Saving…':settingUp?'Creating accounts…':'Signing in…';
  el('entry').setAttribute('aria-busy','true');
  try{
    if(actorId)await authenticateActor(actorId);
    else await authenticate(id,pass);
  }
  catch(err){
    el('entry-key').value='';el('confirm-key').value='';showPassword(false);
    if(actorId){
      el('login-error').textContent=err.status?err.message:'Cannot reach AMS. Check the local server and try again.';
      return;
    }
    const field=upgrading&&err.status===401?'upgrade-key':'entry-key';
    if(field==='upgrade-key')el(field).value='';
    loginError(err.status?err.message:'Cannot reach AMS. Check the local server and try again.',field);
  }finally{
    submitting=false;
    for(const button of shortcuts.children)button.disabled=false;
    el('submit-login').disabled=false;
    el('entry').removeAttribute('aria-busy');
    el('submit-label').textContent=submitLabel();
  }
}
async function boot(){
  try{await initialize();el('loading').hidden=true}
  catch{
    el('loading').innerHTML='Could not open the local service. <button type="button" class="secondary">Retry</button>';
    el('loading').querySelector('button').onclick=boot;
  }
}
