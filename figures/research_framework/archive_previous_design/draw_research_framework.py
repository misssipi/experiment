"""Native editable SVG; deterministic local drawing, no models or network.

Run with the project Python. Dependencies: fontTools, Pillow
(the existing .research-libs directory is automatically used).
Chrome renders the SVG itself to PNG and vector PDF, with embedded subset fonts.
"""
from pathlib import Path
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from zipfile import ZipFile

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT / '.research-libs'))
from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image, ImageFont

W, H = 1800, 1290
WIDTH_MM, DPI = 180, 600
INK, MUTED, LINE = '#29333D', '#606A74', '#CCD3DA'
BLUE, PURPLE, ORANGE, GREEN = '#426F96', '#7B6099', '#A76B31', '#4F7C63'
BP, PP, OP, GP = '#F1F6FA', '#F5F1F8', '#FCF6EE', '#F1F7F3'
FONT = Path('C:/Windows/Fonts/Noto Sans SC (TrueType).otf')
BOLD = Path('C:/Windows/Fonts/Noto Sans SC Bold (TrueType).otf')
NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)
svg = ET.Element(f'{{{NS}}}svg', dict(width='180mm', height='129mm', viewBox=f'0 0 {W} {H}',
                                    role='img', **{'aria-labelledby':'figure-title figure-description'}))
ET.SubElement(svg, f'{{{NS}}}title', id='figure-title').text = '面向经济博弈的大语言模型能力评测与推理增强研究技术路线'
ET.SubElement(svg, f'{{{NS}}}desc', id='figure-description').text = (
    '三层总体研究框架：基准构建与能力评测、能力瓶颈诊断与候选增强方法、独立实验验证。'
    '候选机制并列展示，其选择组合由诊断与可行性实验决定。独立评测数据仅进入最终验证。')
defs = ET.SubElement(svg, f'{{{NS}}}defs')
for key, color in [('gray',MUTED),('blue',BLUE),('purple',PURPLE),('orange',ORANGE),('green',GREEN)]:
    m = ET.SubElement(defs, f'{{{NS}}}marker', dict(id='arrow-'+key, viewBox='0 0 10 10', refX='9', refY='5',
                        markerWidth='7', markerHeight='7', orient='auto-start-reverse', markerUnits='userSpaceOnUse'))
    ET.SubElement(m, f'{{{NS}}}path', d='M 0 0 L 10 5 L 0 10 Z', fill=color)
style = ET.SubElement(defs, f'{{{NS}}}style')
texts, ids, boxes = [], set(), []
parent = svg

def el(tag, **kw):
    if 'id' in kw:
        assert kw['id'] not in ids, kw['id']
        ids.add(kw['id'])
    return ET.SubElement(parent, f'{{{NS}}}{tag}', {k.replace('_','-'):str(v) for k,v in kw.items()})

def group(name):
    global parent
    parent = svg
    parent = el('g', id=name)

def rect(x,y,w,h,fill='white',stroke=LINE,r=0,dash=False,id=None):
    kw = dict(x=x,y=y,width=w,height=h,fill=fill,stroke=stroke,stroke_width=1.4,rx=r)
    if dash: kw['stroke_dasharray']='7 5'
    if id: kw['id']=id
    return el('rect', **kw)

def text(x,y,s,size=23,bold=False,color=INK,anchor='start',maxw=None,id=None):
    kw=dict(x=x,y=y,font_size=size,font_family='Framework SC',font_weight=700 if bold else 400,
            fill=color,text_anchor=anchor)
    if id: kw['id']=id
    e=el('text',**kw); e.text=s
    texts.append(dict(x=x,y=y,s=s,size=size,bold=bold,anchor=anchor,maxw=maxw))
    return e

def line(points,color=LINE,width=1.5,dash=False,arrow=False,id=None):
    key={MUTED:'gray',BLUE:'blue',PURPLE:'purple',ORANGE:'orange',GREEN:'green'}.get(color,'gray')
    kw=dict(d='M '+' L '.join(f'{x} {y}' for x,y in points),fill='none',stroke=color,
            stroke_width=width,stroke_linecap='round',stroke_linejoin='round')
    if dash: kw['stroke_dasharray']='6 5'
    if arrow: kw['marker_end']='url(#arrow-'+key+')'
    if id: kw['id']=id
    return el('path',**kw)

