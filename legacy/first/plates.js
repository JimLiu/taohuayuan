import captions from './plates.json';
const prints = import.meta.glob('./plates/*.webp', {eager:true, import:'default', query:'?url'});
const gallery = document.querySelector('#plates');
const viewer = document.querySelector('#viewer');
const image = viewer.querySelector('img');
const url = number => prints['./plates/' + number + '.webp'];
let current;
function show(index) {
  current = (index + captions.length) % captions.length;
  const [number, name] = captions[current];
  image.src = url(number);
  image.alt = name;
  viewer.querySelector('[role=status]').textContent = number + '　' + name + '　/　' + captions.length;
  if (!viewer.open) viewer.showModal();
}
for (const [index, [number, name]] of captions.entries()) {
  const button = document.createElement('button');
  button.type = 'button';
  button.innerHTML = '<span class="print"><img alt="" loading="lazy" width="1280" height="720"></span>' +
    '<span class="caption"><small></small><span></span></span>';
  button.querySelector('img').src = url(number);
  button.querySelector('small').textContent = number;
  button.querySelector('.caption span').textContent = name;
  button.addEventListener('click', () => show(index));
  gallery.append(button);
}
viewer.querySelector('#previous').onclick = () => show(current - 1);
viewer.querySelector('#next').onclick = () => show(current + 1);
viewer.addEventListener('keydown', e => {
  if (e.key === 'ArrowLeft') show(current - 1);
  if (e.key === 'ArrowRight') show(current + 1);
});
viewer.addEventListener('click', e => {
  if (e.target === viewer) viewer.close();
});
let touch = null;
image.addEventListener('touchstart', e => {
  touch = e.touches.length === 1 ? e.touches[0] : null;
}, {passive:true});
image.addEventListener('touchend', e => {
  if (!touch) return;
  const dx = e.changedTouches[0].clientX - touch.clientX;
  const dy = e.changedTouches[0].clientY - touch.clientY;
  if (Math.abs(dx) > Math.max(46, 1.7 * Math.abs(dy))) show(current - Math.sign(dx));
  touch = null;
});
