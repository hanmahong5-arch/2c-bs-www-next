"""Build the public site map and static link previews.

Use --render to generate missing cover artwork with local Chrome and a Chinese
font. Use --check for a read-only, browser-free check of the published sources.
Never enumerate arbitrary files or unpublished drafts into the site map.
"""

import argparse
from hashlib import sha256
from html import escape, unescape
import json
from pathlib import Path
import re


SITE = Path(__file__).resolve().with_name("company")
TEMPLATE = SITE.with_name("preview-card.html")
ROOT = "https://www.ailurus.top/"
BRAND = "硅知睿智能科技"

# Public pages only. Kicker, two-line cover, caption and illustration.
CARDS = {
    "index": ("企业 AI 应用与运维", "企业 AI 上线\n每一步都可验证", "从小范围试点，到上线后的持续运维。", "panda"),
    "products": ("产品与计费", "按量使用\n还是按期订阅？", "看模型单价、软件套餐和部署成本。", "panda"),
    "downloads": ("软件下载", "选对版本\n再核对文件", "Windows、macOS、Linux 与 Android", "package"),
    "guides": ("产品图解", "看界面\n跟着做一遍", "从检查模型连接到试算每月费用。", "screen:switch-network"),
    "cost": ("费用测算", "算清用量\n再比较部署", "估算每月模型费用，导出计算明细。", "screen:guide-rates"),
    "library": ("技术资料库", "找一份指南\n看一次回放", "按产品和任务查阅文档、演练与测试记录。", "panda"),
    "atlas": ("三维图解", "一句咨询\n三层检查", "跟着小熊猫，检查知识来源、访问权限和中断恢复。", "model:1"),
    "practice": ("试点验收练习", "这份记录\n足以验收吗？", "从手册、工单和账单里找出缺失的证据。", "model:2"),
    "reports": ("执行回放", "一次任务\n逐步看", "沿着历史记录，复盘步骤、结果和异常。", "model:3"),
    "durable": ("中断恢复实验室", "重试三次\n会建几张工单？", "模拟一次回执丢失，比较不同的恢复策略。", "board:kova:1"),
    "switch": ("Windows 桌面应用", "Lurus Switch\n切换与恢复", "保存快照，再试一套新的编程助手配置。", "board:switch:2"),
    "forge": ("工作流编排", "Lurus Forge\n让人来复核", "由 AI 起草，复核后再决定是否发送。", "board:forge:2"),
    "kova": ("任务执行引擎", "Kova\n从中断处继续", "当工单没有回执，先查状态再决定是否重试。", "board:kova:3"),
    "memorus": ("业务记忆", "Memorus\n查证交付日期", "区分意向、确认记录和待核实的变更。", "board:memorus:2"),
    "lux": ("命令行编程助手", "Lux\n看懂一次用量", "分清常规输入与缓存命中，核对费用估算。", "board:lux:2"),
    "about": ("中国 · 烟台", "关于硅知睿", "企业 AI 应用接入、权限管理与持续运维。", "ridge"),
    "privacy": ("硅知睿智能科技", "隐私说明", "了解官网工具、咨询邮件和企业服务如何处理信息。", "ridge"),
    "terms": ("硅知睿智能科技", "合同说明", "了解服务范围与项目验收方式。", "ridge"),
}


def url(name):
    return ROOT if name == "index" else ROOT + name + ".html"


def image_source(card):
    mode, *args = card[-1].split(":")
    if mode == "board":
        product, step = args
        guide = (SITE / (product + ".html")).read_text(encoding="utf8")
        diagram = re.search(r'<div class="diagram"[^>]*>.*?</div>', guide, re.S)[0]
        artwork = diagram + f'<style>.diagram [data-case]:not([data-case~="{step}"]){{display:none}}</style>'
        assets = []
    elif mode == "package":
        assets, artwork = [], ""
    else:
        art = {"panda": "ailurus-circuit.webp", "ridge": "ridge-01.jpg",
               "model": "atlas-{}.webp", "screen": "{}.png"}[mode].format(*args)
        assets = [art]
        artwork = "" if mode == "ridge" else f'<img src="company/{art}" alt="">'
    # Keep existing links stable until the visual inputs actually change.
    data = [TEMPLATE.read_bytes(), json.dumps(card).encode(), artwork.encode()]
    data.extend((SITE / f).read_bytes() for f in ["product-v1.css", "house-01.png", *assets])
    return mode, artwork, sha256(b"\0".join(data)).hexdigest()[:10]


