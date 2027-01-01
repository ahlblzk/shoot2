import os, math, textwrap
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, FancyArrowPatch, Arc
from matplotlib.transforms import Affine2D
from matplotlib import font_manager

outdir=os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(outdir, exist_ok=True)

# Font selection
font_candidates = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/PrivateFrameworks/FontServices.framework/Versions/A/Resources/Reserved/PingFangUI.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
]
font_path=None
prop=None
for candidate in font_candidates:
    if not os.path.exists(candidate):
        continue
    try:
        font_manager.fontManager.addfont(candidate)
        prop=font_manager.FontProperties(fname=candidate)
        font_path=candidate
        break
    except Exception:
        continue
if prop:
    plt.rcParams["font.family"]="sans-serif"
    plt.rcParams["font.sans-serif"]=[prop.get_name(), "Hiragino Sans GB", "Heiti TC", "Songti SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"]=False

def save_diagram1(path):
    fig, ax=plt.subplots(figsize=(11,5.8))
    ax.set_xlim(0,12); ax.set_ylim(0,6); ax.axis("off")
    # housing
    ax.add_patch(FancyBboxPatch((1.0,0.65),10,4.8,boxstyle="round,pad=0.15,rounding_size=0.25",
                                linewidth=2,edgecolor="#27364b",facecolor="#f4f6f8"))
    # trigger shape
    trigger_patch=FancyBboxPatch((4.9,2.4),1.05,1.65,boxstyle="round,pad=0.08,rounding_size=0.3",
                                linewidth=2,edgecolor="#1f2937",facecolor="#cbd5e1")
    trigger_patch.set_transform(Affine2D().rotate_deg_around(5.425,3.225,-10)+ax.transData)
    ax.add_patch(trigger_patch)
    ax.add_patch(Circle((5.55,3.75),0.13,color="#1f2937"))
    # pivot
    ax.add_patch(Circle((5.55,3.75),0.28,facecolor="#fff",edgecolor="#1f2937",linewidth=2))
    ax.add_patch(Circle((5.55,3.75),0.08,color="#1f2937"))
    # spring stylized
    xs=[6.0+i*0.16 for i in range(11)]
    ys=[2.0+(0.28 if i%2 else -0.28) for i in range(11)]
    ax.plot(xs,ys,color="#d97706",lw=2)
    # magnet and hall PCB
    ax.add_patch(Rectangle((6.55,3.2),0.42,0.25,facecolor="#dc2626",edgecolor="#7f1d1d"))
    ax.text(6.76,3.32,"磁体",ha="center",va="center",fontsize=9,color="white")
    ax.add_patch(FancyBboxPatch((7.45,2.75),1.15,0.55,boxstyle="round,pad=0.05",
                                facecolor="#bbf7d0",edgecolor="#15803d",linewidth=1.7))
    ax.text(8.02,3.02,"霍尔 PCB",ha="center",va="center",fontsize=10)
    # load cell beam (fixed)
    ax.add_patch(Rectangle((3.2,1.3),2.2,0.18,facecolor="#93c5fd",edgecolor="#1d4ed8",linewidth=1.5))
    ax.add_patch(Rectangle((3.05,1.12),0.28,0.55,facecolor="#64748b",edgecolor="#334155"))
    ax.text(4.35,1.02,"固定式弹性测力梁 / 应变片",ha="center",fontsize=9,color="#1d4ed8")
    # labels and arrows
    def label(xy, xy2, s, tx=None, ty=None):
        ax.annotate(s,xy=xy,xytext=xy2,arrowprops=dict(arrowstyle="->",lw=1.4,color="#475569"),
                    fontsize=10,ha="left",va="center",color="#111827")
    label((5.55,3.75),(2.0,4.7),"单一转轴")
    label((5.1,2.8),(2.0,2.5),"一体式扳机")
    label((6.3,1.95),(7.6,1.55),"单扭簧复位")
    label((6.76,3.32),(8.5,4.1),"随扳机运动的磁体")
    label((8.0,3.0),(9.0,2.35),"固定式霍尔传感器")
    ax.text(6,5.75,"AIM10 建议方案：单转轴 + 扭簧复位 + 霍尔检测 + 固定式测力",ha="center",fontsize=14,weight="bold")
    ax.text(6,0.25,"示意图仅表达功能关系，不代表尺寸、公差或最终机械结构",ha="center",fontsize=9,color="#64748b")
    fig.tight_layout(); fig.savefig(path,dpi=180,bbox_inches="tight"); plt.close(fig)

