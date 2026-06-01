"""
01_revenue.py  —  Day 3 维度1:营收结构与增长质量

分析:
1. 10 家公司 5 年营收 CAGR 排序
2. 业务分部营收占比演进 (2021 vs 2025)
3. AI 受益度:数据中心/AI 业务占比变化
输出: revenue_summary.csv + 多张图到 viz/
"""
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['Noto Sans CJK JP', 'WenQuanYi Zen Hei']
matplotlib.rcParams['axes.unicode_minus'] = False
import os

os.makedirs('viz', exist_ok=True)

# ---- 配色(深墨蓝+铜橙,和作品集统一) ----
INK='#16314D'; ACCENT='#C45A28'; GREEN='#1D9E75'; PURPLE='#7F77DD'; GRAY='#888780'

conn = sqlite3.connect('db/semi.db')
fin = pd.read_sql('SELECT * FROM annual_financials', conn)
seg = pd.read_sql('SELECT * FROM business_segments', conn)
co = pd.read_sql('SELECT * FROM companies', conn)
conn.close()

# 金额换成百万美元
money=['revenue','cogs','gross_profit','rd_expense','sga_expense','operating_income','net_income','inventory','receivables','payables','capex']
for c in money: fin[c]=fin[c]/1e6

names = dict(zip(co.ticker, co.name))

# ========== 1. 营收 CAGR 排序 ==========
rows=[]
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t].sort_values('year')
    r21=sub[sub.year==2021].revenue.values[0]
    r25=sub[sub.year==2025].revenue.values[0]
    cagr=((r25/r21)**(1/4)-1)*100
    rows.append({'ticker':t,'name':names[t],'rev_2021':round(r21),'rev_2025':round(r25),
                 'CAGR_pct':round(cagr,1),'growth_x':round(r25/r21,2)})
rev_summary=pd.DataFrame(rows).sort_values('CAGR_pct',ascending=False).reset_index(drop=True)
print('=== 营收 5 年 CAGR 排序 ===')
print(rev_summary.to_string(index=False))
rev_summary.to_csv('04_revenue_summary.csv',index=False,encoding='utf-8-sig')

# 图1: CAGR 横向条形图
fig,ax=plt.subplots(figsize=(10,6))
colors=[ACCENT if c>30 else (GREEN if c>10 else GRAY) for c in rev_summary.CAGR_pct]
bars=ax.barh(rev_summary.name, rev_summary.CAGR_pct, color=colors)
ax.set_xlabel('5 年营收 CAGR (%)',fontsize=11)
ax.set_title('谁增长最快? — 10 家半导体公司 2021-2025 营收复合增速',fontsize=13,fontweight='bold',color=INK)
ax.invert_yaxis()
for bar,v in zip(bars,rev_summary.CAGR_pct):
    ax.text(v+0.8,bar.get_y()+bar.get_height()/2,f'{v}%',va='center',fontsize=9,fontweight='bold')
ax.axvline(0,color='#ccc',lw=0.8)
ax.spines[['top','right']].set_visible(False)
plt.tight_layout(); plt.savefig('viz/01_revenue_cagr.png',dpi=130,bbox_inches='tight'); plt.close()
print('图1 已存: viz/01_revenue_cagr.png')

# ========== 2. NVIDIA 数据中心占比演进 (核心图) ==========
nv=seg[seg.ticker=='NVDA'].copy()
nv_pivot=nv.pivot(index='year',columns='segment',values='revenue_usd_m').fillna(0)
order=['Data Center','Gaming','Pro Viz','Automotive','OEM Other']
nv_pivot=nv_pivot[[c for c in order if c in nv_pivot.columns]]
seg_colors={'Data Center':ACCENT,'Gaming':INK,'Pro Viz':GREEN,'Automotive':PURPLE,'OEM Other':GRAY}

fig,(ax1,ax2)=plt.subplots(1,2,figsize=(15,6))
# 左:绝对值堆叠
bottom=np.zeros(len(nv_pivot))
for s in nv_pivot.columns:
    ax1.bar(nv_pivot.index.astype(str),nv_pivot[s],bottom=bottom,label=s,color=seg_colors.get(s,GRAY))
    bottom+=nv_pivot[s].values
ax1.set_title('NVIDIA 各业务营收 (百万美元)',fontsize=12,fontweight='bold',color=INK)
ax1.set_ylabel('营收 (百万美元)'); ax1.legend(fontsize=9); ax1.spines[['top','right']].set_visible(False)
# 右:占比
nv_pct=nv_pivot.div(nv_pivot.sum(axis=1),axis=0)*100
bottom=np.zeros(len(nv_pct))
for s in nv_pct.columns:
    ax2.bar(nv_pct.index.astype(str),nv_pct[s],bottom=bottom,label=s,color=seg_colors.get(s,GRAY))
    bottom+=nv_pct[s].values
# 标注数据中心占比
for i,y in enumerate(nv_pct.index):
    dc=nv_pct.loc[y,'Data Center']
    ax2.text(i,dc/2,f'{dc:.0f}%',ha='center',va='center',color='white',fontweight='bold',fontsize=10)
ax2.set_title('NVIDIA 业务占比演进 — 数据中心 40%→88%',fontsize=12,fontweight='bold',color=INK)
ax2.set_ylabel('占比 (%)'); ax2.set_ylim(0,100); ax2.spines[['top','right']].set_visible(False)
plt.suptitle('AI 如何重塑 NVIDIA:数据中心从 40% 到 88%',fontsize=14,fontweight='bold',color=ACCENT,y=1.02)
plt.tight_layout(); plt.savefig('viz/02_nvidia_segments.png',dpi=130,bbox_inches='tight'); plt.close()
print('图2 已存: viz/02_nvidia_segments.png')

# ========== 3. 营收增长全景(折线) ==========
fig,ax=plt.subplots(figsize=(11,6.5))
highlight={'NVDA':ACCENT,'AVGO':PURPLE,'MU':GREEN}
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t].sort_values('year')
    c=highlight.get(t,'#d5d9de'); lw=2.8 if t in highlight else 1.2
    ax.plot(sub.year,sub.revenue,marker='o',color=c,lw=lw,label=names[t] if t in highlight else None,
            zorder=5 if t in highlight else 1)
    if t in highlight:
        ax.text(2025.05,sub[sub.year==2025].revenue.values[0],names[t],color=c,fontweight='bold',va='center',fontsize=10)
ax.set_title('营收五年全景 — NVIDIA 一骑绝尘,美光 V 型反转',fontsize=13,fontweight='bold',color=INK)
ax.set_ylabel('营收 (百万美元)'); ax.set_xlabel('年份'); ax.set_xticks([2021,2022,2023,2024,2025])
ax.spines[['top','right']].set_visible(False); ax.grid(axis='y',alpha=0.3)
plt.tight_layout(); plt.savefig('viz/03_revenue_trends.png',dpi=130,bbox_inches='tight'); plt.close()
print('图3 已存: viz/03_revenue_trends.png')

print('\n维度1 营收分析完成')