"""
03_profitability.py  —  Day 3 维度3:盈利质量与费用结构

分析:
1. 毛利率 5 年趋势 + 波动范围 (反映定价权)
2. 营业利润率 vs 净利率
3. 研发费用率 (R&D/Revenue)
4. 研发杠杆 = 营收增长率 / 研发增长率 (自创衍生指标,衡量研发ROI)
输出: profit_summary.csv + 图到 viz/
"""
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.rcParams['font.sans-serif']=['Noto Sans CJK JP','WenQuanYi Zen Hei']
matplotlib.rcParams['axes.unicode_minus']=False
import os
os.makedirs('viz',exist_ok=True)

INK='#16314D'; ACCENT='#C45A28'; GREEN='#1D9E75'; PURPLE='#7F77DD'; GRAY='#888780'; RED='#C0392B'

conn=sqlite3.connect('db/semi.db')
fin=pd.read_sql('SELECT * FROM annual_financials',conn)
co=pd.read_sql('SELECT * FROM companies',conn)
conn.close()
money=['revenue','cogs','gross_profit','rd_expense','sga_expense','operating_income','net_income','inventory','receivables','payables','capex']
for c in money: fin[c]=fin[c]/1e6
names=dict(zip(co.ticker,co.name))

# 各种率
fin['gross_margin']=fin.gross_profit/fin.revenue*100
fin['op_margin']=fin.operating_income/fin.revenue*100
fin['net_margin']=fin.net_income/fin.revenue*100
fin['rd_ratio']=fin.rd_expense/fin.revenue*100

# ========== 盈利汇总表 ==========
rows=[]
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t].sort_values('year')
    gm=sub.gross_margin
    # 研发杠杆: (2025营收/2021营收 - 1) / (2025研发/2021研发 - 1)
    rev_g=sub[sub.year==2025].revenue.values[0]/sub[sub.year==2021].revenue.values[0]-1
    rd_g=sub[sub.year==2025].rd_expense.values[0]/sub[sub.year==2021].rd_expense.values[0]-1
    rd_lever=rev_g/rd_g if rd_g!=0 else np.nan
    rows.append({
        'ticker':t,'name':names[t],
        'gross_margin_2025':round(sub[sub.year==2025].gross_margin.values[0],1),
        'gm_volatility':round(gm.max()-gm.min(),1),  # 毛利率波动范围
        'net_margin_2025':round(sub[sub.year==2025].net_margin.values[0],1),
        'rd_ratio_2025':round(sub[sub.year==2025].rd_ratio.values[0],1),
        'rd_leverage':round(rd_lever,2),
    })
profit=pd.DataFrame(rows).sort_values('gross_margin_2025',ascending=False).reset_index(drop=True)
print('=== 盈利质量汇总 ===')
print(profit.to_string(index=False))
profit.to_csv('05_profit_summary.csv',index=False,encoding='utf-8-sig')

# ========== 图4: 毛利率5年趋势 ==========
fig,ax=plt.subplots(figsize=(11,6.5))
hl={'NVDA':ACCENT,'AVGO':PURPLE,'MU':GREEN,'TXN':INK}
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t].sort_values('year')
    c=hl.get(t,'#d8dce1'); lw=2.8 if t in hl else 1.1
    ax.plot(sub.year,sub.gross_margin,marker='o',color=c,lw=lw,zorder=5 if t in hl else 1)
    if t in hl:
        ax.text(2025.05,sub[sub.year==2025].gross_margin.values[0],names[t],color=c,fontweight='bold',va='center',fontsize=10)
ax.set_title('毛利率五年趋势 — 定价权的体现',fontsize=13,fontweight='bold',color=INK)
ax.set_ylabel('毛利率 (%)');ax.set_xlabel('年份');ax.set_xticks([2021,2022,2023,2024,2025])
ax.axhline(0,color=RED,lw=0.8,ls='--',alpha=0.5)
ax.text(2021,2,'美光2023存储巨亏跌破0',color=RED,fontsize=8)
ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=0.3)
plt.tight_layout();plt.savefig('viz/04_gross_margin.png',dpi=130,bbox_inches='tight');plt.close()
print('图4 已存: viz/04_gross_margin.png')

# ========== 图5: 研发杠杆 (核心自创指标) ==========
pl=profit.dropna(subset=['rd_leverage']).sort_values('rd_leverage',ascending=False)
fig,ax=plt.subplots(figsize=(10,6))
colors=[ACCENT if v>2 else (GREEN if v>1 else GRAY) for v in pl.rd_leverage]
bars=ax.barh(pl.name,pl.rd_leverage,color=colors)
ax.invert_yaxis()
ax.axvline(1,color=RED,lw=1,ls='--')
ax.text(1.02,len(pl)-0.5,'杠杆=1\n(研发与营收同步)',color=RED,fontsize=8,va='center')
for bar,v in zip(bars,pl.rd_leverage):
    ax.text(v+0.05 if v>0 else v-0.05,bar.get_y()+bar.get_height()/2,f'{v}',va='center',
            ha='left' if v>0 else 'right',fontsize=9,fontweight='bold')
ax.set_xlabel('研发杠杆 = 营收增长率 / 研发增长率',fontsize=11)
ax.set_title('研发杠杆:谁的研发投入「真有效」?\n(>1 = 研发每涨1%撬动营收涨更多)',fontsize=12,fontweight='bold',color=INK)
ax.spines[['top','right']].set_visible(False)
plt.tight_layout();plt.savefig('viz/05_rd_leverage.png',dpi=130,bbox_inches='tight');plt.close()
print('图5 已存: viz/05_rd_leverage.png')

# ========== 图6: 营业利润率vs净利率 2025 ==========
fig,ax=plt.subplots(figsize=(11,6))
d=fin[fin.year==2025].sort_values('op_margin',ascending=False)
x=np.arange(len(d));w=0.38
ax.bar(x-w/2,d.op_margin,w,label='营业利润率',color=INK)
ax.bar(x+w/2,d.net_margin,w,label='净利率',color=ACCENT)
ax.set_xticks(x);ax.set_xticklabels([names[t] for t in d.ticker],rotation=40,ha='right',fontsize=9)
ax.set_ylabel('利润率 (%)');ax.legend()
ax.set_title('2025 营业利润率 vs 净利率 — 差异看非经营损益',fontsize=13,fontweight='bold',color=INK)
ax.axhline(0,color='#999',lw=0.8);ax.spines[['top','right']].set_visible(False)
plt.tight_layout();plt.savefig('viz/06_op_vs_net_margin.png',dpi=130,bbox_inches='tight');plt.close()
print('图6 已存: viz/06_op_vs_net_margin.png')

print('\n维度3 盈利质量分析完成')