def save_diagram2(path):
    fig, ax=plt.subplots(figsize=(11,6))
    ax.set_xlim(0,12); ax.set_ylim(0,7); ax.axis("off")
    ax.text(6,6.65,"模块化零部件分解示意（概念）",ha="center",fontsize=16,weight="bold")
    parts=[
        (0.7,4.4,2.0,0.8,"① 扳机本体","#dbeafe"),
        (3.1,4.4,1.8,0.8,"② 转轴 / 轴套","#e2e8f0"),
        (5.3,4.4,1.8,0.8,"③ 扭簧","#fef3c7"),
        (7.5,4.4,1.8,0.8,"④ 磁体座","#fee2e2"),
        (9.7,4.4,1.7,0.8,"⑤ 霍尔 PCB","#dcfce7"),
        (2.0,2.1,2.2,0.8,"⑥ 固定支架","#e0e7ff"),
        (5.0,2.1,2.2,0.8,"⑦ 测力梁","#cffafe"),
        (8.0,2.1,2.2,0.8,"⑧ 限位 / 防尘件","#f1f5f9"),
    ]
    for x,y,w,h,t,c in parts:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.08",facecolor=c,edgecolor="#334155",linewidth=1.4))
        ax.text(x+w/2,y+h/2,t,ha="center",va="center",fontsize=10)
    # arrows to assembly core
    for x in [1.7,4.0,6.2,8.4,10.5]:
        ax.add_patch(FancyArrowPatch((x,4.3),(6,3.35),arrowstyle="->",mutation_scale=12,color="#64748b",lw=1.2))
    for x in [3.1,6.1,9.1]:
        ax.add_patch(FancyArrowPatch((x,2.05),(6,1.15),arrowstyle="->",mutation_scale=12,color="#64748b",lw=1.2))
    ax.add_patch(FancyBboxPatch((4.2,0.35),3.6,0.75,boxstyle="round,pad=0.1",facecolor="#0f172a",edgecolor="#0f172a"))
    ax.text(6,0.72,"装配后的电子扳机模块",ha="center",va="center",fontsize=12,color="white",weight="bold")
    fig.tight_layout(); fig.savefig(path,dpi=180,bbox_inches="tight"); plt.close(fig)

def save_diagram3(path):
    fig, ax=plt.subplots(figsize=(11,4.7))
    ax.set_xlim(0,12); ax.set_ylim(0,4.5); ax.axis("off")
    ax.text(6,4.15,"传感与控制信号关系",ha="center",fontsize=15,weight="bold")
    boxes=[
        (0.35,2.2,2.0,1.0,"手指输入\n扳机位移 / 力"),
        (3.0,2.2,2.0,1.0,"位置检测\n霍尔传感器"),
        (5.8,2.2,2.0,1.0,"控制器 MCU\n滤波 / 标定 / 判定"),
        (8.7,2.2,2.6,1.0,"训练事件输出\n触发时间戳 / 行程 / 力值"),
    ]
    for x,y,w,h,t in boxes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.1",facecolor="#eff6ff",edgecolor="#2563eb",linewidth=1.5))
        ax.text(x+w/2,y+h/2,t,ha="center",va="center",fontsize=10)
    for i in range(3):
        x1=boxes[i][0]+boxes[i][2]; x2=boxes[i+1][0]
        ax.add_patch(FancyArrowPatch((x1+0.05,2.7),(x2-0.05,2.7),arrowstyle="-|>",mutation_scale=14,color="#334155",lw=1.5))
    # optional load sensor branch
    ax.add_patch(FancyBboxPatch((3.0,0.35),2.0,0.85,boxstyle="round,pad=0.1",facecolor="#fef3c7",edgecolor="#d97706",linewidth=1.5))
    ax.text(4.0,0.78,"固定式测力梁\n应变片 / 放大器",ha="center",va="center",fontsize=10)
    ax.add_patch(FancyArrowPatch((4.0,1.25),(4.0,2.15),arrowstyle="-|>",mutation_scale=14,color="#d97706",lw=1.5))
    ax.add_patch(FancyArrowPatch((5.05,0.78),(6.7,2.1),arrowstyle="-|>",mutation_scale=14,color="#d97706",lw=1.5))
    ax.text(8.0,0.75,"激光发射控制应与传感采样逻辑解耦；\n传感器数据用于训练分析，不等于机械释放机构。",ha="center",va="center",fontsize=9,color="#475569")
    fig.tight_layout(); fig.savefig(path,dpi=180,bbox_inches="tight"); plt.close(fig)

