"""One editable scene, four genuine vector/raster exports. No model/network calls."""
from pathlib import Path
import os
import sys
import json
import hashlib
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.research-libs'))
os.environ['MPLCONFIGDIR'] = str(ROOT / '.mplconfig')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon
from matplotlib.lines import Line2D
from matplotlib.font_manager import FontProperties
from PIL import Image

OUT = Path(__file__).resolve().parent
W, H = 2200, 1220
INK, EDGE, BLUE, GREEN, ORANGE, GRAY = '#334155', '#94A3B8', '#E8F0FA', '#E8F3EC', '#FCF0E2', '#F1F5F9'
ACCENT, FEEDBACK = '#58758B', '#B27B46'
FONT = Path('C:/Windows/Fonts/Noto Sans SC (TrueType).otf')
BOLD = Path('C:/Windows/Fonts/Noto Sans SC Bold (TrueType).otf')
scene = []

def box(x, y, w, h, fill='white', stroke=EDGE, radius=8, lw=1.3):
    scene.append(dict(kind='box', x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, radius=radius, lw=lw))

def text(x, y, value, size=23, bold=False, color=INK, align='left', maxw=None):
    scene.append(dict(kind='text', x=x, y=y, value=value, size=size, bold=bold, color=color, align=align, maxw=maxw))

def line(points, arrow=False, dash=False, color=EDGE, lw=1.5):
    scene.append(dict(kind='line', points=points, arrow=arrow, dash=dash, color=color, lw=lw))

def arrow(points, **kw):
    line(points, arrow=True, **kw)

def label(x,y,value,size=23,bold=False,maxw=None):
    text(x,y,value,size,bold,maxw=maxw)

def stage(x,w,num,title,status,fill=GRAY,core=False):
    box(x,105,w,1008,'white', ACCENT if core else EDGE,12,2 if core else 1.4)
    box(x+1,106,w-2,111,fill,'none',11)
    text(x+22,132,'STAGE '+num,20,True,color=ACCENT)
    text(x+22,169,title,28,True,maxw=w-40)
    text(x+22,200,status,19,color=ACCENT,maxw=w-40)

text(30,43,'面向经济博弈收益计算的评测与神经符号推理增强',37,True)
text(30,79,'研究技术方案  /  基准构建 → 能力诊断 → 方法设计 → 独立验证',23,color=ACCENT)
stage(30,270,'I','评测基准构建','已有基准 · 保留冻结版本')
stage(324,336,'II','模型能力诊断','已有部分分析 · 对照待完善',BLUE)
stage(688,1096,'III','神经符号推理增强','拟研究方法  ·  免训练  ·  神经与符号职责分离',GRAY,True)
stage(1808,362,'IV','实验验证与评价','拟开展 · 独立评测待准备')

# I: a generator and its independent answer branch, rather than a dataset icon.
text(50,258,'经典经济博弈',25,True)
text(50,291,'＋ 扩展结算机制',23)
arrow([(165,309),(165,340)])
box(50,348,230,100,GRAY)
text(65,382,'参数化收益规则',24,True)
text(65,418,'规则 · 状态 · 复杂度',21)
arrow([(165,448),(165,478)])
text(50,512,'多复杂度样本生成',24,True)
# Abstract rule document, every stroke editable.
box(62,535,71,77,'white',EDGE,3)
for yy,ww in [(552,48),(568,42),(584,48),(600,30)]:
    line([(73,yy),(73+ww,yy)],lw=1.6)
text(151,559,'规则文本',21)
text(151,590,'状态与任务',21)
arrow([(165,625),(165,658)])
box(50,667,230,124,GRAY)
text(65,701,'确定性参考程序',24,True)
text(65,739,'标准答案生成',22)
text(65,772,'独立校验',22)
arrow([(165,791),(165,828)])
for dx,dy in [(8,8),(4,4),(0,0)]:
    box(50+dx,838+dy,222,114,GRAY,EDGE,5)
text(161,875,'收益计算评测基准',23,True,align='center')
text(161,910,'Benchmark',22,True,align='center',color=ACCENT)
text(50,1007,'规则识别 / 单项计算',21)
text(50,1042,'多项收益组合',21)

