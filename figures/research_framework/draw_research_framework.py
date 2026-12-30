"""Hand-authored native SVG reconstruction of reference_original.png.

No tracing, raster embedding, model calls or network. Render with local Chrome.
Usage: python draw_research_framework.py --round 1 (then 2 and 3).
"""
from pathlib import Path
import argparse, base64, hashlib, io, json, math, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET
from fractions import Fraction

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT/'.research-libs'))
from PIL import Image, ImageFont, ImageChops, ImageStat
from fontTools import subset
from fontTools.ttLib import TTFont

W,H=1754,896
FONT=Path('C:/Windows/Fonts/Noto Sans SC (TrueType).otf')
BOLD=Path('C:/Windows/Fonts/Noto Sans SC Bold (TrueType).otf')
INK='#080C2E'; BLUE='#0058AE'; PURPLE='#6334A5'; ORANGE='#AD4806'; RED='#BD200B'; GREEN='#18572C'
FAMILY="'Framework SC','Noto Sans SC','Microsoft YaHei',sans-serif"
NS='http://www.w3.org/2000/svg'
ET.register_namespace('',NS)
texts=[]; all_ids=set(); parent=None; svg=None; style=None
ROUND=1

def element(tag,**attrs):
    attrs={k.replace('_','-'):str(v) for k,v in attrs.items() if v is not None}
    if 'id' in attrs:
        assert attrs['id'] not in all_ids,attrs['id']
        all_ids.add(attrs['id'])
    return ET.SubElement(parent,'{'+NS+'}'+tag,attrs)

def group(id):
    global parent
    parent=svg
    parent=element('g',id=id)

def rect(x,y,w,h,fill='white',stroke='none',r=0,lw=.8,dash=None,id=None):
    return element('rect',x=x,y=y,width=w,height=h,rx=r,fill=fill,stroke=stroke,stroke_width=lw,stroke_dasharray=dash,id=id)

def path(d,color=BLUE,lw=1.5,fill='none',id=None,**kw):
    return element('path',d=d,stroke=color,stroke_width=lw,stroke_linecap='round',stroke_linejoin='round',fill=fill,id=id,**kw)

def line(x1,y1,x2,y2,color=BLUE,lw=1.3,id=None):
    return element('line',x1=x1,y1=y1,x2=x2,y2=y2,stroke=color,stroke_width=lw,stroke_linecap='round',id=id)

def circle(x,y,r,color=BLUE,lw=1.5,fill='none',id=None):
    return element('circle',cx=x,cy=y,r=r,stroke=color,stroke_width=lw,fill=fill,id=id)

def text(x,y,s,size=16,bold=True,color=INK,anchor='start',id=None,maxw=None):
    e=element('text',x=x,y=y,font_family=FAMILY,font_size=size,font_weight=700 if bold else 400,
              fill=color,text_anchor=anchor,id=id)
    e.text=s
    texts.append(dict(x=x,y=y,s=s,size=size,bold=bold,anchor=anchor,maxw=maxw))
    return e

def rich_text(x,y,parts,size=15,bold=True,color=INK,id=None):
    e=element('text',x=x,y=y,font_family=FAMILY,font_size=size,font_weight=700 if bold else 400,fill=color,id=id)
    plain=''
    for s,kind in parts:
        a={}
        if kind=='sub': a={'baseline-shift':'sub','font-size':str(size*.7)}
        if kind=='sup': a={'baseline-shift':'super','font-size':str(size*.7)}
        ET.SubElement(e,'{'+NS+'}tspan',a).text=s
        plain+=s
    texts.append(dict(x=x,y=y,s=plain,size=size,bold=bold,anchor='start',maxw=None))
    return e

def arrow(points,color=BLUE,lw=1.4,id=None):
    key={BLUE:'blue',PURPLE:'purple',ORANGE:'orange',GREEN:'green',INK:'ink'}.get(color,'blue')
    return path('M '+' L '.join(f'{x},{y}' for x,y in points),color,lw,id=id,marker_end='url(#arrow_'+key+')')

def block_arrow(x,y,w=38,h=24,color='blue',id=None):
    d=f'M{x},{y+7} H{x+w-13} V{y} L{x+w},{y+h/2} L{x+w-13},{y+h} V{y+h-7} H{x} Z'
    return path(d,'none',0,'url(#flow_'+color+')',id=id)

