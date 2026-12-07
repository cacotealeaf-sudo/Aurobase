#!/usr/bin/env python3
"""編輯器與產生器的測試：在網站的暫存複本上跑，不動到真的檔案。

    python3 -m unittest tools/cms/test_cms.py
"""
import glob
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
os.environ['CMS_SKIP_FONTS'] = '1'

import server  # noqa: E402

gen = server.gen
SKIP = shutil.ignore_patterns('.git', 'WOFF2', 'images', 'archive', 'blogpost', 'scss', 'fonts', 'api')


class SiteCopy(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, 'site')
        shutil.copytree(REPO, self.root, ignore=SKIP)
        # 圖片資料夾不整包複製；產品頁「實機畫面」引用的截圖要在，否則驗證會擋
        for f in glob.glob(os.path.join(REPO, 'tools', 'module-pages', '*.json')):
            with open(f, encoding='utf-8') as fh:
                doc = json.load(fh)
            for it in (doc.get('shots') or {}).get('items', []) if isinstance(doc, dict) else []:
                os.makedirs(os.path.dirname(os.path.join(self.root, it['src'])), exist_ok=True)
                shutil.copy(os.path.join(REPO, it['src']), os.path.join(self.root, it['src']))
        gen.set_root(self.root)

    def tearDown(self):
        gen.set_root(REPO)
        shutil.rmtree(self.tmp)

    def doc(self, slug):
        with open(os.path.join(gen.SRC, slug + '.json'), encoding='utf-8') as f:
            return json.load(f)

    def page(self, name):
        with open(os.path.join(self.root, name), encoding='utf-8') as f:
            return f.read()


class GeneratorTest(SiteCopy):
    def test_current_content_passes(self):
        self.assertEqual(gen.check_all(), [])

    def test_build_is_idempotent(self):
        gen.build_all()
        first = {f: self.page(f) for f in ('nexus.html', 'nexus-forge.html', 'llms.txt', 'sitemap.xml', 'search-index.json')}
        gen.build_all()
        for f, text in first.items():
            self.assertEqual(self.page(f), text, f)

    def test_validation_catches_broken_content(self):
        mods, pf = gen.load_modules(), gen.load_platform()
        m = self.doc('nexus-cardea')
        m['summary'] = [['所屬', 'x']]
        m['platform']['related'] = ['nexus-nope']
        m['inquiry_chip'] = '不存在的選項'
        m['theme']['deep'] = 'red'
        errors, _ = gen.validate(m, mods, pf)
        joined = '\n'.join(errors)
        for needle in ('是什麼', 'nexus-nope', 'inquiry_chip', 'theme.deep'):
            self.assertIn(needle, joined)

    def test_validation_rejects_progress_wording(self):
        # 對外頁面不寫進度：計畫中的能力寫成提供的功能
        mods, pf = gen.load_modules(), gen.load_platform()
        m = self.doc('nexus-library')
        m['limits'] = [{'title': '瀏覽器擴充套件為原型', 'text': '團隊空間規劃中，SQL Server 於導入時驗證。'}]
        m['faq'][0]['a'] = '目前版本尚未支援。'
        errors, _ = gen.validate(m, mods, pf)
        joined = '\n'.join(errors)
        for needle in ('limits.0.title', '原型', '規劃中', '於導入時驗證', 'faq.0.a', '目前版本', '尚未支援'):
            self.assertIn(needle, joined)

    def test_build_refuses_to_write_when_content_is_broken(self):
        m = self.doc('nexus-forge')
        m['hero']['h1'] = ''
        with open(os.path.join(gen.SRC, 'nexus-forge.json'), 'w', encoding='utf-8') as f:
            json.dump(m, f, ensure_ascii=False)
        before = self.page('nexus-forge.html')
        r = gen.build_all()
        self.assertTrue(r['errors'])
        self.assertEqual(self.page('nexus-forge.html'), before)

    def test_draft_page_is_removed_and_hidden_from_overview(self):
        gen.build_all()
        m = self.doc('nexus-library')
        m['draft'] = True
        with open(os.path.join(gen.SRC, 'nexus-library.json'), 'w', encoding='utf-8') as f:
            json.dump(m, f, ensure_ascii=False)
        r = gen.build_all()
        self.assertEqual(r['errors'], [])
        self.assertIn('nexus-library.html', r['removed'])
        self.assertFalse(os.path.exists(os.path.join(self.root, 'nexus-library.html')))
        self.assertNotIn('href="nexus-library.html"', self.page('nexus.html'))
        self.assertNotIn('nexus-library.html', self.page('llms.txt'))
        self.assertNotIn('nexus-library.html', self.page('sitemap.xml'))


