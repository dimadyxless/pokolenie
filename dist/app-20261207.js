const dialog = document.querySelector('#info-dialog');
const panels = [...dialog.querySelectorAll('[data-panel]')];
function show(key) {
  const panel = panels.find(item => item.dataset.panel === key);
  if (!panel) return;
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
const menu = document.querySelector('.menu'), nav = document.querySelector('#navigation');
function closeMenu(restoreFocus = false) {
  nav.classList.remove('open');
  menu.setAttribute('aria-expanded', 'false');
  menu.setAttribute('aria-label', 'Открыть меню');
  if (restoreFocus) menu.focus();
}
menu.addEventListener('click', event => {
  const open = nav.classList.toggle('open');
  menu.setAttribute('aria-expanded', String(open));
  menu.setAttribute('aria-label', open ? 'Закрыть меню' : 'Открыть меню');
  // Keyboard activation enters the revealed navigation without moving pointer focus.
  if (open && event.detail === 0) nav.querySelector('a,button')?.focus();
});
nav.querySelectorAll('a,button').forEach(item => item.addEventListener('click', () => closeMenu()));
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && nav.classList.contains('open')) closeMenu(true);
});
document.addEventListener('click', event => {
  if (nav.classList.contains('open') && !nav.contains(event.target) && !menu.contains(event.target)) closeMenu();
});
document.querySelector('#year').textContent = new Date().getFullYear();

// A telephone click is an intention to call, never a confirmed lead.
document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="tel:"]');
  if (link && location.hostname === 'pro-pokolenie.com' && typeof window.ym === 'function') {
    window.ym(114810770, 'reachGoal', 'phone_click');
  }
});
