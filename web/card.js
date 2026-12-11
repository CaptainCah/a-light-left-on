(() => {
  'use strict';
  const pristine = document.documentElement.cloneNode(true);
  const byId = id => document.getElementById(id);
  const defaultMessage = '路上慢慢走。\n到家说一声。';
  const segmenter = typeof Intl.Segmenter === 'function' ? new Intl.Segmenter('zh', { granularity: 'grapheme' }) : null;
  const letters = text => segmenter ? Array.from(segmenter.segment(text), part => part.segment) : Array.from(text);
  const card = byId('card');
  const editor = byId('editor');
  const field = byId('message');
  const status = byId('status');
  const linkField = byId('manual-link');
  const linkButton = byId('copy-link');
  const art = byId('art');
  const switchButton = byId('switch');
  const pageIsOnline = location.protocol === 'https:' && !['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);

  byId('media-links').hidden = !pageIsOnline;

  function validate(value) {
    if (typeof value !== 'string' || value.length > 640) return null;
    const clean = value.replace(/\r\n?/g, '\n').replace(/[\x00-\x09\x0b-\x1f\x7f]/g, ' ').trim();
    if (!clean || clean.split('\n').length > 4 || letters(clean).length > 72) return null;
    return clean;
  }

  function incoming() {
    try {
      if (location.hash.length <= 9000) {
        const fragment = new URLSearchParams(location.hash.slice(1));
        const note = validate(fragment.get('m'));
        if (note) return note;
      }
      return validate(JSON.parse(byId('letter-data').textContent).message) || defaultMessage;
    } catch { return defaultMessage; }
  }

  const receivedMessage = incoming();
  let draft = receivedMessage;
  function toggleLight() {
    const lit = card.dataset.light !== 'on';
    card.dataset.light = lit ? 'on' : 'off';
    for (const button of [switchButton, art]) button.setAttribute('aria-pressed', String(lit));
    art.setAttribute('aria-label', lit ? '看看熄灯时的窗' : '点亮画里的窗');
    byId('dark-art').alt = lit ? '窗户亮起，猫坐在窗边，金色的光映在雨后的石板路上。' : '夜里的临水老街。雨水顺着瓦檐落下。';
    byId('switch-text').textContent = lit ? '再看一眼夜色' : '点亮这扇窗';
    byId('reading').textContent = lit ? receivedMessage : '雨停了。\n抬头，看看那扇窗。';
  }
  art.addEventListener('click', toggleLight);
  switchButton.addEventListener('click', toggleLight);

  function updateCount() {
    byId('count').textContent = letters(field.value).length + ' / 72';
    field.removeAttribute('aria-invalid');
    status.textContent = '';
    linkField.hidden = true;
  }
  byId('write').addEventListener('click', () => {
    field.value = draft;
    updateCount();
    editor.showModal();
    field.focus({ preventScroll: true });
    field.setSelectionRange(0, field.value.length);
  });
  byId('close').addEventListener('click', () => editor.close());
  editor.addEventListener('close', () => { draft = field.value; byId('write').focus({ preventScroll: true }); });
  editor.addEventListener('click', event => {
    if (event.target !== editor) return;
    const box = editor.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) editor.close();
  });
  field.addEventListener('input', updateCount);

  function currentDraft() {
    const note = validate(field.value);
    if (note !== null) return note;
    status.textContent = !field.value.trim() ? '先写一句想留给对方的话。' : '请把留言写在 4 行、72 个字以内。';
    field.setAttribute('aria-invalid', 'true');
    field.focus();
    return null;
  }

  function download(blob, filename) {
    const url = URL.createObjectURL(blob);
    const anchor = Object.assign(document.createElement('a'), { href: url, download: filename });
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }

  byId('save-html').addEventListener('click', () => {
    const note = currentDraft();
    if (!note) return;
    const copy = pristine.cloneNode(true);
    copy.querySelector('#letter-data').textContent = JSON.stringify({ message: note }).replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026');
    const blob = new Blob(['<!doctype html>\n', copy.outerHTML], { type: 'text/html;charset=utf-8' });
    download(blob, '给你留了灯.html');
    status.textContent = '互动卡已生成。把 HTML 文件发给对方，用浏览器打开。';
  });

  function shareURL(note) {
    const url = new URL(location.href);
    url.search = '';
    url.hash = new URLSearchParams({ m: note }).toString();
    return url.href;
  }
  if (pageIsOnline) {
    linkButton.hidden = false;
    linkButton.className = 'primary';
    linkButton.parentElement.prepend(linkButton);
    byId('save-png').className = 'secondary';
    byId('write').lastChild.textContent = ' 写信转寄';
    byId('instructions').textContent = '最多 72 个字，4 行。把链接发给对方，就能点灯读信。也可以保存图片或离线互动卡。';
  }
  linkButton.addEventListener('click', async () => {
    const note = currentDraft();
    if (!note) return;
    const url = shareURL(note);
    try {
      await navigator.clipboard.writeText(url);
      status.textContent = '链接已复制。寄给你想念的人吧。';
    } catch {
      linkField.hidden = false;
      linkField.value = url;
      linkField.focus();
      linkField.select();
      status.textContent = '请复制上面选中的链接。';
    }
  });

  function wrap(context, note, maxWidth) {
    const result = [];
    for (const paragraph of note.split('\n')) {
      let line = '';
      for (const symbol of letters(paragraph)) {
        if (line && context.measureText(line + symbol).width > maxWidth) {
          result.push(line);
          line = '';
        }
        line += symbol;
      }
      result.push(line);
    }
    return result;
  }

  async function renderImage(note) {
    const img = byId('lit-art');
    await Promise.all([img.decode(), document.fonts.ready]);
    const canvas = document.createElement('canvas');
    canvas.width = 1080;
    const context = canvas.getContext('2d');
    if (!context) throw new Error('Canvas unavailable');
    const song = '"Letter Song","Songti SC","Noto Serif CJK SC","Noto Serif SC","SimSun",serif';
    const bodyFont = '36px ' + song;
    context.font = bodyFont;
    const lines = wrap(context, note, 900);
    const panelTop = 1180;
    const messageBaseline = panelTop + 197;
    canvas.height = messageBaseline + (lines.length - 1) * 58 + 78;
    context.fillStyle = '#f5efdf';
    context.fillRect(0, 0, canvas.width, canvas.height);
    const box = { x: 32, y: 32, width: 1016, height: panelTop - 32 };
    const scale = Math.max(box.width / img.naturalWidth, box.height / img.naturalHeight);
    const visibleW = box.width / scale;
    const visibleH = box.height / scale;
    const cropY = (img.naturalHeight - visibleH) * .45;
    context.drawImage(img, (img.naturalWidth - visibleW) / 2, cropY, visibleW, visibleH, box.x, box.y, box.width, box.height);
    context.fillStyle = '#192e33';
    context.font = '500 65px ' + song;
    context.fillText('给你留了灯。', 76, panelTop + 103);
    context.textAlign = 'right';
    context.fillStyle = '#77413a';
    context.font = 'italic 29px Georgia,serif';
    context.fillText('A light left on', 1002, panelTop + 98);
    context.strokeStyle = '#b1a99a';
    context.beginPath();
    context.moveTo(78, panelTop + 131);
    context.lineTo(1001, panelTop + 131);
    context.stroke();
    context.textAlign = 'left';
    context.fillStyle = '#21383b';
    context.font = bodyFont;
    lines.forEach((line, index) => context.fillText(line, 78, messageBaseline + index * 58));
    return new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('PNG unavailable')), 'image/png'));
  }
  byId('save-png').addEventListener('click', async event => {
    const note = currentDraft();
    if (!note) return;
    const button = event.currentTarget;
    button.disabled = true;
    try {
      download(await renderImage(note), '给你留了灯.png');
      status.textContent = '图片已生成，可以直接发给对方。';
    } catch {
      status.textContent = '浏览器没能生成图片。请重新打开试试，也可以保存互动卡。';
    } finally { button.disabled = false; }
  });
})();