def icon(kind,x,y,s=30,color=BLUE,id=None):
    """Native line-icon library. x,y are top-left; shared 32-unit grid."""
    global parent
    old=parent
    parent=element('g',id=id,transform=f'translate({x} {y}) scale({s/32})')
    if kind=='people':
        circle(16,9,4,color); circle(6,12,3,color);circle(26,12,3,color)
        path('M9 27 V22 Q9 17 16 17 Q23 17 23 22 V27 Z M3 26 V20 Q3 16 8 17 M29 26 V20 Q29 16 24 17',color)
        line(3,26,9,26,color);line(23,26,29,26,color)
    elif kind=='handshake':
        path('M2 8 L7 6 L12 10 L17 8 L23 10 L29 7 L31 16 L26 19 L22 25 Q19 28 16 25 L9 21 L5 18 L2 18 Z M12 10 L9 15 Q9 18 12 17 L17 14 L24 20 M11 21 L15 24 M14 19 L19 24 M18 18 L23 22',color)
    elif kind=='balance':
        path('M16 3 V28 M9 29 H23 M4 9 H28 M16 4 L12 8 H20 Z M7 10 L2 22 H12 Z M25 10 L20 22 H30 Z',color)
    elif kind=='rings':
        path('M18 8 C9 1 1 11 4 19 C6 24 12 25 17 20 L22 14 M14 24 C23 31 33 20 28 12 C25 6 20 7 15 13 L10 19',color)
    elif kind=='person':
        circle(16,8,5,color);path('M6 29 V25 Q6 18 16 18 Q26 18 26 25 V29 Z',color)
    elif kind=='gavel':
        path('M10 6 L14 2 L26 13 L22 17 Z M7 10 L10 7 L22 18 L19 21 Z M16 19 L29 30 M5 25 H15 L19 30 H1 Z',color)
    elif kind=='gift':
        rect(5,12,23,18,'none',color,1,1.5);rect(3,10,27,5,'none',color,1,1.5)
        path('M16 10 V30 M16 10 C4 11 7 0 13 4 Z M16 10 C28 11 25 0 19 4 Z',color)
    elif kind=='transfer':
        path('M3 9 H27 L23 5 M3 9 L8 4 M3 9 L8 14 M29 23 H5 M29 23 L24 18 M29 23 L24 28',color)
    elif kind=='database':
        element('ellipse',cx=16,cy=7,rx=12,ry=5,fill='none',stroke=color,stroke_width=1.5)
        path('M4 7 V25 C4 32 28 32 28 25 V7 M4 15 C4 22 28 22 28 15 M4 22 C4 29 28 29 28 22',color)
    elif kind=='shield':
        path('M16 2 L28 7 V16 Q27 25 16 30 Q5 25 4 16 V7 Z M16 9 V22 M10 15 H22',color)
    elif kind=='nodes':
        for xx,yy in [(6,23),(16,7),(27,25)]:circle(xx,yy,3.5,color)
        line(8,20,14,10,color);line(19,10,25,22,color);line(10,24,23,25,color)
    elif kind=='layers':
        path('M2 10 L16 3 L30 10 L16 17 Z M2 16 L16 23 L30 16 M2 22 L16 29 L30 22',color)
    elif kind=='cube':
        path('M4 9 L16 3 L28 9 L16 15 Z M4 9 V23 L16 29 L28 23 V9 M16 15 V29',color)
    elif kind=='document':
        path('M6 2 H20 L29 11 V30 H6 Z M20 2 V11 H29 M11 16 H24 M11 21 H24 M11 26 H20',color)
    elif kind=='gear':
        # Eight spokes and teeth surrounding the central deterministic operation.
        for i in range(8):
            a=i*math.pi/4
            line(16+10*math.cos(a),16+10*math.sin(a),16+14*math.cos(a),16+14*math.sin(a),color,3)
        circle(16,16,10,color);circle(16,16,4,color)
    elif kind=='check':
        rect(4,4,21,22,'none',color,2,1.5)
        path('M9 13 L15 19 L29 2',color,1.8)
    elif kind=='code':
        path('M10 7 L2 16 L10 25 M23 7 L31 16 L23 25 M19 5 L14 27',color)
    elif kind=='chart':
        for xx,hh in [(3,9),(11,16),(19,24),(27,31)]:rect(xx,32-hh,5,hh,'none',color,0,1.3)
        line(1,32,32,32,color)
    elif kind=='brain':
        path('M16 4 C11 -1 5 4 6 8 C0 9 0 17 4 19 C0 24 6 29 11 27 C12 32 20 32 21 27 C29 30 33 23 29 19 C34 15 29 7 25 8 C26 2 19 0 16 4 Z M16 4 V29 M10 8 Q15 10 10 15 M22 10 Q17 14 23 17 M7 20 Q13 18 12 24 M21 24 Q18 20 23 20',color)
    elif kind=='llm':
        # Six overlapping curved lobes: abstract inference glyph, no raster logo.
        for i in range(6):
            element('path',d='M16 4 C31 -1 32 19 20 21 C15 22 9 17 11 11 C12 8 18 8 20 11',
                    transform=f'rotate({i*60} 16 16)',fill='none',stroke=color,stroke_width=1.2)
    elif kind=='magnify':
        circle(13,13,11,color);path('M21 21 L31 31 M8 13 Q8 7 14 6',color)
    elif kind=='examples':
        for xx in [2,18]:
            rect(xx,3,13,23,'none',color,0,1.4);line(xx+3,10,xx+10,10,color);line(xx+3,16,xx+10,16,color)
    elif kind=='verify':
        circle(15,15,12,color);path('M9 15 L14 20 L23 10',color,2)
    elif kind=='target':
        circle(14,17,12,color);circle(14,17,7,color);path('M14 17 L27 2 M23 2 H29 V8',color,2)
    parent=old