class SearchTest(SiteCopy):
    def test_index_covers_every_published_page(self):
        gen.build_all()
        idx = json.loads(self.page('search-index.json'))
        urls = {e['u'] for e in idx}
        for m in gen.load_modules().values():
            self.assertIn(m['file'], urls)
        for e in json.loads(open(os.path.join(gen.SRC, '_search.json'), encoding='utf-8').read())['entries']:
            self.assertIn(e['url'], urls)

    def test_draft_product_is_left_out_of_search(self):
        m = self.doc('nexus-library')
        m['draft'] = True
        with open(os.path.join(gen.SRC, 'nexus-library.json'), 'w', encoding='utf-8') as f:
            json.dump(m, f, ensure_ascii=False)
        gen.build_all()
        self.assertNotIn('nexus-library.html', self.page('search-index.json'))

    def test_every_page_has_the_search_button(self):
        gen.build_all()
        for f in ('index.html', 'nexus-forge.html', 'contact.html'):
            self.assertIn('nav-search-btn', self.page(f), f)


class AuditTest(SiteCopy):
    def test_current_content_has_no_failing_checks(self):
        mods, pf = gen.load_modules(), gen.load_platform()
        for m in mods.values():
            fails = [c['label'] for c in gen.audit(m, mods, pf)['checks'] if c['status'] == 'fail']
            self.assertEqual(fails, [], m['slug'])
        self.assertEqual([c for c in gen.audit_platform(pf)['checks'] if c['status'] == 'fail'], [])

    def test_audit_flags_missing_keyword_and_entity_sentence(self):
        mods, pf = gen.load_modules(), gen.load_platform()
        m = self.doc('nexus-cardea')
        m['hero']['h1'] = 'Cardea｜機器身分'
        m['definition']['a'] = ['沒有實體句的回答。']
        bad = {c['label'] for c in gen.audit(m, mods, pf)['checks'] if c['status'] == 'fail'}
        self.assertIn('主關鍵字出現在 H1', bad)
        self.assertTrue(any('實體句' in b for b in bad))

    def test_site_audit_flags_progress_wording_on_hand_written_page(self):
        p = os.path.join(self.root, 'ai-companion.html')
        with open(p, encoding='utf-8') as f:
            page = f.read()
        with open(p, 'w', encoding='utf-8') as f:
            f.write(page.replace('</h2>', '（建置中）</h2>', 1))
        c = [c for c in gen.page_audit('ai-companion.html')['checks'] if c['label'].startswith('內容不寫開發進度')][0]
        self.assertEqual((c['status'], c['detail']), ('fail', '建置中'))

    def test_site_pages_have_no_progress_wording(self):
        for a in gen.site_audit():
            for c in a['checks']:
                if c['label'].startswith('內容不寫開發進度'):
                    self.assertEqual(c['status'], 'pass', (a['page'], c['detail']))

    def test_site_font_is_subset_only_with_cmap_range(self):
        # 只宣告子集，不宣告 10 MB 的完整字型；unicode-range 由子集的 cmap 產生，
        # 子集沒有的字（例如選單的 ⌕ ▾）不能落在 range 裡，否則瀏覽器會以為這支有、改用 .notdef 豆腐
        import re
        from fontTools.ttLib import TTFont
        css = open(os.path.join(REPO, 'css', 'fonts.css'), encoding='utf-8').read()
        faces = re.findall(r"@font-face \{[^}]*font-family: 'Zev Hei TC';[^}]*\}", css)
        self.assertEqual(len(faces), 1)
        self.assertIn('ZevHeiTC-F.subset.woff2', faces[0])
        self.assertIn('font-weight: 300 900;', faces[0])
        ur = re.search(r'unicode-range: ([^;]+);', faces[0]).group(1)
        spans = [[int(x, 16) for x in r[2:].split('-')] for r in ur.split(',')]
        cmap = set(TTFont(os.path.join(REPO, 'WOFF2', 'ZevHeiTC-F.subset.woff2')).getBestCmap())
        for ch in '⌕▾':
            self.assertNotIn(ord(ch), cmap)
            self.assertFalse(any(s[0] <= ord(ch) <= s[-1] for s in spans), ch)
        for ch in '奧洛治理平台':
            self.assertIn(ord(ch), cmap)
        self.assertFalse(re.search(r'LINESeed|LINE Seed', css))

    def test_guides_reach_ai_engines(self):
        # 指南頁：Article 結構化資料附出處，全文進 llms-full.txt，常見問題用深色版型的展開式問答
        gen.build_all()
        full = open(os.path.join(self.root, 'llms-full.txt'), encoding='utf-8').read()
        for rel, cfg in gen.load_pages_cfg().items():
            if cfg.get('type') != 'Article':
                continue
            page = open(os.path.join(self.root, rel), encoding='utf-8').read()
            self.assertIn('"@type": "%s"' % cfg.get('schema_type', 'Article'), page, rel)
            if cfg.get('faq'):
                self.assertIn('<details><summary>', page, rel)
            self.assertIn(cfg['headline'], full, rel)
        self.assertIn('【實務建議】', full)
        self.assertIn('"citation"', open(os.path.join(self.root, 'fsc-ai-guideline.html'), encoding='utf-8').read())

    def test_hand_written_solution_pages_join_solutions(self):
        # _platform.json solution_pages 列的手寫頁（AI 智慧語伴）要出現在選單的產業解決方案與首頁方案區，不在服務區
        gen.build_all()
        home = open(os.path.join(self.root, 'index.html'), encoding='utf-8').read()
        nav = home[home.index('id="nav-sub-solutions"'):]
        nav = nav[:nav.index('</ul>')]
        self.assertIn('社福長照', nav)
        self.assertIn('ai-companion.html', nav)
        sol = home[home.index('id="idx-solutions"'):home.index('id="idx-agency"')]
        svc = home[home.index('id="idx-services"'):]
        self.assertIn('ai-companion.html', sol)
        self.assertNotIn('ai-companion.html', svc[:svc.index('</section>')])

    def test_press_release_is_findable_but_not_linked_from_the_site(self):
        # 新聞稿給搜尋引擎、AI 與媒體用：要在 sitemap 與 llms 裡，但不出現在選單、新聞中心與站內搜尋
        rel = 'press-auro-nexus.html'
        page = open(os.path.join(self.root, rel), encoding='utf-8').read()
        self.assertIn('"@type": "NewsArticle"', page)
        self.assertIn(rel, self.page('sitemap.xml'))
        self.assertIn(rel, self.page('llms.txt'))
        self.assertIn('## 新聞稿', self.page('llms-full.txt'))
        self.assertNotIn(rel, self.page('search-index.json'))
        for f in os.listdir(self.root):
            if f.endswith('.html') and f != rel:
                self.assertNotIn('href="%s"' % rel, open(os.path.join(self.root, f), encoding='utf-8').read(), f)

    def test_platform_overview_offers_inquiry_between_sections(self):
        # 平台總覽很長：頁首之後、部署段與常見問題段之後都要有打開諮詢表單的按鈕，表單預勾 AI 治理平台
        gen.build_all()
        page = self.page('nexus.html')
        for cta in ('hero', 'band-deploy', 'band-faq'):
            self.assertRegex(page, r'data-target="#myModal" data-cta="%s"' % cta)
        self.assertIn('value="AURO NEXUS AI 治理平台" checked', page)
        self.assertLess(page.index('data-cta="band-deploy"'), page.index('id="modules"'))
        self.assertLess(page.index('關於 AURO NEXUS 的常見問題'), page.index('data-cta="band-faq"'))
        self.assertIn('href="tel:+886-2-5568-4688"', page[page.index('data-cta="band-deploy"'):])
        # 從搜尋進站的指南：頁首與文末都能直接打開諮詢表單
        for rel in ('fsc-ai-guideline.html', 'llm-gateway-guide.html'):
            g = self.page(rel)
            self.assertIn('data-target="#myModal" data-cta="guide-hero"', g, rel)
            self.assertIn('data-target="#myModal" data-cta="guide-end"', g, rel)
            self.assertLess(g.index('data-cta="guide-end"'), g.index('PAGE-FAQ:BEGIN') if 'PAGE-FAQ:BEGIN' in g else len(g), rel)

    def test_lead_offers_render_and_point_at_real_files(self):
        # 留 Email 換資料：標記要被填成表單、PDF 要存在、送出的諮詢類型要是表單既有的選項、頁面要載入 lead-magnet.js
        gen.build_all()
        offers = gen.load_offers()
        chips = gen.inquiry_chips()
        for oid, o in offers.items():
            self.assertTrue(os.path.exists(os.path.join(REPO, o['file'])), o['file'])
            self.assertIn(o['lead_type'], chips, oid)
        for rel, pdf in (('nexus.html', 'fsc-ai-guideline-checklist.pdf'), ('fsc-ai-guideline.html', 'fsc-ai-guideline-checklist.pdf'),
                         ('llm-gateway-guide.html', 'llm-gateway-poc-worksheet.pdf')):
            page = self.page(rel)
            self.assertIn('class="lm-form"', page, rel)
            self.assertIn('data-lead-file="downloads/%s"' % pdf, page, rel)
            self.assertIn('<script src="js/lead-magnet.js" defer></script>', page, rel)
        # 搬走的段落不再留在平台總覽，各自成頁
        nx = self.page('nexus.html')
        self.assertNotIn('id="nexus-v4"', nx)
        self.assertNotIn('id="nexus-voice"', nx)
        for rel in ('nexus-os.html', 'voice-studio.html'):
            self.assertIn(rel, self.page('sitemap.xml'))
            self.assertIn('"@type": "FAQPage"', self.page(rel), rel)

    def test_conversion_events_reach_ga4_only_on_production_without_extra_page_views(self):
        # GTM 沒有這些事件的觸發條件，site-events.js 直接送 GA4：只在正式網域、不多送瀏覽、不把 gtm.* 欄位帶過去
        js = self.page('js/site-events.js')
        self.assertIn("/(^|\\.)aurobase\\.com$/.test(location.hostname) ? 'G-5ENB94SQ7C' : null", js)
        self.assertIn('send_page_view: false', js)
        self.assertLess(js.index('var p = { send_to: GA_ID }'), js.index('window.dataLayer.push(o)'))

    def test_every_hand_written_page_has_breadcrumb_and_entity_aliases(self):
        # 手寫頁（首頁除外）都要有 BreadcrumbList；Organization 列出對外品牌名「奧洛 Aurobase」，AI 引擎才對得到同一個實體
        import re
        gen.build_all()
        for rel in gen.load_pages_cfg():
            path = os.path.join(self.root, rel)
            if rel == 'index.html' or not os.path.exists(path):
                continue
            s = open(path, encoding='utf-8').read()
            self.assertIn('"@type": "BreadcrumbList"', s, rel)
        home = open(os.path.join(self.root, 'index.html'), encoding='utf-8').read()
        self.assertIn('"奧洛 Aurobase"', home)
        self.assertIsNone(re.search('奧洛科技', home))
        about = open(os.path.join(self.root, 'about.html'), encoding='utf-8').read()
        self.assertIn('"@type": "AboutPage"', about)

    def test_title_width_counts_latin_as_half(self):
        self.assertEqual(gen.disp_width('AI 治理'), 3.5)

    def test_robots_blocking_ai_bots_fails_site_check(self):
        with open(os.path.join(self.root, 'robots.txt'), 'w') as f:
            f.write('User-agent: GPTBot\nDisallow: /\n')
        checks = gen.site_checks('nexus-forge.html')
        self.assertEqual(checks[0]['status'], 'fail')


