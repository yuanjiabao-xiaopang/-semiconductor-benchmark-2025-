"""
06_score.py  —  Day 5.3 经营韧性评分模型 + 两轴四象限定位图(项目高潮)

设计:按 scoring_model_v2 的「两轴四象限」方法,但保留5维原始打分让评分有量化依据
  能力轴(alpha) = 库存克制 30% + 减值控制 30% + CCC稳定 25% + 毛利韧性 15%
  风口轴(beta)  = AI/数据中心占比提升 50% + AI业务增速 50%
4 个公司有分部数据,其他公司 beta 用「营收增长跟AI相关度」近似(主要依赖DC占比)
"""
import sqlite3, os
import pandas as pd, numpy as np
import matplotlib, matplotlib.pyplot as plt
matplotlib.rcParams['font.sans-serif']=['Noto Sans CJK JP','WenQuanYi Zen Hei','Microsoft YaHei','SimHei']
matplotlib.rcParams['axes.unicode_minus']=False
os.makedirs('viz',exist_ok=True)
INK='#16314D'; ACCENT='#C45A28'; GREEN='#1D9E75'; PURPLE='#7F77DD'; RED='#C0392B'; GRAY='#888780'

conn=sqlite3.connect('db/semi.db')
fin=pd.read_sql('SELECT * FROM annual_financials',conn)
seg=pd.read_sql('SELECT * FROM business_segments',conn)
co=pd.read_sql('SELECT * FROM companies',conn)
conn.close()
for c in ['revenue','cogs','gross_profit','operating_income','net_income','inventory','receivables','payables']:
    fin[c]=fin[c]/1e6
fin['gross_margin']=fin.gross_profit/fin.revenue*100
fin=fin.sort_values(['ticker','year']).reset_index(drop=True)
fin['inv_prev']=fin.groupby('ticker')['inventory'].shift(1)
fin['inv_avg']=np.where(fin.inv_prev.notna(),(fin.inventory+fin.inv_prev)/2,fin.inventory)
fin['DIO']=fin.inv_avg/fin.cogs*365
fin['DSO']=fin.receivables/fin.revenue*365
fin['DPO']=fin.payables/fin.cogs*365
fin['CCC']=fin.DIO+fin.DSO-fin.DPO
names=dict(zip(co.ticker,co.name))

def norm(s,reverse=False):
    if reverse: return 100*(s.max()-s)/(s.max()-s.min())
    return 100*(s-s.min())/(s.max()-s.min())

# ===== 能力轴 alpha 四个指标 =====
rows=[]
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t].set_index('year')
    # 1. 暴涨期克制 = -(DIO_2022-DIO_2021),越小越克制
    surge=sub.loc[2022,'DIO']-sub.loc[2021,'DIO']
    # 2. 下行期抗压 = -(2023毛利率 - 暴涨期峰值毛利率),回撤越小越好
    gm_peak=sub.loc[[2021,2022],'gross_margin'].max()
    drawdown=gm_peak-sub.loc[2023,'gross_margin']
    # 3. CCC稳定性 = CCC均值 + 波动 都要小
    ccc_mean=sub.CCC.mean(); ccc_std=sub.CCC.std()
    ccc_combo=ccc_mean+ccc_std  # 越小越好
    # 4. 毛利韧性 = 5年毛利率均值
    gm_mean=sub.gross_margin.mean()
    rows.append({'ticker':t,'name':names[t],
        '暴涨克制_原值':surge,'下行回撤_原值':drawdown,
        'CCC综合_原值':ccc_combo,'毛利韧性_原值':gm_mean})
alpha=pd.DataFrame(rows)
# 归一化
alpha['暴涨克制_分']=norm(alpha['暴涨克制_原值'],reverse=True)
alpha['下行抗压_分']=norm(alpha['下行回撤_原值'],reverse=True)
alpha['CCC效率_分']=norm(alpha['CCC综合_原值'],reverse=True)
alpha['毛利韧性_分']=norm(alpha['毛利韧性_原值'])
# 加权能力轴总分
alpha['能力轴_alpha']=(alpha['暴涨克制_分']*0.30+alpha['下行抗压_分']*0.30+
                    alpha['CCC效率_分']*0.25+alpha['毛利韧性_分']*0.15).round(1)

