const lines = ['春水满四泽', '夏云多奇峰', '秋月扬明晖', '冬岭秀孤松'];
const views = document.querySelectorAll('.island img');
const buttons = [...document.querySelectorAll('[data-time]')];
const water = document.querySelector('#water');
const listen = document.querySelector('#listen');
let selected = 0;
function seek() {
  water.currentTime = Number(buttons[selected].dataset.time);
}
function select(i) {
  selected = (i + views.length) % views.length;
  document.querySelector('#line').textContent = lines[selected];
  buttons.forEach((button, index) => {
    button.setAttribute('aria-pressed', index === selected);
    views[index].classList.toggle('on', index === selected);
  });
  if (!water.paused) seek();
}
buttons.forEach((button, index) => button.onclick = () => select(index));
document.addEventListener('keydown', e => {
  if (e.altKey || e.metaKey || e.ctrlKey) return;
  if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
  select(selected + (e.key === 'ArrowRight' ? 1 : -1));
  buttons[selected].focus();
});
listen.onclick = async () => {
  if (!water.paused) return water.pause();
  try {
    if (water.readyState) seek();
    else water.addEventListener('loadedmetadata', seek, {once:true});
    await water.play();
  } catch (e) {
    if (e.name !== 'AbortError') listen.querySelector('span').textContent = '重试';
  }
};
water.onplay = water.onpause = () => {
  listen.setAttribute('aria-pressed', !water.paused);
  listen.querySelector('span').textContent = water.paused ? '听水' : '静音';
};
