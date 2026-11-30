(() => {
  const csrf = () => document.querySelector('meta[name="csrf-token"]')?.content || '';

  // Theme / Appearance (Auto, Light, Dark)
  const systemLight = window.matchMedia('(prefers-color-scheme: light)');
  function applyTheme(mode) {
    const resolvedLight = mode === 'light' || (mode === 'auto' && systemLight.matches);
    document.body.classList.toggle('light', resolvedLight);
    document.querySelectorAll('.appearance-option').forEach((btn) => {
      const check = btn.querySelector('.appearance-check');
      if (check) check.style.visibility = btn.dataset.theme === mode ? 'visible' : 'hidden';
    });
  }
  const savedTheme = localStorage.getItem('theme') || 'dark';
  applyTheme(savedTheme);
  systemLight.addEventListener('change', () => {
    if ((localStorage.getItem('theme') || 'dark') === 'auto') applyTheme('auto');
  });

  document.querySelectorAll('.appearance-option').forEach((btn) => {
    btn.addEventListener('click', () => {
      const mode = btn.dataset.theme;
      localStorage.setItem('theme', mode);
      applyTheme(mode);
    });
  });

  // Toast helper
  let toastTimer;
  window.showToast = (msg) => {
    const t = document.getElementById('app-toast');
    if (!t) return;
    t.textContent = msg;
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { t.hidden = true; }, 2600);
  };

  // Sidebar toggle
  const sidebarBtn = document.getElementById('sidebar-toggle');
  if (localStorage.getItem('sidebarCollapsed') === '1') {
    document.body.classList.add('sidebar-collapsed');
  }
  sidebarBtn?.addEventListener('click', () => {
    document.body.classList.toggle('sidebar-collapsed');
    localStorage.setItem(
      'sidebarCollapsed',
      document.body.classList.contains('sidebar-collapsed') ? '1' : '0'
    );
  });

  // Promo banner dismiss
  const promo = document.getElementById('promo-strip');
  if (promo && localStorage.getItem('bannerDismissed') === '1') {
    promo.hidden = true;
  }
  document.getElementById('promo-close')?.addEventListener('click', () => {
    if (promo) promo.hidden = true;
    localStorage.setItem('bannerDismissed', '1');
  });

  // Dropdown popovers
  function closeAllMenus(exceptId) {
    document.querySelectorAll('.dropdown-menu').forEach((el) => {
      if (el.id !== exceptId) el.hidden = true;
    });
  }

  document.querySelectorAll('[data-menu-toggle]').forEach((trigger) => {
    trigger.addEventListener('click', (e) => {
      e.stopPropagation();
      const targetId = trigger.getAttribute('data-menu-toggle');
      const menu = document.getElementById(targetId);
      if (!menu) return;
      const wasHidden = menu.hidden;
      closeAllMenus(targetId);
      menu.hidden = !wasHidden;
      if (!menu.hidden && targetId === 'notif-menu') loadNotifications();
    });
  });

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.menu-anchor')) closeAllMenus(null);
  });

  // Modals
  window.openModal = (id) => {
    closeAllMenus(null);
    const m = document.getElementById(id);
    if (m) m.hidden = false;
  };
  window.closeModal = (id) => {
    const m = document.getElementById(id);
    if (m) m.hidden = true;
  };

  document.querySelectorAll('[data-open-modal]').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      window.openModal(btn.getAttribute('data-open-modal'));
    });
  });

  document.querySelectorAll('[data-close-modal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      window.closeModal(btn.getAttribute('data-close-modal'));
    });
  });

  document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) backdrop.hidden = true;
    });
  });

  // Notifications
  async function loadNotifications() {
    const list = document.getElementById('notif-list');
    if (!list) return;
    try {
      const res = await fetch('/api/notifications');
      if (!res.ok) return;
      const data = await res.json();
      const badge = document.getElementById('notif-badge');
      if (badge) {
        badge.textContent = data.unread;
        badge.hidden = data.unread === 0;
      }
      if (!data.items.length) {
        list.innerHTML = '<div class="notif-item" style="color:var(--muted)">You are all caught up.</div>';
        return;
      }
      list.innerHTML = data.items.map((n) => `
        <a class="notif-item ${n.is_read ? '' : 'unread'}" href="${n.post_id ? '/post/' + n.post_id : '/profile'}">
          <div>${escapeHtml(n.message)}</div>
          <small style="color:var(--subtle)">${escapeHtml(n.created_at)}</small>
        </a>
      `).join('');
    } catch {}
  }

  document.getElementById('mark-read-btn')?.addEventListener('click', async () => {
    await fetch('/api/notifications/read', {
      method: 'POST',
      headers: { 'X-CSRF-Token': csrf() },
    });
    const badge = document.getElementById('notif-badge');
    if (badge) badge.hidden = true;
    loadNotifications();
  });

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));
  }

  // AJAX Reactions (clap/like, save/bookmark, repost)
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-react-kind]');
    if (btn) {
      e.preventDefault();
      const kind = btn.getAttribute('data-react-kind');
      const id = btn.getAttribute('data-post-id');
      const res = await fetch(`/api/reaction/${kind}/${id}`, {
        method: 'POST',
        headers: { 'X-CSRF-Token': csrf() },
      });
      if (!res.ok) return;
      const data = await res.json();
      const countEl = btn.querySelector('.react-count');
      if (countEl) countEl.textContent = data.count;
      btn.classList.toggle(kind === 'save' ? 'saved' : 'active', data.active);
      if (kind === 'save') window.showToast(data.active ? 'Saved to your Library' : 'Removed from Library');
      if (kind === 'repost') window.showToast(data.active ? 'Reposted to your followers' : 'Repost removed');
    }

    const hideBtn = e.target.closest('[data-hide-post]');
    if (hideBtn) {
      e.preventDefault();
      const id = hideBtn.getAttribute('data-hide-post');
      const res = await fetch(`/api/hide/${id}`, {
        method: 'POST',
        headers: { 'X-CSRF-Token': csrf() },
      });
      if (res.ok) {
        hideBtn.closest('article.feedcard')?.remove();
        window.showToast('Story hidden from your feed');
      }
    }

    const copyBtn = e.target.closest('[data-copy-link]');
    if (copyBtn) {
      e.preventDefault();
      const url = window.location.origin + copyBtn.getAttribute('data-copy-link');
      navigator.clipboard?.writeText(url);
      window.showToast('Story link copied');
    }
  });

  // Daily Editorial Word Game (Play Games modal)
  const WORDS = ['PROSE', 'DRAFT', 'ESSAY', 'WRITE', 'STORY', 'IDEAS', 'QUILL', 'VERSE'];
  let secretWord = WORDS[new Date().getDate() % WORDS.length];
  let guesses = [];
  const gameGrid = document.getElementById('game-grid');
  const gameInput = document.getElementById('game-guess-input');
  const gameStatus = document.getElementById('game-status');

  function renderGame() {
    if (!gameGrid) return;
    gameGrid.innerHTML = '';
    for (let r = 0; r < 6; r++) {
      const row = document.createElement('div');
      row.className = 'game-row';
      const word = guesses[r] || '';
      for (let c = 0; c < 5; c++) {
        const cell = document.createElement('div');
        cell.className = 'game-cell';
        const ch = word[c] || '';
        cell.textContent = ch;
        if (word) {
          if (secretWord[c] === ch) cell.classList.add('correct');
          else if (secretWord.includes(ch)) cell.classList.add('present');
          else cell.classList.add('absent');
        }
        row.appendChild(cell);
      }
      gameGrid.appendChild(row);
    }
  }
  renderGame();

  document.getElementById('game-guess-form')?.addEventListener('submit', (e) => {
    e.preventDefault();
    const val = (gameInput.value || '').trim().toUpperCase();
    if (!/^[A-Z]{5}$/.test(val)) {
      if (gameStatus) gameStatus.textContent = 'Enter a 5-letter word.';
      return;
    }
    if (guesses.length >= 6 || guesses.includes(secretWord)) return;
    guesses.push(val);
    gameInput.value = '';
    renderGame();
    if (val === secretWord) {
      gameStatus.textContent = `Solved in ${guesses.length}/6!`;
    } else if (guesses.length === 6) {
      gameStatus.textContent = `Word was ${secretWord}. Click New Word to play again.`;
    } else {
      gameStatus.textContent = `${6 - guesses.length} tries remaining.`;
    }
  });

  document.getElementById('game-reset-btn')?.addEventListener('click', () => {
    secretWord = WORDS[Math.floor(Math.random() * WORDS.length)];
    guesses = [];
    if (gameStatus) gameStatus.textContent = 'Guess the 5-letter writing word.';
    renderGame();
  });
})();
