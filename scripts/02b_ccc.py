"""
02b_ccc.py  —  Day 4 维度2核心:DSO + DPO + CCC 综合分析

DSO = (应收账款 / 营收) × 365      → 客户付款速度
DPO = (应付账款 / 营业成本) × 365   → 对供应商议价能力
CCC = DIO + DSO - DPO              → 营运资金占用天数(越短越好)
输出: ccc_summary.csv + 热力图
"""
import sqlite3, os
import pandas as pd, numpy as np
import matplotlib, matplotlib.pyplot as plt
for f in ['Noto Sans CJK JP','WenQuanYi Zen Hei','Microsoft YaHei','SimHei']:
    try: matplotlib.rcParams['font.sans-serif']=[f]; break
    except: continue
matplotlib.rcParams['axes.unicode_minus']=False
try:
    import seaborn as sns; HAS_SNS=True
except: HAS_SNS=False
os.makedirs('viz',exist_ok=True)
INK='#16314D'; ACCENT='#C45A28'; GREEN='#1D9E75'; PURPLE='#7F77DD'; RED='#C0392B'

conn=sqlite3.connect('db/semi.db')
fin=pd.read_sql('SELECT * FROM annual_financials',conn)
co=pd.read_sql('SELECT * FROM companies',conn)
conn.close()
for c in ['revenue','cogs','inventory','receivables','payables']: fin[c]=fin[c]/1e6
names=dict(zip(co.ticker,co.name))

fin=fin.sort_values(['ticker','year']).reset_index(drop=True)
fin['inv_prev']=fin.groupby('ticker')['inventory'].shift(1)
fin['inv_avg']=np.where(fin.inv_prev.notna(),(fin.inventory+fin.inv_prev)/2,fin.inventory)
fin['DIO']=fin.inv_avg/fin.cogs*365
fin['DSO']=fin.receivables/fin.revenue*365
fin['DPO']=fin.payables/fin.cogs*365
fin['CCC']=fin.DIO+fin.DSO-fin.DPO

# ===== 汇总表 =====
rows=[]
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t]
    ccc_mean=sub.CCC.mean(); ccc_std=sub.CCC.std()
    rows.append({'ticker':t,'name':names[t],
        'DIO_均值':round(sub.DIO.mean(),0),'DSO_均值':round(sub.DSO.mean(),0),
        'DPO_均值':round(sub.DPO.mean(),0),'CCC_均值':round(ccc_mean,0),
        'CCC_波动':round(ccc_std,0),'CCC_2025':round(sub[sub.year==2025].CCC.values[0],0)})
ccc_df=pd.DataFrame(rows).sort_values('CCC_均值').reset_index(drop=True)
print('=== CCC 现金转换周期汇总(越短越好) ===')
print(ccc_df.to_string(index=False))
ccc_df.to_csv('ccc_summary.csv',index=False,encoding='utf-8-sig')

# ===== 图1: CCC 热力图(公司×年份) =====
ccc_pivot=fin.pivot(index='ticker',columns='year',values='CCC').round(0)
# 按2023(下行期)CCC排序,最稳的在上
ccc_pivot=ccc_pivot.loc[ccc_df.sort_values('CCC_均值').ticker]
ccc_pivot.index=[names[t] for t in ccc_pivot.index]
fig,ax=plt.subplots(figsize=(9,7))
if HAS_SNS:
    sns.heatmap(ccc_pivot,annot=True,fmt='.0f',cmap='RdYlGn_r',center=100,
                cbar_kws={'label':'CCC (天)'},linewidths=1,ax=ax)
else:
    im=ax.imshow(ccc_pivot.values,cmap='RdYlGn_r',aspect='auto')
    ax.set_xticks(range(len(ccc_pivot.columns)));ax.set_xticklabels(ccc_pivot.columns)
    ax.set_yticks(range(len(ccc_pivot.index)));ax.set_yticklabels(ccc_pivot.index)
    for i in range(len(ccc_pivot.index)):
        for j in range(len(ccc_pivot.columns)):
            ax.text(j,i,f'{ccc_pivot.values[i,j]:.0f}',ha='center',va='center',fontsize=9)
    plt.colorbar(im,label='CCC (天)')
ax.set_title('现金转换周期 CCC 热力图 — 绿=高效,红=占用资金多\n(按五年均值排序:Broadcom最优,TXN最差)',
             fontsize=12,fontweight='bold',color=INK)
ax.set_xlabel('');ax.set_ylabel('')
plt.tight_layout();plt.savefig('viz/02b_ccc_heatmap.png',dpi=130,bbox_inches='tight');plt.close()
print('图 已存: viz/02b_ccc_heatmap.png')

# ===== 图2: CCC五年趋势(重点公司) =====
fig,ax=plt.subplots(figsize=(11,6.5))
hl={'AVGO':PURPLE,'TXN':RED,'MU':GREEN,'NVDA':ACCENT}
for t in fin.ticker.unique():
    sub=fin[fin.ticker==t].sort_values('year')
    c=hl.get(t,'#d5d9de'); lw=2.8 if t in hl else 1.0
    ax.plot(sub.year,sub.CCC,marker='o',color=c,lw=lw,zorder=5 if t in hl else 1)
    if t in hl:
        ax.text(2025.05,sub[sub.year==2025].CCC.values[0],names[t],color=c,fontweight='bold',va='center',fontsize=10)
ax.axvspan(2022.5,2023.5,alpha=0.08,color=RED)
ax.set_title('现金转换周期 CCC 五年趋势 — 营运资金效率',fontsize=13,fontweight='bold',color=INK)
ax.set_ylabel('CCC (天)');ax.set_xlabel('年份');ax.set_xticks([2021,2022,2023,2024,2025])
ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=0.3)
plt.tight_layout();plt.savefig('viz/02b_ccc_trends.png',dpi=130,bbox_inches='tight');plt.close()
print('图 已存: viz/02b_ccc_trends.png')

print('\nCCC 分析完成')