img1=f"{outdir}/aim10_trigger_concept.png"
img2=f"{outdir}/aim10_trigger_exploded.png"
img3=f"{outdir}/aim10_trigger_signal.png"
save_diagram1(img1); save_diagram2(img2); save_diagram3(img3)


doc=Document()
sec=doc.sections[0]
sec.top_margin=Inches(0.65); sec.bottom_margin=Inches(0.65); sec.left_margin=Inches(0.75); sec.right_margin=Inches(0.75)

styles=doc.styles
styles["Normal"].font.name="Microsoft YaHei"
styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"),"Microsoft YaHei")
styles["Normal"].font.size=Pt(10.5)
for stylename,size,color in [("Title",26,"12304A"),("Heading 1",17,"12304A"),("Heading 2",13,"1D4E89"),("Heading 3",11,"334155")]:
    st=styles[stylename]; st.font.name="Microsoft YaHei"; st._element.rPr.rFonts.set(qn("w:eastAsia"),"Microsoft YaHei")
    st.font.size=Pt(size); st.font.bold=True; st.font.color.rgb=RGBColor.from_string(color)

def shade(cell, fill):
    tcPr=cell._tc.get_or_add_tcPr()
    shd=OxmlElement("w:shd"); shd.set(qn("w:fill"),fill); tcPr.append(shd)

def set_cell_text(cell, text, bold=False, color=None, size=9):
    cell.text=""
    p=cell.paragraphs[0]
    r=p.add_run(str(text)); r.bold=bold; r.font.size=Pt(size)
    r.font.name="Microsoft YaHei"; r._element.rPr.rFonts.set(qn("w:eastAsia"),"Microsoft YaHei")
    if color: r.font.color.rgb=RGBColor.from_string(color)
    cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER

def add_table(headers, rows):
    t=doc.add_table(rows=1, cols=len(headers))
    t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.style="Table Grid"
    for i,h in enumerate(headers):
        set_cell_text(t.rows[0].cells[i],h,True,"FFFFFF",9); shade(t.rows[0].cells[i],"12304A")
    for ri,row in enumerate(rows):
        cells=t.add_row().cells
        for i,v in enumerate(row):
            set_cell_text(cells[i],v,size=8.5)
            if ri%2==1: shade(cells[i],"F3F6F9")
    doc.add_paragraph()
    return t

def para(text=""):
    p=doc.add_paragraph(); p.add_run(text); return p

def bullet(text):
    p=doc.add_paragraph(style="List Bullet"); p.add_run(text); return p

def numbered(text):
    p=doc.add_paragraph(style="List Number"); p.add_run(text); return p

header=sec.header.paragraphs[0]
header.text="AIM10  |  电子式扳机建议方案"
header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
for r in header.runs:
    r.font.size=Pt(8); r.font.color.rgb=RGBColor(100,116,139)
footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
rr=footer.add_run("内部研发讨论稿 · 初步技术分析，不是正式不侵权意见 · 版本 1.1")
rr.font.size=Pt(8); rr.font.color.rgb=RGBColor(100,116,139)

p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run("\n\nAIM10"); r.bold=True; r.font.size=Pt(18); r.font.color.rgb=RGBColor(29,78,137)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run("电子式训练扳机\n结构设计与专利风险分析方案"); r.bold=True; r.font.size=Pt(24); r.font.color.rgb=RGBColor(18,48,74)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run("对照 CN211346507U 与同日发明专利 CN110849210B\n给出更简洁的自主设计建议"); r.font.size=Pt(12); r.font.color.rgb=RGBColor(71,85,105)
doc.add_picture(img1,width=Inches(6.6))
doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run("建议方向：单轴转动扳机 + 弹性复位 + 电子压力检测"); r.bold=True; r.font.size=Pt(12)
doc.add_page_break()

doc.add_heading("结论先说",0)
para("AIM10 不要沿用 CN211346507U 的机械结构。取消蓄能、卡扣、撞击和多连杆，重新做一套零件更少的电子式扳机。")
para("核心建议是采用「单轴转动扳机 + 弹性复位 + 电子压力检测」。方案 A 只做霍尔位置检测，适合作为最简基础结构；方案 B 在此基础上增加固定在机架上的测力梁。建议选择方案 B。AIM10 不只完成激光发射，还要留下扣动力、行程和速度，供后续训练分析使用。")
para("这份文件是工程讨论稿，不是专利律师出具的不侵权意见。方案 B 仍需把传感器布置、受力传递和控制流程逐项比对到有效权利要求。")

