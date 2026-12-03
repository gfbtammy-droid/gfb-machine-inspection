"""Makes the tutorial videos for the Guide from the test copy (made-up names only), in English and Bahasa Malaysia.
Phone size (720 x 1280), one caption per step, the button to tap circled in orange. No voice.
Run from the repo root:  python3 tests/make_videos.py   -> videos/v<N>-<key>-<lang>.mp4 + poster .jpg"""
import os, io, json, shutil, subprocess, threading, http.server, functools
from playwright.sync_api import sync_playwright
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, 'videos'); TMP = '/tmp/micvid'
os.makedirs(OUT, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8767), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
FAKE = open(os.path.join(ROOT, 'tests', 'fake-supabase.js')).read()
VP = {'width': 360, 'height': 640}
PHOTO = os.path.join(ROOT, 'img', '0238ac1a18.jpg')
TXT = {'en': dict(rm='Small dent on the valve handle', dn='Dent on the handle only. No product contact.', rel='Management approved: dent on the handle only, valve seals fully', back='Back'),
       'bm': dict(rm='Kemek kecil pada pemegang injap', dn='Kemek pada pemegang sahaja. Tiada sentuhan produk.', rel='Diluluskan pengurusan: kemek pada pemegang sahaja, injap tutup rapat', back='Kembali')}
# video key, title EN, title BM, who EN, who BM
VIDEOS = [('signin', 'Sign in and find your way around', 'Log masuk dan kenali aplikasi', 'Everyone', 'Semua pengguna'),
          ('inspect', 'Do a machine inspection', 'Buat pemeriksaan mesin', 'Operator', 'Operator'),
          ('share', 'Two operators, one inspection', 'Dua operator, satu pemeriksaan', 'Operators', 'Operator'),
          ('check', 'QC: decide and sign Check by', 'QC: buat keputusan dan tandatangan Check by', 'QC (Check by)', 'QC (Check by)'),
          ('verify', 'Release a hold and Verify by', 'Lepaskan tahanan dan Verify by', 'Production Executive (Verify by)', 'Production Executive (Verify by)'),
          ('pdf', 'PDF, printing and old records', 'PDF, cetakan dan rekod lama', 'Everyone', 'Semua pengguna')]
INTRO = {'signin': "Hi there! In this short video, you will learn how to sign in to the Machine Inspection app and find your way around. Let's go!",
         'inspect': "Hello! Ready to inspect a machine? Let's do it together, step by step. It only takes a few minutes.",
         'share': "Hi! Sometimes two operators work on different stations of the same machine. Here's how you share one inspection.",
         'check': "Hello QC! In this video, you'll learn how to decide on a Not OK part, and sign as Check by.",
         'verify': "Hi! This video is for the Production Executive. You'll learn how to release a hold, and verify the checklist.",
         'pdf': "Hello! Last one! Let's see how to download the PDF, print the F52 form, and find old records."}
OVL = r"""(a) => {
  const [sel, cap, num] = a; document.querySelectorAll('.toast,.vovl').forEach(x => x.remove());
  const H = innerHeight; let top = false;
  if (sel) { const r = sel.getBoundingClientRect(); const ring = document.createElement('div'); ring.className = 'vovl';
    ring.style.cssText = 'position:fixed;z-index:99998;pointer-events:none;border:3px solid #f59e0b;border-radius:12px;box-shadow:0 0 0 4px rgba(245,158,11,.35);left:' + (r.left - 5) + 'px;top:' + (r.top - 5) + 'px;width:' + (r.width + 4) + 'px;height:' + (r.height + 4) + 'px';
    document.body.appendChild(ring); top = (r.top + r.height / 2) > H * 0.55; }
  const c = document.createElement('div'); c.className = 'vovl';
  c.style.cssText = 'position:fixed;z-index:99999;left:8px;right:8px;' + (top ? 'top:8px' : 'bottom:62px') + ';background:rgba(15,61,46,.96);color:#fff;border-radius:12px;padding:10px 12px;font:600 15px/1.35 system-ui,Segoe UI,Arial;box-shadow:0 4px 14px rgba(0,0,0,.3);display:flex;gap:10px;align-items:flex-start';
  c.innerHTML = (num ? '<span style="flex:none;background:#f59e0b;color:#1f2937;border-radius:999px;padding:1px 8px;font-size:13px;margin-top:1px">' + num + '</span>' : '') + '<span></span>';
  c.lastChild.textContent = cap; document.body.appendChild(c);
}"""