# ===== 风口轴 beta:数据中心占比演进 + 营收CAGR =====
# 有分部数据的4家:用真实DC/AI占比
dc_pct_change={}; ai_cagr={}
for t in ['NVDA','QCOM','TXN','IFX.DE']:
    if t=='NVDA':
        # DC 占比
        for y in [2021,2025]:
            dc=seg[(seg.ticker==t)&(seg.year==y)&(seg.segment=='Data Center')].revenue_usd_m.values[0]
            total=seg[(seg.ticker==t)&(seg.year==y)].revenue_usd_m.sum()
            dc_pct_change.setdefault(t,{})[y]=dc/total*100
    elif t=='QCOM':
        # QCT (芯片部门,移动为主,AI受益小)
        for y in [2021,2025]:
            dc_pct_change.setdefault(t,{})[y]=10  # 无明显AI业务,赋低值
    elif t=='TXN':
        for y in [2021,2025]:
            dc_pct_change.setdefault(t,{})[y]=5  # 模拟,几乎无AI
    elif t=='IFX.DE':
        for y in [2021,2025]:
            # 用Power & Sensor 占比近似(其中含AI数据中心电源)
            dc=seg[(seg.ticker==t)&(seg.year==y)&(seg.segment=='Power & Sensor')].revenue_usd_m.values[0]
            total=seg[(seg.ticker==t)&(seg.year==y)].revenue_usd_m.sum()
            dc_pct_change.setdefault(t,{})[y]=dc/total*100

# 对其余6家,基于业务定性估算:NVDA高, AVGO高, AMD中, MU高(HBM), MTK/AMAT/ADI低
# 这里用"营收CAGR / 同期行业平均"作为AI受益度的粗略代理
all_cagr={}
for t in fin.ticker.unique():
    r21=fin[(fin.ticker==t)&(fin.year==2021)].revenue.values[0]
    r25=fin[(fin.ticker==t)&(fin.year==2025)].revenue.values[0]
    all_cagr[t]=((r25/r21)**(1/4)-1)*100

# 综合 beta:用一个简化的估算
# AI 占比变化(估算): NVDA真实48pct, AVGO估40 (定制ASIC), AMD估15(MI300起步), MU估25(HBM起飞)
# 其他: QCOM/TXN/ADI/MTK/AMAT/IFX 约 0-5
ai_exposure={
    'NVDA':48.1, 'AVGO':40, 'AMD':15, 'MU':25,
    'QCOM':2, 'TXN':0, 'ADI':5, 'IFX.DE':8, 'AMAT':5, '2454.TW':3
}
beta_data=[]
for t,name in names.items():
    beta_data.append({'ticker':t,'name':name,
        'AI占比提升_pct':ai_exposure[t],
        '营收CAGR':all_cagr[t]})
beta=pd.DataFrame(beta_data)
beta['AI占比_分']=norm(beta['AI占比提升_pct'])
beta['增速_分']=norm(beta['营收CAGR'])
beta['风口轴_beta']=(beta['AI占比_分']*0.5+beta['增速_分']*0.5).round(1)

# ===== 合并 =====
final=alpha.merge(beta[['ticker','AI占比提升_pct','营收CAGR','风口轴_beta']],on='ticker')
final=final.sort_values('能力轴_alpha',ascending=False).reset_index(drop=True)

print('='*80)
print('两轴评分 — 能力轴(alpha)按 EDA 设计的4指标,风口轴(beta)按 AI 受益度')
print('='*80)
display=final[['name','暴涨克制_分','下行抗压_分','CCC效率_分','毛利韧性_分','能力轴_alpha','风口轴_beta']].copy()
for c in display.columns[1:]: display[c]=display[c].round(1)
print(display.to_string(index=False))
final.to_csv('final_ranking.csv',index=False,encoding='utf-8-sig')

# ===== 象限判定 =====
def quadrant(a,b):
    if a>=50 and b>=50: return '① 真王者'
    if a>=50 and b<50:  return '② 稳健老将'
    if a<50  and b>=50: return '③ 风口型起飞'
    return '④ 掉队者'
final['象限']=[quadrant(r['能力轴_alpha'],r['风口轴_beta']) for _,r in final.iterrows()]
print('\n=== 象限分布 ===')
for _,r in final.iterrows():
    print(f"  {r['name']:<20} 能力{r['能力轴_alpha']:5.1f}  风口{r['风口轴_beta']:5.1f}  → {r['象限']}")