doc.add_heading("一、这份专利保护什么",1)
para("直接对照的是用户提供的中国实用新型 CN211346507U《扳机装置及激光模拟射击枪》。公开著录记载：申请日 2019-11-14，授权公告日 2020-08-25，专利权人珠海光格信息技术有限公司。")
para("它保护的不是普通扳机外形，而是把机械蓄能、压力传感器和释放机构组在一起：一边采集扣动压力，一边用机械撞击模拟击发反馈。")
doc.add_heading("1. 核心结构",2)
add_table(["机构","专利中的设计"],[
("蓄能卡扣机构","多个卡扣、撞击块及复位弹簧"),
("扳把机构","连杆、转轴、压轮"),
("扳机手柄","手柄绕第一转轴转动"),
("压力检测","压力传感器安装在手柄上"),
("机械释放","压力传感器挤压并释放蓄能卡扣"),
("击发反馈","撞击块、撞击销钉"),
("激光控制","微动开关控制激光发射"),
("稳定机构","磁铁稳定扳把机构"),
])
para("权利要求 1 把下面五项收成一个完整装置，这是比对时最先要看的组合：")
numbered("蓄能卡扣机构。")
numbered("常态空置、扳动后接触蓄能卡扣机构的扳把机构。")
numbered("带压力传感器的旋转式扳机手柄。")
numbered("压力传感器随手柄旋转，并在第二状态下挤压蓄能卡扣机构、释放蓄能。")
numbered("固定转轴的外壳支架。")
para("权利要求 2 至 8 继续写到微动开关、磁铁稳定机构、压杆和复位弹簧、撞击块 / 撞击销钉 / 蓄能卡扣、多转轴压轮连杆，以及压力传感器保护销。权利要求 9 是包含该扳机装置的激光模拟射击枪。")

doc.add_heading("2. 同日还有一件发明专利",2)
para("同一申请人在同一天还申请了名称相同的发明专利 CN110849210B。公开著录记载申请号 201911110561.6，申请日 2019-11-14，授权公告日 2024-06-25，专利权人同样是珠海光格信息技术有限公司。两件专利的核心方案高度一致，都涉及蓄能卡扣、扳把联动、旋转式压力传感器和释放机构。")
add_table(["专利","公开著录中的状态","期限提示"],[
("实用新型 CN211346507U","第三方数据库显示为有效","自申请日起 10 年，预计至 2029-11-14，前提是权利持续有效"),
("发明专利 CN110849210B","2024-06-25 授权；第三方数据库显示为有效","自申请日起 20 年，预计至 2039-11-14，前提是权利持续有效"),
])
para("不能把 2029 年实用新型到期理解成这套结构就可以自由使用。发明专利要单独核对。年费、权利转移、无效和诉讼记录，以国家知识产权局专利登记簿为准。查询入口：https://cponline.cnipa.gov.cn/")

doc.add_heading("二、AIM10 采用什么设计",1)
para("设计目标收成八条：零件尽量少；不用复杂机械击锤；不用蓄能卡扣；不用多级连杆；能检测行程；能采集扣动压力；手感可调；方便拆卸和维修。")
doc.add_heading("方案 A：单转轴 + 扭簧 + 霍尔检测",2)
para("方案 A 是最简基础结构，由扳机本体、固定转轴、扭簧和霍尔传感器组成。")
numbered("扳机停在初始位置。")
numbered("手指扣动，扳机绕转轴旋转。")
numbered("扭簧产生阻力并回弹。")
numbered("扳机上的磁铁一起移动。")
numbered("固定 PCB 上的霍尔传感器读取磁场变化。")
numbered("控制器按设定阈值判断扣动，并给出激光发射触发信号。")
para("优点是零件少，没有机械卡扣、微动开关、撞击块和撞击销钉。传感器与运动件可以不接触，磨损少，寿命和一致性比较好控制。不足是霍尔主要读位置和角度，不能直接测真实扣动力。")