# II: paired diagnostic axes without invented outcomes.
text(346,258,'不同规模 LLM',25,True)
text(346,293,'统一协议 · 自动评分',23)
arrow([(492,310),(492,339)])
text(346,372,'提示方式对照',22,True)
box(346,392,137,63,BLUE)
box(497,392,141,63,BLUE)
text(414,431,'直接回答',23,align='center')
text(567,431,'分步推理',23,align='center')
line([(492,345),(492,382),(414,382),(414,392)])
line([(492,382),(567,382),(567,392)])
arrow([(414,455),(414,478),(492,478),(492,495)])
line([(567,455),(567,478),(492,478)])
text(346,525,'轻量模型规则理解对照',22,True)
box(346,548,137,63,BLUE)
box(497,548,141,63,BLUE)
text(414,587,'局部规则',23,align='center')
text(567,587,'全局规则',23,align='center')
arrow([(414,611),(414,639),(492,639),(492,674)])
line([(567,611),(567,639),(492,639)])
text(346,713,'统计分析',24,True)
text(346,752,'典型错误案例分析',23)
arrow([(492,772),(492,813)])
box(346,829,292,133,BLUE,ACCENT)
text(364,865,'能力瓶颈识别',24,True)
text(364,906,'语义转换与确定性执行',22)
text(364,940,'能力差异分析',22)
text(346,1012,'诊断结论由实验确定',21,color=ACCENT)
text(346,1046,'作为候选方法设计依据',21,color=ACCENT)

# Stage-level spine and a separate evidence path anchored to the actual diagnosis.
arrow([(300,159),(324,159)],color=ACCENT,lw=2)
arrow([(660,159),(688,159)],color=ACCENT,lw=2)
arrow([(1784,159),(1808,159)],color=ACCENT,lw=2)
arrow([(638,900),(674,900),(674,310),(740,310),(740,328)],dash=True,color=ACCENT,lw=1.5)
text(767,319,'诊断依据',19,color=ACCENT)

# III input is public data only.
box(710,234,1052,62,GRAY,'none',6)
text(730,273,'输入   自然语言收益规则  ·  博弈状态  ·  待求解任务',25,True)
arrow([(950,296),(950,328)],color=ACCENT)

# A neural semantic conversion, with a real field mapping.
box(710,328,480,215,BLUE,ACCENT)
text(730,361,'A  证据约束的局部规则语义转换',24,True,maxw=440)
text(730,397,'规则划分 → 局部语义单元',23)
box(730,414,167,48,'white',EDGE,4)
text(813,446,'原文规则片段',22,align='center')
arrow([(897,438),(935,438)],color=ACCENT)
box(945,414,222,48,'white',EDGE,4)
text(1056,446,'轻量级 LLM 转换',22,align='center')
text(730,496,'条件 · 主体 · 变量 · 收益表达式',22)
text(730,528,'原文证据约束',22,True,color=ACCENT)
arrow([(1190,438),(1234,438)],color=ACCENT,lw=2)

# B explicit, compact IR fields; no code block.
box(1234,328,528,215,GREEN,ACCENT)
text(1254,361,'B  结构化收益规则表示',24,True)
text(1728,360,'Rule IR',21,True,align='right',color=ACCENT)
for yy,k,v in [(402,'主体 / 条件','作用主体 · 生效条件'),(447,'收益项','输入变量 · 收益表达式'),(492,'依赖 / 阶段','前置规则 · 执行阶段')]:
    text(1254,yy,k,21,True)
    text(1410,yy,v,22)
    line([(1254,yy+13),(1740,yy+13)],lw=0.8)
text(1254,530,'语义转换与符号执行的接口',21,color=ACCENT)
arrow([(1498,543),(1498,588)],color=ACCENT,lw=2)

# C dependency-aware deterministic execution, a DAG tied to a stage ledger.
box(710,588,1052,267,GREEN,ACCENT)
text(730,623,'C  确定性收益推理',25,True)
text(1738,623,'外部确定性算法',22,True,align='right',color=ACCENT)
text(730,659,'激活判断 → 依赖感知调度',22,True)
for x,y,r in [(768,727,'r1'),(872,692,'r2'),(872,767,'r3'),(976,727,'r4')]:
    box(x-29,y-20,58,40,'white',ACCENT,5)
    text(x,y+8,r,23,True,align='center')