class EditorTest(SiteCopy):
    def test_new_product_starts_as_draft_and_publishes_into_overview(self):
        code, body = server.create({'slug': 'nexus-vault', 'code': 'Vault', 'name_zh': '金鑰管理',
                                    'platform_leg': '安全', 'need': '集中管理金鑰與系統密碼'})
        self.assertEqual(code, 200, body)
        m = self.doc('nexus-vault')
        self.assertTrue(m['draft'])
        self.assertEqual(gen.build_all()['errors'], [])
        self.assertNotIn('nexus-vault', self.page('nexus.html'))

        # 草稿缺欄位也能存；取消草稿時才會擋
        m['draft'] = False
        code, body = server.save('nexus-vault', m)
        self.assertEqual(code, 422)

        donor = self.doc('nexus-cardea')
        for k in ('title', 'description', 'keywords', 'eyebrow', 'hero', 'summary', 'definition', 'audience',
                  'pain', 'capabilities', 'diff', 'platform', 'deploy', 'faq', 'cta'):
            m[k] = donor[k]
        code, body = server.save('nexus-vault', m)
        self.assertEqual(code, 200, body)
        self.assertTrue(os.path.exists(os.path.join(self.root, 'nexus-vault.html')))
        pf = gen.load_platform()
        self.assertIn('nexus-vault', next(lg for lg in pf['legs'] if lg['name'] == '安全')['modules'])
        self.assertIn(['集中管理金鑰與系統密碼', 'nexus-vault'], pf['needs']['rows'])
        self.assertIn('href="nexus-vault.html"', self.page('nexus.html'))
        self.assertIn('nexus-vault.html', self.page('sitemap.xml'))

    def test_solution_publishes_into_overview_menu_and_needs_table(self):
        code, body = server.create({'kind': 'solution', 'slug': 'solution-ai-demo', 'code': '示範方案', 'name_zh': '示範方案',
                                    'industry': '公部門', 'need': '示範需求'})
        self.assertEqual(code, 200, body)
        m = self.doc('solution-ai-demo')
        self.assertEqual(m['kind'], 'solution')
        donor = self.doc('solution-police-record')
        for k in ('title', 'description', 'keywords', 'eyebrow', 'hero', 'summary', 'definition', 'audience', 'pain',
                  'capabilities', 'diff', 'platform', 'deploy', 'faq', 'cta', 'flow'):
            m[k] = donor[k]
        m['draft'] = False
        code, body = server.save('solution-ai-demo', m)
        self.assertEqual(code, 200, body)
        pf = gen.load_platform()
        self.assertFalse(any('solution-ai-demo' in lg['modules'] for lg in pf['legs']))
        self.assertIn(['示範需求', 'solution-ai-demo'], pf['needs']['rows'])
        self.assertIn('href="solution-ai-demo.html"', self.page('nexus.html'))
        self.assertIn('href="solution-ai-demo.html"', self.page('index.html'))
        self.assertIn('"@type": "Service"', self.page('solution-ai-demo.html'))

    def test_solution_slug_must_use_solution_prefix(self):
        r = server.create({'kind': 'solution', 'slug': 'nexus-wrong', 'code': 'x', 'name_zh': 'x', 'industry': 'x', 'need': 'x'})
        self.assertEqual(r[0], 400)

    def test_create_rejects_bad_or_existing_slug(self):
        base = {'code': 'X', 'name_zh': 'x', 'platform_leg': '安全', 'need': 'x'}
        self.assertEqual(server.create(dict(base, slug='Vault'))[0], 400)
        self.assertEqual(server.create(dict(base, slug='nexus-forge'))[0], 409)

    def test_save_updates_date_only_when_content_changes(self):
        m = self.doc('nexus-forge')
        m['updated'] = '2000-01-01'
        with open(os.path.join(gen.SRC, 'nexus-forge.json'), 'w', encoding='utf-8') as f:
            json.dump(m, f, ensure_ascii=False)
        self.assertEqual(server.save('nexus-forge', dict(m))[0], 200)
        self.assertEqual(self.doc('nexus-forge')['updated'], '2000-01-01')
        m['cta']['heading'] = '改過的標題'
        self.assertEqual(server.save('nexus-forge', m)[0], 200)
        self.assertEqual(self.doc('nexus-forge')['updated'], gen.today())
        self.assertIn('改過的標題', self.page('nexus-forge.html'))

    def test_doc_ids_cannot_escape_the_content_folder(self):
        with self.assertRaises(ValueError):
            server.doc_path('../../etc/passwd')

    def test_http_preview_rewrites_assets_and_drops_analytics(self):
        srv = server.make_server(self.root, 0)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            port = srv.server_address[1]
            m = self.doc('nexus-scanner')
            req = urllib.request.Request('http://127.0.0.1:%d/api/preview/nexus-scanner' % port,
                                         data=json.dumps(m).encode(), method='POST',
                                         headers={'Content-Type': 'application/json'})
            out = json.loads(urllib.request.urlopen(req).read())
            self.assertEqual(out['errors'], [])
            # 共用樣式表帶內容雜湊（?v=…）；預覽伺服器取檔時忽略查詢字串
            mo = re.search(r'href="/site/(css/nexus-module\.css\?v=[0-9a-f]{8})"', out['html'])
            self.assertIsNotNone(mo)
            self.assertEqual(urllib.request.urlopen('http://127.0.0.1:%d/site/%s' % (port, mo.group(1))).status, 200)
            self.assertNotIn('googletagmanager', out['html'])
            page = urllib.request.urlopen('http://127.0.0.1:%d/site/nexus-forge.html' % port).read().decode('utf-8')
            self.assertNotIn('googletagmanager', page)
            r = urllib.request.urlopen('http://127.0.0.1:%d/site/css/nexus-module.css' % port)
            self.assertEqual(r.status, 200)
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen('http://127.0.0.1:%d/site/../../etc/passwd' % port)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == '__main__':
    unittest.main()
