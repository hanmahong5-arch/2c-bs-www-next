(() => {
  const demo = document.querySelector('#demo');
  const page = document.querySelector('link[rel="canonical"]');
  if (!demo || !page) return;

  const steps = ['one', 'two', 'three'].map(id => demo.querySelector(
    'input[type="radio"][name="scene"]#' + id
  ));
  if (steps.some(step => !step)) return;

  const canonical = new URL(page.href);
  const stepHash = index => '#demo-' + (index + 1);
  const stepFromHash = () => steps.findIndex((_, index) => stepHash(index) === location.hash);

  // On narrow screens the product title is above the shared scene, off screen.
  const intro = document.createElement('a');
  intro.className = 'step-intro';
  intro.href = '#product';
  intro.hidden = true;
  intro.textContent = document.querySelector('h1#product').textContent;
  const hint = document.createElement('span');
  hint.textContent = '产品介绍 ↑';
  intro.append(hint);
  demo.prepend(intro);

  const controls = document.createElement('div');
  controls.className = 'step-share';

  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = '复制本步链接';

  const status = document.createElement('span');
  status.setAttribute('role', 'status');

  const manual = document.createElement('textarea');
  manual.readOnly = true;
  manual.rows = 2;
  manual.hidden = true;
  manual.setAttribute('aria-label', '本步链接，可手动复制');
  manual.addEventListener('focus', () => manual.select());

  controls.append(button, status, manual);
  demo.append(controls);

  let copyAttempt = 0;
  function clearFeedback() {
    copyAttempt += 1;
    status.textContent = '';
    manual.hidden = true;
    manual.value = '';
  }

  function applySharedStep() {
    clearFeedback();
    const index = stepFromHash();
    intro.hidden = index === -1;
    if (index === -1) return;

    steps[index].checked = true;
    requestAnimationFrame(() => {
      if (stepFromHash() === index) demo.scrollIntoView({ block: 'start' });
    });
  }

  demo.addEventListener('change', event => {
    const index = steps.indexOf(event.target);
    if (index === -1 || !steps[index].checked) return;

    clearFeedback();
    if (stepFromHash() !== -1) {
      history.replaceState(history.state, '', stepHash(index));
    }
  });

  button.addEventListener('click', async () => {
    clearFeedback();
    const index = steps.findIndex(step => step.checked);
    if (index === -1) return;

    const attempt = copyAttempt;
    canonical.hash = stepHash(index);
    const link = canonical.href;
    try {
      await navigator.clipboard.writeText(link);
      if (attempt === copyAttempt) status.textContent = '链接已复制';
    } catch {
      if (attempt !== copyAttempt) return;

      manual.value = link;
      manual.hidden = false;
      status.textContent = '请手动复制下方链接';
      if (document.activeElement === button || document.activeElement === document.body) {
        manual.focus({ preventScroll: true });
      }
    }
  });

  window.addEventListener('hashchange', applySharedStep);
  window.addEventListener('pageshow', applySharedStep);
  applySharedStep();
})();
