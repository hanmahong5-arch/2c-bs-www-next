"""Build the editable company workbook with openpyxl. Run from deploy/."""
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter as letter
from openpyxl.worksheet.datavalidation import DataValidation

book = Workbook()
book.remove(book.active)
book.properties.creator = "硅知睿智能科技"
book.properties.title = "企业 AI 项目工作簿"
ink, orange, cream = "222820", "AD4118", "F5F3EB"


def style(cell, bg, color=ink, bold=False, size=11):
    cell.font = Font(name="Microsoft YaHei", size=size, bold=bold, color=color)
    cell.fill = PatternFill("solid", fgColor=bg)
    cell.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    cell.border = Border(bottom=Side(style="thin", color="D8D6CA"))


def sheet(title, intro, labels, widths, examples, count=12):
    ws = book.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.sheet_properties.tabColor = orange if len(book.worksheets) < 3 else "566453"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = ws.page_setup.fitToHeight = 1
    ws.oddFooter.center.text = "硅知睿智能科技   /   www.ailurus.top"
    ws.freeze_panes = "B5"
    ws.print_title_rows = "1:4"
    ws.print_area = f"A1:{letter(len(widths))}{4+count}"
    for row, value, height, bg, color, size in [
        (1, f"硅知睿    /    企业 AI 项目工作簿                                     {len(book.worksheets):02}    {title}", 42, ink, "FFFFFF", 16),
        (2, intro, 42, cream, ink, 11),
        (3, "橙色文字为填写提示或示例，可直接替换。蓝色为填写区，绿色为自动计算。请勿记录密码、密钥或客户原始资料。", 30, "FFFFFF", "53564C", 10),
    ]:
        ws.merge_cells(start_row=row, end_row=row, start_column=1, end_column=len(widths))
        ws.cell(row, 1, value)
        style(ws.cell(row, 1), bg, color, row == 1, size)
        ws.row_dimensions[row].height = height
    assert len(labels) == len(widths)
    for i, (label, width) in enumerate(zip(labels, widths), 1):
        ws.column_dimensions[letter(i)].width = width
        style(ws.cell(4, i, label), "3B493F", "FFFFFF", True)
    ws.row_dimensions[4].height = 34
    for n in range(count):
        ws.row_dimensions[5+n].height = 44
        row = examples[n] if n < len(examples) else []
        for i in range(len(widths)):
            hint = row[i] if i < len(row) else None
            style(ws.cell(5+n, i+1, hint), cream if hint else "F0F6FB", orange if hint else "1A5274")
    return ws


def choices(ws, col, values):
    rule = DataValidation(type="list", formula1='"' + values + '"', allow_blank=True, showErrorMessage=True)
    rule.error = "请选择列表中的值。"
    ws.add_data_validation(rule)
    rule.add(f"{col}5:{col}{ws.max_row}")


sheet("试点设计", "先填写本页，再按工作表顺序比较方案、划分角色、准备场景测试。上线后按月复制月报与回执，用末页跟踪差异。",
      ["讨论项","填写提示","本项目约定","负责人","确认日期"], [22,51,44,18,18], [
    ["业务目标","哪一类工作需要改善？如何观察变化？"],
    ["试点对象","哪些团队参与？哪些流程暂不开放？"],
    ["当前基线","现行流程需要多少时间、费用和人工复核？"],
    ["样本范围","涵盖常见任务、例外和资料缺失的情况。"],
    ["部署约束","数据和日志在哪里处理？是否需要外部依赖？"],
    ["通过标准","逐项约定预期结果和不可接受的偏差。"],
    ["暂停条件","什么情况需要暂停试点并转回原流程？"],
    ["评审安排","约定复核日期、决定人和下次复测时间。"],
    ["推广决定","扩大范围、继续试点或暂停，记录理由。"],
], 9)

cost = sheet("费用比较", "同一币种、周期和任务量下比较。周期总投入 = 首次投入 + 月数 × 三项月费之和。无费用请填 0，未知留空。最后一列按周期内复核通过的任务总数计算。",
    ["方案","币种","月数","首次投入","月资源费","月调用费","月维护费","周期总投入","通过任务数","每项成本"],
    [19,10,10,16,16,16,16,19,16,17], [["内网"],["云端"],["混合"]], 8)
for row in range(5, 13):
    for col in (4,5,6,7,8,10):
        cost.cell(row,col).number_format = '#,##0.00'
    total = f'=IF(AND(B{row}<>"",COUNT(C{row}:G{row})=5,C{row}>0,MIN(D{row}:G{row})>=0),D{row}+C{row}*SUM(E{row}:G{row}),"")'
    unit = f'=IF(AND(ISNUMBER(H{row}),ISNUMBER(I{row}),I{row}>0),H{row}/I{row},"")'
    for col, formula in [(8,total),(10,unit)]:
        style(cost.cell(row,col,formula), "DBEBDD", "1D4933", True)
