const KEY = 'nahj_settings';
const DEF = { newView: true, showLit: true, statsLit: true, sortLessons: true, statsHidden: false, showEmpty: false };
const inputs = Array.from(document.querySelectorAll('input[data-k]'));

function paint(s) { inputs.forEach(i => { i.checked = !!s[i.dataset.k]; }); }

chrome.storage.local.get(KEY, r => paint(Object.assign({}, DEF, r[KEY] || {})));

inputs.forEach(i => i.addEventListener('change', () => {
  chrome.storage.local.get(KEY, r => {
    const cur = r[KEY] || {};
    cur[i.dataset.k] = i.checked;
    chrome.storage.local.set({ [KEY]: cur });
  });
}));

chrome.storage.onChanged.addListener((c, area) => {
  if (area === 'local' && c[KEY]) paint(Object.assign({}, DEF, c[KEY].newValue || {}));
});

const resetBtn = document.getElementById('resetManual');
const geminiKey = document.getElementById('geminiKey');
const runAi = document.getElementById('runAi');
chrome.storage.local.get([KEY, 'nahj_gemini_key'], r => {
  geminiKey.value = r.nahj_gemini_key || '';
});
geminiKey.addEventListener('change', () => chrome.storage.local.set({ nahj_gemini_key: geminiKey.value.trim() }));
runAi.addEventListener('click', async () => {
  const key = geminiKey.value.trim();
  if (!key) {
    runAi.textContent = 'أدخل مفتاح Gemini أولًا';
    return;
  }
  chrome.storage.local.set({ nahj_gemini_key: key });
  runAi.textContent = 'جارٍ التصنيف…';
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || !tab.id) {
    runAi.textContent = 'افتح موقع نهج الأزهر أولًا';
    return;
  }
  chrome.tabs.sendMessage(tab.id, { type: 'nahj-ai-classify' }, response => {
    if (chrome.runtime.lastError) runAi.textContent = 'تعذر التواصل مع الصفحة';
    else runAi.textContent = response?.message || 'تم إرسال طلب التصنيف';
  });
});
let sure = false;
resetBtn.addEventListener('click', () => {
  if (!sure) {
    sure = true;
    resetBtn.classList.add('sure');
    resetBtn.textContent = 'اضغط مرة أخرى للتأكيد';
    setTimeout(() => { sure = false; resetBtn.classList.remove('sure'); resetBtn.textContent = 'مسح تصنيفاتى اليدوية'; }, 3000);
    return;
  }
  chrome.storage.local.get(KEY, r => {
    const cur = r[KEY] || {};
    cur.manualL = {}; cur.customSubjects = {}; cur.customLec = {};
    chrome.storage.local.set({ [KEY]: cur });
  });
  sure = false;
  resetBtn.classList.remove('sure');
  resetBtn.textContent = '✅ تم المسح';
  setTimeout(() => { resetBtn.textContent = 'مسح تصنيفاتى اليدوية'; }, 1500);
});