for pts in [[(797,727),(812,727),(812,692),(843,692)],[(797,727),(812,727),(812,767),(843,767)],[(901,692),(922,692),(922,727),(947,727)],[(901,767),(922,767),(922,727),(947,727)]]:
    arrow(pts,color=ACCENT)
text(730,820,'规则依赖图（DAG）',21)
text(730,847,'精确数值计算',21,True,color=ACCENT)
arrow([(1005,727),(1052,727)],color=ACCENT,lw=2)
text(1072,662,'阶段化收益账本',23,True)
tx,ty=1072,679
widths=[126,159,159,222]
headers=['阶段','主体 A','主体 B','结算操作']
rows=[['s0','uA(0)','uB(0)','初始收益'],['s1','uA(1)','uB(1)','收益转移'],['s2','uA(2)','uB(2)','阶段结算']]
box(tx,ty,sum(widths),151,'white',EDGE,3)
box(tx,ty,sum(widths),37,GRAY,'none',0)
for j,row in enumerate([headers]+rows):
    xx=tx
    for ww,word in zip(widths,row):
        text(xx+ww/2,ty+26+j*37,word,21,j==0,align='center')
        xx+=ww
    if j<3: line([(tx,ty+(j+1)*37),(tx+sum(widths),ty+(j+1)*37)],lw=.8)
xx=tx
for ww in widths[:-1]:
    xx+=ww
    line([(xx,ty),(xx,ty+151)],lw=.8)

# D inspects both IR and execution; localized orange feedback, no new repair algorithm.
box(710,910,1052,103,ORANGE,FEEDBACK)
text(730,944,'D  规则一致性验证与反馈',24,True)
text(730,980,'规则覆盖 · 类型约束 · 依赖合法性 · 结果一致性',23)
text(1738,944,'异常定位 / 局部修复',22,True,align='right',color=FEEDBACK)
arrow([(1600,855),(1600,910)],color=ACCENT)
text(1614,887,'执行记录',20,color=ACCENT)
# IR inspection path is on the outside of the two modules.
arrow([(1739,543),(1774,543),(1774,963),(1762,963)],color=ACCENT)
text(1692,568,'IR 检查',19,color=ACCENT)
# Feedback returns to exact module borders in reserved gutters.
arrow([(747,910),(747,881),(700,881),(700,563),(950,563),(950,543)],dash=True,color=FEEDBACK,lw=1.8)
text(740,582,'语义异常 → 局部重转换',19,color=FEEDBACK)
arrow([(1210,910),(1210,878),(1170,878),(1170,855)],dash=True,color=FEEDBACK,lw=1.8)
text(1260,890,'执行异常 → 局部修复',19,color=FEEDBACK)
arrow([(1235,1013),(1235,1048)],color=ACCENT)
box(710,1048,1052,46,GRAY,'none',5)
text(1236,1079,'输出   通过一致性检查的收益计算结果 ＋ 必要推理记录',24,True,align='center')

# IV: an independent holdout, followed by experiment design and metrics (no results).
box(1830,238,318,128,GRAY,ACCENT)
text(1850,276,'独立评测数据',25,True)
text(1850,315,'与方法开发数据隔离',23)
text(1850,348,'独立构建与封存',22,color=ACCENT)
arrow([(1989,366),(1989,399)])
text(1830,435,'实验设计',25,True)
for yy,value in [(477,'基线对照'),(517,'模块消融'),(557,'跨模型规模泛化')]:
    text(1846,yy,value,23)
    line([(1830,yy-8),(1837,yy-8)],color=ACCENT,lw=2)
arrow([(1989,579),(1989,615)])
text(1830,650,'评价指标',25,True)
line([(1830,671),(2148,671)])
text(1830,708,'准确性',23,True)
text(1846,747,'收益计算准确率',23)
text(1846,782,'核心任务宏平均准确率',22)
text(1830,829,'可靠性',23,True)
text(1846,868,'错误修复率',23)
text(1830,915,'效率与成本',23,True)
text(1846,954,'推理时间 · 模型调用次数',22)
text(1846,989,'资源消耗',23)
arrow([(1989,1005),(1989,1034)])
text(1989,1073,'有效性 · 可靠性 · 效率',23,True,align='center')

