(function () {
  const WHO_LABELS = {
    exec: 'Executives',
    cio: 'CIO / CTO',
    finops: 'FinOps',
    sre: 'SRE & Platform',
    arch: 'Architects'
  };

  const DD = {
    steps: 0,
    onStep: null,

    go(target) {
      window.parent.postMessage({ type: 'goto', target }, '*');
    },

    initChrome() {
      const whoAttr = document.body.dataset.who;
      if (whoAttr) {
        const bar = document.createElement('div');
        bar.className = 'who-bar in1';
        whoAttr.split(',').map(s => s.trim()).filter(Boolean).forEach(role => {
          const span = document.createElement('span');
          span.className = 'who ' + role;
          span.textContent = WHO_LABELS[role] || role;
          bar.appendChild(span);
        });
        document.body.appendChild(bar);
      }

      const footText = document.body.dataset.foot;
      if (footText !== undefined) {
        const foot = document.createElement('div');
        foot.className = 'foot';
        foot.innerHTML =
          '<span class="wm">COMPETITIVE BRIEFING · THIRD-PARTY ANALYSIS, PUBLIC LIST SOURCES ONLY</span>' +
          '<span>' + footText + '</span>';
        document.body.appendChild(foot);
      }

      document.querySelectorAll('[data-d]').forEach(el => {
        const idx = parseFloat(el.dataset.d || '0');
        el.style.animation = `rise .58s ${(0.22 + idx * 0.09).toFixed(2)}s var(--ease) both`;
      });
    },

    dots(svg, cols = 15, rows = 16) {
      if (!svg) return;
      const ns = 'http://www.w3.org/2000/svg';
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const circle = document.createElementNS(ns, 'circle');
          circle.setAttribute('cx', String(40 + c * 40));
          circle.setAttribute('cy', String(44 + r * 42));
          circle.setAttribute('r', '1.4');
          const op = (0.08 + ((c + r) % 4) * 0.06).toFixed(2);
          circle.setAttribute('fill', `rgba(201,178,242,${op})`);
          svg.appendChild(circle);
        }
      }
    },

    count() {
      document.querySelectorAll('[data-count]').forEach(el => {
        const end = parseFloat(el.dataset.count);
        const prefix = el.dataset.prefix || '';
        const suffix = el.dataset.suffix || '';
        const decimals = parseInt(el.dataset.decimals || '0', 10);
        const dur = 680;
        const t0 = performance.now();
        function tick(now) {
          const p = Math.min(1, (now - t0) / dur);
          const ease = 1 - Math.pow(1 - p, 3);
          const val = end * ease;
          el.textContent = prefix + val.toLocaleString('en-US', {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals
          }) + suffix;
          if (p < 1) requestAnimationFrame(tick);
        }
        requestAnimationFrame(tick);
      });
    }
  };

  window.DD = DD;

  document.addEventListener('DOMContentLoaded', () => {
    DD.initChrome();
    DD.count();

    const stepEls = Array.from(document.querySelectorAll('[data-step]'));
    const maxStep = stepEls.reduce((m, el) => Math.max(m, parseInt(el.dataset.step || '0', 10)), 0);
    DD.steps = parseInt(document.body.dataset.steps || String(maxStep), 10) || 0;

    window.parent.postMessage({ type: 'ready', steps: DD.steps }, '*');
  });

  window.addEventListener('keydown', e => {
    const tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : '';
    if (tag === 'input' || tag === 'select' || tag === 'textarea') {
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight' || e.key === 'ArrowUp' || e.key === 'ArrowDown') {
        return;
      }
    }
    const forwardKeys = [
      'ArrowRight', 'ArrowLeft', ' ', 'PageDown', 'PageUp', 'Home', 'End',
      'g', 'G', 'n', 'N', 'p', 'P', 'l', 'L', 'd', 'D', 'c', 'C',
      't', 'T', 'r', 'R', '+', '=', '-', '_', 'f', 'F', 'h', 'H', '?', 'Escape'
    ];
    if (forwardKeys.includes(e.key)) {
      e.preventDefault();
      window.parent.postMessage({
        type: 'key',
        key: e.key,
        shift: e.shiftKey,
        meta: e.metaKey || e.ctrlKey
      }, '*');
    }
  });

  window.addEventListener('message', e => {
    const m = e.data || {};
    if (m.type === 'density') {
      document.documentElement.dataset.density = String(m.v);
    } else if (m.type === 'step') {
      document.querySelectorAll('[data-step]').forEach(el => {
        el.classList.toggle('on', parseInt(el.dataset.step || '0', 10) <= m.i);
      });
      if (typeof DD.onStep === 'function') DD.onStep(m.i);
    }
  });
})();