for area, kind, minimum in [("C5:C12","whole",1),("D5:G12","decimal",0),("I5:I12","whole",0)]:
    rule = DataValidation(type=kind, operator="greaterThanOrEqual", formula1=str(minimum), allow_blank=True, showErrorMessage=True)
    rule.error = "请检查数值范围与格式。"
    cost.add_data_validation(rule)
    rule.add(area)

roles = sheet("权限矩阵","每行记录一个角色的一项操作。请同时验证允许和拒绝两类路径。以下为示例权限，按项目实际约定替换。",
    ["角色","对象","操作","预期","实际","复核人","记录位置或问题编号"],[22,25,25,16,16,17,34],
    [["客服","已发布手册","查阅","允许"],["客服","服务手册","发布","拒绝"],["内容负责人","服务手册","发布","允许"]])
choices(roles,"D","允许,拒绝,待确认")
choices(roles,"E","允许,拒绝,未执行")

tests = sheet("场景测试","每条用例填写样本编号、实际观察与证据。失败项在「问题复测」登记，使用同一编号交叉核对。",
    ["场景","测试动作","预期表现","样本编号","实际观察","结论","证据或问题编号"],[17,33,37,15,25,15,21],[
    ["知识库","查询生效后的新规则","引用当前版本及条款原文"],
    ["知识库","查询旧订单适用规则","说明生效时间和适用对象"],
    ["知识库","询问材料未覆盖的问题","提示缺少依据，给出人工渠道"],
    ["客服助手","例外请求转交专员","保留诉求与已核对事项"],
    ["客服助手","重复提交同一请求","关联原工单并保留处理状态"],
    ["客服助手","转交过程中断线","恢复后可查询是否已有接手人"],
    ["多模型","切换模型后复测同一任务","实际模型和版本可查"],
    ["多模型","核对一次失败重试","首次与重试分列，费用有依据"],
    ["多模型","模拟备用方案启用","按约定处理并记录最终状态"],
])
choices(tests,"F","待核对,通过,未通过,待复测,不适用")

sheet("运维月报","每个报告期复制一页。缺少样本的时段标为未采样。空白项不代表已通过，演练结果另附恢复回执。",
    ["栏目","填写提示","本期记录","证据位置","复核角色"],[22,49,42,25,19],[
    ["报告期","起止日期、时区和系统范围"],
    ["实际检查","巡检、外部探测与恢复演练的执行时间"],
    ["核对依据","样本来源、测量方法与比较范围"],
    ["未采样时段","记录时间范围、影响和补查办法"],
    ["变更记录","授权记录、变更内容及验证结果"],
    ["恢复演练","关联演练回执及未解决差异"],
    ["未关闭项","问题编号、负责人和复测日期"],
    ["复核签署","执行人、业务复核人及复核日期"],
],8)
sheet("恢复回执","每次演练单独填写。结合数据核对和业务复测判断结果。请只写备份类别与内部记录编号。",
    ["核验项","记录要求","实际结果","证据编号","见证角色"],[22,54,41,18,19],[
    ["演练时间","开始、结束时间和时区"],
    ["恢复对象","约定的系统、数据表及文档清单"],
    ["备份类别","逻辑备份、快照或其他类型及时间点"],
    ["见证角色","环境负责人、业务代表或受托方"],
    ["数据核对","逐表比对预期和实际行数，列出差异"],
    ["业务复测","用原始样本复核关键操作、引用或工单状态"],
    ["遗留问题","关联问题编号、影响和复测安排"],
    ["结论","注明已验证范围、未覆盖范围及确认人"],
],8)
issues = sheet("问题复测","同一问题沿用同一编号。复测后填写结果及证据位置，再由项目负责人决定是否关闭。",
    ["编号","来源","问题与影响","负责人","复测日期","状态","复测结论与证据位置"],[13,20,36,16,18,17,38],[])
choices(issues,"F","待分派,处理中,待复测,已关闭,暂缓")

target = Path(__file__).parent / "company" / "ai-project-v1.xlsx"
book.save(target)
check = load_workbook(target)
assert len(check.worksheets) == 7
assert check["费用比较"]["H5"].value.startswith("=IF")
assert check["费用比较"]["J12"].value.endswith('H12/I12,"")')
assert all(ws.freeze_panes == "B5" for ws in check)
print(target, target.stat().st_size)
