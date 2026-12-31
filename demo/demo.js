// Recorded demo: replays saved GEMMA responses. No model or server is called.
(function () {
  const realFetch = window.fetch.bind(window);
  const loaded = realFetch('/recordings/recordings.json').then(r => r.json());
  const patients = [];
  let samples = [];
  let current = null;

  const reply = (body, status = 200) => new Response(JSON.stringify(body), {
    status, headers: { 'Content-Type': 'application/json' },
  });

  window.fetch = async (url, opts = {}) => {
    const path = String(url).split('?')[0];
    const method = (opts.method || 'GET').toUpperCase();
    // PDF and Excel downloads are static files (see vercel.json rewrites).
    if (!path.startsWith('/api/') || /^\/api\/export\/(pdf|excel)\//.test(path)) {
      return realFetch(url, opts);
    }
    await loaded;
    if (path === '/api/shifts/start') {
      return reply({ id: 'demo-shift', bhw_name: JSON.parse(opts.body).bhw_name });
    }
    if (path === '/api/triage' || path === '/api/triage/image') {
      if (!current) return reply({ detail: 'Pick a sample patient first.' }, 400);
      await new Promise(done => setTimeout(done, 1500));
      const refined = (opts.body.get('followup_answers') || '{}') !== '{}';
      return reply(refined ? current.refined : current.initial);
    }
    if (path === '/api/patients' && method === 'POST') {
      if (!patients.some(p => p.id === current.patient.id)) patients.push({ ...current.patient });
      return reply(current.patient);
    }
    if (path === '/api/patients') return reply(patients);
    const status = path.match(/^\/api\/patients\/(\d+)\/status$/);
    if (status) {
      const patient = patients.find(p => p.id === Number(status[1]));
      if (patient) patient.status = JSON.parse(opts.body).status;
      return reply(patient || {});
    }
    if (path.startsWith('/api/export/enrichment-status/')) return reply({ ready: true });
    if (path === '/api/shifts/end') return reply({});
    return reply({ detail: 'This feature is switched off in the recorded demo.' }, 503);
  };

  const byId = id => document.getElementById(id);

  function setField(id, value) {
    const el = byId(id);
    if (!el) return;
    el.value = value;
    el.readOnly = true;
  }

  async function pick(key) {
    current = samples.find(s => s.case.key === key) || null;
    state.capturedImageFile = null;
    state.capturedImagePath = null;
    state.followupQA = {};
    byId('demo-photo').hidden = true;
    byId('image-findings-card').classList.add('hidden');
    if (!current) return;
    const c = current.case;
    const [sys, dia] = c.bp ? c.bp.split('/') : ['', ''];
    Object.entries({
      'input-name': c.name, 'input-age': c.age, 'input-address': 'Sample only',
      'input-bp-sys': sys, 'input-bp-dia': dia, 'input-temp': c.temp,
      'input-hr': c.hr, 'input-spo2': c.spo2, 'input-complaint': c.complaint,
    }).forEach(([id, value]) => setField(id, value));
    const sex = document.querySelector(`input[name="sex"][value="${c.sex}"]`);
    if (sex) sex.click();
    if (c.photo) {
      const src = `/recordings/photos/${c.photo}.jpg`;
      const blob = await (await realFetch(src)).blob();
      state.capturedImageFile = new File([blob], 'photo.jpg', { type: blob.type });
      byId('demo-photo').src = src;
      byId('demo-photo').hidden = false;
    }
  }

  const realSubmit = window.submitTriage;
  window.submitTriage = () => (current ? realSubmit() : showError('Pick a sample patient first.'));

  const realClear = window.clearIntakeForm;
  window.clearIntakeForm = () => {
    realClear();
    current = null;
    const select = byId('demo-pick');
    if (select) select.value = '';
    if (byId('demo-photo')) byId('demo-photo').hidden = true;
  };

  const realRender = window.renderTriageResult;
  window.renderTriageResult = result => {
    realRender(result);
    (current?.case.answers || []).forEach((answer, i) => setField(`fq-answer-${i}`, answer));
  };

  loaded.then(data => {
    samples = data.samples;
    const card = document.createElement('div');
    card.className = 'm-4 p-4 bg-white rounded-2xl border-2 border-navy';
    card.innerHTML = `
      <label for="demo-pick" class="block text-lg font-bold text-navy mb-2">Pick a sample patient</label>
      <select id="demo-pick" class="w-full border-2 border-gray-200 rounded-xl px-3 h-12 text-base">
        <option value="">Choose one...</option>
      </select>
      <img id="demo-photo" alt="Sample patient photo" class="mt-3 rounded-xl max-h-48" hidden />
      <p class="text-xs text-gray-500 mt-2" ${data.credits.length ? "" : "hidden"}>Photo credit: ${data.credits.join("<br>")}</p>`;
    byId('screen-intake').prepend(card);
    const select = byId('demo-pick');
    samples.forEach(s => select.add(new Option(s.case.label, s.case.key)));
    select.addEventListener('change', () => pick(select.value));
  });
})();
