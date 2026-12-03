// In-memory stand-in for Supabase, for testing the screens only (dummy data, no real passwords).
// The real rules live in setup.sql; this copy follows them closely enough to click through every screen.
(function () {
  const U = [
    {id: 'u1', email: 'admin@demo.my', name: 'Demo Admin', funcs: ['fill', 'check', 'verify', 'admin'], active: true},
    {id: 'u2', email: 'ali@mic.gfbfood.com', name: 'Ali bin Abu', funcs: ['fill'], active: true},
    {id: 'u3', email: 'siti@mic.gfbfood.com', name: 'Siti QC', funcs: ['fill', 'check'], active: true},
    {id: 'u4', email: 'farah@demo.my', name: 'Farah Exec', funcs: ['fill', 'check', 'verify'], active: true},
    {id: 'u5', email: 'bala@mic.gfbfood.com', name: 'Bala Krishnan', funcs: ['fill'], active: true, listed: false}
  ];
  const DB = {users: U, tpls: [], insp: [], log: [], ctr: {}, del: []};
  window.__DB = DB;
  let me = null, n = 0;
  const today = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
  const E = m => { throw {message: m}; };
  const rk = () => !me || !me.active ? 0 : me.funcs.includes('admin') ? 4 : me.funcs.includes('verify') ? 3 : me.funcs.includes('check') ? 2 : 1;
  const has = x => me && me.active && me.funcs.includes(x);
  const need = r => { if (!me) E('Sila log masuk / Please sign in'); if (rk() < r) E('Akaun anda tidak dibenarkan untuk tindakan ini / Your account is not allowed to do this'); };
  const isNg = x => x.c === 'ng' || x.p === 'n';
  const hands = r => [...new Set([r.done_by].concat(Object.values(r.items).map(x => x.by).filter(Boolean)))];
  const rj = (r, full) => { const o = Object.assign({}, r); o.hands = hands(r); const nm = []; Object.values(r.items).sort((x, y) => (x.at || '') < (y.at || '') ? -1 : 1).forEach(x => { if (x.bn && !nm.includes(x.bn)) nm.push(x.bn); }); o.done_names = nm; o.rv_pending = Object.values(r.items).filter(x => isNg(x) && !x.rv).length; o.rv_hold = Object.values(r.items).filter(x => x.rv && x.rv.d === 'hold').length; if (!full) { delete o.items; delete o.refs; } return o; };
  const findR = id => { for (const i of DB.insp) { const r = i.rounds.find(x => x.id === id); if (r) return [i, r]; } E('Pusingan tidak dijumpai / Round not found'); };
  const lg = (act, i, detail) => DB.log.push({at: new Date().toISOString(), name: me.name, act, insp: i && i.id, detail});
  const F = {
    mic_me(a) { if (!me) E('Please sign in'); if (a.p_name && !me.named) { me.name = a.p_name; me.named = true; } return {id: me.id, name: me.name, login: me.email.replace('@mic.gfbfood.com', ''), funcs: me.funcs, active: me.active, today: today()}; },
    mic_boot() { need(1); return {today: today(), templates: JSON.parse(JSON.stringify(DB.tpls))}; },
    mic_seed_templates(a) { need(4); let k = 0; a.p_data.forEach(t => { if (!DB.tpls.some(x => x.key === t.key)) { DB.tpls.push(JSON.parse(JSON.stringify(t))); k++; } }); return k; },
    mic_users_list() { need(4); return DB.users.filter(u => u.listed !== false).map(u => ({id: u.id, name: u.name, login: u.email.replace('@mic.gfbfood.com', ''), funcs: u.funcs, active: u.active, created_at: '2026-11-24T00:00:00Z', username: u.email.endsWith('@mic.gfbfood.com')})); },
    mic_save_user(a) { need(4); const u = DB.users.find(x => x.id === a.p_id); if (!(a.p_funcs.includes('admin') && a.p_active) && !DB.users.some(x => x.funcs.includes('admin') && x.active && x.id !== a.p_id)) E('Mesti ada sekurang-kurangnya seorang Admin aktif / There must be at least one active Admin'); u.name = a.p_name; u.funcs = a.p_funcs; u.active = a.p_active; },
    mic_add_user(a) { need(4); let e = a.p_login.toLowerCase(); if (!e.includes('@')) e += '@mic.gfbfood.com'; const u = DB.users.find(x => x.email === e); if (!u) return 'no_account'; if (u.listed !== false) return 'exists'; u.listed = true; u.name = a.p_name; u.funcs = a.p_funcs; u.active = a.p_active; return 'added'; },
    mic_reset_password(a) { need(4); if (a.p_password.length < 8) E('x / Password must be at least 8 characters'); DB.users.find(x => x.id === a.p_id).pw = a.p_password; },
    mic_save_template(a) { need(4); const i = DB.tpls.findIndex(t => t.key === a.p_key); DB.tpls[i] = JSON.parse(JSON.stringify(a.p_data)); },
    mic_delete_inspection(a) { need(4); if (!String(a.p_reason).trim()) E('x / Please give a reason'); const i = DB.insp.find(x => x.id === a.p_id); if (i.status === 'verified') E('x / A verified checklist must be reopened first'); DB.del.unshift({at: new Date().toISOString(), by: me.name, detail: {name: i.template.name, date: i.date, reason: a.p_reason, inspections: i.rounds.map(r => ({no: r.seq, batch: r.batch, status: r.status, done_by: r.done_name, check_by: r.check_name}))}}); DB.insp = DB.insp.filter(x => x !== i); },
    mic_deleted_log() { need(4); return DB.del; },
    mic_range(a) { need(1); return DB.insp.filter(i => i.rounds.length && i.date >= a.p_from && i.date <= a.p_to).map(i => ({id: i.id, machine: i.machine, date: i.date, status: i.status, verify_name: i.verify_name, verify_at: i.verify_at, formNo: i.template.formNo, rev: i.template.rev, name: i.template.name, rounds: i.rounds.map(r => rj(r, false))})); },
    mic_sheet(a) { need(1); const i = DB.insp.find(x => x.machine === a.p_machine && x.date === a.p_date); if (!i) return null; return JSON.parse(JSON.stringify(Object.assign({}, i, {rounds: i.rounds.map(r => rj(r, true)), log: rk() >= 2 ? DB.log.filter(l => l.insp === i.id) : []}))); },
    mic_export(a) { need(2); return DB.insp.filter(i => i.date >= a.p_from && i.date <= a.p_to).map(i => F.mic_sheet({p_machine: i.machine, p_date: i.date})); },
    mic_start_round(a) {
      need(1); if (!has('fill')) E('x / Your account is not allowed to do this'); const t = DB.tpls.find(x => x.key === a.p_machine); if (t.status === 'not_in_use') E('Mesin ini ditanda Tidak Digunakan / This machine is marked Not in use');
      let i = DB.insp.find(x => x.machine === a.p_machine && x.date === a.p_date);
      if (!i) { i = {id: 'i' + (++n), machine: a.p_machine, date: a.p_date, status: 'open', template: JSON.parse(JSON.stringify(t)), rounds: []}; DB.insp.push(i); }
      if (i.status === 'verified') E('Senarai semak ini telah disahkan / This checklist has already been verified');
      const d = i.rounds.find(r => r.done_by === me.id && r.status === 'draft'); if (d) return d.id;
      const r = {id: 'r' + (++n), seq: i.rounds.reduce((m, x) => Math.max(m, x.seq), 0) + 1, time: a.p_time, batch: '', status: 'draft', ng: 0, done_by: me.id, done_name: me.name, items: {}, refs: {}, updated_at: new Date().toISOString()};
      i.rounds.push(r); lg('round_start', i, {round: r.seq}); return r.id;
    },
    mic_save_round(a) {
      need(1); const [i, r] = findR(a.p_id); if (!has('fill') && rk() < 4) E('x / Your account is not allowed to do this'); if (r.status !== 'draft') E('Pusingan ini telah dihantar / This round has already been submitted');
      let missing = 0, bad = 0; const clean = {}, now = new Date().toISOString();
      i.template.sections.forEach(s => s.items.forEach(it => { const o = r.items[it.id], x = (a.p_items || {})[it.id] || o; if (x && x.c && (x.c === 'na' || x.p)) { if (x.c === 'ng' || x.p === 'n') { bad++; if (a.p_submit && !String(x.r || '').trim()) E('x / Please write a remark for every part that is Not OK or missing'); } const p = x.c === 'na' ? '' : x.p, rm = String(x.r || '').trim(); const same = o && o.c === x.c && o.p === p && (o.r || '') === rm && o.by;
        const n = {c: x.c, p, r: rm, by: same ? o.by : me.id, bn: same ? o.bn : me.name, at: same ? o.at : now}; const ph = (x.c === 'ng' || p === 'n') && Array.isArray(x.ph) ? x.ph.filter(q => q.startsWith(r.id + '/')).slice(0, 3) : []; if (ph.length) n.ph = ph; clean[it.id] = n; } else missing++; }));
      if (a.p_submit && missing) E(missing + ' bahagian belum diperiksa / ' + missing + ' part(s) not yet inspected');
      if (a.p_submit && !a.p_time) E('Masa diperlukan / Time is required');
      if (a.p_submit && !String(a.p_batch || '').trim()) E('x / Please fill in the Batch No. (production job)');
      if (a.p_submit && !/^\d{6}-\d+$/.test(r.batch)) { const ym = i.date.slice(0, 7).replace('-', ''); do { DB.ctr[ym] = (DB.ctr[ym] || 0) + 1; r.batch = ym + '-' + String(DB.ctr[ym]).padStart(3, '0'); } while (DB.insp.some(x => x.rounds.some(y => y !== r && y.batch === r.batch))); }
      Object.assign(r, {job: String(a.p_batch || '').trim().slice(0, 40), time: a.p_time, refs: a.p_refs || {}, items: clean, ng: bad, status: a.p_submit ? 'submitted' : 'draft', submitted_at: a.p_submit ? now : null, submit_name: a.p_submit ? me.name : null, updated_at: now});
      if (a.p_submit) { r.note = null; lg('round_submit', i, {round: r.seq}); }
      return {status: r.status, ng: bad, missing, batch: r.batch};
    },
    mic_delete_round(a) { need(1); const [i, r] = findR(a.p_id); if (r.status !== 'draft') E('x / Only a draft can be deleted'); i.rounds = i.rounds.filter(x => x !== r); if (!i.rounds.length) DB.insp = DB.insp.filter(x => x !== i); },
    mic_check_round(a) {
      need(1); if (!has('check')) E('x / Your account is not allowed to do this'); const [i, r] = findR(a.p_id); if (i.status === 'verified') E('x / This checklist has already been verified');
      if (a.p_ok) { if (r.status !== 'submitted') E('x / This round is not waiting for a check'); if (hands(r).includes(me.id)) E('x / You cannot check your own inspection'); if (Object.values(r.items).some(x => isNg(x) && !x.rv)) E('x / Decide Can proceed or Hold for every Not OK part first'); Object.assign(r, {status: 'checked', check_by: me.id, check_name: me.name, check_at: new Date().toISOString(), note: a.p_note || null}); lg('round_check', i, {round: r.seq, note: a.p_note}); }
      else { if (!a.p_note) E('x / Please give a reason'); Object.assign(r, {status: 'draft', check_by: null, check_name: null, check_at: null, submitted_at: null, note: a.p_note}); lg('round_return', i, {round: r.seq, reason: a.p_note}); }
    },
    mic_review_item(a) { need(1); if (!has('check') && !has('verify')) E('x / Your account is not allowed to do this'); const [i, r] = findR(a.p_round); if (i.status === 'verified') E('x / This checklist has already been verified'); if (hands(r).includes(me.id)) E('x / You cannot decide on your own inspection');
      const x = r.items[a.p_item], cur = x.rv, note = String(a.p_note || '').trim(); let f = String(a.p_form || '').trim();
      if (cur && cur.s === 'major' && !has('verify')) E('x / Only Verify by (Production Executive / Management) can change a Major issue decision');
      if (a.p_sev === 'major' && a.p_dec === 'go' && (!has('verify') || !cur || cur.s !== 'major')) E('x / Only Verify by can release a Major hold');
      if (a.p_dec === 'go' && !note) E('x / Please write why the machine can proceed');
      if (a.p_sev === 'major' && !f && cur) f = cur.f || ''; if (a.p_sev === 'minor') f = '';
      if (cur && cur.s === a.p_sev && cur.d === a.p_dec && (cur.r || '') === note && (cur.f || '') === f) return;
      const act = cur && cur.s === 'major' && cur.d === 'hold' && a.p_dec === 'go' ? 'release' : cur ? 'change' : 'decide';
      if (cur) x.rh = (x.rh || []).concat([cur]);
      x.rv = {s: a.p_sev, d: a.p_dec, r: note, f, act, by: me.id, name: me.name, at: new Date().toISOString()}; lg('item_review', i, {round: r.seq, note}); },
    mic_verify(a) {
      need(1); if (!has('verify')) E('x / Your account is not allowed to do this'); const i = DB.insp.find(x => x.id === a.p_id); if (i.rounds.some(r => r.status !== 'checked')) E('x / Every round must be checked (Check by) first');
      if (i.rounds.some(r => hands(r).includes(me.id) || r.check_by === me.id)) E('x / You cannot verify a checklist that you filled in or checked yourself');
      Object.assign(i, {status: 'verified', verify_by: me.id, verify_name: me.name, verify_at: new Date().toISOString(), verify_note: a.p_note || null}); lg('verify', i, {note: a.p_note});
    },
    mic_batch_info() { need(4); const now = today().slice(0, 7).replace('-', ''); const used = {}; DB.insp.forEach(i => i.rounds.forEach(r => { if (/^\d{6}-\d+$/.test(r.batch)) { const ym = r.batch.slice(0, 6), n = +r.batch.slice(7); used[ym] = Math.max(used[ym] || 0, n); } }));
      const yms = [...new Set([now].concat(Object.keys(DB.ctr), Object.keys(used)))].sort().reverse(); return {current: now, months: yms.map(ym => ({ym, last_issued: DB.ctr[ym] || 0, highest_in_use: used[ym] || 0, next: ym + '-' + String((DB.ctr[ym] || 0) + 1).padStart(3, '0')}))}; },
    mic_set_batch_next(a) { need(4); if (!String(a.p_reason).trim()) E('x / Please give a reason'); if (!/^\d{4}(0[1-9]|1[0-2])$/.test(a.p_ym)) E('x / Invalid month'); const hi = F.mic_batch_info().months.find(m => m.ym === a.p_ym); if (hi && a.p_next <= hi.highest_in_use) E('x / The next number must be higher than ' + String(hi.highest_in_use).padStart(3, '0') + ' (the highest number already used this month)'); DB.ctr[a.p_ym] = a.p_next - 1; },
    mic_set_round_batch(a) { need(4); const [i, r] = findR(a.p_round); const b = String(a.p_batch).trim(); if (!/^\d{4}(0[1-9]|1[0-2])-\d{3,5}$/.test(b)) E('x / Format must be YYYYMM-NNN, e.g. 202611-005'); if (DB.insp.some(x => x.rounds.some(y => y.batch === b && y !== r))) E('x / Batch number ' + b + ' is already used'); lg('batch_edit', i, {round: r.seq, old: r.batch, new: b, reason: a.p_reason}); r.batch = b; const ym = b.slice(0, 6); DB.ctr[ym] = Math.max(DB.ctr[ym] || 0, +b.slice(7)); },
    mic_reopen(a) { need(4); const i = DB.insp.find(x => x.id === a.p_id); Object.assign(i, {status: 'open', verify_by: null, verify_name: null, verify_at: null}); lg('reopen', i, {reason: a.p_reason}); }
  };
  window.supabase = {createClient(u_, k_, opt) {
    const tmp = opt && opt.auth && opt.auth.persistSession === false;
    return {
      auth: {
        async getSession() { return {data: {session: me ? {user: me} : null}}; },
        async signInWithPassword(c) { const u = DB.users.find(x => x.email === c.email); if (!u) return {error: {message: 'Invalid login credentials'}}; me = u; return {data: {session: {}}, error: null}; },
        async signUp(c) { if (DB.users.some(x => x.email === c.email)) return {data: null, error: {message: 'User already registered'}}; const u = {id: 'u' + (DB.users.length + 1), email: c.email, name: c.options.data.name, funcs: ['fill'], active: false, listed: tmp ? false : true}; DB.users.push(u); if (!tmp) me = u; return {data: {session: tmp ? null : {}, user: {id: u.id}}, error: null}; },
        async signOut() { if (!tmp) me = null; return {}; },
        async updateUser() { return {error: null}; },
        async resetPasswordForEmail() { return {error: null}; },
        onAuthStateChange() { return {data: {subscription: {unsubscribe() {}}}}; }
      },
      storage: {from(b) { return {
        async upload(p, blob) { if (!has('fill')) return {error: {message: 'new row violates row-level security policy'}}; const id = p.split('/')[0], f = findR(id)[1]; if (f.status !== 'draft') return {error: {message: 'new row violates row-level security policy'}}; DB.files = DB.files || {}; DB.files[p] = URL.createObjectURL(blob); return {data: {path: p}, error: null}; },
        async createSignedUrls(ps) { DB.files = DB.files || {}; return {data: ps.map(p => ({path: p, signedUrl: DB.files[p] || null})), error: null}; },
        async remove(ps) { ps.forEach(p => delete (DB.files || {})[p]); return {data: [], error: null}; }
      }; }},
      functions: {async invoke(name, o) { const b = o.body; if (!has('admin')) return {data: {ok: false, error: 'not_admin'}, error: null}; const e = b.username + '@mic.gfbfood.com'; if (DB.users.some(x => x.email === e)) return {data: {ok: false, error: 'taken'}, error: null}; DB.users.push({id: 'u' + (DB.users.length + 1), email: e, name: b.name, funcs: ['fill'], active: false, listed: false}); return {data: {ok: true}, error: null}; }},
      async rpc(fn, args) { try { const d = F[fn](args || {}); return {data: d === undefined ? null : JSON.parse(JSON.stringify(d)), error: null}; } catch (e) { if (e && e.message && !(e instanceof Error)) return {data: null, error: e}; throw e; } }
    };
  }};
})();