def section(x,y,w,h,title,color,fill,id):
    rect(x,y,w,h,'url(#'+fill+')',color,16,.85 if ROUND>=3 else .65,id=id+'_frame')
    path(f'M{x+16} {y} H{x+w-16} Q{x+w} {y} {x+w} {y+16} V{y+39} H{x} V{y+16} Q{x} {y} {x+16} {y}',
         'none',0,'url(#'+fill+'_header)')
    inset={'capability_diagnosis':22,'reasoning_enhancement':21,'independent_validation':33}.get(id,14) if ROUND>=2 else 14
    title_size=24.5 if ROUND>=3 else 23
    text(x+inset,y+28,title,title_size,True,RED if id=='reasoning_enhancement' else INK,id=id+'_title')

def card(x,y,w,h,title,color='blue',title_size=18,id=None):
    rect(x,y,w,h,'url(#card_'+color+')',{'blue':'#C2D7FC','purple':'#E1D2FB','orange':'#F4D7B7','green':'#CEE7DA'}[color],11,.8 if ROUND>=3 else .6,id=id)
    rect(x,y,w,31,'url(#card_'+color+'_header)','none',11)
    text(x+w/2,y+23,title,title_size,True,anchor='middle')

def bullet(x,y,s,size=16,color=INK):
    circle(x,y-5,2.8,color,0,color)
    text(x+16,y,s,size,True,color)

def fraction(x,y,num,den,size=16,width=50):
    if num=='3sum':
        rich_text(x+4,y-5,[('3Σc',''),('j','sub')],size)
    else:
        text(x+width/2,y-5,num,size,True,anchor='middle')
    line(x,y,x+width,y,INK,1)
    text(x+width/2,y+18,den,size,True,anchor='middle')

