const dialog = document.querySelector('#info-dialog');
const panels = [...dialog.querySelectorAll('[data-panel]')];
function show(key) {
  const panel = panels.find(item => item.dataset.panel === key);
  if (!panel) return;
  document.querySelector('#stay-selection')?.remove();
  panels.forEach(item => { item.hidden = item !== panel; });
  document.querySelector('#dialog-title').textContent = panel.dataset.title;
  if (!dialog.open) dialog.showModal();
}
document.querySelectorAll('[data-modal]').forEach(button => button.addEventListener('click', () => show(button.dataset.modal)));
document.querySelectorAll('.close,.dialog-done').forEach(button => button.addEventListener('click', () => dialog.close()));
dialog.addEventListener('click', event => {
  if (event.target !== dialog) return;
  const r = dialog.getBoundingClientRect();
  if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
});
document.querySelector('#stay-form button').addEventListener('click', () => {
  show('visit');
  const placeholders = ['Срок проживания', 'Какая помощь нужна', 'Когда планируете'];
  const values = [...document.querySelectorAll('#stay-form select')].map(field => field.value).filter(v => !placeholders.includes(v));
  if (values.length) {
    const p = document.createElement('p'); p.id = 'stay-selection';
    p.textContent = 'Вы выбрали: ' + values.join(', ').toLowerCase() + '.';
    document.querySelector('[data-panel="visit"]').prepend(p);
  }
  // Local selector only: never emit lead_success without a server-confirmed lead.
});
const menu = document.querySelector('.menu-toggle'), nav = document.querySelector('#mainnav');
function closeMenu() { nav.classList.remove('open'); menu.setAttribute('aria-expanded', 'false'); }
menu.addEventListener('click', () => menu.setAttribute('aria-expanded', String(nav.classList.toggle('open'))));
nav.querySelectorAll('a,button').forEach(item => item.addEventListener('click', closeMenu));
document.addEventListener('keydown', event => { if (event.key === 'Escape') closeMenu(); });
document.querySelector('#year').textContent = new Date().getFullYear();

// A telephone click is an intention to call, never a confirmed lead.
document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="tel:"]');
  if (link && location.hostname === 'pro-pokolenie.com' && typeof window.ym === 'function') {
    window.ym(114810770, 'reachGoal', 'phone_click');
  }
});
