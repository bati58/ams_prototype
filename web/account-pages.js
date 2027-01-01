// Account routes keep the current portal mounted, including any unsent form.
let accountPage=null,accountContent=null,returnTop=0;
const field=id=>accountContent.querySelector('#'+id);
const accountPages=[['profile','person','Profile'],['password','lock','Change password']];
let portalTitle='', returnFocus=null;
const pageHeading=(title,description='')=>'<h1 id="account-title" tabindex="-1">'+title+'</h1>'+
  (description?'<p class="account-intro">'+description+'</p>':'');
function profile(){
  const p=currentProfile();
  const details=[['Account ID',user],['Role',p.role]];
  if(p.email)details.push(['Email',p.email]);
  if(p.department)details.push(['Department',AMS_SEED.departments[p.department]||p.department]);
  if(p.role==='Instructor'){
    const classes=frame.contentWindow.amsAssignments?.()||Model.courses.filter(c=>c.instructor===user&&c.department===p.department);
    details.push(['Assigned classes',classes.map(c=>c.code+' · '+c.title+(c.sectionName?' · '+c.sectionName:'')).join('\n')||'No assigned classes']);
  }
  details.push(['Institution','Adama Science and Technology University']);
  accountContent.innerHTML=pageHeading('Profile')+identity()+
    '<dl>'+details.map(([name,value])=>'<div class="account-row"><dt>'+name+'</dt><dd>'+clean(value)+'</dd></div>').join('')+'</dl>';
}
function passwordForm(){
  const intro=offline?'Use at least 8 characters and a fictional password. This changes manual sign-in '+(store?'in this browser':'for this temporary session')+'. Demo shortcuts stay available.':
    'Use at least 8 characters. Updating your password signs you out on all devices.';
  accountContent.innerHTML=pageHeading('Change password',intro)+
    '<form id="password-change"><input type="hidden" autocomplete="username" value="'+user+'">'+
    [['current','Current password'],['new','New password'],['repeat','Confirm new password']].map(([id,title])=>
      '<div class="account-row"><label for="pw-'+id+'">'+title+'</label><input type="password" id="pw-'+id+'" autocomplete="'+(id==='current'?'current':'new')+'-password" maxlength="72" required></div>').join('')+
    '<div id="password-error" role="alert"></div></form>'+
    '<div class="account-actions"><button type="button" data-account="cancel" class="secondary">Cancel</button>'+
    '<button type="submit" form="password-change" class="primary">Update password</button></div>';
  field('password-change').onsubmit=async e=>{
    e.preventDefault();
    const password=field('pw-new').value;
    const message=field('password-error');
    if(password.trim().length<8){message.textContent='Choose at least 8 characters.';return}
    if(password!==field('pw-repeat').value){message.textContent='New passwords must match.';return}
    const save=accountContent.querySelector('button[type=submit]');
    if(save.disabled)return;
    save.disabled=true;
    const session=serverProfile;
    try{
      await updatePassword(field('pw-current').value,password);
      if(session===serverProfile)leave('Password updated. Sign in again.');
    }catch(err){
      if(session!==serverProfile||!message.isConnected)return;
      if(err.status===401||err.status===403)leave('Session ended. Sign in again.');
      else message.textContent=err.status?err.message:offline?'Unable to update the password in this browser.':'Server unavailable. Try again.';
    }finally{save.disabled=false}
  };
}
function clearAccountPage(){
  accountPage?.remove();
  accountPage=accountContent=null;
  returnFocus=null;
  if(accountPages.some(([key])=>location.hash==='#'+key)){
    history.replaceState(null,'',location.href.split('#')[0]);
  }
}
function backToPortal(){
  if(!accountPage)return;
  history.pushState(null,'',location.href.split('#')[0]);
  syncAccountPage();
}
function syncAccountPage(){
  const main=frame?.contentDocument?.querySelector('main');
  if(!user||!main)return;
  const route=accountPages.find(([key])=>location.hash==='#'+key);
  if(!route){
    if(!accountPage)return;
    const focus=returnFocus;
    clearAccountPage();
    document.title=portalTitle;
    frame.contentWindow.PortalUI?.updateHeading();
    frame.contentWindow.scrollTo(0,returnTop);
    (focus?.isConnected?focus:main).focus({preventScroll:true});
    return;
  }
  const [key,,title]=route;
  if(accountPage?.isConnected&&accountPage.dataset.view===key)return;
  if(panel.open)close();
  if(!accountPage?.isConnected){
    returnTop=frame.contentWindow.scrollY;
    portalTitle=document.title;
    accountPage=frame.contentDocument.createElement('div');
    accountPage.id='account-page';
    main.append(accountPage);
    accountPage.addEventListener('click',e=>{
      const action=e.target.closest('[data-account]')?.dataset.account;
      if(action==='back'||action==='cancel')backToPortal();
    });
  }
  accountPage.dataset.view=key;
  document.title=title+' · AMS';
  const label=frame.contentDocument.getElementById('support-page')?'Back to support':'Back to portal';
  accountPage.innerHTML='<button class="account-back" type="button" data-account="back">'+icon('arrow')+label+'</button>'+
    '<div id="account-content"></div>';
  accountContent=accountPage.querySelector('#account-content');
  if(key==='profile')profile();
  if(key==='password')passwordForm();
  frame.contentWindow.PortalUI?.updateHeading();
  frame.contentWindow.scrollTo(0,0);
  field('account-title').focus({preventScroll:true});
}
window.addEventListener('hashchange',syncAccountPage);
window.addEventListener('popstate',syncAccountPage);
