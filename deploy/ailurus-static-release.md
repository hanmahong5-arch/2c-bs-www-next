# 公司官网静态发布记录

2026-12-29 20:08 UTC 修正 WebKit 点按搜索后关闭弹窗时的焦点返回。为默认请求 `favicon.ico` 的浏览器提供 16、32、48、64 像素的公司标识。首页 SHA-256 为 `3dd1a7030f12dda8f8f5ca5485a1ddf05acf24fe4c96775bbd00051adc4ec8f7`。在 `deploy/company/` 中执行 `sha256sum -c ../releases/2026-12-29-3dd1a703.sha256` 核对 [19 个文件](releases/2026-12-29-3dd1a703.sha256)。使用 `node deploy/build-favicon.mjs --check` 检查从现有标识生成的图标。

- 在相同的触屏操作下，WebKit 修正前失焦，修正后回到搜索按钮。`python deploy/check-finder.py` 默认启动临时本地网页服务。分别指定 `--engine chrome`、`--engine firefox`、`--engine webkit`，也可以追加 `https://www.ailurus.top`。本地和公网各验证 17 页、4 种宽度、3 种引擎，共 204 组导航操作。浏览器模拟未覆盖所有移动设备。
- 两个域名 44 个 HTTPS 响应与最终发布内容一致。6 个静态资源从 2,145,586 字节降到 1,344,154 字节。候选包在页面默认状态及搜索弹窗打开时分别运行 38 次、34 次 axe-core 4.11.2 检查，所测规则通过。
- 备份位于 `/var/www/ailurus-release-3dd1a703/`。在 `previous/` 核对 `../previous.sha256`，在站点根目录核对发布目录的 `candidate.sha256`。回滚时原子恢复旧脚本、16 个子页和首页，保留新增的默认图标。

2026-12-29 20:01 UTC 将本地搜索扩展到 17 页，收录 80 个公开入口。首页 SHA-256 为 `a465de2feef7cd01181d29753aaa9d9211eb60d6a16850dc74f99d5de616e660`。在 `deploy/company/` 执行 `sha256sum -c ../releases/2026-12-29-a465de2f.sha256` 可核对 [18 个文件](releases/2026-12-29-a465de2f.sha256)。

- 搜索词在当前页面处理。支持中文问句、分词和全角输入。试算、验收与中断演练默认在新标签页打开搜索结果。图册和进度导入框打开时保留现有对话框操作。单文件回放没有增加外部依赖。
- 两个域名的 42 个 HTTPS 响应匹配。本地与公网运行 `python deploy/check-finder.py`，在 4 种宽度下分别检查 17 页的触摸操作、推荐入口和焦点。通过 Chrome 验证切换资料后保留试算及演练进度。WebKit 另有触摸关闭后焦点回到文档的问题，需要单独复测。
- 备份目录为 `/var/www/ailurus-release-a465de2f/`。核对 `previous.sha256` 和 `candidate.sha256`，确认版本后从 `previous/` 逐个原子恢复 17 页，最后恢复首页。保留 `finder-v1.js` 供已打开的页面使用。

2026-12-29 19:39 UTC 优化官网与旧版 New API 的公开静态资源传输。首页内容沿用 `42223831`。官网的 5 个脚本、样式和三维模型从 2,122,431 字节降至 1,335,293 字节。旧入口此次首屏使用的 14 个带版本号的脚本和样式从 7,543,735 字节降至 2,212,396 字节。数据仅计响应正文。