# Caption / visual key are part of the figure and shared across all exports.
arrow([(31,1150),(84,1150)],color=ACCENT)
text(97,1158,'处理 / 数据流',21)
arrow([(300,1150),(353,1150)],dash=True,color=ACCENT)
text(366,1158,'研究依据',21)
arrow([(553,1150),(606,1150)],dash=True,color=FEEDBACK)
text(619,1158,'异常反馈 / 局部修复',21)
text(2170,1158,'账本仅为符号示意，非实验结果',21,color=ACCENT,align='right')
text(30,1200,'注：本图为研究技术方案；阶段 III 与 IV 的候选机制及其有效性待实验验证，一致性检查不等同于语义正确性证明。',21,color=ACCENT)


def export_matplotlib():
    matplotlib.rcParams.update({'svg.fonttype':'none','pdf.fonttype':42,'ps.fonttype':42})
    fig=plt.figure(figsize=(W/100,H/100),facecolor='white')
    ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,W); ax.set_ylim(H,0); ax.axis('off')
    text_art=[]
    for p in scene:
        if p['kind']=='box':
            ax.add_patch(FancyBboxPatch((p['x'],p['y']),p['w'],p['h'],boxstyle=f"round,pad=0,rounding_size={p['radius']}",facecolor=p['fill'],edgecolor=p['stroke'],linewidth=p['lw']*.72,zorder=1))
        elif p['kind']=='text':
            ascii_only=p['value'].isascii()
            font_path=Path('C:/Windows/Fonts/arialbd.ttf' if p['bold'] else 'C:/Windows/Fonts/arial.ttf') if ascii_only else (BOLD if p['bold'] else FONT)
            fp=FontProperties(fname=str(font_path),size=p['size']*.72)
            a=ax.text(p['x'],p['y'],p['value'],fontproperties=fp,color=p['color'],ha=p['align'],va='baseline',zorder=3)
            text_art.append((p,a))
        else:
            xx,yy=zip(*p['points'])
            ax.add_line(Line2D(xx,yy,color=p['color'],linewidth=p['lw']*.72,linestyle=(0,(5,4)) if p['dash'] else '-',solid_capstyle='round',zorder=2))
            if p['arrow']:
                x,y=p['points'][-1]; x0,y0=p['points'][-2]
                import math
                dx,dy=x-x0,y-y0; norm=math.hypot(dx,dy); dx/=norm; dy/=norm
                ax.add_patch(Polygon([(x,y),(x-8*dx-3.6*dy,y-8*dy+3.6*dx),(x-8*dx+3.6*dy,y-8*dy-3.6*dx)],closed=True,facecolor=p['color'],edgecolor='none',zorder=2))
    fig.canvas.draw(); renderer=fig.canvas.get_renderer(); issues=[]
    for p,a in text_art:
        bb=a.get_window_extent(renderer)
        if bb.x0<0 or bb.x1>W or bb.y0<0 or bb.y1>H:
            issues.append('canvas overflow: '+p['value'])
        if p['maxw'] and bb.width>p['maxw']:
            issues.append(f"text exceeds assigned width: {p['value']} {bb.width:.1f}/{p['maxw']}")
    for ext in ['svg','pdf','png']:
        fig.savefig(OUT/f'technical_framework.{ext}',dpi=200,facecolor='white',metadata={'Creator':'Local vector scene exporter'} if ext=='pdf' else None)
    # Smaller artifact to inspect readability at 2200px, without changing final export.
    fig.savefig(OUT/'preview.png',dpi=100,facecolor='white')
    plt.close(fig)
    return issues