def arrow(points,**kw): return line(points,arrow=True,**kw)

def node(x,y,label,color=BLUE,id=None,r=16):
    kw=dict(cx=x,cy=y,r=r,fill='white',stroke=color,stroke_width=1.5)
    if id: kw['id']=id
    el('circle',**kw)
    text(x,y+6,label,18,bold=True,color=color,anchor='middle')

def heading(x,y,w,letter,title,status,color):
    text(x,y,letter,28,True,color)
    text(x+38,y,title,26,True,maxw=w-38)
    line([(x,y+14),(x+w,y+14)],color=color,width=2)
    text(x,y+43,status,20,color=MUTED,maxw=w)

def tiny_table(x,y,width,headers,rows,id):
    rect(x,y,width,28*(len(rows)+1),'white',LINE,id=id)
    cw=width/len(headers)
    rect(x,y,width,28,BP,'none')
    for j,h in enumerate(headers): text(x+cw*(j+.5),y+20,h,18,True,anchor='middle')
    for i,row in enumerate(rows):
        yy=y+28*(i+1)
        line([(x,yy),(x+width,yy)],width=1)
        for j,v in enumerate(row): text(x+cw*(j+.5),yy+20,str(v),18,anchor='middle')
    for j in range(1,len(headers)): line([(x+cw*j,y),(x+cw*j,y+28*(len(rows)+1))],width=1)

