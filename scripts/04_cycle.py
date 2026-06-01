"""
04_cycle.py  —  Day 5.1 周期管理与穿越能力分析

把 2021-2025 切成三阶段:
  - 暴涨期 2021-2022:营收增长 + DIO变化(克制度) + 资本开支
  - 下行期 2022-2023:营收回撤 + 毛利率守住 + 减值代理
  - 复苏期 2024-2025:AI业务增速 + 反应时间
判断:谁是「穿越者」?谁是「受困者」?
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
for c in ['revenue','cogs','gross_profit','operating_income','net_income','inventory','receivables','payables','capex']:
    fin[c]=fin[c]/1e6
fin['gross_margin']=fin.gross_profit/fin.revenue*100
fin=fin.sort_values(['ticker','year']).reset_index(drop=True)
fin['inv_prev']=fin.groupby('ticker')['inventory'].shift(1)
fin['inv_avg']=np.where(fin.inv_prev.notna(),(fin.inventory+fin.inv_prev)/2,fin.inventory)
fin['DIO']=fin.inv_avg/fin.cogs*365
names=dict(zip(co.ticker,co.name))

# ===== 各阶段表现 =====
rows=[]
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t].set_index('year')
    # 暴涨期 (2021->2022)
    surge_rev_growth=(sub.loc[2022,'revenue']/sub.loc[2021,'revenue']-1)*100
    surge_dio_chg=sub.loc[2022,'DIO']-sub.loc[2021,'DIO']
    # 下行期 (2022->2023)
    down_rev_chg=(sub.loc[2023,'revenue']/sub.loc[2022,'revenue']-1)*100
    down_gm_peak21_22=sub.loc[[2021,2022],'gross_margin'].max()
    down_gm_2023=sub.loc[2023,'gross_margin']
    down_gm_drawdown=down_gm_peak21_22-down_gm_2023
    # 复苏期 (2023->2025)
    rec_rev_growth=(sub.loc[2025,'revenue']/sub.loc[2023,'revenue']-1)*100
    rec_cagr_2yr=((sub.loc[2025,'revenue']/sub.loc[2023,'revenue'])**(1/2)-1)*100
    rows.append({
        'ticker':t,'name':names[t],
        '暴涨_营收增长_%':round(surge_rev_growth,1),
        '暴涨_DIO变化_天':round(surge_dio_chg,0),
        '下行_营收变化_%':round(down_rev_chg,1),
        '下行_毛利回撤_pct':round(down_gm_drawdown,1),
        '复苏_营收增长_%':round(rec_rev_growth,1),
        '复苏_CAGR_%':round(rec_cagr_2yr,1),
    })
cycle_df=pd.DataFrame(rows)
print('=== 三阶段表现汇总 ===')
print(cycle_df.to_string(index=False))
cycle_df.to_csv('cycle_summary.csv',index=False,encoding='utf-8-sig')

# ===== 三阶段评分逻辑 =====
def normalize(s, reverse=False):
    """归一化到0-100,reverse=True表示数值越小得分越高"""
    if reverse:
        return 100 * (s.max() - s) / (s.max() - s.min())
    return 100 * (s - s.min()) / (s.max() - s.min())

# 暴涨期评分:DIO变化越小越克制(0-100,越高越克制)
cycle_df['暴涨_克制分']=normalize(cycle_df['暴涨_DIO变化_天'],reverse=True).round(0)
# 下行期评分:毛利回撤越小越抗周期(0-100,越高越抗压)
cycle_df['下行_抗压分']=normalize(cycle_df['下行_毛利回撤_pct'],reverse=True).round(0)
# 复苏期评分:CAGR越高越好(0-100,越高反应越快)
cycle_df['复苏_反应分']=normalize(cycle_df['复苏_CAGR_%']).round(0)
# 综合三阶段
cycle_df['周期管理_综合分']=(cycle_df['暴涨_克制分']*0.3+
                          cycle_df['下行_抗压分']*0.4+
                          cycle_df['复苏_反应分']*0.3).round(1)
cycle_df=cycle_df.sort_values('周期管理_综合分',ascending=False).reset_index(drop=True)
print('\n=== 周期管理三阶段评分(0-100) ===')
print(cycle_df[['name','暴涨_克制分','下行_抗压分','复苏_反应分','周期管理_综合分']].to_string(index=False))

# ===== 图: 三阶段表现热力图 =====
display_df=cycle_df.set_index('name')[['暴涨_克制分','下行_抗压分','复苏_反应分','周期管理_综合分']]
display_df.columns=['暴涨期克制','下行期抗压','复苏期反应','综合分']
fig,ax=plt.subplots(figsize=(10,7))
import seaborn as sns
sns.heatmap(display_df,annot=True,fmt='.0f',cmap='RdYlGn',vmin=0,vmax=100,
            cbar_kws={'label':'得分(0-100)'},linewidths=1.2,ax=ax)
ax.set_title('周期管理三阶段评分 — 谁是「穿越者」?谁是「受困者」?',
             fontsize=13,fontweight='bold',color=INK)
ax.set_xlabel('');ax.set_ylabel('')
plt.tight_layout();plt.savefig('viz/04_cycle_heatmap.png',dpi=130,bbox_inches='tight');plt.close()
print('\n图 已存: viz/04_cycle_heatmap.png')

# 保存评分供 06_score 使用
cycle_df.to_csv('cycle_scores.csv',index=False,encoding='utf-8-sig')
print('\n周期管理评分 已保存 cycle_scores.csv (供 5.3 评分模型用)')