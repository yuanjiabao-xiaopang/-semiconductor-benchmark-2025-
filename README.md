# 半导体龙头穿越周期财务对标 (2021-2025)

> 用 BP 的视角,对全球 10 家半导体龙头的 2021-2025 一个完整周期做财务深度对标——
> 回答:**谁是真正穿越周期的选手,谁只是搭上了 AI 顺风车?**

[![Status](https://img.shields.io/badge/Status-Completed-success)]()
[![Python](https://img.shields.io/badge/Python-3.12-blue)]()
[![Data](https://img.shields.io/badge/Data%20Source-SEC%2010--K-orange)]()
[![BI](https://img.shields.io/badge/BI-Power%20BI-yellow)]()

---

## 📌 一图看懂(One-Pager)

> 完整高清版见 [`report/Bonnie_一页纸概览.pdf`](./report/Bonnie_一页纸概览.pdf)

![一页纸概览](./report/hero.jpg)

---

## 🎯 核心发现

> **营收冠军 NVIDIA 和经营冠军 Broadcom,不是同一家公司。**
> 看一年财报会看错,五年纵向才看得清「谁靠本事穿越,谁靠 AI 风口起飞」。

### Top 3 推荐

| 排名 | 公司 | 象限 | 一句话 |
| --- | --- | --- | --- |
| 🥇 | **Broadcom** | ① 真王者 | DIO 35-63 天行业最低,CCC 45 天断层第一,下行期毛利逆势升 |
| 🥈 | **NVIDIA** | ① 真王者 | 数据中心占比 40%→88%,AI 史诗级物证,但经营韧性不如 AVGO 极致 |
| 🥉 | **Analog Devices** | ② 稳健老将 | 能力轴全行业第一(82.6),纯靠纪律穿越,不依赖 AI 风口 |

### 5 大核心数据发现

- **40% → 88%** — NVIDIA 数据中心占比演进,AI 重塑一家公司的铁证
- **45 天** — Broadcom CCC 均值,断层行业第一且波动最小
- **−9.1%** — Micron 2023 毛利率,下行期唯一跌破 0
- **238 天** — TI 库存周转峰值,「逆周期战略性建库存」,赌注未兑现
- **$5.3B** — NVDA + AMD 出口管制减值合计,地缘政治穿透财务报表

---

## 📁 项目结构

```
semiconductor-benchmark-2025/
├── README.md                  ← 当前文件
├── requirements.txt           ← Python 依赖
│
├── report/                    ← 📊 最终交付物(主要看这里)
│   ├── Bonnie_一页纸概览.pdf       简历附页 · BOSS 直聘门面
│   ├── Bonnie_作品集_完整版.pdf    8 页精华作品集
│   ├── 半导体经营对标报告.docx     14 页 Word 投资报告
│   └── hero.jpg                    一页纸头图(README 用)
│
├── powerbi/                   ← 📈 Power BI 看板
│   ├── 看板搭建指引.md
│   ├── data/                       3 张 BI 数据表(中文表头)
│   └── screenshots/                看板截图(可选)
│
├── data/                      ← 📂 分析数据
│   ├── semi_financials_complete.csv    主财务数据 50 行
│   ├── business_segments.csv           业务分部 80 行
│   └── inventory_writedown_real.csv    存货减值补充数据
│
├── scripts/                   ← 🐍 Python 分析脚本
│   ├── fetch_semi.py                yfinance 自动采集
│   ├── build_db.py                  SQLite 数据库构建
│   ├── 01_revenue.py                Day3 营收结构
│   ├── 03_profitability.py          Day3 盈利质量
│   ├── 02a_inventory.py             Day4 DIO 分析
│   ├── 02b_ccc.py                   Day4 CCC 综合
│   ├── 02c_writedown.py             Day4 减值追踪
│   ├── 04_cycle.py                  Day5 周期管理
│   └── 06_score.py                  Day5 评分+四象限
│
└── docs/                      ← 📝 项目文档
    ├── project_brief.md             项目命题
    ├── scoring_model_v2.md          评分模型设计(含 v1→v3 迭代)
    ├── eda_notes.md                 探索性分析笔记
    ├── day4_findings.md             ⭐ 库存周转核心发现
    ├── top3.md                      Top 3 推荐+投资逻辑
    └── elevator_pitch.md            面试电梯讲稿三版
```

---

## 🔬 方法论:两轴四象限定位法

### 关键决策:为什么不用加权总分

不把指标加权求和成一个总分——**一旦加总,「能力」和「运气」就被搅在一起**。踩中 AI 的公司总分自然最高,从而被误判为「穿越选手」,而这恰恰是项目想反驳的结论。

### 解法:拆成两个独立的轴

**能力轴 α(经营硬功夫)**
| 维度 | 权重 |
| --- | --- |
| 暴涨期备货克制 (DIO 变化) | 30% |
| 下行期减值控制 (毛利率回撤) | 30% |
| CCC 现金转换周期稳定性 | 25% |
| 毛利率韧性 | 15% |

**风口轴 β(AI 受益度)**
| 维度 | 权重 |
| --- | --- |
| AI / 数据中心营收占比提升 | 50% |
| 营收复合增速 CAGR | 50% |

横轴 = 本事,纵轴 = 运气。**四象限定位后,谁靠经营能力穿越、谁靠风口起飞、谁两者兼备,一目了然。**

### ⭐ 自创衍生指标:研发杠杆

```
研发杠杆 = 营收增长率 / 研发增长率
```

衡量研发投入的 ROI。NVIDIA 高达 2.98(每 1% 研发撬动近 3% 营收),TI 为 -0.11(研发涨、营收反跌)。比单看「研发费用率」更能区分「真投入」与「真有效」。

---

## 🛡️ 数据可信度 · 三重核验

| 核验机制 | 具体做法 |
| --- | --- |
| **① 一手来源** | 全部来自 SEC EDGAR 10-K 年报,非聚合站二手数据 |
| **② 财年对齐** | NVIDIA、美光等财年错位公司逐家映射 + 多货币换汇 |
| **③ 诚实标注** | 未披露科目用代理指标 + 注释,**不编造数字** |

**数据采集路径**:
- 主数据(2022-2025):`scripts/fetch_semi.py` 用 yfinance 批量采集
- 2021 数据:手工从 stockanalysis 抄录 + 逐家 SEC 10-K 交叉核对
- 业务分部数据:手工从各家年报 / 10-K 抄录(NVIDIA Market Platform、Qualcomm QCT/QTL、TI Analog/Embedded、Infineon 官方 PDF)

---

## 🛠️ 技术栈

| 工具 | 在本项目的应用 |
| --- | --- |
| **Python · pandas** | yfinance 采集 + 数据清洗 + 财务指标计算 + 五维建模 |
| **SQL · SQLite** | 三表关联建库,跨年跨公司查询 |
| **Power BI** | 5 页交互看板,含 CCC 热力图、四象限定位 |
| **matplotlib · seaborn** | 14 张可视化图表,出版级排版 |
| **Excel** | 2021 数据手工补录 + SEC 交叉核对 |

---

## ⚡ 快速复现

```bash
# 1. 克隆仓库
git clone https://github.com/<your-username>/semiconductor-benchmark-2025.git
cd semiconductor-benchmark-2025

# 2. 安装依赖
pip install -r requirements.txt

# 3. (可选)重新采集数据
cd scripts
python fetch_semi.py

# 4. 构建数据库
python build_db.py

# 5. 跑所有分析
python 01_revenue.py
python 03_profitability.py
python 02a_inventory.py
python 02b_ccc.py
python 02c_writedown.py
python 04_cycle.py
python 06_score.py
```

---

## 🌐 项目可复用性

本项目的「两轴四象限 + 五维评分」框架,**不限于半导体**。适用于所有重资产、强周期、长链条的行业:

- **智能硬件 / 消费电子** — 同样面临库存周期、AI 转型、营运资金管理问题
- **新能源车 / 动力电池** — 产能扩张与库存平衡是核心命题
- **光伏 / 风电** — 周期烈度甚至超过半导体,「死于库存」案例同样多
- **晶圆代工设备 / 工业自动化** — 终端需求高度周期化

---

## 📚 反思与局限

- 评分权重存在主观成分,已通过「因果交叉验证」对冲;后续可做权重敏感性测试。
- 部分公司未单独披露存货减值,以毛利率回撤作为代理指标,并诚实标注。
- 受免费数据源限制,2021 年部分数据通过手工补录并交叉核对 SEC 10-K。

---

## 🔭 持续追踪(2026 更新)

项目完成后我仍在跟踪这些公司。**2026 年 Micron 股价飙至 $971(年内 +200%、市值破万亿),恰恰验证了项目结论** —— 它依然是「风口型起飞」:2023 年毛利率 -9.1%(全行业最惨)、2026 年 74.9%(全行业最猛),三年摆动 84 个百分点,这不是经营能力,是周期烈度。**跌得最深的,也涨得最猛;稳,才是穿越周期。** 详见 [`docs/2026_update_micron_tracking.md`](./docs/2026_update_micron_tracking.md)。

> 一个好的分析框架,应该能解释后续发生的事,而不是被它推翻。

---

## 👤 作者

**Bonnie** · 7 年财经业务伙伴(BP) · 跨界硬科技

- 招商信诺人寿(中美合资) · 电销 BP
- 华为慧通 · 智选车渠道财经
- 方向:财务 BP / FP&A / 经营分析
- 专长:业财融合 · 库存周转建模 · 周期管理评估

---

## 📜 License

本项目仅供个人作品集展示使用。所有财务数据来源于 SEC EDGAR 等公开渠道。

---

<p align="center">
  <i>「营收冠军和经营冠军不是同一个人——这正是 BP 视角能为投资判断提供的差异化价值。」</i>
</p>
