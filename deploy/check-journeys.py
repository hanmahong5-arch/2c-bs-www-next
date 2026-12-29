"""Exercise the static site's search, product guides, download verification and budget handoff.

Run without arguments for local files, or pass the published HTTPS site root.
File inputs use inert test data. No real messages, orders or account changes.
"""

from contextlib import contextmanager
import csv
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright


SITE = Path(__file__).resolve().with_name('company')
WIDTHS = (320, 390, 768, 861, 901, 1440)
GUIDES = ('switch', 'forge', 'kova', 'memorus', 'lux')


class Links(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(file.read_text(encoding='utf-8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if 'id' in fields:
            assert fields['id'] not in self.ids, fields['id']
            self.ids.add(fields['id'])
        for field in ('href', 'src', 'for', 'aria-labelledby', 'aria-describedby'):
            if field not in fields:
                continue
            if field in ('href', 'src'):
                self.links.append(fields[field])
            else:
                self.links += ['#' + name for name in fields[field].split()]


def check_links():
    pages = {file.name: Links(file) for file in SITE.glob('*.html')}
    # The practice page reads scene names from its navigation, not element IDs.
    practice = pages['practice.html']
    scenes = {link[1:] for link in practice.links if link.startswith('#')} - practice.ids
    assert scenes == {'knowledge', 'support', 'models'}
    pages['practice.html'].ids.update(scenes)
    index = (SITE / 'index.html').read_text(encoding='utf-8')
    rows = json.loads(index.split('<script id="find-data" type="application/json">')[1].split('</script>')[0])
    pages['index.html'].links += [row[2] for row in rows]
    for name in pages:
        for link in pages[name].links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                assert url.scheme in ('https', 'mailto'), (name, link)
                continue
            path = 'index.html' if url.path in ('/', './') else url.path.lstrip('/') or name
            assert (SITE / path).is_file(), (name, link)
            if url.fragment:
                assert url.fragment in pages[path].ids, (name, link)
    print('Verified links and labels on', len(pages), 'pages and', len(rows), 'search destinations', flush=True)


def no_overflow(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (page.url, page.viewport_size)


def check_products(page, base):
    page.goto(base+'index.html')
    page.locator('#find-open').click()
    searches = {
        '模型价目': 'https://hub.ailurus.top/pricing', 'Lucrum 套餐': 'https://lucrum.ailurus.top/pricing',
        '充值': 'products.html#wallet', '进销存': 'products.html#tally', '校验文件': 'downloads.html#verify',
        'Switch 安装指南': 'switch.html#start', '回放': 'downloads.html#lumen',
        '复核 流程': 'forge.html', '业务记忆': 'memorus.html', 'Lux 缓存': 'lux.html',
        'Token 试算': 'cost.html#tokens',
    }
    for text, url in searches.items():
        page.fill('#find-input', text)
        match = page.locator('.found').first
        assert match.count() and match.get_attribute('href') == url, (text, match.all_text_contents())
    page.locator('#find-input').press('Enter')
    page.wait_for_url('**/cost.html#tokens')
    assert page.locator('#tokens').evaluate('d=>d.open')
    page.goto(base+'products.html')
    assert page.locator('.routes a').evaluate_all('as=>as.map(a=>a.getAttribute("href"))') == [
        'https://hub.ailurus.top/pricing', 'https://lucrum.ailurus.top/pricing', 'cost.html'
    ]
    for width in WIDTHS:
        page.set_viewport_size({'width':width, 'height':844})
        no_overflow(page)
        assert page.locator('.routes a').last.bounding_box()['y'] < 780
        for anchor in ('wallet', 'online', 'desktop', 'enterprise', 'billing'):
            page.locator(f'.hero a[href="#{anchor}"]').click()
            assert page.url.endswith('#'+anchor)
            rect = page.locator('#'+anchor).bounding_box()
            assert page.locator('header').bounding_box()['height'] <= rect['y'] < 844, (anchor, rect)
    for name in GUIDES:
        page.goto(base+name+'.html')
        for width in WIDTHS:
            page.set_viewport_size({'width':width, 'height':844})
            for i in (0, 1, 2, 0):
                page.locator('.choices label').nth(i).click()
                assert page.locator('.reading p:visible').count() == 1
                assert page.locator('.reading p:visible').get_attribute('data-case') == str(i+1)
                assert page.locator('.diagram g[data-case]:visible').count() >= 1
                no_overflow(page)
            page.locator('#one').press('ArrowRight')
            assert page.is_checked('#two')
            page.locator('#two').press('ArrowRight')
            assert page.is_checked('#three')
            page.locator('#three').press('ArrowRight')
            assert page.is_checked('#one')
        page.locator('a[href="#start"]').press('Enter')
        assert page.url.endswith('#start') and page.locator('#start li').count() == 3
    print('Verified product selection, keyboard and all 15 guide states', flush=True)


@contextmanager
def no_requests(page):
    requests = []
    def record(request):
        requests.append(request.resource_type)
    page.on('request', record)
    try:
        yield
    finally:
        page.remove_listener('request', record)
    assert not requests, requests


def check_files(page, base):
    page.set_viewport_size({'width':320,'height':900})
    page.goto(base+'switch.html#start')
    page.locator('#start a[href="downloads.html#switch"]').click()
    page.wait_for_url('**/downloads.html#switch')
    page.locator('#switch a[href="#verify"]').click()
    assert page.url.endswith('#verify')
    links = page.locator('a[data-bytes]')
    assert links.count() == page.locator('#release option').count() == 9
    page.locator('#digests summary').press('Enter')
    for i in range(9):
        link = links.nth(i)
        prefix = 'https://github.com/hanmahong5-arch/lumen/releases/download/' if i>=5 else 'https://releases.ailurus.top/'
        assert link.get_attribute('href').startswith(prefix)
        expected = link.get_attribute('data-sha256')
        assert re.fullmatch('[a-f0-9]{64}', expected)
        page.select_option('#release', str(i))
        assert page.text_content('#digest') == expected
        assert page.text_content('#filename') == link.get_attribute('href').split('/')[-1]
        no_overflow(page)

    def select(data, state, phrase):
        page.set_input_files('#package', {'name':'fixture.exe', 'mimeType':'application/octet-stream', 'buffer':data})
        page.wait_for_function("v=>document.querySelector('#result').dataset.state===v", arg=state)
        assert phrase in page.inner_text('#result')
        assert page.input_value('#package') == ''

    # Shrink one fixture's manifest values. Exercise the actual file reader and hashing function.
    data = b'local test content'
    links.first.evaluate("""(el, values) => Object.assign(el.dataset, values)""",
                         {'bytes':str(len(data)), 'sha256':sha256(data).hexdigest()})
    with no_requests(page):
        select(data, 'pass', 'Switch')
        select(data[:-1], 'fail', '大小')
        select(data[:-1]+b'!', 'fail', 'SHA-256')
        select(data, 'pass', 'Switch')
        assert page.input_value('#release') == '0'
        # A late read cannot overwrite the failure message for a newer selection.
        page.evaluate("""() => {
          const read = File.prototype.arrayBuffer;
          File.prototype.arrayBuffer = function(){
            File.prototype.arrayBuffer=read;
            return new Promise(resolve=>{ window.finishRead=()=>resolve(read.call(this)); });
          };
        }""")
        page.set_input_files('#package', {'name':'slow.exe','mimeType':'application/octet-stream','buffer':data})
        select(b'too short','fail','大小')
        page.evaluate('async()=>{finishRead(); await new Promise(requestAnimationFrame)}')
        assert '大小' in page.inner_text('#result')
    print('Verified local matching, incomplete, different and superseded files', flush=True)


def check_contact(page, base):
    page.set_viewport_size({'width':320, 'height':850})
    page.goto(base+'products.html#newapi')
    page.locator('#newapi a[href*="product=newapi"]').click()
    page.wait_for_url('**/index.html?product=newapi#contact')
    assert page.input_value('#interest-product') == 'newapi'
    assert page.is_checked('#product-topic input')
    no_overflow(page)
    with no_requests(page):
        choices = page.locator('#interest-product option')
        for i in range(1, choices.count()):
            selected = choices.nth(i)
            page.select_option('#interest-product', selected.get_attribute('value'))
            message = urlsplit(page.get_attribute('#write', 'href'))
            assert message.scheme == 'mailto' and message.path == 'contact@ailurus.top'
            fields = parse_qs(message.query)
            assert selected.text_content() in fields['subject'][0]
            assert fields['body'] == [page.text_content('#draft')]
            assert selected.text_content() in fields['body'][0]
        page.select_option('#interest-product', '')
        assert 'New API' not in page.text_content('#draft')
    page.goto(base+'index.html?product=UnknownSelection#contact')
    assert page.input_value('#interest-product') == ''
    assert 'UnknownSelection' not in page.get_attribute('#write','href')
    page.goto(base+'about.html')
    with page.expect_download() as saved:
        page.locator('a[download]').click()
    assert saved.value.suggested_filename == 'ailurus-contact.vcf'
    lines = saved.value.path().read_bytes().split(b'\r\n')
    assert lines[-1] == b'' and lines[0] == b'BEGIN:VCARD' and lines[-2] == b'END:VCARD'
    assert all(len(line)<=75 and b'\n' not in line for line in lines)
    card = b'\r\n'.join(lines).decode('utf-8').replace('\r\n ', '')
    assert 'EMAIL;TYPE=INTERNET,WORK:contact@ailurus.top' in card
    assert 'ORG:' + page.locator('dd').first.text_content() in card
    assert 'URL:https://www.ailurus.top/' in card
    street = card.split('ADR;TYPE=WORK:;;')[1].split(';')[0]
    assert street in page.locator('dd').nth(2).text_content()
    print('Verified product drafts and company vCard, without sending mail', flush=True)

def check_rates(page, base):
    page.goto(base+'products.html#newhub')
    page.locator('#newhub a[href="cost.html#tokens"]').click()
    page.wait_for_url('**/cost.html#tokens')
    assert page.is_disabled('#apply-rate')
    cells = page.locator('#costs input')
    cloud = cells.nth(7)
    with no_requests(page):
        page.click('#rate-sample')
        assert page.inner_text('#monthly') == '¥48.00'
        assert '演示数据' in page.inner_text('#rate-source')
        for width in WIDTHS:
            page.set_viewport_size({'width':width,'height':900})
            no_overflow(page)
        page.select_option('#rate-unit','9')
        assert page.input_value('#rate-in') == '0.002'
        assert page.inner_text('#monthly') == '¥48.00'
        page.select_option('#rate-currency','USD')
        assert page.inner_text('#monthly') == '$48.00'
        assert page.is_disabled('#apply-rate')
        page.fill('#fx','0')
        assert page.is_disabled('#apply-rate')
        page.fill('#fx','7.23')
        assert '¥347.04' in page.inner_text('#pieces')
        page.click('#apply-rate')
        assert cloud.input_value() == '347.04' and cells.nth(6).input_value() == '500'
        assert '折算汇率 7.23' in page.inner_text('#assumptions')
    with page.expect_download() as export:
        page.click('#download')
    with export.value.path().open(encoding='utf-8-sig',newline='') as source:
        rows = list(csv.reader(source))
    assert all(len(row) == 13 for row in rows)
    assert rows[2][5] == '347.04' and rows[2][-1].startswith('含演示数据')
    assert '折算汇率 7.23' in rows[2][-1] and rows[1][-1] == rows[3][-1] == ''
    page.click('#undo')
    assert cloud.input_value() == '2100' and not page.inner_text('#assumptions')
    page.click('#rate-clear')
    assert page.is_disabled('#apply-rate')
    page.click('#rate-undo')
    assert page.input_value('#fx') == '7.23'
    page.click('#rate-clear')
    for field, value in (('rate-in','5'),('count-in','1'),('count-out','0'),('calls','1000')):
        page.fill('#'+field,value)
    assert page.is_disabled('#apply-rate')  # Blank price is not free.
    page.fill('#rate-out','0')
    assert page.inner_text('#monthly') == '¥0.01'  # Round half up at 0.005.
    page.fill('#calls','1')
    assert page.is_disabled('#apply-rate') and '低于' in page.inner_text('#monthly')
    page.fill('#calls','0')
    assert page.inner_text('#monthly') == '¥0.00' and page.is_enabled('#apply-rate')
    for field, bad in (('rate-in','-2'),('rate-in','0.1234567'),('rate-out','1e2'),('count-in','1.2'),
                       ('calls','1000000000'),('calls','=1+1'),('count-out','NaN')):
        value = page.input_value('#'+field)
        page.fill('#'+field,bad)
        assert page.is_disabled('#apply-rate') and page.get_attribute('#'+field,'aria-invalid')=='true', bad
        page.fill('#'+field,value)
    page.fill('#calls','1000000')
    page.fill('#rate-in','999999999')
    page.fill('#count-in','2')
    assert page.is_disabled('#apply-rate') and '上限' in page.inner_text('#preapply')
    page.fill('#rate-in','5')
    page.select_option('#destination','2')
    page.click('#apply-rate')
    assert cells.nth(8).input_value()=='10.00' and '自填估算' in page.inner_text('#assumptions')
    page.click('#clear')
    assert not page.inner_text('#assumptions')
    page.click('#undo')
    assert '自填估算' in page.inner_text('#assumptions')
    cells.nth(8).fill('0')
    assert not page.inner_text('#assumptions')
    print('Verified rate units, currencies, rounding, invalid values, undo and CSV provenance', flush=True)


def run(base):
    check_links()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome')
        page = browser.new_page(reduced_motion='reduce', has_touch=True)
        page.set_default_timeout(12000)
        page.set_default_navigation_timeout(60000)
        errors = []
        page.on('pageerror', lambda error:errors.append(error))
        check_products(page, base)
        check_contact(page, base)
        check_rates(page, base)
        check_files(page, base)
        assert not errors, errors
        basic = browser.new_page(java_script_enabled=False,viewport={'width':390,'height':844})
        basic.goto(base+'switch.html')
        basic.locator('label[for="two"]').click()
        assert basic.locator('.reading p:visible').get_attribute('data-case') == '2'
        basic.goto(base+'downloads.html#verify')
        assert basic.locator('[href="#verify"]:visible').count() == 0
        assert '手动核对 SHA-256' in basic.inner_text('#verify')
        basic.locator('#switch summary').click()
        assert basic.locator('#switch a[href$="manifest.json"]').is_visible()
        browser.close()
    print('Verified no-JavaScript guide and manual download options')


if __name__ == '__main__':
    root = sys.argv[1] if len(sys.argv)>1 else SITE.as_uri()
    if not root.startswith(('file://','https://')):
        raise SystemExit('Use a local file URI or an HTTPS site root')
    run(root.rstrip('/')+'/')
