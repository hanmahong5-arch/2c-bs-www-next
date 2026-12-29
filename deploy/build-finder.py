"""Build the homepage finder from approved destinations and the published library."""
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
    ["下载", "Lumen CLI 下载 · 选择操作系统", "downloads.html#lumen", "命令行 Mac Linux 下载Lumen"],
    ["演示", "知识库的三层检查 · 小熊猫 3D 图解", "atlas.html", "模型 立体 权限 三维 3D图解 小熊猫"],
    ["产品", "产品与计费 · 模型服务及软件订阅", "products.html", "价格 多少钱 怎么计费 充值 费用 报价 NewHub API价格"],
    ["产品", "Switch · 管理编程助手", "switch.html", "Claude Code Codex Gemini 配置"],
    ["产品", "Forge · 编排工作流", "forge.html", "workflow"],
    ["产品", "Kova · 任务执行与恢复", "kova.html", "durable 持久化"],
    ["图解", "Creator · 制作多平台文案", "guides.html#creator", "内容创作"],
    ["图解", "Claude2Master · 浏览提示词库", "guides.html#learn", "prompt"],
    ["图解", "寓言星球 · 亲子共读", "guides.html#stories", "故事 fable"],
    ["方案", "部署选型 · 内网、云端与混合", "#compare", "私有化 本地部署"],
    ["方案", "场景实践 · 客服、知识库与多模型", "#cases", "案例"],
    ["服务", "试点与运维服务范围", "#service"],
    ["服务", "联系硅知睿 · 咨询项目", "#contact", "邮箱 联系我们"],
    ["公司", "关于硅知睿", "about.html", "公司介绍"],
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

if len({entry[2] for entry in pages}) != len(pages):
    raise ValueError("Duplicate finder destinations")
html = index.read_text(encoding="utf8")
begin = '<script id="find-data" type="application/json">'
before, tail = html.split(begin)
after = tail.split('</script>', 1)[1]
data = json.dumps(pages, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
output = before + begin + data + "</script>" + after
if "--check" in sys.argv:
    if output != html:
        raise SystemExit("Run python deploy/build-finder.py")
else:
    index.write_bytes(output.encode())
print(f"{len(pages)} finder destinations")
