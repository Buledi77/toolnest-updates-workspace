(() => {
  const menu=document.querySelector('#field-top details');
  document.addEventListener('click',event=>{if(menu&&!menu.contains(event.target))menu.open=false});
  document.addEventListener('keydown',event=>{if(event.key==='Escape'&&menu?.open){menu.open=false;menu.querySelector('summary').focus()}});
  const save=document.querySelector('[data-save]');
  if(!save)return;
  const id=save.dataset.save;
  function saved(){
    const data=JSON.parse(localStorage.getItem('tn-saved')||'[]');
    return Array.isArray(data)?data:[];
  }
  function refresh(){
    try{
      const active=saved().includes(id);
      save.textContent=active?'Saved ✓':'Save tool';
      save.setAttribute('aria-pressed',String(active));
      save.hidden=false;
    }catch{save.hidden=true}
  }
  refresh();
  addEventListener('pageshow',refresh);
  addEventListener('storage',refresh);
  save.onclick=()=>{
    try{
      const list=saved();
      localStorage.setItem('tn-saved',JSON.stringify(list.includes(id)?list.filter(key=>key!==id):[...list,id]));
      refresh();
    }catch{save.textContent='Storage unavailable'}
  };
  const checks=document.querySelector('.field-actions details');
  checks.onchange=()=>{checks.querySelector('output').textContent=`${checks.querySelectorAll(':checked').length} of 3 checks complete`};
})();