doc.add_heading("方案 B：单转轴 + 扭簧 + 独立压力检测",2)
para("方案 B 在方案 A 上增加一个固定在机架上的弹性测力结构。组成是：扳机本体、转轴、扭簧、固定式弹性测力梁、应变片或微型力传感器、霍尔传感器。")
bullet("霍尔传感器采集角度和行程。")
bullet("弹性测力梁采集手指施加的力。测力件固定在支架上，不随手柄旋转，也不去顶开任何卡扣。")
bullet("扭簧负责复位和基础阻力。")
bullet("控制器综合位置和压力判断训练动作。")
add_table(["训练数据","作用"],[
("扣动力度","分析手指施力"),
("扣动行程","分析扳机移动距离"),
("扣动速度","分析动作速度"),
("击发时刻","分析击发动作"),
("复位时间","分析连续操作能力"),
])
para("这比只用一个微动开关更有训练价值。方案 B 是工程建议，不代表已经完成专利规避。传感器怎么布置、力怎么传递，仍要和有效权利要求逐项比对。")
doc.add_picture(img1,width=Inches(6.6)); doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
para("图 1：建议采用的功能关系。扳机和磁体一起动，霍尔传感器固定在支架或 PCB 上，扭簧提供回位力，测力梁固定在支架的受力路径上。")

doc.add_heading("两种方案怎么选",2)
add_table(["对比项目","方案 A","方案 B"],[
("零件数量","少","较少"),
("机械复杂度","低","中低"),
("行程检测","支持","支持"),
("压力检测","不直接支持","支持"),
("生产成本","低","中低"),
("训练数据价值","基础","较高"),
("维护难度","低","低"),
])
para("建议选择方案 B。压力、行程和速度可以成为后续训练分析的数据基础。若样机阶段先验证手感和触发一致性，可以先装方案 A 的转轴、扭簧和霍尔，但产品目标按方案 B 预留测力梁的安装位置和标定流程，避免结构定型后再改受力路径。")

doc.add_heading("三、零件怎么拆",1)
doc.add_picture(img2,width=Inches(6.6)); doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
para("图 2：零部件分解，用于讨论和建模分工。轴套、磁体座可以和扳机做成一体，实际件数不必凑满八件。")
add_table(["序号","零件","作用","方案"],[
("1","扳机本体","手指直接操作，绕轴转动","A / B"),
("2","转轴 / 轴套","提供旋转支点","A / B"),
("3","扭簧","复位，并给出基础阻力","A / B"),
("4","磁体","随扳机移动，供霍尔读取","A / B"),
("5","霍尔 PCB","固定检测磁场，输出位置","A / B"),
("6","固定支架","定位转轴、限位和 PCB","A / B"),
("7","测力梁 / 应变片","固定采集扣动力","B"),
("8","限位件","限制最大行程，止挡不压到传感器","A / B"),
])
para("手感调节放在扭簧预紧或可更换扭簧上，行程调节放在机械限位上。不要为了手感再加二级杠杆或压轮。")

doc.add_heading("四、哪些设计要主动避开",1)
add_table(["对方专利的技术特征","AIM10 建议"],[
("蓄能卡扣机构","不采用"),
("扳把二级联动机构","不采用"),
("压轮驱动蓄能机构","不采用"),
("压力传感器安装在扳机手柄上","改用固定在支架上的测力结构"),
("压力传感器旋转后挤压卡扣","不采用"),
("撞击块和撞击销钉","不采用"),
("多组复位弹簧","简化为一个扭簧"),
("磁铁用来稳定扳把机构","不采用这组稳定机构；磁体只服务于霍尔位置检测"),
])
para("侵权判断要逐项看权利要求里的技术特征，也包括可能的等同特征。把压力传感器换成霍尔传感器，并不能单独推出不侵权。还要看整体方案、功能、实现方式和效果。研发上避开的是整套蓄能释放构思，而不是只改零件名称或外形。")
bullet("不复制权利要求 1 的完整组合。")
bullet("不把传感器留在转动手柄上，再让它去挤压机械卡扣。")
bullet("不把专利附图、说明书结构图或第三方 CAD 直接当成自有设计。")
bullet("每轮结构取舍、测试记录和原创 CAD 都留下。")
bullet("法律核验完成前，对外不说「完全规避」或「保证不侵权」。")

