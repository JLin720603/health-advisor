# 健康养生顾问 App

本机运行的健康知识查询与养生建议应用，汇集疾病预防、食疗药膳、体质调理、节气养生等知识，做您的私人健康管理助手。

## 功能特性

- **疾病百科**：16种常见疾病 + 8种亚健康状态的预防、保护、恢复全指南
- **症状自查**：输入症状，智能匹配相关健康问题
- **食疗药膳**：12种药食同源调理方案，含食材、做法、功效、禁忌
- **食物百科**：15种常见食物的性味归经、功效与食用禁忌
- **体质辨识**：基于国家标准的中医九种体质测评（59道题目）
- **节气养生**：四季养生原则、饮食、起居、运动建议
- **预防保健**：8大主题日常健康管理知识
- **全文搜索**：支持关键词搜索和自动补全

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

API文档：http://127.0.0.1:8765/docs

## 项目结构

```
health-advisor/
├── corpus/                    # 知识语料库（JSON）
│   ├── diseases.json          # 疾病知识
│   ├── subhealth.json         # 亚健康状态
│   ├── dietary_therapy.json   # 食疗药膳
│   ├── foods.json             # 食物百科
│   ├── constitutions.json     # 中医体质
│   ├── seasonal.json          # 节气养生
│   └── prevention.json        # 预防保健
├── src/
│   ├── __init__.py
│   ├── corpus_loader.py       # 语料加载模块
│   ├── search_engine.py       # 知识检索引擎
│   ├── health_advisor.py      # 健康顾问推荐引擎
│   ├── constitution.py        # 体质辨识模块
│   ├── app.py                 # FastAPI主应用
│   └── static/                # 前端静态文件
│       ├── index.html
│       ├── css/style.css
│       └── js/app.js
├── tests/                     # 测试文件
├── docs/                      # 文档
├── generate_corpus.py         # 语料库生成脚本
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── run.sh
└── README.md
```

## 技术栈

- **后端**：Python 3.8+ / FastAPI / Uvicorn
- **前端**：原生 HTML/CSS/JavaScript（无框架依赖）
- **数据**：JSON 语料库（本地存储，无需数据库）
- **部署**：支持本机直接运行 / Docker 容器化

## 免责声明

本应用所有内容仅供健康科普参考，不构成医疗诊断或治疗建议。如有不适请及时就医，紧急情况请拨打120。