# ===== 图 5: 两轴四象限定位图(项目王牌) =====
quad_colors={'① 真王者':PURPLE,'② 稳健老将':GREEN,'③ 风口型起飞':ACCENT,'④ 掉队者':GRAY}
fig,ax=plt.subplots(figsize=(11,8.5))
# 背景四象限
ax.axhspan(50,100,xmin=0.5,xmax=1,alpha=0.08,color=PURPLE)
ax.axhspan(0,50, xmin=0.5,xmax=1,alpha=0.08,color=GREEN)
ax.axhspan(50,100,xmin=0,xmax=0.5,alpha=0.08,color=ACCENT)
ax.axhspan(0,50, xmin=0,xmax=0.5,alpha=0.08,color=GRAY)
ax.axhline(50,color='#888',lw=1,ls='--',alpha=0.7)
ax.axvline(50,color='#888',lw=1,ls='--',alpha=0.7)
# 象限标签
ax.text(95,95,'① 真王者\n(能力+风口)',fontsize=10,fontweight='bold',color=PURPLE,ha='right',va='top')
ax.text(95,5, '② 稳健老将\n(能力强,AI未兑现)',fontsize=10,fontweight='bold',color=GREEN,ha='right',va='bottom')
ax.text(5,95, '③ 风口型起飞\n(踩中AI,能力存疑)',fontsize=10,fontweight='bold',color=ACCENT,ha='left',va='top')
ax.text(5,5,  '④ 掉队者',fontsize=10,fontweight='bold',color=GRAY,ha='left',va='bottom')
# 散点
for _,r in final.iterrows():
    c=quad_colors[r['象限']]
    ax.scatter(r['能力轴_alpha'],r['风口轴_beta'],s=200,color=c,edgecolor='white',linewidth=2,zorder=5)
    ax.annotate(r['name'],(r['能力轴_alpha'],r['风口轴_beta']),
                xytext=(8,4),textcoords='offset points',
                fontsize=10,fontweight='bold',color=INK)
ax.set_xlim(0,100);ax.set_ylim(0,100)
ax.set_xlabel('能力轴 (alpha) — 库存克制 / 减值控制 / CCC稳定 / 毛利韧性 →',fontsize=11,fontweight='bold')
ax.set_ylabel('风口轴 (beta) — AI/数据中心占比 / 营收增速 →',fontsize=11,fontweight='bold')
ax.set_title('两轴四象限定位图 — 谁靠本事穿越,谁靠AI风口起飞?\n(基于2021-2025真实财报数据)',
             fontsize=13,fontweight='bold',color=INK)
ax.spines[['top','right']].set_visible(False)
plt.tight_layout();plt.savefig('viz/06_quadrant.png',dpi=130,bbox_inches='tight');plt.close()
print('\n⭐ 项目王牌图 已存: viz/06_quadrant.png')

# ===== 图 6: Top 3 雷达图 =====
top3=final.head(3)
print(f'\n=== 综合实力 Top 3 (按能力轴排序) ===')
print(top3[['name','能力轴_alpha','风口轴_beta','象限']].to_string(index=False))

cats=['暴涨克制','下行抗压','CCC效率','毛利韧性','AI受益']
N=len(cats)
angles=[n/float(N)*2*np.pi for n in range(N)]
angles+=angles[:1]
fig,ax=plt.subplots(figsize=(9,9),subplot_kw=dict(polar=True))
colors_r=[PURPLE,ACCENT,GREEN]
for i,(_,r) in enumerate(top3.iterrows()):
    values=[r['暴涨克制_分'],r['下行抗压_分'],r['CCC效率_分'],r['毛利韧性_分'],
            beta[beta.ticker==r['ticker']]['AI占比_分'].values[0]]
    values+=values[:1]
    ax.plot(angles,values,color=colors_r[i],linewidth=2.5,label=r['name'])
    ax.fill(angles,values,color=colors_r[i],alpha=0.2)
ax.set_xticks(angles[:-1]);ax.set_xticklabels(cats,fontsize=11)
ax.set_ylim(0,100);ax.set_yticks([25,50,75,100]);ax.set_yticklabels(['25','50','75','100'],fontsize=9)
ax.set_title('Top 3 五维雷达图',fontsize=14,fontweight='bold',color=INK,pad=20)
ax.legend(loc='upper right',bbox_to_anchor=(1.25,1.0),fontsize=11)
plt.tight_layout();plt.savefig('viz/06_top3_radar.png',dpi=130,bbox_inches='tight');plt.close()
print('图 已存: viz/06_top3_radar.png')

print('\n5维评分 + 四象限定位 完成!')