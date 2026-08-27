# 健康养生顾问 App

本机运行的健康知识查询与养生建议应用，汇集疾病预防、食疗药膳、体质调理、节气养生等知识，做您的私人健康管理助手。**当前版本 v2.6.0**。

## 功能特性

- **4 主页面布局**：健康小贴士（疾病百科/食疗药膳/食物百科/节气养生/中医理论/养生茶饮）、今日食谱、认识自己（症状自查/体质辨识）、优选食材（健康商城）
- **今日食谱**：基于用户 Profile（年龄/性别/长期居住地区/体质）+ 当前时令，一日三餐按 早/午/晚 规范推荐（早餐粥品主食、午餐炖汤菜式、晚餐饭菜），一周不重样；含"今日养生茶"（每天一款）
- **节气+阴历日历**：主页顶部实时显示 24 节气 × 三候、农历月相、时令变化与饮食调整
- **地区×时令食谱库**：1600 道（8 地区 × 4 时令，每组合 50 道），以当地特色农产品与药食同源食材为原料，含对症/注意事项/时令/食材/完整做法
- **养生健康茶饮库**：1136 款（8 地区 × 4 时令，24 症状 × 8 体质全覆盖），每天一款、周内不重样，含完整制作方法
- **老年病关联（v2.6）**：全部食疗/茶饮/食材/健康建议自动标注对 15 类常见老年病（高血压/糖尿病/冠心病/慢阻肺/骨质疏松/失眠等）的辅助调理价值
- **健康商城双维分类（v2.6）**：主分类=老年病/中医辩证，辅分类=材料类型；支持排列方式切换与单品/套装开关；单品+食谱套装双销售模式（如大枣可单独购买，也可购买"黄芪枸杞乌鸡汤"红枣/枸杞/黄芪套装汤包）
- **微信一键注册登录**：模拟微信扫码，注册即采集头像/昵称/手机号/生日/性别/居住地/体质问答构建个人 Profile
- **二维码分享与分销积分**：所有页面与商品可生成二维码分享，新用户经邀请注册即与分享者建立永久上下级关系，下级购买上级得 5% 积分
- **订单物流**：用户可查订单状态/运单号；商城管理员后台更新订单执行信息并与用户互动；消息页面推送优惠与订单动态
- **管理员后台**：内容增删改查、商品/套装管理、订单物流管理、用户管理、积分流水、消息广播

## 快速开始

### 方式一：脚本启动（推荐）

```bash
chmod +x run.sh
./run.sh
```

### 方式二：手动启动

```bash
pip install -r requirements.txt
python generate_corpus.py
python -m uvicorn src.app:app --host 127.0.0.1 --port 8765
```

### 方式三：Docker启动

```bash
docker-compose up -d
```

启动后访问：http://127.0.0.1:8765

## 项目结构

```
health-advisor/
├── corpus/                    # 知识语料库（JSON，12 类共 2900+ 条）
│   ├── diseases.json          # 疾病知识
│   ├── subhealth.json         # 亚健康状态
│   ├── dietary_therapy.json   # 食疗药膳
│   ├── foods.json             # 食物百科
│   ├── constitutions.json     # 中医体质
│   ├── seasonal.json          # 节气养生
│   ├── prevention.json        # 预防保健
│   ├── solar_terms.json       # 24节气×三候
│   ├── lunar_calendar.json    # 农历月相
│   ├── tcm_theory.json        # 中医养生理论（治未病/五运六气）
│   ├── regional_recipes.json  # 地区×时令食谱库 1600 道
│   └── health_teas.json       # 养生健康茶饮库 1136 款
├── src/
│   ├── __init__.py
│   ├── corpus_loader.py       # 语料加载模块
│   ├── search_engine.py       # 知识检索引擎
│   ├── health_advisor.py      # 健康顾问推荐引擎
│   ├── constitution.py        # 体质辨识模块
│   ├── recommender.py         # 地区×体质动态推荐
│   ├── meal_planner.py        # 三餐/周菜单规划（地区×时令×体质）
│   ├── geriatric.py           # 老年病关联层（v2.6）
│   ├── ecommerce.py           # 电商：商品/购物车/订单/积分分销
│   ├── auth.py                # 微信模拟登录/二维码/邀请关系
│   ├── admin.py               # 管理后台 CRUD
│   ├── app.py                 # FastAPI主应用
│   └── static/                # 前端静态文件
│       ├── index.html
│       ├── css/style.css
│       └── js/app.js
├── tests/                     # 测试文件（222 项）
├── docs/                      # 文档（用户手册 user_manual_v3.md）
├── generate_corpus.py         # 语料库生成脚本
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── run.sh
└── README.md
```

## 技术栈

- **后端**：Python 3.8+ / FastAPI / Uvicorn / SQLite（SQLAlchemy）
- **前端**：原生 HTML/CSS/JavaScript（无框架依赖）
- **数据**：JSON 语料库 + SQLite（用户/订单/积分/商品）
- **部署**：支持本机直接运行 / Docker 容器化

## 测试

```bash
python -m pytest tests/ -q    # 222 项测试
```

## 免责声明

本应用所有内容仅供健康科普参考，不构成医疗诊断或治疗建议。如有不适请及时就医，紧急情况请拨打120。