def build():
    group('scope-and-title')
    rect(0,0,W,H,'white','none',id='white-background')
    text(32,43,'面向经济博弈的大语言模型能力评测与推理增强',33,True)
    text(1768,42,'总体研究技术路线',23,color=MUTED,anchor='end')
    text(32,80,'静态收益计算：自然语言规则 ＋ 已知参与者行动与输入状态 → 规则理解、条件判断、收益计算与组合推理',23)
    text(32,111,'多阶段结算＝规则执行与状态更新顺序；不涉及动态策略、长期交互、强化学习及多智能体合作策略优化。',21,color=MUTED)

    group('A-benchmark-construction')
    heading(32,165,955,'A','经济博弈评测基准构建','已构建 Benchmark v1.0 · 标准答案与模型推理隔离',BLUE)
    # Scene and rule vocabulary: compact rule cards rather than a text column.
    text(32,246,'六类经济博弈',23,True,color=BLUE)
    for x,y,s in [(32,281,'公共物品'),(173,281,'信任'),(32,313,'最后通牒'),(173,313,'囚徒困境'),(32,345,'独裁者'),(173,345,'拍卖')]:
        el('circle',cx=x+5,cy=y-7,r=3,fill=BLUE)
        text(x+16,y,s,22)
    text(32,385,'扩展收益规则',23,True,color=BLUE)
    for i,s in enumerate(['条件奖惩','收益转移','税收再分配','收益保底','条件依赖','多阶段结算']):
        x=32+(i%2)*133; y=402+(i//2)*32
        rect(x,y,125,27,BP,'none',r=3,id='rule-card-'+str(i+1))
        text(x+62.5,y+20,s,19,anchor='middle')
    arrow([(290,335),(315,335)],color=BLUE,id='scenes-to-generator')
    text(326,246,'参数化模板 × 可控状态',23,True,color=BLUE)
    # Actual public development example, simplified with its original rule IDs.
    tiny_table(326,263,200,['主体','资源','贡献'],[['A',13,2],['B',15,2]],'example-public-goods-state')
    text(544,286,'倍率 3/2',22)
    text(544,320,'公共池＝6',22)
    text(326,376,'R132：pool = 3/2 × (2+2)',22,id='example-pool-rule')
    arrow([(425,389),(425,410)],color=BLUE,id='example-pool-to-share')
    text(326,436,'R135：A 分得 6/2 = 3',22,id='example-share-rule')
    text(326,472,'确定性答案：A=14，B=16',23,True,color=BLUE,id='example-final-answer')
    arrow([(660,335),(690,335)],color=BLUE,id='generator-to-benchmark')
    rect(710,230,277,104,BP,'none',id='benchmark-summary')
    text(727,260,'Benchmark v1.0',25,True,color=BLUE)
    text(727,293,'6 类博弈 · 60 种模板',22)
    text(727,322,'420 状态组 · 2419 题',22)
    text(710,370,'多种参考实现交叉验证',22)
    text(710,403,'语义对照样本',22,True)
    text(710,432,'规则顺序 / 状态 / 文本变化',20)
    line([(710,446),(987,446)],BLUE)
    text(710,474,'开发集 / 同分布测试集',21)
    text(710,502,'规则结构留出测试集',21)

    group('B-model-evaluation')
    heading(1055,165,713,'B','大语言模型能力评测','统一协议已实现 · 多模型评测部分完成',BLUE)
    text(1055,245,'模型规模',22,True,color=BLUE)
    for j,h in enumerate([15,25,36]):
        rect(1173+j*24,248-h,15,h,BP,BLUE,id='model-scale-'+str(j))
    text(1265,245,'提示：Direct / Stepwise',22)
    text(1265,277,'模式：Thinking 关 / 开',22)
    text(1055,277,'分轴比较',21,color=MUTED)
    # Task matrix uses grouping, not fake scores or a model leaderboard.
    rect(1055,296,713,85,BP,'none',id='task-matrix')
    text(1070,324,'核心',21,True,color=BLUE)
    text(1150,324,'收益规则识别',22)
    text(1360,324,'单项收益计算',22)
    text(1570,324,'多项收益组合',22)
    line([(1070,336),(1750,336)],color='white',width=2)
    text(1070,365,'辅助',21,True,color=MUTED)
    text(1150,365,'条件判断',22)
    text(1360,365,'收益主体识别',22)
    text(1570,365,'输入变量绑定',22)
    text(1055,414,'统一输入输出',22,True)
    arrow([(1194,406),(1225,406)],color=BLUE,id='protocol-to-matching')
    text(1237,414,'标准答案匹配',22,True)
    arrow([(1381,406),(1412,406)],color=BLUE,id='matching-to-scoring')
    text(1424,414,'自动化评分',22,True)
    text(1055,449,'示例：集合 / 单项 3 / 收益映射 {A:14, B:16}',21,color=MUTED)
    text(1055,481,'输出合规率 · 答案可提取率',23,color=BLUE)
    text(1420,481,'语义准确率 · 端到端准确率',23,color=BLUE)
    group('main-research-flow')
    arrow([(1004,335),(1037,335)],color=BLUE,width=2.4,id='A-to-B')
    arrow([(1730,512),(1730,541),(340,541),(340,566)],color=PURPLE,width=2,id='B-to-C')
    rect(760,526,366,28,'white','none')
    text(943,547,'评测响应与统计 → 瓶颈诊断',22,True,color=PURPLE,anchor='middle')

    group('C-capability-bottleneck-diagnosis')
    heading(32,598,630,'C','能力瓶颈诊断与错误分析','正在开展 · 诊断维度与待检验错误类型',PURPLE)
    text(32,680,'多维统计',23,True,color=PURPLE)
    text(177,680,'博弈类型 · 任务类别 · 规则数量',22)
    text(177,711,'依赖深度 · 规则交互机制',22)
    text(32,753,'能力解耦',23,True,color=PURPLE)
    text(177,753,'局部理解 / 全局转换',22)
    text(177,784,'结构化表达 / 外部确定性执行',22)
    # Abstract attribution chain; question marks explicitly indicate hypotheses.
    xs=[72,239,406,573]
    labs=['规则理解','依赖推理','状态维护','数值执行']
    for i,(x,lab) in enumerate(zip(xs,labs)):
        if i<3: arrow([(x+23,832),(xs[i+1]-23,832)],color=PURPLE,id='diagnosis-link-'+str(i))
        node(x,832,'?',PURPLE,id='diagnosis-stage-'+str(i),r=19)
        text(x,878,lab+'错误',20,anchor='middle')
    text(32,911,'归因示意（非真实响应）：中间量是否被重复计账？',21,color=MUTED,id='example-error-hypothesis')
    rect(32,931,630,39,PP,'none',id='diagnostic-output')
    text(347,958,'轻量级模型能力瓶颈及针对性增强依据',23,True,color=PURPLE,anchor='middle')

    group('diagnosis-drives-design')
    arrow([(676,790),(782,790)],color=PURPLE,width=3,id='C-to-D-bottleneck-driven')
    text(729,735,'能力瓶颈',22,True,color=PURPLE,anchor='middle')
    text(729,764,'驱动',22,True,color=PURPLE,anchor='middle')
    text(729,831,'方法设计',21,color=PURPLE,anchor='middle')

    group('D-candidate-training-free-enhancement')
    heading(800,598,968,'D','面向轻量级大语言模型的针对性推理增强','候选技术空间 · 待筛选、组合与改进 · 不增大参数规模，不额外训练',ORANGE)
    # Four parallel options have no serial arrows between them.
    titles=['D1 上下文推理增强','D2 规则语义转换','D3 确定性推理增强','D4 错误验证与反馈']
    for i in range(4):
        x=800+244*i
        rect(x,662,236,190,OP,ORANGE,r=5,dash=True,id='candidate-D'+str(i+1))
        text(x+12,691,titles[i],21,True,color=ORANGE,maxw=212)
    # D1: example library + feature-based selection.
    for i in range(3):
        rect(815+30*i,707,24,32,'white',ORANGE,id='example-library-'+str(i))
        line([(820+30*i,716),(833+30*i,716)],ORANGE)
        line([(820+30*i,726),(830+30*i,726)],ORANGE)
    arrow([(905,724),(929,724)],color=ORANGE,id='example-selection')
    text(941,731,'提示',20,color=ORANGE)
    text(813,774,'可验证的标准推理示例',20)
    text(813,805,'任务结构＋模型能力特征',19)
    text(813,836,'示例选择与针对性提示',20)
    # D2: source sentence and independent structured slots.
    text(1058,729,'规则',21,color=ORANGE)
    arrow([(1110,722),(1134,722)],color=ORANGE,id='language-to-structure')
    text(1144,729,'{条件, 主体}',20,color=ORANGE)
    text(1057,774,'任务分解与结构化表示',20)
    text(1057,805,'语义约束',20)
    text(1057,836,'条件与主体绑定',20)
    # D3: dependency fanout, state register, exact arithmetic.
    for j,(xx,yy) in enumerate([(1313,724),(1354,710),(1354,739)]):
        if j: line([(1322,724),(xx-8,yy)],ORANGE)
        el('circle',cx=xx,cy=yy,r=7,fill='white',stroke=ORANGE,id='candidate-dependency-'+str(j))
    text(1381,732,'Σ / 精确数',19,color=ORANGE)
    text(1301,774,'规则依赖处理',20)
    text(1301,805,'收益状态维护',20)
    text(1301,836,'精确数值计算',20)
    # D4: checker with local feedback, not a global method pipeline.
    rect(1552,708,70,33,'white',ORANGE,id='candidate-checker')
    text(1587,731,'检查',19,color=ORANGE,anchor='middle')
    arrow([(1622,724),(1656,724),(1656,743),(1587,743),(1587,739)],color=ORANGE,id='candidate-local-feedback')
    text(1673,731,'?',22,True,color=ORANGE)
    text(1545,774,'规则覆盖检查',20)
    text(1545,805,'结构一致性验证',20)
    text(1545,836,'定向错误修复',20)
    # These arrows describe the method research process, not internal inference.
    flow=[(800,'已有方法适配与对比'),(1060,'小规模可行性实验'),(1303,'有效机制筛选'),(1514,'针对性组合与改进')]
    for i,(x,s) in enumerate(flow):
        text(x,896,s,20,True,color=ORANGE)
        if i<3:
            end=x+ImageFont.truetype(str(BOLD),200).getlength(s)/10
            arrow([(end+9,888),(flow[i+1][0]-10,888)],color=ORANGE,id='method-research-step-'+str(i))
    rect(800,931,968,39,OP,'none',id='proposed-method-output')
    text(1284,958,'拟形成：面向轻量级大语言模型的免训练推理增强方法',23,True,color=ORANGE,anchor='middle')

    group('method-freeze-gate')
    arrow([(1284,978),(1284,1025)],color=GREEN,width=2.4,id='D-to-E-frozen-method')
    text(1311,1007,'方法与提示冻结后',21,True,color=GREEN)
    # Isolation boundary is crossed only by the frozen method, no data feedback.
    line([(32,1012),(1214,1012)],color=LINE,dash=True)

    group('E-independent-validation')
    heading(32,1053,1736,'E','独立实验验证','拟开展 · 与方法开发隔离的独立数据及公平对照',GREEN)
    rect(32,1110,290,76,GP,GREEN,r=3,id='sealed-independent-data')
    text(177,1139,'新独立评测数据',24,True,color=GREEN,anchor='middle')
    text(177,1172,'仅进入最终验证',22,color=GREEN,anchor='middle')
    arrow([(336,1148),(375,1148)],color=GREEN,width=2,id='independent-data-to-E-only')
    text(395,1133,'基线对照',23,True,color=GREEN)
    text(611,1133,'模块消融',23,True,color=GREEN)
    text(827,1133,'不同规模模型泛化',23,True,color=GREEN)
    text(395,1173,'同模型 · 同题 · 可比 Token / 调用预算',22)
    line([(1077,1111),(1077,1188)],color=LINE)
    text(1103,1133,'准确性',23,True,color=GREEN)
    text(1222,1133,'收益计算准确率 · 核心任务宏平均准确率',22)
    text(1103,1173,'计算效率',23,True,color=GREEN)
    text(1222,1173,'推理时间 · Token 消耗 · 模型调用次数',22)

    group('research-objective-and-legend')
    line([(32,1207),(1768,1207)],GREEN,width=2)
    text(32,1242,'研究目标',24,True,color=GREEN)
    text(164,1242,'提高复杂收益计算的准确性与可靠性，探索有限资源下达到或接近强模型推理性能的可行性。',24)
    text(32,1276,'实线：研究信息流；虚线框：候选机制；问号：待检验归因。独立评测数据不用于示例、提示或方法筛选；目标不代表已获结论。',20,color=MUTED)

def export_svg():
    chars=''.join(p['s'] for p in texts)
    font_css=[]
    for p,weight in [(FONT,400),(BOLD,700)]:
        f=TTFont(p)
        cmap=f.getBestCmap()
        missing=sorted(set(chars)-set(chr(i) for i in cmap))
        assert not missing, (p,missing)
        opts=subset.Options(); opts.flavor=None
        sub=subset.Subsetter(options=opts); sub.populate(text=chars); sub.subset(f)
        buf=io.BytesIO(); f.save(buf)
        encoded=base64.b64encode(buf.getvalue()).decode('ascii')
        font_css.append("@font-face{font-family:'Framework SC';font-style:normal;font-weight:"+str(weight)+";src:url(data:font/otf;base64,"+encoded+") format('opentype');}")
    style.text='\n'.join(font_css)+'\ntext { font-kerning:normal; }'
    ET.indent(svg)
    ET.ElementTree(svg).write(OUT/'research_framework.svg',encoding='utf-8',xml_declaration=True)

def check_text():
    issues=[]
    bounds=[]
    for p in texts:
        f=ImageFont.truetype(str(BOLD if p['bold'] else FONT),round(p['size']*10))
        width=f.getlength(p['s'])/10
        x=p['x']-width/2 if p['anchor']=='middle' else p['x']-width if p['anchor']=='end' else p['x']
        if x<0 or x+width>W or p['y']>H: issues.append('canvas: '+p['s'])
        if p['maxw'] and width>p['maxw']: issues.append('assigned width: '+p['s'])
        l,t,r,b=f.getbbox(p['s'],anchor='ls')
        bounds.append((x+l/10,p['y']+t/10,x+r/10,p['y']+b/10,p['s']))
    for i,a in enumerate(bounds):
        for b in bounds[i+1:]:
            if min(a[2],b[2])-max(a[0],b[0])>1 and min(a[3],b[3])-max(a[1],b[1])>1:
                issues.append('text overlap: '+a[4]+' / '+b[4])
    return issues

def render():
    chrome=Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
    if not chrome.exists(): chrome=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
    assert chrome.exists(), 'Install Chrome/Edge or render SVG with Inkscape.'
    # A standalone local HTML wrapper sets the publication size; every page item
    # is the original inline SVG. No image embedding or raster PDF conversion.
    source=(OUT/'research_framework.svg').read_text('utf-8').split('?>',1)[1]
    px=round(WIDTH_MM/25.4*DPI); py=round(px*H/W)
    html='''<!doctype html><meta charset="utf-8"><title>Research framework</title>
<style>@page{size:180mm 129mm;margin:0}html,body{margin:0;padding:0;background:white}
svg{display:block;width:100vw;height:auto}@media print{svg{width:180mm;height:129mm}}</style>'''+source
    (OUT/'render.html').write_text(html,'utf-8')
    common=[str(chrome),'--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check',
            '--disable-background-networking','--disable-extensions', '--allow-file-access-from-files',
            '--user-data-dir='+str(OUT/'chrome-profile'),'--run-all-compositor-stages-before-draw','--virtual-time-budget=4000']
    def call(args):
        p=subprocess.run(common+args+[ (OUT/'render.html').as_uri() ],capture_output=True,timeout=60)
        if p.returncode: raise RuntimeError(p.stderr.decode('utf-8','replace')[-2000:])
    call(['--hide-scrollbars',f'--window-size={px},{py}', '--screenshot='+str(OUT/'research_framework.png')])
    call(['--no-pdf-header-footer','--print-to-pdf='+str(OUT/'research_framework.pdf')])
    with Image.open(OUT/'research_framework.png') as im:
        assert im.size==(px,py), im.size
        im.save(OUT/'research_framework.png',dpi=(DPI,DPI))
        im.resize((1800,1290),Image.Resampling.LANCZOS).save(OUT/'preview.png')
    # Delete only the dedicated generated browser profile under this output dir.
    profile=(OUT/'chrome-profile').resolve()
    assert profile.is_relative_to(OUT.resolve()) and profile.name=='chrome-profile'
    shutil.rmtree(profile,ignore_errors=True)
    return px,py

def verify_example():
    sid='v05-public_goods-v0-s1-combined'
    s=next(json.loads(l) for l in (ROOT/'data/benchmark_v1/development.jsonl').read_text('utf-8').splitlines()
           if json.loads(l)['sample_id']==sid)
    v=s['game_state']; pool=Fraction(v['m_num'],v['m_den'])*(v['cA']+v['cB'])
    result={p:Fraction(v['e'+p])-v['c'+p]+pool/2 for p in ['A','B']}
    # Independent event ledger check, local to this illustration, not the scorer.
    ledger={p:sum([Fraction(v['e'+p]),-Fraction(v['c'+p]),Fraction(v['m_num']*(v['cA']+v['cB']),2*v['m_den'])]) for p in ['A','B']}
    assert result==ledger=={'A':14,'B':16} and pool==6
    assert {r['rule_id'] for r in s['natural_language_rules']}=={'R163','R069','R092','R135','R031','R132','R125'}
    return {'sample_id':sid,'pool':str(pool),'final_payoffs':{k:str(v) for k,v in result.items()},
            'source_sha256':hashlib.sha256((ROOT/'data/benchmark_v1/development.jsonl').read_bytes()).hexdigest(),
            'verification':'closed form = event ledger; public development input only; no private Gold read'}

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    example=verify_example()
    build()
    issues=check_text()
    assert not issues, issues
    export_svg()
    dims=render()
    tree=ET.parse(OUT/'research_framework.svg')
    assert not tree.findall('.//{'+NS+'}image')
    pdf=(OUT/'research_framework.pdf').read_bytes()
    pages=len(re.findall(rb'/Type /Page\b',pdf))
    assert pages==1, pages
    report={'canvas':[W,H],'publication_mm':[WIDTH_MM,129],'png_pixels':list(dims),'dpi':DPI,
            'font':str(FONT),'font_embedding':'SVG: two subset OpenType fonts; PDF: self-contained Type3 vector glyphs with ToUnicode',
            'editable_text_count':len(texts),'text_bounds_issues':issues,'raster_images_in_svg':0,
            'pdf_image_objects':pdf.count(b'/Subtype /Image'),'pdf_pages':pages,
            'pdf_page_boxes':[b.decode('ascii') for b in re.findall(rb'/MediaBox\s*\[[^\]]+\]',pdf)],
            'pdf_embedded_font_streams':len(re.findall(rb'/FontFile[23]\b',pdf)),
            'pdf_type3_fonts':pdf.count(b'/Subtype /Type3'),'pdf_unicode_maps':pdf.count(b'/ToUnicode'),
            'example':example,
            'renderer':str(Path('C:/Program Files/Google/Chrome/Application/chrome.exe')),
            'outputs':{}}
    assert report['pdf_image_objects']==0, 'PDF must contain vector objects only'
    for ext in ['svg','pdf','png']:
        p=OUT/f'research_framework.{ext}'
        report['outputs'][p.name]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
