"""Build homepage and child-page finders from one set of approved destinations."""
from hashlib import sha256
from pathlib import Path
from html import unescape
import json
import re
import sys

site = Path(__file__).parent / "company"
index = site / "index.html"
pages = [
    ["下载", "Switch 下载 · Windows 安装版与便携版", "downloads.html#switch", "下载Switch 客户端 桌面版 exe 安装包 Windows下载"],
    ["下载", "路途 Lutu 下载 · Android 历史版本", "downloads.html#lutu", "安卓 手机 APK 下载路途 下载Lutu"],
    ["下载", "Lumen CLI 下载 · Windows、macOS 与 Linux", "downloads.html#lumen", "命令行 Mac Intel 苹果 Apple 芯片 下载Lumen 本地回放 离线示例"],
    ["下载", "校验文件 · 本机核对 SHA-256", "downloads.html#verify", "下载校验 检查安装包 校验码 摘要 完整性 哈希 Switch 路途 Lutu APK EXE"],
    ["演示", "知识库的三层检查 · 小熊猫 3D 图解", "atlas.html", "模型 立体 权限 三维 3D图解 小熊猫"],
    ["产品", "产品与计费 · 模型服务及软件订阅", "products.html", "价格 多少钱 怎么计费 费用 报价"],
    ["产品", "NewHub · 模型价目与分组", "https://hub.ailurus.top/pricing", "模型价格 模型单价 Lurus Hub API价格 Token 价格 查模型"],
    ["工具", "模型调用费试算 · 按 Token 估算月费", "cost.html#tokens", "API调用费 Token计算器 单价估算 估算调用费 模型成本 每千 每百万"],
    ["账户", "Lurus 钱包 · 充值与账单", "products.html#wallet", "余额 充值入口 钱包充值 NewHub 账单"],
    ["产品", "Lucrum · 比较软件订阅套餐", "https://lucrum.ailurus.top/pricing", "量化研究 定价 回测 软件价格"],
    ["产品", "New API · 已接入用户控制台", "products.html#newapi", "原控制台 旧版"],
    ["产品", "Tally · 进销存试点", "products.html#tally", "库存 企业管理"],
    ["产品", "Switch · 切换配置与恢复快照", "switch.html", "Claude Code Codex Gemini 配置 编程助手"],
    ["指南", "Switch 安装指南 · 首次连接", "switch.html#start", "Windows安装 怎么安装Switch 新手 网络测试"],
    ["图解", "Switch · 检查模型连接", "guides.html#switch", "网络控制台 连接测试 还原直连 截图"],
    ["指南", "Switch · 日常使用", "https://docs.ailurus.top/switch/usage", "如何使用 使用手册 使用说明"],
    ["指南", "Lumen CLI · 运行离线示例", "downloads.html#lumen-start", "命令行怎么用 demo sample 安装指南"],
    ["图解", "模型费用 · 从单价算到月费", "guides.html#rates", "Token 计费示例 用量计算图解"],
    ["产品", "Forge · 试走人工复核流程", "forge.html", "workflow 工作流 编排 审核"],
    ["产品", "Kova · 任务执行与恢复", "kova.html", "durable 持久化"],
    ["产品", "Memorus · 查询业务记忆", "memorus.html", "业务事实 长期记忆 交付日期"],
    ["产品", "Lux · 查看编程会话用量", "lux.html", "命令行 缓存 /cost 编码"],
    ["图解", "Creator · 制作多平台文案", "guides.html#creator", "内容创作"],
    ["图解", "Claude2Master · 浏览提示词库", "guides.html#learn", "prompt"],
    ["图解", "寓言星球 · 亲子共读", "guides.html#stories", "故事 fable"],
    ["方案", "部署选型 · 内网、云端与混合", "#compare", "私有化 本地部署"],
    ["方案", "场景实践 · 客服、知识库与多模型", "#cases", "案例"],
    ["服务", "试点与运维服务范围", "#service"],
    ["服务", "联系硅知睿 · 咨询项目", "#contact", "邮箱 联系我们"],
    ["公司", "关于硅知睿 · 企业信息与联系方式", "about.html", "公司介绍 公司地址 公司全称 备案 烟台 地址 联系方式"],
    ["公司", "保存公司名片 · 邮箱与地址", "about.html#information", "通讯录 vCard 联系人 下载公司名片"],
    ["公司", "隐私说明 · 官网与产品的数据处理", "privacy.html", "个人信息 文件上传 数据使用"],
    ["公司", "合同说明 · 服务范围与验收", "terms.html", "商务合作 问询 合同条款"],
    ["资料", "技术资料库 · 文档与测试", "library.html"],
    ["帮助", "常见问题", "#review", "FAQ"],
]
aliases = {
    "durable.html": "恢复演练 中断恢复实验室 幂等 重试 回查 durable",
    "cost.html": "算费用 费用测算 成本估算 测算 预算 价格 多少钱",
    "#plan": "验收清单 上线检查",
    "#flow": "数据流向 离线 部署演示",
    "ai-project-v1.xlsx": "下载工作簿 表格 模板",
}
rows = (site / "library.html").read_text(encoding="utf8").split('<div id="list">', 1)[1].split('</div>', 1)[0]
for line in rows.strip().splitlines():
    match = re.fullmatch(r'<a data-type="([^"]+)" href="([^"]+)"(?: download)?><span>[^<]+</span><b>([^<]+)</b><strong>([^<]+)</strong><i .*?</i></a>', line)
    if not match:
        raise ValueError(f"Review changed library markup: {line}")
    category, url, product, task = map(unescape, match.groups())
    url = url.removeprefix("index.html")
    if not re.fullmatch(r'(?:https://docs\.ailurus\.top/[\w/-]+|[\w.-]+\.(?:html|xlsx)(?:#[\w-]+)?|#[\w-]+)', url):
        raise ValueError(url)
    pages.append([category, product + " · " + task, url, aliases.get(url, "")])

