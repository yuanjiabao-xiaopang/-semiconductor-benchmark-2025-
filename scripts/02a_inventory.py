"""
02a_inventory.py  —  Day 4 维度2核心:DIO 存货周转天数分析

DIO = (平均存货 / 营业成本) × 365
- 用"平均存货"=(期初+期末)/2 更专业(但2021是起点,只能用期末)
- 关键:对比 2021暴涨期 vs 2023下行期,DIO 飙升 = 备货失控
输出: dio_summary.csv + 图
"""
import sqlite3, os
import pandas as pd, numpy as np
import matplotlib, matplotlib.pyplot as plt
# 自动找可用中文字体(跨平台)
for f in ['Noto Sans CJK JP','WenQuanYi Zen Hei','Microsoft YaHei','SimHei']:
    try: matplotlib.rcParams['font.sans-serif']=[f]; break
    except: continue
matplotlib.rcParams['axes.unicode_minus']=False
os.makedirs('viz',exist_ok=True)

INK='#16314D'; ACCENT='#C45A28'; GREEN='#1D9E75'; PURPLE='#7F77DD'; GRAY='#888780'; RED='#C0392B'

conn=sqlite3.connect('db/semi.db')
fin=pd.read_sql('SELECT * FROM annual_financials',conn)
co=pd.read_sql('SELECT * FROM companies',conn)
conn.close()
money=['revenue','cogs','gross_profit','inventory','receivables','payables']
for c in money: fin[c]=fin[c]/1e6
names=dict(zip(co.ticker,co.name))

# ===== 计算 DIO =====
# 平均存货:有上一年用(期初+期末)/2,2021用期末
fin=fin.sort_values(['ticker','year']).reset_index(drop=True)
fin['inv_prev']=fin.groupby('ticker')['inventory'].shift(1)
fin['inv_avg']=np.where(fin.inv_prev.notna(),(fin.inventory+fin.inv_prev)/2,fin.inventory)
fin['DIO']=fin.inv_avg/fin.cogs*365

# ===== 汇总表:各年DIO + 暴涨期变化 + 下行期峰值 =====
rows=[]
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t].set_index('year')
    dio={y:round(sub.loc[y,'DIO'],0) for y in [2021,2022,2023,2024,2025]}
    # 暴涨期变化:2022 vs 2021 (用期末存货口径更可比,因为DIO2021是期末)
    surge=round((sub.loc[2022,'DIO']-sub.loc[2021,'DIO']),0)
    peak=max(dio.values())
    peak_yr=[y for y,v in dio.items() if v==peak][0]
    rows.append({'ticker':t,'name':names[t],
        'DIO_2021':dio[2021],'DIO_2022':dio[2022],'DIO_2023':dio[2023],
        'DIO_2024':dio[2024],'DIO_2025':dio[2025],
        '暴涨期变化_22vs21':surge,'峰值':peak,'峰值年':peak_yr})
dio_df=pd.DataFrame(rows).sort_values('DIO_2023').reset_index(drop=True)
print('=== DIO 存货周转天数汇总(越低越好) ===')
print(dio_df.to_string(index=False))
dio_df.to_csv('dio_summary.csv',index=False,encoding='utf-8-sig')

# ===== 图1: 10家公司DIO五年趋势 =====
fig,ax=plt.subplots(figsize=(12,7))
hl={'AVGO':PURPLE,'TXN':RED,'MU':GREEN,'NVDA':ACCENT}
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t].sort_values('year')
    c=hl.get(t,'#d5d9de'); lw=2.8 if t in hl else 1.1
    ax.plot(sub.year,sub.DIO,marker='o',color=c,lw=lw,zorder=5 if t in hl else 1)
    if t in hl:
        ax.text(2025.05,sub[sub.year==2025].DIO.values[0],names[t],color=c,fontweight='bold',va='center',fontsize=10)
ax.axvspan(2022.5,2023.5,alpha=0.08,color=RED)
ax.text(2023,ax.get_ylim()[1]*0.95,'下行期\n(库存峰值)',ha='center',color=RED,fontsize=9)
ax.set_title('库存周转天数 DIO 五年趋势 — 谁备货失控,谁克制',fontsize=14,fontweight='bold',color=INK)
ax.set_ylabel('DIO (天)');ax.set_xlabel('年份');ax.set_xticks([2021,2022,2023,2024,2025])
ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=0.3)
plt.tight_layout();plt.savefig('viz/02a_dio_trends.png',dpi=130,bbox_inches='tight');plt.close()
print('图 已存: viz/02a_dio_trends.png')

# ===== 图2: 暴涨期备货克制度(2022 vs 2021 DIO变化) =====
fig,ax=plt.subplots(figsize=(10,6))
d=dio_df.sort_values('暴涨期变化_22vs21')
colors=[GREEN if v<10 else (GRAY if v<30 else RED) for v in d['暴涨期变化_22vs21']]
bars=ax.barh(d.name,d['暴涨期变化_22vs21'],color=colors)
ax.invert_yaxis();ax.axvline(0,color='#999',lw=0.8)
for bar,v in zip(bars,d['暴涨期变化_22vs21']):
    ax.text(v+(1 if v>=0 else -1),bar.get_y()+bar.get_height()/2,f'{v:+.0f}天',
            va='center',ha='left' if v>=0 else 'right',fontsize=9,fontweight='bold')
ax.set_xlabel('暴涨期 DIO 变化 (2022 - 2021,天)')
ax.set_title('暴涨期备货克制度 — 谁在芯片荒时保持理性?\n(绿=克制,红=大幅扩库)',fontsize=12,fontweight='bold',color=INK)
ax.spines[['top','right']].set_visible(False)
plt.tight_layout();plt.savefig('viz/02a_surge_discipline.png',dpi=130,bbox_inches='tight');plt.close()
print('图 已存: viz/02a_surge_discipline.png')

print('\nDIO 分析完成')