def build():
    global parent,svg,style
    svg=ET.Element('{'+NS+'}svg',width='240mm',height=str(240*H/W)+'mm',viewBox=f'0 0 {W} {H}',
                   role='img',attrib={'aria-labelledby':'svg_title svg_description'})
    parent=svg
    element('title',id='svg_title').text='经济博弈收益计算研究技术框架'
    element('desc',id='svg_description').text='依据参考PNG手工程序化矢量复刻。三层布局，四种并列候选增强机制。算例使用增量收益，错误输出为归因示意。'
    defs=element('defs');parent=defs
    style=element('style')
    gradients={'blue':('#FCFDFF','#F8FBFF'),'purple':('#FEFCFF','#FCFAFF'),
               'orange':('#FFFCF8','#FFFCF8'),'green':('#F7FCF9','#F9FDFB'),
               'blue_header':('#EEF3FF','#F3F7FE'),'purple_header':('#F4EEFE','#F8F5FE'),
               'orange_header':('#FFF4EC','#FFFAF6'),'green_header':('#F2FAF5','#F8FCF9'),
               'card_blue':('#F5F8FF','#F7FAFF'),'card_purple':('#F6F1FF','#FBF9FF'),
               'card_orange':('#FFF4E4','#FFF9F1'),'card_green':('#EDF8F1','#F8FCFA'),
               'card_blue_header':('#E7EEFF','#F4F7FF'),'card_purple_header':('#EDE5FD','#F6F2FE'),
               'card_orange_header':('#FFF2DE','#FFF7ED'),'card_green_header':('#EDF7F1','#F7FCF9'),
               'flow_blue':('#F3FAFD','#2DAAE0'),'flow_green':('#E4F3EC','#45AD7F'),
               'flow_purple':('#FCFAFF','#E8DAFC') if ROUND>=3 else ('#F7F1FF','#E4D3FF')}
    for k,(c1,c2) in gradients.items():
        horizontal=k.startswith('flow') or (ROUND>=3 and k=='card_purple_header')
        if ROUND>=3 and k=='card_purple_header':c1,c2='#EDF1FF','#EEE5FA'
        a=element('linearGradient',id=k,x1='0%',y1='0%',x2='100%' if horizontal else '0%',y2='0%' if horizontal else '100%')
        ET.SubElement(a,'{'+NS+'}stop',offset='0%',attrib={'stop-color':c1})
        ET.SubElement(a,'{'+NS+'}stop',offset='100%',attrib={'stop-color':c2})
    for key,color in [('blue',BLUE),('purple',PURPLE),('orange',ORANGE),('green',GREEN),('ink',INK)]:
        a=element('marker',id='arrow_'+key,viewBox='0 0 10 10',refX=9,refY=5,markerWidth=7,markerHeight=7,orient='auto',markerUnits='userSpaceOnUse')
        ET.SubElement(a,'{'+NS+'}path',d='M0 0 L10 5 L0 10 L3 5 Z',fill=color)
    group('background');rect(0,0,W,H,'#FFFFFF')

    group('benchmark_construction')
    section(31,11,972,347,'经济博弈评测基准构建（Benchmark v1.0）','#86A9FF','blue','benchmark_construction')
    card(45,58,175,221,'六类经济博弈',id='game_family_table')
    for i,(label,kind) in enumerate(zip(['公共物品','信任','最后通牒','囚徒困境','独裁者','拍卖'],['people','handshake','balance','rings','person','gavel'])):
        yy=89+i*31.5
        if i%2==0:rect(46,yy,173,31,'#F0F6FD')
        if i:line(47,yy,219,yy,'#E2EBF8',.6)
        icon(kind,74,yy+5,30,BLUE,id='game_icon_'+str(i))
        text(126,yy+26,label,17)
    card(238,58,189,221,'扩展收益规则',id='extended_rules')
    for i,(label,kind) in enumerate(zip(['条件奖励/惩罚','收益转移','税收再分配','收益保底','条件依赖','多阶段结算'],['gift','transfer','database','shield','nodes','layers'])):
        yy=89+i*31.5
        if i%2==0:rect(239,yy,187,31,'#F3F5FD')
        if i:line(240,yy,426,yy,'#E4E8F7',.6)
        icon(kind,266,yy+5,29,PURPLE,id='rule_icon_'+str(i))
        text(313,yy+26,label,16.2)
    # Example occupies the exact reference rectangle; arithmetic is repaired.
    card(444,58,345,194,'示例：公共物品博弈（增量收益）','purple',17,id='rule_example')
    for yy in [96,130,164]:rect(457,yy,317,28,'#F3F5FF','none',11)
    rich_text(468,116,[('R1:  两人均分公共池 P = 3/2 Σc',''),('j','sub'),('；','')],15)
    rich_text(468,150,[('R2:  Σc',''),('j','sub'),(' ≥ 4 且 c',''),('i','sub'),(' > 0 时，额外 +2；','')],14.6)
    rich_text(468,184,[('R3:  u',''),('i','sub'),(' = ','')],15)
    fraction(548,179,'3sum','4',15,45)
    rich_text(600,184,[('+ 2·I[Σc',''),('j','sub'),('≥4 ∧ c',''),('i','sub'),('>0] − c',''),('i','sub')],12.8)
    rect(452,214,331,29,'#F1EDFC','none',10)
    rich_text(458,234,[('状态：c',''),('A','sub'),('=2, c',''),('B','sub'),('=2','')],14.5)
    rich_text(610,234,[('标准答案：u',''),('A','sub'),('=3, u',''),('B','sub'),('=3','')],14.5)
    card(805,58,187,173,'Benchmark v1.0',title_size=18,id='benchmark_statistics')
    for i,(s,kind) in enumerate(zip(['6 类经济博弈','60 种规则模板','420 个状态组','2419 道评测题'],['cube','layers','database','document'])):
        icon(kind,828,99+i*33,24,BLUE,id='benchmark_stat_icon_'+str(i));text(869,118+i*33,s,16.6)
    card(805,239,187,107,'数据划分',title_size=17,id='dataset_splits')
    for i,s in enumerate(['开发集','同分布测试集','规则结构留出集']):
        rect(831,270+i*24,147,24,'#F1F5FF','#CFDCFB',5,.7);text(904,288+i*24,s,15.5,anchor='middle')
    rect(46,292,752,51,'url(#blue)','none',9,id='dataset_generation_process')
    text(69,323,'数据构建流程',17)
    flow=[(200,'document','参数化','规则模板'),(329,'gear','可控','状态生成'),(443,'code','确定性','答案计算'),(581,'check','多实现','交叉验证'),(708,'database','语义','对照样本')]
    for i,(x,k,a,b) in enumerate(flow):
        icon(k,x,301,27,BLUE,id='generation_icon_'+str(i));text(x+33,309,a,15);text(x+33,330,b,15)
        if i<4:arrow([(x+102,313),(flow[i+1][0]-9,313)],BLUE,id='generation_arrow_'+str(i))

    group('model_evaluation')
    section(1029,11,702,347,'大语言模型能力评测','#86A9FF','blue','model_evaluation')
    icon('chart',1073,64,52,BLUE,id='model_size_icon');text(1147,81,'模型规模',18);text(1147,106,'（轻量级为主）',15)
    line(1274,67,1274,103,'#9180BA',1.1)
    icon('document',1320,64,39,PURPLE,id='prompt_icon');text(1376,81,'提示方式',18);text(1376,104,'Direct / Stepwise',15)
    line(1519,67,1519,103,'#9180BA',1.1)
    icon('brain',1555,63,36,PURPLE,id='thinking_mode_icon');text(1603,81,'推理模式',18);text(1603,104,'Thinking: 关 / 开',15)
    text(1070,147,'评测任务',19)
    card(1076,156,201,121,'核心评测任务',title_size=18,id='core_tasks')
    for i,s in enumerate(['收益规则识别','单项收益计算','多项收益组合']):
        icon('check',1112,194+i*28,22,BLUE,id='core_task_check_'+str(i));text(1145,211+i*28,s,16.5)
    card(1296,156,207,121,'辅助诊断任务','purple',18,id='auxiliary_tasks')
    for i,s in enumerate(['条件判断','收益主体识别','输入变量绑定']):bullet(1344,210+i*27,s,16.2)
    icon('chart',1537,130,20,GREEN,id='metrics_icon');text(1570,147,'评价指标',19,color='#173B37')
    rect(1534,156,181,121,'url(#card_green)','#D6E9DE',12,.6,id='evaluation_metrics')
    for i,s in enumerate(['输出合规率','答案可提取率','语义准确率','端到端准确率']):
        icon('check',1557,165+i*28,20,'#168369',id='metric_check_'+str(i));text(1591,181+i*28,s,16)
    rect(1048,293,670,49,'url(#card_purple)','#CBCAFA',11,.65,id='evaluation_pipeline')
    text(1063,324,'评测流程',17)
    icon('document',1158,305,24,BLUE,id='input_protocol_icon');text(1189,324,'统一协议输入',13.5)
    arrow([(1274,318),(1296,318)],PURPLE,id='protocol_to_generation')
    icon('llm',1307,304,26,PURPLE,id='llm_inference_icon');text(1342,324,'LLM 推理生成',13.5)
    arrow([(1435,318),(1455,318)],PURPLE,id='generation_to_matching')
    icon('code',1465,306,25,PURPLE,id='answer_match_icon');text(1499,324,'标准答案匹配',13.5)
    arrow([(1586,318),(1605,318)],PURPLE,id='matching_to_scoring')
    icon('verify',1611,306,24,BLUE,id='scoring_icon');text(1645,324,'自动化评分',13.5)
    group('research_connections')
    block_arrow(1004,192,42,25,'blue',id='benchmark_to_evaluation')
    arrow([(1390,359),(1390,370),(381,370),(381,388)],PURPLE,1.6,id='evaluation_to_diagnosis')
    path('M660 493 H725 V469 L765 539 L725 612 V588 H660 Z','none',0,'url(#flow_purple)',id='bottleneck_driven_arrow')
    # Reference arrow has no label; add only the required logical annotation in its open shaft.
    if ROUND>=2:
        text(700,533,'瓶颈',15,color=PURPLE,anchor='middle');text(700,553,'驱动',15,color=PURPLE,anchor='middle')

    group('capability_diagnosis')
    section(14,392,646,293,'能力瓶颈诊断与错误分析','#A57AE5','purple','capability_diagnosis')
    for i,(title,kind,ls) in enumerate([
        ('多维度统计分析','chart',['博弈类型 / 任务类别','规则数量 / 依赖深度 …']),
        ('能力解耦实验','layers',['局部规则理解 / 全局转换','结构化表达 / 外部执行']),
        ('细粒度错误归因','magnify',['规则理解 / 依赖推理错误','状态维护 / 数值执行错误'])]):
        yy=444+i*82
        rect(36,yy,320,71,'url(#card_purple)','#E2D4FC',11,.65,id='diagnostic_method_'+str(i))
        icon(kind,60,yy+12,38,PURPLE,id='diagnostic_icon_'+str(i))
        text(123,yy+23,title,19)
        if ROUND>=2 and i==2:text(279,yy+22,'（待检验）',12,False,PURPLE)
        body_size=16.5 if ROUND>=3 else 15.5
        text(123,yy+44,ls[0],body_size);text(123,yy+65,ls[1],body_size)
    card(374,449,274,219,'错误示例与归因','purple',19,id='error_attribution_example')
    rich_text(388,513,[('规则：R2: Σc',''),('j','sub'),('≥4 且 c',''),('i','sub'),('>0, +2。','')],14.2)
    rich_text(388,548,[('状态：c',''),('A','sub'),('=2, c',''),('B','sub'),('=2','')],16)
    rich_text(388,584,[('示意输出：u',''),('A','sub'),('=1, u',''),('B','sub'),('=1','')],16)
    path('M595 571 L606 582 M606 571 L595 582','#D83340',2,id='error_cross')
    text(388,620,'归因：',17)
    rect(444,598,195,59,'#FDEBEC','none',12,id='error_explanation')
    text(541,623,'条件判断错误',17,color=RED,anchor='middle')
    text(541,648,'（漏触发 R2，假设示例）',14.5,color=RED,anchor='middle')

    group('reasoning_enhancement')
    section(759,392,983,293,'面向轻量级大语言模型的针对性推理增强（候选方案）','#FF8F73','orange','reasoning_enhancement')
    rect(772,436,960,185,'none','#FF9470',16,.9,'5 3',id='candidate_mechanism_space')
    specs=[(775,235,'上下文推理增强'),(1025,220,'规则语义转换'),(1260,222,'确定性推理增强'),(1497,229,'错误验证与反馈')]
    for i,(x,w,title) in enumerate(specs):
        rect(x,444,w,173,'url(#card_orange)','#F3D8BD',12,.65,id='candidate_mechanism_'+str(i))
        text(x+w/2,470,title,23 if ROUND>=3 else 21,color=RED,anchor='middle')
    icon('examples',826,483,46,ORANGE,id='context_example_library');text(925,516,'…',25,color=ORANGE)
    icon('document',1061,484,39,ORANGE,id='structured_rule_document');arrow([(1113,505),(1149,505)],ORANGE,1.6,id='semantic_conversion_arrow')
    if ROUND>=2:
        text(1158,515,'{',33,False,ORANGE,id='structured_representation')
        for j in range(3):circle(1184+j*9,504,1.5,ORANGE,0,ORANGE,id='structured_slot_'+str(j))
        text(1213,515,'}',33,False,ORANGE)
    else:text(1158,515,'{···}',33,False,ORANGE,id='structured_representation')
    for xx,yy in [(1339,499),(1365,514),(1393,493)]:circle(xx,yy,7,'#E52520',1.5)
    line(1345,502,1358,511,'#E52520',1.5);line(1371,510,1388,498,'#E52520',1.5)
    icon('verify',1557,486,40,ORANGE,id='feedback_checker');arrow([(1609,505),(1645,505)],ORANGE,1.5,id='feedback_arrow');text(1655,516,'?',33,False,ORANGE)
    contents=[['可验证的标准推理示例','基于任务结构的示例选择','针对性提示构建'],
              ['任务分解与子目标','结构化规则表示','语义约束与主体绑定'],
              ['规则依赖处理','收益状态维护','精确数值计算'],
              ['规则覆盖检查','结构一致性验证','定向错误修复']]
    for (x,w,_),ss in zip(specs,contents):
        for j,s in enumerate(ss):bullet(x+28,551+j*26,s,16.5 if ROUND>=3 else 15.4)
    flow=[(811,202,'已有方法适配与对比'),(1065,191,'小规模可行性实验'),(1308,161,'有效机制筛选'),(1521,193,'针对性组合与改进')]
    for i,(x,w,s) in enumerate(flow):
        rect(x,636,w,35,'url(#card_orange)','#F6D9B3',8,.6,id='method_development_step_'+str(i));text(x+w/2,660,s,18,color=RED,anchor='middle')
        if i<3:arrow([(x+w+11,653),(flow[i+1][0]-12,653)],ORANGE,1.5,id='method_development_arrow_'+str(i))

    group('independent_validation')
    section(11,714,1731,116,'独立实验验证','#6FBA9A','green','independent_validation')
    rect(37,759,236,59,'url(#card_green)','#C3E5D5',12,.65,id='independent_data')
    icon('database',69,768,39,GREEN,id='independent_data_icon');text(122,783,'独立评测数据',19,color=GREEN);text(122,806,'（与方法开发隔离）',15,color='#183D31')
    block_arrow(282,775,32,24,'green',id='independent_data_to_validation')
    rect(324,751,486,68,'url(#green)','#D0E9DB',11,.65,id='validation_experiments')
    for i,(x,s,k) in enumerate([(400,'基线对照实验','balance'),(548,'模块消融实验','layers'),(712,'不同规模模型泛化实验','chart')]):
        icon(k,x-17,756,32,GREEN,id='validation_experiment_icon_'+str(i));text(x,807,s,16,anchor='middle')
    line(825,759,825,816,'#C4E1D3',.7)
    rect(841,744,528,75,'url(#green)','#D6EADF',12,.65,id='validation_metrics')
    text(871,789,'评价维度',19,color=GREEN)
    for i,(x,y,s) in enumerate([(1017,774,'收益计算准确率'),(1017,805,'核心任务宏平均准确率'),(1250,766,'推理时间'),(1250,789,'Token 消耗'),(1250,812,'模型调用次数')]):
        icon('check',x-32,y-16,20,'#17866B',id='validation_metric_check_'+str(i));text(x,y,s,16)
    block_arrow(1379,771,30,24,'green',id='validation_to_objective')
    rect(1416,744,315,75,'url(#card_green)','#D1E8DC',13,.65,id='research_objective')
    icon('target',1433,753,37,GREEN,id='research_objective_icon');text(1478,766,'研究目标',19,color=GREEN)
    text(1478,789,'提高轻量级大语言模型在复杂',15);text(1478,812,'收益计算任务中的准确性与可靠性',15)

