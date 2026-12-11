// Contact form: sends to Yv'e's inbox through FormSubmit (formsubmit.co). The address is assembled here
  // rather than written out in the page, so spam bots scanning the HTML don't pick it up.
  // info@tpotdoc.com forwards (Cloudflare Email Routing) to Yv'e and anyone she adds as a helper.
  var INBOX = ['info', 'tpotdoc.com'].join('@');
  var askForm = document.getElementById('ask-form');
  var bibleAddress = document.getElementById('bible-address');
  if (askForm) askForm.querySelectorAll('input[name=bible]').forEach(function (r) {
    r.addEventListener('change', function () { bibleAddress.hidden = askForm.elements.bible.value !== 'need'; });
  });
  if (askForm) askForm.addEventListener('submit', function (e) {
    e.preventDefault();
    var f = askForm.elements;
    var err = document.getElementById('ask-error');
    var send = document.getElementById('ask-send');
    var kind = f.kind.value === 'prayer' ? 'Prayer request' : 'Question';
    var email = f.email.value.trim();
    var message = f.message.value.trim();
    var needsBible = f.bible.value === 'need';
    var addr = ['fullname', 'street', 'city', 'state', 'zip'].map(function (k) { return f[k].value.trim(); });
    err.hidden = true;
    if (needsBible) {
      var missing = ['fullname', 'street', 'city', 'state', 'zip'].filter(function (k, i) { return !addr[i]; })[0];
      if (missing) { err.textContent = 'Please fill in your full mailing address so Yv\'e can send your Bible.'; err.hidden = false; f[missing].focus(); return; }
      if (!/^\d{5}(-\d{4})?$/.test(addr[4])) { err.textContent = 'Please check your ZIP code. It should be 5 digits.'; err.hidden = false; f.zip.focus(); return; }
    }
    if (!message && !needsBible) { err.textContent = 'Please write your message before sending.'; err.hidden = false; f.message.focus(); return; }
    var wantsReply = f.contact.value === 'yes';
    if (wantsReply && !email) { err.textContent = 'Please add your email so Yv\'e can reply, or choose “No reply needed.”'; err.hidden = false; f.email.focus(); return; }
    if (email && !f.email.checkValidity()) { err.textContent = 'That email address doesn\'t look complete. Please check it.'; err.hidden = false; f.email.focus(); return; }
    if (f._honey.value) return;
    var name = f.name.value.trim() || 'Someone';
    var payload = {
      _subject: 'TPOT DOC ' + kind.toLowerCase() + ' from ' + name + ' (' + f.topic.value + ')',
      _template: 'table',
      // FormSubmit's captcha is a separate page that only ordinary (page-loading) form posts can show. This form sends in
      // the background through the /ajax/ address, which can't show it, so it stays off; the hidden _honey field (checked
      // above) is the spam trap. A real captcha would mean the form leaving the page, or a different form service.
      _captcha: 'false',
      'Type': kind,
      'Name': name,
      'Email': email || '(not given)',
      'Contact me': wantsReply ? 'Yes, please reply' : 'No reply needed',
      'Topic': f.topic.value,
      'Message': message || '(no message)',
      'Bible': needsBible ? 'Needs a Bible' : (f.bible.value === 'have' ? 'Has a Bible' : '(not answered)'),
      'Sent from': location.href
    };
    if (needsBible) {
      payload._subject += ' + free Bible request';
      payload['Mail Bible to'] = addr[0] + ', ' + addr[1] + ', ' + addr[2] + ', ' + addr[3].toUpperCase() + ' ' + addr[4];
    }
    if (email && wantsReply) payload._replyto = email;
    send.disabled = true; send.textContent = 'Sending…';
    fetch('https://formsubmit.co/ajax/' + INBOX, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify(payload)
    }).then(function (r) { return r.json().then(function (d) { if (!r.ok || String(d.success) !== 'true') throw new Error(d.message || 'failed'); }); })
      .then(function () {
        askForm.querySelectorAll('input:not([type=radio]), textarea').forEach(function (el) { el.value = ''; });
        document.getElementById('ask-thanks').hidden = false;
        if (needsBible) document.getElementById('ask-thanks').insertAdjacentHTML('beforeend', ' Your Bible request is in, and Yv\'e will mail it to the address you gave.');
        send.textContent = 'Sent';
      })
      .catch(function () {
        err.textContent = 'Your message didn\'t go through. Please check your connection and try again in a minute.';
        err.hidden = false;
        send.disabled = false; send.textContent = 'Send message';
      });
  });

  var faqSearch = document.getElementById('faq-q');
  if (faqSearch) faqSearch.addEventListener('input', function (e) {
    var q = e.target.value.trim().toLowerCase();
    var shown = 0;
    document.querySelectorAll('#faq-list .faq-item').forEach(function (item) {
      var hit = !q || item.textContent.toLowerCase().indexOf(q) !== -1;
      item.hidden = !hit;
      if (hit) shown++;
    });
    document.getElementById('faq-empty').hidden = shown > 0;
  });

  // Menu (the three-line button): it opens without this script; this closes it after a link is chosen,
  // on Escape, or on a tap outside, and keeps the open list within the screen so it can scroll.
  var menu = document.querySelector('details.menu');
  if (menu) {
    var menuNav = menu.querySelector('nav');
    menu.addEventListener('toggle', function () {
      if (menu.open) menuNav.style.maxHeight = Math.max(240, window.innerHeight - menuNav.getBoundingClientRect().top - 12) + 'px';
    });
    menuNav.addEventListener('click', function (e) { if (e.target.closest('a')) menu.open = false; });
    document.addEventListener('click', function (e) { if (menu.open && !menu.contains(e.target)) menu.open = false; });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary').focus(); }
    });
  }

  // Start here: the stairway. The couple turn from the "dead works" gravestone, climb step 1 into the
  // Repentance classroom, review with notepads, then step up. Progress is kept in this browser only.
  (function () {
    var jr = document.getElementById('jr');
    if (!jr) return;
    var KEY = 'tpotdoc-journey';
    var state = { done: [], slide: 0, board: 'green', started: false };
    try { var saved = JSON.parse(localStorage.getItem(KEY) || 'null'); if (saved) for (var k in saved) state[k] = saved[k]; } catch (e) {}
    function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var WAIT = still ? 0 : 1150;

    var links = [].map.call(jr.parentNode.querySelectorAll('.jr-list a'), function (a) { return a.getAttribute('href'); });
    var STEPS = [['Repentance'], ['Faith'], ['Baptisms'], ['Laying on', 'of hands'], ['Resurrection'], ['Eternal', 'judgment']];
    // Board lessons, shortened from Yv'e's Repentance lesson.
    var SLIDES = [
      ['What is repentance?', 'Repentance means changing your mind about sin and about God, and letting that change turn your whole life around.', ''],
      ['The Greek word: metanoia', 'Meta means “after” or “change.” Noeō means “to think.” Put together: to think differently afterward.', 'Strong’s G3341'],
      ['1. We see it differently', 'God opens our eyes, and we agree with Him that sin is wrong.', ''],
      ['2. We feel it', 'A real, godly sorrow over sin. It is not shame that crushes us. It is sorrow that leads us to God.', '“For godly sorrow worketh repentance to salvation” · 2 Corinthians 7:10'],
      ['3. We turn around', 'We stop walking away from God and start walking with Him.', ''],
      ['What are dead works?', 'Anything that cannot give life: the sins we used to live in, and our own efforts to earn God’s approval. Our new life comes from Jesus.', 'Hebrews 9:14'],
      ['Fruit that fits repentance', 'Real repentance shows in how we live, as the Holy Spirit grows His fruit in us.', '“Bring forth therefore fruits meet for repentance.” · Matthew 3:8'],
      ['The good news', 'Repentance is not a punishment. It is a doorway. When we turn to God, He forgives and He refreshes.', '“If we confess our sins, he is faithful and just to forgive us our sins” · 1 John 1:9']
    ];
    // Notepads: questions drafted by Claude; answers from Yv'e's lesson.
    var PADS = [
      ['What does repentance mean?', 'Changing my mind about sin and God, and turning my whole life around.'],
      ['What is the first thing that happens?', 'I see it differently. Sin is wrong.'],
      ['Is godly sorrow the same as shame?', 'No. Godly sorrow leads me to God.'],
      ['What are dead works?', 'Anything that can’t give life: old sins, and trying to earn God’s approval.'],
      ['What does God do when I turn to Him?', 'He forgives me, cleanses me and refreshes me.']
    ];

    var NS = 'http://www.w3.org/2000/svg';
    var stepsG = document.getElementById('jr-steps');
    var couple = document.getElementById('jr-couple');
    var hint = document.getElementById('jr-hint');
    var stage = document.getElementById('jr-stage'), room = document.getElementById('jr-room'), review = document.getElementById('jr-review');
    var goBtn = document.getElementById('jr-go'), resetBtn = document.getElementById('jr-reset');
    function el(tag, attrs, text) { var n = document.createElementNS(NS, tag); for (var a in attrs) n.setAttribute(a, attrs[a]); if (text) n.textContent = text; return n; }
    function stepTop(i) { return 420 - (i + 1) * 56; }
    function stepX(i) { return 190 + i * 76; }

    STEPS.forEach(function (lines, i) {
      var g = el('g', { 'class': 'jr-step', tabindex: '0', role: 'button', 'aria-label': (i + 1) + ': ' + lines.join(' ') });
      g.appendChild(el('rect', { x: stepX(i), y: stepTop(i), width: 76, height: 420 - stepTop(i), rx: 3 }));
      g.appendChild(el('text', { 'class': 'num', x: stepX(i) + 10, y: stepTop(i) + 24 }, String(i + 1)));
      g.appendChild(el('text', { 'class': 'check', x: stepX(i) + 58, y: stepTop(i) + 22 }, ''));
      lines.forEach(function (t, j) { g.appendChild(el('text', { x: stepX(i) + 38, y: stepTop(i) + 42 + j * 14, 'text-anchor': 'middle' }, t)); });
      g.addEventListener('click', function () { choose(i); });
      g.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(i); } });
      stepsG.appendChild(g);
    });

    function place(x, y) { couple.style.transform = 'translate(' + x + 'px,' + y + 'px)'; }
    function standAt(level) { // level -1 = at the gravestone, 0..5 = on that step
      if (level < 0) place(150, 420); else place(stepX(level) + 38, stepTop(level));
    }
    function walk(level, then) {
      couple.classList.add('walking'); couple.classList.remove('face-left');
      standAt(level);
      setTimeout(function () { couple.classList.remove('walking'); if (then) then(); }, WAIT);
    }
    function level() { return state.done.length ? Math.max.apply(null, state.done) : -1; }
    function paint() {
      var lv = level();
      [].forEach.call(stepsG.children, function (g, i) {
        var done = state.done.indexOf(i) !== -1;
        g.classList.toggle('done', done); g.classList.toggle('next', i === lv + 1);
        g.querySelector('.check').textContent = done ? '✓' : '';
      });
      resetBtn.hidden = !state.started;
      if (state.done.indexOf(0) !== -1) {
        hint.innerHTML = 'Repentance is done! Tap <strong>2 · Faith</strong> to keep climbing.';
        goBtn.textContent = 'Step up to Faith';
      } else if (state.started) {
        hint.innerHTML = 'Welcome back! You were in the Repentance classroom, on board ' + (state.slide + 1) + ' of ' + SLIDES.length + '.';
        goBtn.textContent = 'Pick up where I left off';
      } else {
        hint.innerHTML = 'They are standing at the stone of dead works. Tap <strong>1 · Repentance</strong> to turn around.';
        goBtn.textContent = 'Turn around: start Repentance';
      }
    }
    function show(which) {
      stage.hidden = which !== stage; room.hidden = which !== room; review.hidden = which !== review;
      jr.scrollIntoView({ behavior: still ? 'auto' : 'smooth', block: 'start' });
      if (which !== stage) { var b = which.querySelector('.btn.start'); if (b) b.focus({ preventScroll: true }); }
    }

    function choose(i) {
      if (i === 0) {
        state.started = true; save();
        walk(0, function () { show(room); drawSlide(); });
      } else {
        walk(Math.min(i, level() + 1), function () {
          hint.innerHTML = 'The ' + STEPS[i].join(' ') + ' classroom is still being built. For now, <a href="' + links[i] + '">read the ' + STEPS[i].join(' ') + ' lesson</a>.';
        });
      }
    }
    goBtn.addEventListener('click', function () { choose(state.done.indexOf(0) !== -1 ? 1 : 0); });
    resetBtn.addEventListener('click', function () {
      state = { done: [], slide: 0, board: state.board, started: false }; save();
      couple.classList.add('face-left'); standAt(-1); paint();
    });

    // Classroom
    var board = document.getElementById('jr-board');
    var colorBtns = jr.querySelectorAll('[data-board]:not(.jr-board)');
    function setBoard(c) {
      state.board = c; board.setAttribute('data-board', c); save();
      [].forEach.call(colorBtns, function (b) { b.setAttribute('aria-checked', b.getAttribute('data-board') === c ? 'true' : 'false'); });
    }
    [].forEach.call(colorBtns, function (b) { b.addEventListener('click', function () { setBoard(b.getAttribute('data-board')); }); });
    setBoard(state.board);
    var nextBtn = document.getElementById('jr-next'), prevBtn = document.getElementById('jr-prev');
    function drawSlide() {
      var s = SLIDES[state.slide];
      document.getElementById('jr-count').textContent = 'Board ' + (state.slide + 1) + ' of ' + SLIDES.length;
      document.getElementById('jr-slide-title').textContent = s[0];
      document.getElementById('jr-slide-text').textContent = s[1];
      document.getElementById('jr-slide-ref').textContent = s[2];
      prevBtn.textContent = state.slide === 0 ? 'Leave the classroom' : 'Back';
      nextBtn.textContent = state.slide === SLIDES.length - 1 ? 'Finish: review together' : 'Next';
    }
    nextBtn.addEventListener('click', function () {
      if (state.slide < SLIDES.length - 1) { state.slide++; save(); drawSlide(); }
      else { pad = 0; drawPad(); show(review); }
    });
    prevBtn.addEventListener('click', function () {
      if (state.slide > 0) { state.slide--; save(); drawSlide(); }
      else { paint(); show(stage); }
    });

    // Notepad review
    var pad = 0, showBtn = document.getElementById('jr-show'), padNext = document.getElementById('jr-pad-next');
    var answer = document.getElementById('jr-a');
    function drawPad() {
      document.getElementById('jr-q').textContent = PADS[pad][0];
      answer.textContent = PADS[pad][1];
      answer.classList.add('jr-hidden-answer'); answer.setAttribute('aria-hidden', 'true');
      showBtn.hidden = false;
      document.getElementById('jr-pad-count').textContent = 'Notepad ' + (pad + 1) + ' of ' + PADS.length;
      padNext.textContent = pad === PADS.length - 1 ? 'Done! Step up' : 'Next notepad';
    }
    showBtn.addEventListener('click', function () {
      answer.classList.remove('jr-hidden-answer'); answer.removeAttribute('aria-hidden'); showBtn.hidden = true;
    });
    padNext.addEventListener('click', function () {
      if (pad < PADS.length - 1) { pad++; drawPad(); return; }
      if (state.done.indexOf(0) === -1) state.done.push(0);
      state.slide = 0; save(); paint(); show(stage);
      setTimeout(function () { walk(1, function () {
        hint.innerHTML = 'They stepped up to <strong>Faith</strong>! That classroom is still being built. For now, <a href="' + links[1] + '">read the Faith lesson</a>.';
      }); }, still ? 0 : 500);
    });

    // Starting position
    var lv = level();
    if (lv < 0) { couple.classList.add('face-left'); standAt(-1); } else standAt(lv);
    paint();
    jr.setAttribute('data-ready', 'yes');
  })();
