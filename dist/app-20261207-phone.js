const menu=document.querySelector('.menu'),nav=document.querySelector('#navigation');
function closeMenu(focus=false){nav.classList.remove('open');menu.setAttribute('aria-expanded','false');menu.setAttribute('aria-label','Открыть меню');if(focus)menu.focus()}
menu.addEventListener('click',e=>{const open=nav.classList.toggle('open');menu.setAttribute('aria-expanded',String(open));menu.setAttribute('aria-label',open?'Закрыть меню':'Открыть меню');if(open&&e.detail===0)nav.querySelector('a').focus()});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open'))closeMenu(true)});
document.addEventListener('click',e=>{if(!nav.contains(e.target)&&!menu.contains(e.target))closeMenu()});
nav.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>closeMenu()));
matchMedia('(min-width:1101px)').addEventListener('change',e=>{if(e.matches)closeMenu()});
const contents=[...document.querySelectorAll('.contents nav a')];
if(contents.length){const observer=new IntersectionObserver(entries=>{for(const entry of entries){if(entry.isIntersecting){contents.forEach(a=>{if(a.hash==='#'+entry.target.id)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')})}}},{rootMargin:'-20% 0px -55% 0px'});document.querySelectorAll('.article-section,.scope-note,.faq-group').forEach(s=>observer.observe(s))}

const dialog=document.querySelector('#info-dialog');
const panels=[...dialog.querySelectorAll('[data-panel]')];
function show(key){const panel=panels.find(p=>p.dataset.panel===key);if(!panel)return;panels.forEach(p=>p.hidden=p!==panel);document.querySelector('#dialog-title').textContent=panel.dataset.title;if(!dialog.open)dialog.showModal()}
document.querySelectorAll('[data-modal]').forEach(button=>button.addEventListener('click',()=>show(button.dataset.modal)));
document.querySelectorAll('.close,.dialog-done').forEach(button=>button.addEventListener('click',()=>dialog.close()));
dialog.addEventListener('click',event=>{if(event.target!==dialog)return;const r=dialog.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)dialog.close()});
document.querySelector('#year').textContent=new Date().getFullYear();
document.addEventListener('keydown',event=>{if(['Enter',' '].includes(event.key))document.documentElement.dataset.keyboard='true'});
document.addEventListener('pointerdown',()=>delete document.documentElement.dataset.keyboard);
// A phone click indicates intention; it is not a completed call or a lead.
const phonePlacements = ['header', 'hero', 'aside', 'content', 'contacts', 'bottom'];
document.addEventListener('click', event => {
  const link = event.target instanceof Element ? event.target.closest('a[href^="tel:"]') : null;
  if (!link || location.hostname !== 'pro-pokolenie.com' || typeof window.ym !== 'function') return;
  const goals = ['phone_click'];
  const placement = link.dataset.phonePlacement;
  if (phonePlacements.includes(placement)) goals.push('phone_' + placement);
  goals.forEach(goal => {
    // Analytics must never interrupt the native telephone link.
    try { window.ym(114810770, 'reachGoal', goal); } catch {}
  });
});