doc.add_heading("五、传感和控制",1)
doc.add_picture(img3,width=Inches(6.6)); doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
para("图 3：霍尔通道负责位置和行程，测力通道负责力值。MCU 做滤波、标定和事件判定。激光输出与采样分开，传感器不参与任何机械释放。")
add_table(["数据","来源","说明"],[
("扳机位置","霍尔传感器","换算角度、位移或归一化行程"),
("扣动速度","位置随时间的变化","动作节奏分析，需要滤波"),
("扣动力度","固定式测力梁","独立标定，不能用位置代替力"),
("击发时刻","MCU 状态机","记录一次训练事件的时间戳"),
("复位时间","位置回到复位区间","看连续操作的恢复速度"),
("异常状态","传感器诊断","断线、磁体脱落、卡滞或漂移"),
])
doc.add_heading("状态机",2)
numbered("待机：传感器处在有效复位窗口，基线检查通过。")
numbered("扣动检测：位置连续越过阈值，并满足去抖和滞回。")
numbered("事件确认：记下时间戳、位置和力值，生成一次训练事件。")
numbered("保持：扳机没有回到复位窗口之前，不重复生成事件。")
numbered("复位确认：位置回到复位窗口并稳定一段时间，才允许下一次事件。")
para("阈值、滤波时间和滞回宽度用样机测出来，概念阶段不写死数值。")

doc.add_heading("六、可以考虑的自主专利方向",1)
para("下面三个方向供代理师评估。它们还没有完成新颖性和创造性检索，也不因为将来申请成功就自动获得实施自由。")
add_table(["方向","拟保护的点","类型"],[
("一种基于非接触式位置检测的光电射击训练扳机装置","扳机与磁感应结构的配合、非接触行程检测、复位结构、位置检测和电子触发的关系","实用新型或发明，视创新高度"),
("一种具有独立测力结构的光电射击训练扳机","固定式弹性测力路径、扣动力与行程分开采集、力值标定、多维训练数据","发明为主，需检索"),
("一种模块化可调节扳机组件","可更换组件、可调复位力度、可调行程、便于维护的安装结构","实用新型"),
])
para("申请前准备原创 CAD、结构说明、工作原理、关键尺寸关系、样机照片和测试数据。对外展示或销售前，先和代理师确认申请时点。")

doc.add_heading("七、建议的研发顺序",1)
para("先做机械样机，不马上开模。")
add_table(["阶段","做什么","交付"],[
("1 机械结构","只保留扳机、转轴、扭簧、限位和固定支架","零件模型、装配关系和手感记录"),
("2 传感器","加入霍尔位置检测和固定式测力结构，看数据是否稳定","原始曲线、重复性和温漂记录"),
("3 嵌入式程序","采集压力、行程、速度和触发状态，形成统一数据","状态机、标定流程和数据协议"),
("4 专利检索与申请","把结构映射到有效权利要求，再决定申请类型","权利要求对照表和交底书"),
("5 小批试产","看一致性、寿命、装配公差和维护成本","工艺文件和检验规范"),
])

doc.add_heading("八、投产前还要做 FTO",1)
para("目前只分析了用户提供的实用新型及其对应发明专利，不能据此认为市场上没有其他相关专利。")
bullet("激光模拟射击扳机装置。")
bullet("电子式扳机压力采集。")
bullet("霍尔式扳机行程检测。")
bullet("应变式扳机测力。")
bullet("扳机复位和阻尼结构。")
para("法律状态通过国家知识产权局专利登记簿核实，不单靠第三方数据库。中国结论也不能直接代替海外销售地的 FTO。")

doc.add_heading("九、最终结构",1)
add_table(["序号","结构","说明"],[
("1","一体式扳机","手指输入，绕单一转轴转动"),
("2","单转轴","只保留一个旋转中心"),
("3","单扭簧复位","一个弹性件完成回位和基础手感"),
("4","非接触式霍尔位置检测","磁体随扳机动，传感器固定"),
("5","固定式弹性测力组件","测力梁固定在支架上，采集真实扣动力"),
("6","独立 PCB 检测电路","采样、标定和事件判定都在电子侧完成"),
])
para("设计原则：机械零件尽量少，复杂的动作判断交给电子系统。")
para("以上是基于公开权利要求的初步技术分析，作者不是专利律师，不构成正式的不侵权意见。正式投产前，应由中国专利代理师或专利律师完成 FTO 检索和权利要求比对。")
para("下一步建议直接做 AIM10 专用扳机的机械结构方案：正视图、侧视剖面、零部件分解、传感器安装位置和工作原理。结构先定下来，再做专利布局和打样。")

docx_path=f"{outdir}/AIM10_电子式训练扳机结构设计与专利风险分析方案.docx"
doc.save(docx_path)
print("已生成：", docx_path)
print("插图：", img1, img2, img3)