def render(page, card, mode, artwork, target):
    page.goto(TEMPLATE.as_uri())
    page.evaluate("""async ([mode, art, category, title, caption]) => {
        document.body.className = mode;
        document.querySelector('#art').innerHTML = mode === 'package' ?
            document.querySelector('#package').innerHTML : art;
        document.querySelector('.category').textContent = category;
        document.querySelector('h1').textContent = title.replace(/？$/, '');
        document.querySelector('h1').classList.toggle('question', title.endsWith('？'));
        document.querySelector('.caption span').textContent = caption;
        await Promise.all([...document.images].map(image => image.decode()));
        await document.fonts.ready;
        const bounds = selector => document.querySelector(selector).getBoundingClientRect();
        const text = bounds('h1');
        if (mode !== 'ridge' && text.right > bounds('#art').left - 5)
            throw new Error('Title collides with illustration: ' + title);
        if (text.bottom > bounds('.caption').top - 20 || bounds('.category').top < bounds('.identity').bottom + 20)
            throw new Error('Title collides with brand or caption: ' + title);
    }""", [mode, artwork, *card[:3]])
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(page.screenshot(type="jpeg", quality=92, animations="disabled"))
    print("Rendered", target.name)


START = "<!-- link preview -->"
END = "<!-- /link preview -->"


def metadata(name, html, image, card):
    title = unescape(re.search(r"<title>(.*?)</title>", html)[1])
    description = unescape(re.search(r'<meta name="description" content="([^"]+)">', html)[1])
    heading = card[1].replace("\n", "，")
    label = heading + ("" if heading.endswith("？") else "。") + card[2]
    canonical = url(name)
    tags = [START, f'<link rel="canonical" href="{canonical}">']
    properties = {
        "og:site_name": BRAND, "og:locale": "zh_CN", "og:type": "website",
        "og:url": canonical, "og:title": title, "og:description": description,
        "og:image": ROOT + image, "og:image:type": "image/jpeg",
        "og:image:width": 1200, "og:image:height": 630, "og:image:alt": label,
    }
    for key, value in properties.items():
        tags.append(f'<meta property="{key}" content="{escape(str(value))}">')
    tags.append('<meta name="twitter:card" content="summary_large_image">')
    if name == "index":
        identity = {
            "@context": "https://schema.org", "@type": "Organization", "@id": ROOT + "#company",
            "name": BRAND + "（烟台）有限公司", "alternateName": BRAND, "url": ROOT,
            "logo": ROOT + "house-01.png", "email": "contact@ailurus.top",
        }
        tags.append('<script type="application/ld+json">' +
                    json.dumps(identity, ensure_ascii=False, separators=(",", ":")) + "</script>")
    tags.append(END)
    for marker in (START, END):
        if html.count(marker) > 1:
            raise ValueError(f"Duplicate preview block on {name}")
    clean = re.sub(re.escape(START) + ".*?" + re.escape(END) + "\n", "", html, flags=re.S)
    if START in clean or END in clean or 'rel="canonical"' in clean or 'property="og:' in clean:
        raise ValueError(f"Unexpected preview metadata on {name}")
    at = re.search('<meta name="description"[^>]*>\n', clean).end()
    return clean[:at] + "\n".join(tags) + "\n" + clean[at:]


def build(check=False, page=None):
    files = {}
    for name, card in CARDS.items():
        mode, artwork, version = image_source(card)
        image = f"preview/{name}-{version}.jpg"
        cover = SITE / image
        if page and not cover.exists():
            render(page, card, mode, artwork, cover)
        if not cover.exists():
            raise SystemExit(f"Missing {image}. Run python deploy/build-previews.py --render")
        data = cover.read_bytes()
        if not (data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9") and len(data) < 500_000):
            raise ValueError(f"Invalid or oversized cover {image}")
        html = SITE / (name + ".html")
        files[html] = metadata(name, html.read_text(encoding="utf8"), image, card)
    files[SITE / "sitemap.xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join(f"  <url><loc>{url(name)}</loc></url>\n" for name in CARDS) + "</urlset>\n")
    files[SITE / "robots.txt"] = f"Sitemap: {ROOT}sitemap.xml\n"
    changed = [p for p, text in files.items() if not p.exists() or p.read_text(encoding="utf8") != text]
    if check and changed:
        raise SystemExit("Stale previews. Run python deploy/build-previews.py for " +
                         ", ".join(p.name for p in changed))
    for p in changed:
        p.write_bytes(files[p].encode())
    print(len(CARDS), "public pages,", len(changed), "sources updated")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--render", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.render:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 1200, "height": 630}, reduced_motion="reduce")
            page.route("https://**/*", lambda route: route.abort())
            build(page=page)
            browser.close()
    else:
        build(check=args.check)