def run(lang, b):
    ctx = b.new_context(viewport=VP, device_scale_factor=2, locale='en-GB', accept_downloads=True)
    ctx.add_init_script("try{localStorage.setItem('mic_lang','%s')}catch(e){}" % lang)
    pg = ctx.new_page(); pg.route('**/vendor/supabase.js', lambda r: r.fulfill(body=FAKE, content_type='application/javascript'))
    t = TXT[lang]; L = lambda en, bm: en if lang == 'en' else bm
    st = {'v': None, 'frames': [], 'n': 0}

    def frame(path_img, dur, say=''): st['frames'].append((path_img, dur, say))
    def S(en, bm, target=None, act=None):
        cap = L(en, bm); st['n'] += 1
        el = None
        if target:
            loc = pg.locator(target).first; loc.wait_for(state='visible', timeout=10000)
            loc.evaluate("e => e.scrollIntoView({block:'center'})"); pg.wait_for_timeout(250); el = loc.element_handle()
        pg.evaluate("document.querySelectorAll('.toast').forEach(x=>x.remove());0")
        pg.evaluate(OVL, [el, cap, str(st['n'])]); pg.wait_for_timeout(120)
        p = os.path.join(TMP, lang, st['v'], '%02d.jpg' % len(st['frames']))
        Image.open(io.BytesIO(pg.screenshot())).convert('RGB').save(p, 'JPEG', quality=92)
        frame(p, max(3.6, min(8.5, 2.2 + 0.055 * len(cap))), cap)
        pg.evaluate("document.querySelectorAll('.vovl').forEach(x=>x.remove());0")
        if act: act(); pg.wait_for_timeout(350)
    def card(title, sub, foot, dur, say=''):
        h = ('<html><body style="margin:0;width:360px;height:640px;background:linear-gradient(160deg,#0f3d2e,#1d6b50);color:#fff;font-family:system-ui,Segoe UI,Arial;display:flex;flex-direction:column;justify-content:center;padding:0 28px;box-sizing:border-box">'
             '<img src="http://127.0.0.1:8767/guide/gfb-logo.png" style="width:72px;background:#fff;border-radius:12px;padding:6px;margin-bottom:22px" onerror="this.remove()">'
             '<div style="font-size:13px;letter-spacing:.08em;text-transform:uppercase;opacity:.8">%s</div><div style="font-size:30px;font-weight:800;line-height:1.15;margin:10px 0 14px">%s</div>'
             '<div style="font-size:16px;opacity:.9">%s</div><div style="margin-top:40px;font-size:13px;opacity:.7">%s</div></body></html>') % (
            L('Machine Inspection Checklist (F52)', 'Senarai Semak Pemeriksaan Mesin (F52)'), title, sub, foot)
        cp = ctx.new_page(); cp.set_content(h); cp.wait_for_timeout(300)
        p = os.path.join(TMP, lang, st['v'], '%02d.jpg' % len(st['frames']))
        Image.open(io.BytesIO(cp.screenshot())).convert('RGB').save(p, 'JPEG', quality=92); cp.close(); frame(p, dur, say)
    def begin(i):
        key, ten, tbm, wen, wbm = VIDEOS[i]; st['v'] = key; st['frames'] = []; st['n'] = 0
        os.makedirs(os.path.join(TMP, lang, key), exist_ok=True)
        card(L(ten, tbm), L('For: ', 'Untuk: ') + L(wen, wbm), L('Video %d of %d. Screens from a test copy with made-up names.', 'Video %d daripada %d. Skrin daripada salinan ujian dengan nama rekaan.') % (i + 1, len(VIDEOS)), 3.5, INTRO[key])
    def end(nxt_en, nxt_bm):
        card(L('Done', 'Selesai'), L(nxt_en, nxt_bm), L('Need help? Open the Guide tab in the app.', 'Perlu bantuan? Buka tab Panduan dalam aplikasi.'), 4, 'Great job! ' + nxt_en + ' See you in the next video!' if st['v'] != 'pdf' else 'Great job! You have finished all the video lessons. If you need help, open the Guide tab in the app. Have a good shift!')
        render(st['v'], list(st['frames']))
    def login(u):
        pg.fill('[name=uid]', u); pg.fill('[name=pw]', 'password1'); pg.click('#authf button[type=submit]'); pg.wait_for_selector('.grid')
    def signout():
        pg.wait_for_timeout(1600); pg.evaluate("document.querySelectorAll('.toast').forEach(x=>x.remove());0")
        pg.click('[data-act=menu]'); pg.click('.modal [data-act=signout]'); pg.wait_for_selector('#authf')
    def ids(): return pg.evaluate("Array.from(document.querySelectorAll('.item')).map(x=>x.id.slice(3))")

    pg.goto('http://127.0.0.1:8767/index.html'); pg.wait_for_selector('#authf'); login('admin@demo.my'); signout()

    # 1. sign in and tour
    begin(0)
    pg.fill('[name=uid]', 'ali'); pg.fill('[name=pw]', 'password1')
    S('Type your username and password. Ask your Admin if you do not have one.', 'Taip nama pengguna dan kata laluan anda. Minta Admin jika anda belum ada.', '#authf [name=uid]')
    S('Tap "Sign in".', 'Tekan "Log masuk".', '#authf button[type=submit]', lambda: (pg.click('#authf button[type=submit]'), pg.wait_for_selector('.grid')))
    S('"Today" shows every machine and its status for today. Tap a machine to open its checklist.', '"Hari ini" menunjukkan setiap mesin dan statusnya hari ini. Tekan mesin untuk buka senarai semaknya.', '.mcard >> nth=0')
    S('Use the tabs at the bottom: "Records" for old checklists, "Guide" for help.', 'Guna tab di bawah: "Rekod" untuk senarai semak lama, "Panduan" untuk bantuan.', '.nav')
    S('Tap "BM" to change the screen to Bahasa Malaysia. The printed F52 stays in English.', 'Tekan "EN" untuk tukar skrin ke Bahasa Inggeris. Cetakan F52 kekal dalam Bahasa Inggeris.', '.top [data-act=lang]')
    S('To finish, tap the menu.', 'Untuk selesai, tekan menu.', '[data-act=menu]', lambda: (pg.click('[data-act=menu]'), pg.wait_for_selector('.modal')))
    S('Tap "Sign out". Never share your password.', 'Tekan "Log keluar". Jangan kongsi kata laluan anda.', '.modal [data-act=signout]', lambda: (pg.click('.modal [data-act=signout]'), pg.wait_for_selector('#authf')))
    end('Next: do a machine inspection.', 'Seterusnya: buat pemeriksaan mesin.')

    # 2. do an inspection
    login('ali'); begin(1)
    S('Tap the machine you will use.', 'Tekan mesin yang akan anda guna.', '.mcard >> nth=0', lambda: (pg.click('.mcard >> nth=0'), pg.wait_for_selector('.f52')))
    S('Tap "+ Start new inspection" before production starts and at every product change-over.', 'Tekan "+ Mula pemeriksaan baharu" sebelum pengeluaran bermula dan setiap kali tukar produk.', '[data-act=start]',
      lambda: (pg.click('[data-act=start]'), pg.wait_for_selector('.item'), pg.fill('#r-time', '08:05')))
    S('Check the time.', 'Semak masa.', '#r-time')
    pg.fill('#r-job', 'B/N 24117')
    S('Type the Batch No. of the production job this inspection was done after. It is required.', 'Taip Batch No. kerja pengeluaran yang mendahului pemeriksaan ini. Ia wajib.', '#r-job')
    S('You do not type the Report Ref No. The system gives it after you submit.', 'Anda tidak perlu taip No. Rujukan Laporan. Sistem memberinya selepas anda hantar.', '.f .auto')
    I = ids()
    S('Check each part on the machine. If it is there and in good condition, tap "OK".', 'Periksa setiap bahagian mesin. Jika ada dan dalam keadaan baik, tekan "OK".', '#it-%s [data-v=ok]' % I[0], lambda: pg.click('#it-%s [data-v=ok]' % I[0]))
    if pg.locator('#it-%s [data-act=zoom2]' % I[1]).count():
        S('Not sure what good looks like? Tap "Good / No Good photos".', 'Tidak pasti keadaan yang baik? Tekan "Gambar Baik / Tidak Baik".', '#it-%s [data-act=zoom2]' % I[1], lambda: (pg.click('#it-%s [data-act=zoom2]' % I[1]), pg.wait_for_selector('.lightbox')))
        S('Compare the part with the examples. Tap anywhere to close.', 'Bandingkan bahagian itu dengan contoh. Tekan di mana-mana untuk tutup.', None, lambda: pg.click('.lightbox'))
    pg.click('#it-%s [data-v=ok]' % I[1])
    S('If a part is damaged or not working, tap "Not OK". If it is not there, tap "Missing".', 'Jika bahagian rosak atau tidak berfungsi, tekan "Tidak OK". Jika tiada, tekan "Tiada".', '#it-%s [data-v=ng]' % I[2], lambda: pg.click('#it-%s [data-v=ng]' % I[2]))
    pg.fill('[data-rm="%s"]' % I[2], t['rm'])
    S('Write what is wrong. This is required.', 'Tulis apa masalahnya. Ini wajib.', '[data-rm="%s"]' % I[2])
    def addphoto():
        with pg.expect_file_chooser() as fc: pg.click('#it-%s [data-act=phadd]' % I[2])
        fc.value.set_files(PHOTO); pg.wait_for_selector('#it-%s .pht img[src]' % I[2]); pg.wait_for_timeout(500)
    S('Optional: tap "Add photo" and take a picture of the problem. It helps QC decide.', 'Pilihan: tekan "Tambah gambar" dan ambil gambar masalah itu. Ia membantu QC membuat keputusan.', '#it-%s [data-act=phadd]' % I[2], addphoto)
    S('The photo is saved with the part, up to 3 photos. Tap the red x to remove one.', 'Gambar disimpan bersama bahagian itu, sehingga 3 gambar. Tekan x merah untuk buang.', '#it-%s .phs' % I[2])
    for i in I[3:]: pg.click('#it-%s [data-v=ok]' % i)
    S('Answer every part. The bar shows how many are done. Answers save by themselves.', 'Jawab setiap bahagian. Bar menunjukkan berapa yang siap. Jawapan disimpan sendiri.', '.prog')
    S('When all parts are answered, tap "Submit for check".', 'Apabila semua bahagian dijawab, tekan "Hantar untuk semakan".', '[data-act=submit]', lambda: (pg.click('[data-act=submit]'), pg.wait_for_selector('.modal')))
    S('Read the message, then tap "Submit". After this the answers cannot be changed.', 'Baca mesej, kemudian tekan "Hantar". Selepas ini jawapan tidak boleh diubah.', '.modal [data-x="1"]', lambda: (pg.click('.modal [data-x="1"]'), pg.wait_for_timeout(600)))
    if pg.locator('.modal').count():
        S('A part is Not OK, so the app reminds you about F45. Read it and tap the button.', 'Ada bahagian Tidak OK, jadi aplikasi mengingatkan tentang F45. Baca dan tekan butang.', '.modal [data-x="1"]', lambda: pg.click('.modal [data-x="1"]'))
    pg.wait_for_selector('.rcard'); pg.evaluate("window.scrollTo(0,0);0")
    S('Done. The inspection now has a Report Ref No. and waits for QC to check.', 'Siap. Pemeriksaan kini ada No. Rujukan Laporan dan menunggu QC menyemak.', '.rcard')
    end('Next: QC checks the inspection.', 'Seterusnya: QC menyemak pemeriksaan.')
    signout()

    # 3. two operators share one inspection (second machine)
    login('ali'); begin(2)
    S('Operator A opens the machine.', 'Operator A membuka mesin.', '.mcard >> nth=1', lambda: (pg.click('.mcard >> nth=1'), pg.wait_for_selector('.f52')))
    S('Tap "+ Start new inspection".', 'Tekan "+ Mula pemeriksaan baharu".', '[data-act=start]', lambda: (pg.click('[data-act=start]'), pg.wait_for_selector('.item'), pg.fill('#r-time', '08:10')))
    I = ids(); h = max(2, len(I) // 2)
    for i in I[:h]: pg.click('#it-%s [data-v=ok]' % i)
    S('Operator A answers only the parts at their own station, then leaves. Answers save by themselves.', 'Operator A jawab bahagian di stesen sendiri sahaja, kemudian beredar. Jawapan disimpan sendiri.', '#it-%s' % I[h - 1])
    signout(); login('bala')
    S('Operator B signs in with their own account and opens the same machine.', 'Operator B log masuk dengan akaun sendiri dan buka mesin yang sama.', '.mcard >> nth=1', lambda: (pg.click('.mcard >> nth=1'), pg.wait_for_selector('.rcard')))
    S('Tap "Continue" on that inspection. Do not start a new one.', 'Tekan "Sambung" pada pemeriksaan itu. Jangan mula yang baharu.', '.rcard a.btn', lambda: (pg.click('.rcard a.btn'), pg.wait_for_selector('.item')))
    S('Each part shows "Done by" with the name of the person who answered it.', 'Setiap bahagian menunjukkan "Done by" dengan nama orang yang menjawabnya.', '#it-%s .pby' % I[0])
    for i in I[h:]: pg.click('#it-%s [data-v=ok]' % i)
    S('Operator B answers the parts at their station.', 'Operator B jawab bahagian di stesen beliau.', '#it-%s' % I[-1])
    pg.fill('#r-job', 'B/N 24118')
    S('The last operator checks the Batch No., then taps "Submit for check".', 'Operator terakhir semak Batch No., kemudian tekan "Hantar untuk semakan".', '[data-act=submit]', lambda: (pg.click('[data-act=submit]'), pg.wait_for_selector('.modal')))
    S('Tap "Submit".', 'Tekan "Hantar".', '.modal [data-x="1"]', lambda: (pg.click('.modal [data-x="1"]'), pg.wait_for_timeout(600)))
    if pg.locator('.modal').count(): pg.click('.modal [data-x="1"]')
    pg.wait_for_selector('.rcard'); pg.evaluate("window.scrollTo(0,0);0")
    S('"Done by" now lists both operators. Each part keeps its own name.', '"Done by" kini menyenaraikan kedua-dua operator. Setiap bahagian menyimpan nama masing-masing.', '.rcard')
    end('Next: QC checks the inspection.', 'Seterusnya: QC menyemak pemeriksaan.')
    signout()

    # 4. QC decides and signs Check by (machine 1 inspection from video 2)
    login('siti'); begin(3)
    S('QC: open the machine that is waiting for check.', 'QC: buka mesin yang menunggu semakan.', '.mcard >> nth=0', lambda: (pg.click('.mcard >> nth=0'), pg.wait_for_selector('.rcard')))
    S('Tap "Check" on the submitted inspection.', 'Tekan "Semak" pada pemeriksaan yang dihantar.', '.rcard a.btn', lambda: (pg.click('.rcard a.btn'), pg.wait_for_selector('.rv')))
    S('Look at the Not OK part: the operator\'s remark and photo. Tap the photo to make it bigger.', 'Lihat bahagian Tidak OK: catatan dan gambar operator. Tekan gambar untuk besarkan.', '.item:has(.rv) .phs')
    pg.fill('.rv textarea', t['dn'])
    S('Check the machine, then write a decision note.', 'Periksa mesin, kemudian tulis catatan keputusan.', '.rv textarea')
    S('Choose one. Minor, can proceed: small issue, no risk. Minor, hold: fix before use. Major: machine cannot run or food safety risk.', 'Pilih satu. Kecil, boleh teruskan: isu kecil, tiada risiko. Kecil, tahan: baiki sebelum guna. Besar: mesin tidak boleh jalan atau risiko keselamatan makanan.', '.rv .rvb')
    pg.fill('.rv [data-rvf]', 'F45-0012')
    S('For a Major issue, raise F45, type its number here, then tap "Major: hold + F45".', 'Untuk Isu Besar, buka F45, taip nombornya di sini, kemudian tekan "Besar: tahan + F45".', '.rv [data-rvf]',
      lambda: (pg.click('.rv [data-s=major][data-d=hold]'), pg.wait_for_selector('.rv .chip.bad')))
    S('The decision is saved with your name and time. Only Verify by can change a Major hold.', 'Keputusan disimpan bersama nama dan masa anda. Hanya Verify by boleh mengubah tahanan Isu Besar.', '.rv .chip.bad')
    S('If the operator must redo something, use "Return for correction" and give the reason.', 'Jika operator perlu buat semula, guna "Pulangkan untuk pembetulan" dan beri sebab.', '[data-act=return]')
    S('When every Not OK part has a decision, tap "Sign as Check by".', 'Apabila setiap bahagian Tidak OK ada keputusan, tekan "Tandatangan Check by".', '[data-act=check]', lambda: (pg.click('[data-act=check]'), pg.wait_for_selector('.modal')))
    S('Tap the button to confirm.', 'Tekan butang untuk mengesahkan.', '.modal [data-x="1"]', lambda: (pg.click('.modal [data-x="1"]'), pg.wait_for_selector('.rcard')))
    pg.evaluate("window.scrollTo(0,0);0")
    S('The inspection is now Checked. You cannot check an inspection you answered yourself.', 'Pemeriksaan kini Disemak. Anda tidak boleh menyemak pemeriksaan yang anda jawab sendiri.', '.rcard')
    end('Next: the Production Executive verifies.', 'Seterusnya: Production Executive mengesahkan.')
    signout()

    # 5. release a Major hold and Verify by
    login('farah@demo.my'); begin(4)
    S('Production Executive: open the machine.', 'Production Executive: buka mesin.', '.mcard >> nth=0', lambda: (pg.click('.mcard >> nth=0'), pg.wait_for_selector('.rcard')))
    S('Open the inspection that has a HOLD.', 'Buka pemeriksaan yang ada TAHAN.', '.rcard a.btn', lambda: (pg.click('.rcard a.btn'), pg.wait_for_selector('.rv [data-s=major][data-d=go]')))
    pg.fill('.rv textarea', t['rel'])
    S('Management agrees the machine can run? Write the reason. A reason is required.', 'Pengurusan setuju mesin boleh jalan? Tulis sebabnya. Sebab adalah wajib.', '.rv textarea')
    S('Tap "Release hold: can proceed".', 'Tekan "Lepaskan tahanan: boleh teruskan".', '.rv [data-s=major][data-d=go]', lambda: (pg.click('.rv [data-s=major][data-d=go]'), pg.wait_for_selector('.modal')))
    S('Tap "Release hold" to confirm. The QC hold is not deleted.', 'Tekan "Lepaskan tahanan" untuk mengesahkan. Keputusan tahan QC tidak dipadam.', '.modal [data-x="1"]', lambda: (pg.click('.modal [data-x="1"]'), pg.wait_for_selector('.rv .chip.ok')))
    S('The part shows "Hold released, can proceed". The earlier decisions stay below as a record.', 'Bahagian itu menunjukkan "Tahanan dilepaskan, boleh teruskan". Keputusan terdahulu kekal di bawah sebagai rekod.', '.rv .chip.ok')
    S('Tap "Back".', 'Tekan "Kembali".', 'a.btn >> text=%s' % t['back'], lambda: (pg.click('a.btn >> text=%s' % t['back']), pg.wait_for_selector('[data-act=verify]')))
    S('When every inspection shows Checked, tap "Verify checklist (Verify by)".', 'Apabila setiap pemeriksaan menunjukkan Disemak, tekan "Sahkan senarai semak (Verify by)".', '[data-act=verify]', lambda: (pg.click('[data-act=verify]'), pg.wait_for_selector('.modal')))
    S('Tap the button to confirm.', 'Tekan butang untuk mengesahkan.', '.modal [data-x="1"]', lambda: (pg.click('.modal [data-x="1"]'), pg.wait_for_selector('.banner.info')))
    pg.evaluate("window.scrollTo(0,0);0")
    S('The checklist is verified and locked. You cannot verify a checklist you filled in or checked.', 'Senarai semak telah disahkan dan dikunci. Anda tidak boleh mengesahkan senarai semak yang anda isi atau semak.', '.banner.info')
    end('Next: download the PDF and find old records.', 'Seterusnya: muat turun PDF dan cari rekod lama.')

    # 6. PDF, printing and records
    begin(5)
    S('Tap "Download PDF" to save the F52 form, with decisions and photos.', 'Tekan "Muat turun PDF" untuk simpan borang F52, bersama keputusan dan gambar.', '[data-act=pdf]')
    S('"Print F52" prints the form. "Print without photos" saves paper.', '"Cetak F52" mencetak borang. "Cetak tanpa gambar" menjimatkan kertas.', '[data-act=print]')
    S('Old checklists are in "Records".', 'Senarai semak lama ada dalam "Rekod".', '.nav a >> nth=1', lambda: (pg.click('.nav a >> nth=1'), pg.wait_for_selector('table.list tr.click')))
    S('Choose the dates, then tap a row to open that checklist.', 'Pilih tarikh, kemudian tekan satu baris untuk buka senarai semak itu.', 'table.list tr.click')
    end('You have finished the video lessons.', 'Anda telah selesai semua video.')
    ctx.close()

def render(key, frames, lang=None):
    pass

VOICE = None
def say_fix(t):
    import re
    t = t.replace('"', '').replace('+ ', '').replace('No.', 'number').replace('QC', 'Q C').replace('N/A', 'N A').replace('PDF', 'P D F')
    t = re.sub(r'\bOK\b', 'okay', t).replace('F45', 'F 45').replace('F52', 'F 52').replace(' x ', ' X ')
    return t
def tts(text, out):
    global VOICE
    import soundfile as sf
    if VOICE is None:
        from kokoro_onnx import Kokoro
        VOICE = Kokoro(os.environ.get('KOKORO_MODEL', '/home/claude/tts/kokoro-v1.0.onnx'), os.environ.get('KOKORO_VOICES', '/home/claude/tts/voices-v1.0.bin'))
    a, sr = VOICE.create(say_fix(text), voice=os.environ.get('VOICE_NAME', 'af_heart'), speed=float(os.environ.get('VOICE_SPEED', '1.05')), lang='en-us')
    sf.write(out, a, sr); return a, sr

def encode(lang, key, frames):
    d = os.path.join(TMP, lang, key); parts = []
    talk = lang == 'en' and os.environ.get('NO_VOICE') != '1' and os.path.exists(os.environ.get('KOKORO_MODEL', '/home/claude/tts/kokoro-v1.0.onnx'))
    audio = []
    if talk:
        import numpy as np
        fr = []
        for i, (p, dur, say) in enumerate(frames):
            if say:
                a, sr = tts(say, os.path.join(d, 'say%02d.wav' % i)); lead = 0.6 if i == 0 else 0.35
                dur = round(max(2.4, lead + len(a) / sr + 0.9) * 30) / 30
                audio.append((lead, a, sr, dur))
            else:
                audio.append((0, None, 24000, dur))
            fr.append((p, dur, say))
        frames = fr
    for i, (p, dur, say) in enumerate(frames):
        o = os.path.join(d, 'seg%02d.mp4' % i); tmp = o + '.part.mp4'
        vf = 'scale=720:1280,format=yuv420p,loop=-1:1,trim=duration=%.2f' % dur
        if i == 0: vf += ',fade=t=in:st=0:d=0.4'
        if i == len(frames) - 1: vf += ',fade=t=out:st=%.2f:d=0.5' % (dur - 0.5)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', p, '-vf', vf, '-r', '30', '-c:v', 'libx264', '-crf', '24', '-preset', 'veryfast', '-tune', 'stillimage', '-pix_fmt', 'yuv420p', tmp], check=True)
        os.rename(tmp, o); parts.append(o)
    lst = os.path.join(d, 'list.txt'); open(lst, 'w').write(''.join("file '%s'\n" % x for x in parts))
    n = [v[0] for v in VIDEOS].index(key) + 1
    out = os.path.join(OUT, 'v%d-%s-%s.mp4' % (n, key, lang)); tmp = out + '.part.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', tmp], check=True)
    if talk:
        import numpy as np, soundfile as sf
        sr = 24000; track = []
        for lead, a, r, dur in audio:
            seg = np.zeros(int(round(dur * 30)) * sr // 30, dtype=np.float32)
            if a is not None:
                s0 = int(lead * sr); n = min(len(a), len(seg) - s0); seg[s0:s0 + n] = a[:n]
            track.append(seg)
        wav = os.path.join(d, 'voice.wav'); sf.write(wav, np.concatenate(track) * 0.95, sr)
        tmp2 = out + '.v.mp4'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '96k', '-ar', '48000', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-shortest', '-movflags', '+faststart', tmp2], check=True)
        os.replace(tmp2, tmp)
    os.rename(tmp, out)
    Image.open(frames[0][0]).resize((360, 640)).save(out.replace('.mp4', '.jpg'), 'JPEG', quality=80)
    return out, sum(x[1] for x in frames)

if __name__ == '__main__':
    for l in (os.environ.get('LANGS') or 'en bm').split(): shutil.rmtree(os.path.join(TMP, l), ignore_errors=True)
    done = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--lang=en-GB', '--no-sandbox'], env=dict(os.environ, LANGUAGE='en_GB', LANG='en_GB.UTF-8'))
        for lang in (os.environ.get('LANGS') or 'en').split():   # BM voice: see tests/bm_voice/README.md
            def render(key, frames, lang=lang): done[(lang, key)] = encode(lang, key, frames)
            globals()['render'] = render
            run(lang, b); print('recorded', lang)
        b.close()
    meta = {}
    try:
        for v in json.load(open(os.path.join(OUT, 'videos.json')))['videos']: meta[v['key']] = dict(v['files'])
    except Exception: pass
    for (lang, key), (path, secs) in sorted(done.items()):
        meta.setdefault(key, {})[lang] = {'file': os.path.basename(path), 'secs': round(secs)}
        print(os.path.basename(path), round(secs), 's', os.path.getsize(path) // 1024, 'KB')
    json.dump({'videos': [dict(key=v[0], en=v[1], bm=v[2], who_en=v[3], who_bm=v[4], files=meta.get(v[0], {})) for v in VIDEOS]}, open(os.path.join(OUT, 'videos.json'), 'w'), indent=1)
