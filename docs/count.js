(function () {
  var KEY = 'tpotdoc-dontcount', q = location.search, skip = false, note = '';
  try {
    if (/[?&]dontcount\b/.test(q)) { localStorage.setItem(KEY, '1'); note = 'This device will not be counted in the tpotdoc.com visitor numbers.'; }
    else if (/[?&]count\b/.test(q)) { localStorage.removeItem(KEY); note = 'This device will be counted in the visitor numbers again.'; }
    skip = localStorage.getItem(KEY) === '1';
  } catch (e) {}
  if (note) document.addEventListener('DOMContentLoaded', function () {
    var d = document.createElement('div');
    d.setAttribute('role', 'status');
    d.textContent = note;
    d.style.cssText = 'position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:999;background:#1f2a5a;color:#fff;padding:12px 18px;border-radius:6px;font:15px/1.4 system-ui,sans-serif;max-width:90vw;text-align:center';
    document.body.appendChild(d);
    setTimeout(function () { d.remove(); }, 8000);
  });
  if (skip || !/(^|\.)tpotdoc\.com$/.test(location.hostname)) return;
  var s = document.createElement('script');
  s.defer = true;
  s.src = 'https://static.cloudflareinsights.com/beacon.min.js';
  s.setAttribute('data-cf-beacon', '{"token": "68a88602d3054c4ab0100cb75be105e6"}');
  document.head.appendChild(s);
})();
