const books = [...document.querySelectorAll('[data-edition]')];
const backgrounds = document.querySelectorAll('[data-scene]');
const enter = document.getElementById('enter');
const verse = document.getElementById('verse');
const params = new URLSearchParams(location.search);
const names = {real: '写实', petal: '动画', ink: '水墨', rain: '听雨'};
function show(book) {
  const style = book.dataset.edition;
  if (document.body.dataset.look === style) return;
  document.body.dataset.look = style;
  for (const item of books) item.classList.toggle('selected', item === book);
  for (const image of backgrounds) image.classList.toggle('front', image.dataset.scene === style);
  verse.textContent = book.dataset.verse;
  enter.href = book.href;
  enter.querySelector('span').textContent = '进入' + names[style] + '版';
}
for (const book of books) {
  book.addEventListener('pointerenter', e => {
    if (e.pointerType === 'mouse' || e.pointerType === 'pen') show(book);
  });
  book.addEventListener('focus', () => show(book));
  if (book.dataset.edition === params.get('style')) show(book);
}
// Old time-coded bookmarks now open their moment in the real-time world.
if (params.has('at') || params.has('t')) {
  if (params.has('at')) params.set('t', params.get('at'));
  params.delete('at');
  params.delete('film');
  location.replace('./film/3d.html?' + params);
}
if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const petals = document.getElementById('fall');
  for (let i = 0; i < (innerWidth < 720 ? 11 : 22); i++) {
    const p = document.createElement('i');
    p.style.left = (i * 37.5 % 107 - 10) + '%';
    p.style.scale = .4 + Math.random() * .9;
    p.style.animationDuration = (8 + Math.random() * 10) + 's';
    p.style.animationDelay = (-Math.random() * 18) + 's';
    if (i % 4 === 1) p.style.filter = 'blur(1.4px)';
    petals.append(p);
  }
}