def embed_fonts():
    chars=''.join(t['s'] for t in texts)
    css=[]
    for p,w in [(FONT,400),(BOLD,700)]:
        f=TTFont(p,recalcTimestamp=False)
        missing=set(chars)-set(map(chr,f.getBestCmap()))
        assert not missing,missing
        opts=subset.Options(); sub=subset.Subsetter(options=opts);sub.populate(text=chars);sub.subset(f)
        buf=io.BytesIO();f.save(buf)
        css.append("@font-face{font-family:'Framework SC';font-style:normal;font-weight:"+str(w)+";src:url(data:font/otf;base64,"+base64.b64encode(buf.getvalue()).decode()+") format('opentype');}")
    style.text='\n'.join(css)

def check_bounds():
    issues=[]
    for t in texts:
        f=ImageFont.truetype(str(BOLD if t['bold'] else FONT),round(t['size']*10))
        w=f.getlength(t['s'])/10
        x=t['x']-w/2 if t['anchor']=='middle' else t['x']-w if t['anchor']=='end' else t['x']
        if x<0 or x+w>W or t['y']>H:issues.append('canvas: '+t['s'])
        if t['maxw'] and w>t['maxw']:issues.append('assigned: '+t['s'])
    return issues

def render(round_number):
    chrome=Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
    if not chrome.exists():chrome=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
    p=OUT/'research_framework.svg'
    html='''<!doctype html><meta charset="utf-8"><style>@page{size:240mm 122.6mm;margin:0}
html,body{margin:0;background:white}svg{display:block;width:100vw;height:auto}
@media print{svg{width:240mm;height:122.6mm}}</style>'''+p.read_text('utf-8').split('?>',1)[1]
    (OUT/'render.html').write_text(html,'utf-8')
    profile=OUT/'chrome-profile'
    common=[str(chrome),'--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking',
            '--disable-extensions','--allow-file-access-from-files','--user-data-dir='+str(profile),
            '--run-all-compositor-stages-before-draw','--virtual-time-budget=3500','--hide-scrollbars']
    def call(args):
        r=subprocess.run(common+args+[(OUT/'render.html').as_uri()],capture_output=True,timeout=60)
        if r.returncode:raise RuntimeError(r.stderr.decode('utf-8','replace')[-2000:])
    call([f'--window-size={W*3},{H*3}','--screenshot='+str(OUT/'research_framework.png')])
    call(['--no-pdf-header-footer','--print-to-pdf='+str(OUT/'research_framework.pdf')])
    with Image.open(OUT/'research_framework.png') as im:
        im.save(OUT/'research_framework.png',dpi=(557,557))
        preview=im.resize((W,H),Image.Resampling.LANCZOS)
        preview.save(OUT/'preview.png');preview.save(OUT/f'round_{round_number}.png')
    assert profile.resolve().is_relative_to(OUT.resolve()) and profile.name=='chrome-profile'
    shutil.rmtree(profile,ignore_errors=True)
    # Reference is used only for external comparison, never included in SVG.
    with Image.open(OUT/'reference_original.png') as im:
        ref=im.convert('RGB'); assert ref.size==(W,H)
    compare=Image.new('RGB',(W*2,H),'white');compare.paste(ref,(0,0));compare.paste(preview,(W,0))
    compare.save(OUT/f'comparison_round_{round_number}.png')
    regions={'benchmark':[31,11,1003,358],'evaluation':[1029,11,1731,358],
             'diagnosis':[14,392,660,685],'enhancement':[759,392,1742,685],'validation':[11,714,1742,830]}
    metrics={}
    for k,box in regions.items():
        diff=ImageChops.difference(ref.crop(box),preview.convert('RGB').crop(box))
        metrics[k]={'mean_absolute_rgb_error':sum(ImageStat.Stat(diff).mean)/3}
    return metrics