- [官网规则](nginx/ailurus-static-gzip.conf) 位于 `ailurus` 的 HTTPS 服务内、默认静态资源位置之前。[旧入口规则](nginx/ailurus-newapi-gzip.conf) 位于 `ailurus-products-ssl` 的 `location /` 末尾，只对 `newapi.ailurus.top` 对应版本路径开启压缩。保留上游内容替换。合并时检查同名规则，避免重复添加。应用 [Nginx gzip 模块](https://nginx.org/en/docs/http/ngx_http_gzip_module.html) 后先检查配置，再平滑重载。
- 先在仅本机可访问的临时实例比对新旧配置，再在线上复核 27 个公开地址的原始响应和解压结果。`python deploy/test-transfer.py` 检查路径和域名条件，`python deploy/check-transfer.py --legacy` 复核公网字节和访客页。另复测三维图解、分享及产品操作流程。
- 以 390 × 844 像素 Chromium 新访客窗口打开旧入口，从访问开始到正文可见文字超过 50 个字符。上线前两次为 23.70 秒、34.67 秒，上线后为 20.73 秒、17.91 秒。每组仅两个样本，网络和上游响应都影响等待时间，仍需关注首次加载。
- 旧配置与候选版本保存在 `/var/backups/ailurus-transfer-32007565-deac127b/`。回滚前分别在其 `previous/` 和 `/etc/nginx/sites-available/` 下核对 `previous.sha256` 与 `candidate.sha256`。只在版本一致时原子恢复 `ailurus` 和 `ailurus-products-ssl`。执行 `nginx -t`，通过后执行 `systemctl reload nginx`，再检查首页、图解与旧版控制台。

2026-12-29 19:25 UTC 发布 18 页链接预览、站点地图及 Switch、Forge、Kova、Memorus、Lux 的步骤分享。首页 SHA-256 为 `4222383182f60589c40af45aac7a752fbb005d95b927f3dca2dbbaf9dba2b7ef`。在 `deploy/company/` 目录中运行 `sha256sum -c ../releases/2026-12-29-42223831.sha256` 可复核 [40 个文件](releases/2026-12-29-42223831.sha256)。

- 公开页面在 `deploy/build-previews.py` 的 `CARDS` 中维护。修改插图、模板或封面文案后使用 `--render` 生成新版本，再执行 `python deploy/build-previews.py --check`。纯静态页面在不执行脚本时也能读取规范地址与预览。Founder 未列入站点地图。
- 公网两个 HTTPS 域名的 86 个响应与发布清单一致。`python deploy/check-sharing.py https://www.ailurus.top` 核对图片尺寸和 60 组步骤链接。剪贴板由测试页模拟，预览样式以分享客户端为准。另复测 `check-journeys.py` 与 `check-atlas.py`，官网引用的 32 个文档地址均能打开对应标题。
- 回滚前核对 `/var/www/ailurus-release-42223831/previous/` 下的 `../previous.sha256` 与 `/var/www/ailurus/` 下的 `/var/www/ailurus-release-42223831/candidate.sha256`。确认线上仍是本版后逐个原子恢复 18 个旧页面，先恢复子页再恢复首页。将本次新增的 `sitemap.xml` 和 `robots.txt` 移回发布备份目录。保留分享脚本、样式和预览图供缓存页面使用。

2026-12-29 19:06 UTC 发布产品目录和五个交互示例，更新九个下载文件的入口与本机校验，增加模型月费试算、图解和公司名片。首页 SHA-256 为 `470c95a20752065c75ebf2ccd6e63820f2e062c048370d1cd814676ac6c01d14`。

- 发布包的 17 个文件见 [SHA-256 清单](releases/2026-12-29-470c95a2.sha256)。在本次发布提交的 `deploy/company/` 目录下执行 `sha256sum -c ../releases/2026-12-29-470c95a2.sha256` 可复核发布内容。资源先上线，首页最后切换。
- 回滚前，在 `/var/www/ailurus-release-470c95a2/previous/` 中运行 `sha256sum -c ../previous.sha256`，并在 `/var/www/ailurus/` 中运行 `sha256sum -c /var/www/ailurus-release-470c95a2/candidate.sha256`。确认线上仍是本版后，在同一文件系统逐个原子替换 14 个旧文件，最后恢复首页。保留 `product-v1.css`、`guide-rates.png` 和 `ailurus-contact.vcf` 供已打开的页面使用。
- `www.ailurus.top` 和 `ailurus.top` 的 40 个 HTTPS 响应均与发布包一致。公网运行 `python deploy/check-journeys.py https://www.ailurus.top`。本地对 19 页各做手机与桌面两次自动无障碍检查，所测规则通过。九个下载文件均已核对字节数与 SHA-256，未执行安装。产品示例使用本地模拟数据。

2026-12-29 发布首页站内搜索，首页 SHA-256 为 `875197dd477678bb7bbc56e9d2a385e2510de0056134edc08407e1e9a8f2548a`。旧版位于 `/var/www/ailurus-release-875197dd/previous.html`。已核对两个 HTTPS 域名并运行公网搜索交互检查。更新产品或文档时运行 `python deploy/build-finder.py`，随后运行 `python deploy/build-finder.py --check` 和 `python deploy/check-company.py`。索引从资料库与手选页面生成，搜索词仅在页面中处理。设计与复核提示词见 deploy/skills/ailurus-web/SKILL.md。

2026-12-29 发布知识库 3D 图解。首页 SHA-256 为 `add16502af553b30f35017e94c77317491e59a37c389e6bebd71e98b9fe0786d`，旧版位于 `/var/www/ailurus-release-add16502/previous.html`。回滚时恢复首页并保留图解页。已比对公网文件并执行 `python deploy/check-atlas.py https://www.ailurus.top`。本地另运行 `python deploy/check-company.py`。

- [Mint Red Panda](https://mint.gg/free-3d-models/red-panda) 提供 CC0 GLB 和贴图。自定义骨骼权重依赖该模型的坐标，换模型时重新检查。Three.js MIT 许可保存在 three-license.txt。
- [Poly Haven Studio Small 08](https://polyhaven.com/a/studio_small_08) 提供 CC0 1K HDR。运行 `node deploy/build-atlas.mjs` 将光照系数写入 atlas-light.json 并用 Bun 打包脚本。HDR 仅用于构建。
- 更新静态图时以 1440 × 960 视口、1.5 倍像素密度和减少动态效果模式打开图解，在画布就绪后隐藏 #legend 并移除 figure 圆角。逐层截取 #space，以 WebP 质量 90 编码，检查三张图与动态图一致。先发布模型和资源，再发布图解页与首页。

2026-12-26 在 durable.html 增加重试策略对照与 JSON 进度导入。SHA-256 为 `6724de499fed2c02f2ab39937b1fe704f328a5f2672e37aa08adbf7ab677b8f8`。回滚时将 `/var/www/ailurus-release-6724de49/previous.html` 恢复为 durable.html。两个域名均已核对，公网 Chrome 独立浏览器上下文完成三种情景的进度转移。兼容 94d1915 的已完成演练。版本 1 校验包含事件文本，修改事件文案前请保留原版本解析与迁移测试。

2026-12-26 发布中断恢复实验室 durable.html。首页 SHA-256 为 `4855001b0bddb94f0e2924bade398d61cbab3dbcfb255feb6c4fef679cb973b8`。恢复旧版时从 `/var/www/ailurus-release-4855001b/previous/` 分别恢复 index.html、library.html、reports.html，保留新页面供已分享链接使用。四份公网文件与本地一致，Chrome 公网三场景验证通过。

浏览器模拟采用 IndexedDB，每种情景只保留一轮。无存储权限时使用页面内存。演练 JSON 版本 1。Kova 本地工作副本在 kova-build 的 Linux 环境运行 `cargo test --locked --offline -p kova --no-default-features --features pure-rust,workflow,workflow-http --test idempotency_key_crash_replay --test effect_readback_crash_replay --test approval_policy_crash_replay -- --test-threads=1`，分别通过 9、20、12 项。测试覆盖模拟服务，不代表生产系统的端到端保证。

2026-12-26 发布技术资料库与离线回放。首页 SHA-256 为 `f931e9af15a9a4b3f514a32d0f72a1a31acc3d19b78e61d6a636b026be9a2f22`。回滚首页使用 `/var/www/ailurus-release-f931e9af/previous.html`，保留 library.html 和 reports.html。三个文件均已核对公网字节。Chrome 直接下载回放页并在断网后切换工单成功。

资料库人工选取 30 篇公开文档、6 组回放或摘要和 7 项工具。回放只使用以下本地快照的步骤耗时、状态与统计量，更新时复核数据及说明，禁止直接发布日志和原始脚本。

- 2b-bs-forge/tests/joint/artifacts 下的 forge-kova-lumen-lifecycle.html 与 demo-canned-lifecycle.html
- 2c-cli-lumen/lumen-demo-lifecycle.html
- 2b-svc-kova 下的 demo-llm-wf1 至 wf4 对应 lifecycle HTML、demo-reconcile-flow.html 及 2026-03-01 的 test-report.html

2026-12-26 发布小熊猫主视觉与产品导航。首页 SHA-256 为 `52e77ecd4f86627ac3281a32a2d343744711ea02847ec996c9e313c7189dd23d`。回滚时使用 `/var/www/ailurus-release-52e77ecd/previous.html`，保留 ailurus-circuit.webp。上版首页摘要为 `e5be713384b67c41cf8bbcfb3d1f16b9ffd4bdb381721fa39995e31b5222e118`。本次仅发布首页和 WebP，保留现网产品、下载、指南与联系信息。两个域名的 HTTPS 首页和主图已校验，三条产品入口均返回 200。

发布前发现 Nginx 于 12 月 25 日因上游 www.lurus.cn 解析失败而启动失败。配置复检通过后已启动原服务。未变更 DNS、反向代理或重启策略。

2026-12-12 核对了 `ailurus.top` 和 `www.ailurus.top`。两个域名由同一台 Nginx 服务器提供静态页面，根目录为 `/var/www/ailurus`。当前发布源为 `deploy/company/`，与 Next.js 的 `SITE_PROFILE=company` 预览和 `www.lurus.cn` 的 Kubernetes 发布流程分开。

本次发布保留了旧首页的企业名称、地址、邮箱及备案链接。发布前后以现网文件和本地文件逐字节比对。页面不提交表单，咨询内容仅用于在访客本机生成邮件草稿。

| 版本 | 首页 SHA-256 |
| --- | --- |
| 发布前 | `c64603c5b06a59397a2dd503d003946571501630c7d6b11c08cf1ebbdb494ba9` |
| 首次发布 | `52cbfcb8c3fcdf2f2ce1940d69ea652afd31f2759c166f0afb9c8dde347cda17` |
| 验收清单版 | `64f22ce23eebf54956f980f14c6a00c8782913fe95b294ab237c84b26ee97155` |
| 交互分层图版 | `a4c104327f3e937cf9dc4c7777104b2104ce46a24f5002edf88c924a14825359` |
| 场景实践与工作簿版 | `f48d7890b65987897b3e31eabfa05fc8b6e112b7e18a2f11373f150cf0c0c98e` |
| 部署费用测算版 | `4f5972675d11dc5cee5b951124cd210fc9de6d71eeacd596aa73b91dcea92d7e` |
| 试点验收练习版 | `fc3ce03b629f1edd593169388e8d56164a8d41e6d6099503e4f86e2805d64d64` |
| 产品下载版 | `8a23f851860ef61a3dcdd17b9e22b796321580219de5479e2653fa1550e378f5` |
| 试点选型版 | `1644577fcb4a247d4d6039ffd79f61dc550b8dd805888abd5aca534755e6711b` |
| 数据流向模拟版 | `bd19e8da91f4bfebbfd262366dd543ad792a09b904cc9550061d12221a75bf07` |
| 产品图解版 | `6b204de17b5e9acf904b7767ba3a64dd65ff33e71c39ff6c839c0935dd50d533` |

产品图解版备份目录为 `/var/www/ailurus-release-6b204de1/`，回滚时将 previous.html 和 previous-downloads.html 分别恢复为首页和下载页。保留 guides.html 与五份截图供直接访问。两个域名的 13 个文件已逐字节核对。图解页 SHA-256 为 `272b28a319b5a3b7055f4a95d3c8ea896043028efd74171d9ad5205513d444b4`，下载页为 `8d7a38d66b9b0aafee073a6da589e63cad622e6b745ac43a61e2b5496421214b`。

Switch 截图取自 2c-gui-switch/docs/eval/evidence/M3/01-byo-connected.png。Creator 使用本地 frontend/dist 的创作入口，桌面桥接返回空值，仅展示欢迎页。浏览器截图取自 claude2master.com/prompts、fable.xin/stories 和 cost.html 默认示例。更新截图时使用无登录态的浏览器，检查敏感信息和实际按钮名称。

数据流向模拟版的上一版首页位于 `/var/www/ailurus-release-bd19e8da/previous.html`。图示使用内联 SVG，断网仅为页面状态模拟。回归覆盖三种部署、断开与恢复、减少动画、试点选型跳转与清单联动。两个域名全部七个文件均已比对。

试点选型版的上一版首页位于 `/var/www/ailurus-release-1644577f/previous.html`。两步选择仅在页面内处理，点生成后才更新清单。Chrome 回归覆盖 12 种组合、返回与退出、保留清单进度。两个域名全部七个文件均已比对。

产品下载版的上一版首页位于 `/var/www/ailurus-release-8a23f851/previous.html`。下载页 `downloads.html` 的 SHA-256 为 `0b53c4ba62090e10aadcf5248f391f00b96464a578e7d9e71f0d31c4a3395ce7`。回滚首页时保留下载页，后续更新前单独备份。两个域名全部七个文件均已比对。

更新下载入口时先运行 `python deploy/check-packages.py`。该脚本完整读取 Switch 与路途官方清单中的五份文件，核对长度、SHA-256 及网页链接，约 395 MB，不运行安装包。路途按产品清单发布，统一目录版本较旧。Lumen 单独核实 GitHub 版本页。运行 `python deploy/check-company.py` 检查桌面与移动导航、架构选择、项目工具和工作簿。

练习版的上一版首页位于 `/var/www/ailurus-release-fc3ce03b/previous.html`。独立练习页 `practice.html` 的 SHA-256 为 `084d7a1524850f6d9c4876200c8f16ba0836f8fca35573df3cb04339c6132c12`。回滚首页时保留练习页供已打开的链接使用。替换练习页前单独备份。三组模拟题的作答记录仅保存在页面内存中。

费用测算版的上一版首页位于 `/var/www/ailurus-release-4f597267/previous.html`。独立测算页 `cost.html` 的 SHA-256 为 `95bf111fd1b8a2be6fa4e7d3f5dd0f1a6d660f4ec85e7db7792f861a1a62bee8`。回滚首页后，直接访问测算页的链接仍可使用。后续替换测算页前需单独备份。回归测试覆盖四个周期的总额、单项成本、缺项、输入校验、撤销与 CSV 导出。

场景实践与工作簿版的回滚文件为 `/var/www/ailurus-release-f48d7890/previous.html`，对应交互分层图版。本次下载文件 `ai-project-v1.xlsx` 的 SHA-256 为 `d92f0e997c6a62ab3e99d704b8c37c4b47e95bb6f721c8c1ca0bee424abc4bd3`。回滚首页时保留下载文件，供已打开的页面使用。

工作簿生成器使用 openpyxl 3.1.5。修改模板时先递增生成器与首页中的文件版本，再运行 `python deploy/build-workbook.py`。生成文件含创建时间，重新生成后应记录新摘要。上传新工作簿并验证可下载后再切换首页。

交互分层图版的回滚文件为 `/var/www/ailurus-release-a4c10432/previous.html`，对应验收清单版。

验收清单版的上一个版本位于 `/var/www/ailurus-release-64f22ce2/previous.html`，对应摘要前缀 `52cbfcb8`。首次发布前的首页在 `/var/www/ailurus-release-52cbfcb8/previous.html`。回滚前核对当前首页仍是本次发布版本，并检查备份摘要。将备份复制为同一文件系统上的临时文件，设置权限 0644，再原子替换站点的 `index.html`。保留已发布的版本化图片供浏览器缓存使用。

使用安装了 Playwright 与 Chrome 的 Python 环境运行 `python deploy/check-company.py`，核对首屏分层图、键盘切换、12 种场景组合、清单状态、CSV 和咨询草稿。场景、环境和已勾选序号写入当前标签页的 sessionStorage。浏览器禁用存储时仅保留在内存中。核对进度不写入邮件。

后续发布先检查两域名的实际内容、证书及站点目录。若现场与记录不一致，先确认最新来源。上传新图片时使用新文件名，最后切换首页。验证首页、图片、窄屏布局、示例切换、验收问答、咨询草稿、邮箱和备案链接。