def export_drawio():
    mxfile=ET.Element('mxfile',host='app.diagrams.net',version='24.7.17',type='device')
    diagram=ET.SubElement(mxfile,'diagram',id='technical-framework',name='技术方案总体框架')
    model=ET.SubElement(diagram,'mxGraphModel',dx=str(W),dy=str(H),grid='1',gridSize='10',page='1',pageScale='1',pageWidth=str(W),pageHeight=str(H),math='0',shadow='0')
    root=ET.SubElement(model,'root'); ET.SubElement(root,'mxCell',id='0'); ET.SubElement(root,'mxCell',id='1',parent='0')
    # Original primitive order is preserved. Each text, border and connector is editable.
    for i,p in enumerate(scene,2):
        attrs=dict(id=str(i),parent='1')
        if p['kind']=='box':
            attrs.update(vertex='1',value='',style=f"rounded={int(p['radius']>0)};absoluteArcSize=1;arcSize={p['radius']*2};whiteSpace=wrap;html=0;fillColor={p['fill']};strokeColor={p['stroke']};strokeWidth={p['lw']};")
            cell=ET.SubElement(root,'mxCell',attrs)
            ET.SubElement(cell,'mxGeometry',x=str(p['x']),y=str(p['y']),width=str(p['w']),height=str(p['h']),attrib={'as':'geometry'})
        elif p['kind']=='text':
            # A fixed, transparent one-line label with the same anchor and baseline.
            width=max(80,len(p['value'])*p['size']*1.05); height=p['size']*1.4
            x=p['x'] if p['align']=='left' else p['x']-width/2 if p['align']=='center' else p['x']-width
            family='Arial' if p['value'].isascii() else 'Noto Sans SC'
            attrs.update(vertex='1',value=p['value'],style=f"text;html=0;whiteSpace=nowrap;overflow=visible;fillColor=none;strokeColor=none;align={p['align']};verticalAlign=middle;spacing=0;fontFamily={family};fontSize={p['size']};fontStyle={1 if p['bold'] else 0};fontColor={p['color']};")
            cell=ET.SubElement(root,'mxCell',attrs)
            ET.SubElement(cell,'mxGeometry',x=str(x),y=str(p['y']-p['size']*1.08),width=str(width),height=str(height),attrib={'as':'geometry'})
        else:
            attrs.update(edge='1',value='',style=f"edgeStyle=none;rounded=0;html=0;startArrow=none;endArrow={'block' if p['arrow'] else 'none'};endFill=1;endSize=8;strokeColor={p['color']};strokeWidth={p['lw']};dashed={int(p['dash'])};dashPattern=5 4;")
            cell=ET.SubElement(root,'mxCell',attrs)
            geo=ET.SubElement(cell,'mxGeometry',relative='1',attrib={'as':'geometry'})
            for name,point in [('sourcePoint',p['points'][0]),('targetPoint',p['points'][-1])]:
                ET.SubElement(geo,'mxPoint',x=str(point[0]),y=str(point[1]),attrib={'as':name})
            if len(p['points'])>2:
                arr=ET.SubElement(geo,'Array',attrib={'as':'points'})
                for x,y in p['points'][1:-1]: ET.SubElement(arr,'mxPoint',x=str(x),y=str(y))
    ET.indent(mxfile)
    ET.ElementTree(mxfile).write(OUT/'technical_framework.drawio',encoding='utf-8',xml_declaration=True)


if __name__=='__main__':
    problems=export_matplotlib(); export_drawio()
    svg=ET.parse(OUT/'technical_framework.svg'); drawio=ET.parse(OUT/'technical_framework.drawio')
    ns={'s':'http://www.w3.org/2000/svg'}
    assert not svg.findall('.//s:image',ns), 'Unexpected bitmap in SVG'
    assert len(svg.findall('.//s:text',ns))==sum(p['kind']=='text' for p in scene)
    assert len(drawio.findall('.//mxCell'))==len(scene)+2
    with Image.open(OUT/'technical_framework.png') as im:
        assert im.width>=3200
        dimensions=list(im.size)
    report={'canvas':[W,H],'png_pixels':dimensions,'core_width_share':1096/W,'editable_primitives':len(scene),'svg_text_elements':len(svg.findall('.//s:text',ns)),'text_bounds_issues':problems,'formats_share_one_scene':True,'svg_raster_images':0,'font':str(FONT),'files':{}}
    for ext in ['drawio','svg','pdf','png']:
        path=OUT/f'technical_framework.{ext}'
        report['files'][path.name]={'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if problems: raise SystemExit('Review text size warnings')