def validate(regions):
    assert Fraction(3,4)*4+2-2==3
    assert Fraction(3,4)*4-2==1
    tree=ET.parse(OUT/'research_framework.svg')
    assert not tree.findall('.//{'+NS+'}image')
    pdf=(OUT/'research_framework.pdf').read_bytes()
    report={'canvas':[W,H],'reference_sha256':hashlib.sha256((OUT/'reference_original.png').read_bytes()).hexdigest(),
            'round':ROUND,'text_elements':len(tree.findall('.//{'+NS+'}text')),'tspan_elements':len(tree.findall('.//{'+NS+'}tspan')),
            'svg_image_elements':0,'text_bounds_issues':check_bounds(),
            'pdf_pages':len(re.findall(rb'/Type /Page\b',pdf)),'pdf_image_objects':pdf.count(b'/Subtype /Image'),
            'pdf_type3_vector_fonts':pdf.count(b'/Subtype /Type3'),'png_pixels':[W*3,H*3],'dpi':557,
            'regional_pixel_comparison':regions,'pixel_metrics_note':'Pixel error includes corrected text and manually redrawn icons; not a claimed fidelity percentage.'}
    assert report['pdf_pages']==1 and report['pdf_image_objects']==0
    assert not report['text_bounds_issues'],report['text_bounds_issues']
    report['files']={}
    for name in ['research_framework.svg','research_framework.pdf','research_framework.png','draw_research_framework.py']:
        p=OUT/name;report['files'][name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    (OUT/f'validation_round_{ROUND}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--round',type=int,choices=[1,2,3],default=3)
    ROUND=parser.parse_args().round
    build();embed_fonts()
    ET.indent(svg)
    ET.ElementTree(svg).write(OUT/'research_framework.svg',encoding='utf-8',xml_declaration=True)
    validate(render(ROUND))