# The calculator stays ahead of the illustrated walkthrough for a general cost query.
pages.append(["图解", "部署费用 · 比较三种方案", "guides.html#cost", "成本对比 费用测算步骤 截图"])
if len({entry[2] for entry in pages}) != len(pages):
    raise ValueError("Duplicate finder destinations")
html = index.read_text(encoding="utf8")
begin = '<script id="find-data" type="application/json">'
before, tail = html.split(begin)
after = tail.split('</script>', 1)[1]
data = json.dumps(pages, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
output = before + begin + data + "</script>" + after


def shared_bundle():
    """The homepage remains self-contained. Reuse its accessible UI on child pages."""
    styles = output.split("/* Task finder */", 1)[1].split("</style>", 1)[0]
    button = re.search(r'<button id="find-open".*?</button>', output, re.S)[0]
    dialog = re.search(r'<dialog id="finder".*?</dialog>', output, re.S)[0]
    layout = button + dialog + begin + data + "</script>"
    script = output.split("// The index is generated from the public library. Search terms stay in memory.\n")[1]
    script = script.split("// End shared finder.\n")[0].strip()
    if not script.endswith("})()"):
        raise ValueError("Review revised finder boundaries before publishing")
    shell = (site.parent / "finder-host.js").read_text(encoding="utf8")
    for token, content in (
        ("'FINDER_STYLE'", json.dumps(styles, ensure_ascii=False)),
        ("'FINDER_HTML'", json.dumps(layout, ensure_ascii=False)),
        ("/* FINDER_SCRIPT */", script),
    ):
        if shell.count(token) != 1:
            raise ValueError("Invalid finder template " + token)
        shell = shell.replace(token, content)
    return "// Generated by deploy/build-finder.py. Edit index.html or finder-host.js.\n" + shell


bundle = shared_bundle()
version = sha256(bundle.encode()).hexdigest()[:12]
tag = f'<script defer src="finder-v1.js?v={version}"></script>\n'
files = {index: output, site / "finder-v1.js": bundle}
# reports.html is a self-contained download. Founder is outside the public catalog.
children = ("about", "atlas", "cost", "downloads", "durable", "forge", "guides", "kova",
            "library", "lux", "memorus", "practice", "privacy", "products", "switch", "terms")
for name in children:
    path = site / (name + ".html")
    source = path.read_text(encoding="utf8")
    source = re.sub(r'<script defer src="finder-v1\.js\?v=[0-9a-f]+"></script>\n', "", source)
    if "finder-v1.js" in source or source.count("</head>") != 1:
        raise ValueError(f"Check search loader on {name}")
    files[path] = source.replace("</head>", tag + "</head>")
changed = [p for p, text in files.items() if not p.exists() or p.read_text(encoding="utf8") != text]
if "--check" in sys.argv and changed:
    raise SystemExit("Run python deploy/build-finder.py to update " + ", ".join(p.name for p in changed))
for p in changed:
    p.write_bytes(files[p].encode())
print(f"{len(pages)} finder destinations on {1 + len(children)} pages")
