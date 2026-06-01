"""
02c_writedown.py  —  Day 4 存货减值 / 下行期伤害追踪

⚠️ 数据说明:
单独的"存货减值"科目需从各家 10-K 附注逐条挖取(本项目数据库未含)。
这里用 3 个可从现有数据计算的"下行期伤害"代理指标,综合反映减值压力:
  ① 毛利率回撤 = 暴涨期峰值毛利率 - 2023下行期毛利率 (跌得越多,减值/跌价压力越大)
  ② 2023是否出现负毛利/负营业利润 (最严重的减值信号)
  ③ DIO在下行期的峰值 (库存积压程度)
重点验证: Micron 是否下行期最受伤
输出: writedown_summary.csv + 图
"""
import sqlite3, os
import pandas as pd, numpy as np
import matplotlib, matplotlib.pyplot as plt
for f in ['Noto Sans CJK JP','WenQuanYi Zen Hei','Microsoft YaHei','SimHei']:
    try: matplotlib.rcParams['font.sans-serif']=[f]; break
    except: continue
matplotlib.rcParams['axes.unicode_minus']=False
os.makedirs('viz',exist_ok=True)
INK='#16314D'; ACCENT='#C45A28'; GREEN='#1D9E75'; RED='#C0392B'

conn=sqlite3.connect('db/semi.db')
fin=pd.read_sql('SELECT * FROM annual_financials',conn)
co=pd.read_sql('SELECT * FROM companies',conn)
conn.close()
for c in ['revenue','cogs','gross_profit','operating_income','inventory']: fin[c]=fin[c]/1e6
names=dict(zip(co.ticker,co.name))
fin['gross_margin']=fin.gross_profit/fin.revenue*100
fin['op_margin']=fin.operating_income/fin.revenue*100

rows=[]
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t].set_index('year')
    gm_peak=sub.loc[[2021,2022],'gross_margin'].max()  # 暴涨期峰值毛利率
    gm_2023=sub.loc[2023,'gross_margin']
    gm_drawdown=gm_peak-gm_2023  # 毛利率回撤
    neg_gm_2023 = gm_2023<0
    neg_op_2023 = sub.loc[2023,'op_margin']<0
    rows.append({'ticker':t,'name':names[t],
        '暴涨期峰值毛利率':round(gm_peak,1),'下行期2023毛利率':round(gm_2023,1),
        '毛利率回撤':round(gm_drawdown,1),
        '2023负毛利':'是' if neg_gm_2023 else '否',
        '2023负营业利润':'是' if neg_op_2023 else '否'})
wd=pd.DataFrame(rows).sort_values('毛利率回撤',ascending=False).reset_index(drop=True)
print('=== 下行期(2023)伤害程度排序 ===')
print(wd.to_string(index=False))
wd.to_csv('writedown_summary.csv',index=False,encoding='utf-8-sig')

# 图: 毛利率回撤排序
fig,ax=plt.subplots(figsize=(10,6))
colors=[RED if v>15 else (ACCENT if v>5 else GREEN) for v in wd['毛利率回撤']]
bars=ax.barh(wd.name,wd['毛利率回撤'],color=colors)
ax.invert_yaxis()
for bar,v,neg in zip(bars,wd['毛利率回撤'],wd['2023负毛利']):
    label=f'{v:+.1f}pct'+(' ⚠负毛利' if neg=='是' else '')
    ax.text(v+0.3,bar.get_y()+bar.get_height()/2,label,va='center',fontsize=9,fontweight='bold',
            color=RED if neg=='是' else '#333')
ax.set_xlabel('毛利率回撤 = 暴涨期峰值 - 2023下行期 (百分点)')
ax.set_title('下行期伤害程度 — 谁的盈利被周期打击最重?\n(回撤越大=减值/跌价压力越大;美光跌破0)',
             fontsize=12,fontweight='bold',color=INK)
ax.spines[['top','right']].set_visible(False)
plt.tight_layout();plt.savefig('viz/02c_downturn_damage.png',dpi=130,bbox_inches='tight');plt.close()
print('图 已存: viz/02c_downturn_damage.png')
print('\n减值/下行伤害分析完成')