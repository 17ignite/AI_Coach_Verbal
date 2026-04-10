# AI考公教练 - 言语理解专项版

> **完全本地化运行的智能公考AI私教，零数据上传，隐私绝对安全**

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-red.svg?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![SQLite](https://img.shields.io/badge/SQLite-3.40+-orange.svg?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-0.4+-green.svg)](https://docs.trychroma.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![平台](https://img.shields.io/badge/平台-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)]()

</div>

---

## 🎯 项目简介

**AI考公教练**是一款专为公务员考试**言语理解与表达**板块设计的智能备考系统。基于本地大语言模型和检索增强生成（RAG）技术，提供个性化辅导，所有数据完全本地运行，零云端上传。

### 为什么选择这个项目

✅ **极致隐私保护**：所有模型和数据100%本地运行，零数据外传  
✅ **混合检索架构**：向量语义搜索 + 字符重叠降级，双重保障  
✅ **苏格拉底式教学**：AI不直接给答案，而是引导你自主思考  
✅ **自适应学习**：基于艾宾浩斯遗忘曲线的间隔重复复习  
✅ **双引擎CMS**：SQLite（结构化）与ChromaDB（语义）实时同步

---

## ✨ 核心功能

### 💬 智能对话练习
- **自然语言搜题**：输入"帮我找一道关于成语的题" → 瞬间检索相关真题
- **实时答题反馈**：个性化错因诊断 + 题干关键线索高亮
- **上下文感知对话**：AI记忆你的学习历史，动态调整教学风格
- **同构题推荐**：答错后即时推送3-5道同类考点题目，举一反三

### 📝 智能组卷（对标粉笔APP）
| 模式 | 说明 | 适用场景 |
|------|------|----------|
| **单题型专项** | 针对薄弱题型强化训练（如只练"成语辨析"） | 精准突破短板 |
| **大综合模拟** | 按真实考试比例（40/40/20%）自动生成混合卷 | 全真模拟考试 |
| **错题特训** | 基于艾宾浩斯遗忘曲线，推送待复习错题 | 科学记忆巩固 |

**可配置参数：**
- 📊 题目数量：5-40题自由调节
- 🎯 难度偏好：简单 / 中等 / 困难 / 随机 / 只出错题
- 📅 年份范围：近1/3/5年或全部年份

**练习报告包含：**
- 正确率与平均每题用时
- 各题型（L2/L3分类）表现拆解
- AI生成的下一步学习建议

### 📊 多维度学情分析
- **能力雷达图**：可视化三大题型的掌握程度
- **热力图分析**：9个细分考点（L3级别）的准确率矩阵
- **进步追踪**：30天正确率趋势曲线，每日粒度
- **复杂度指标**：阅读负担指数（字数 + 逻辑连接词密度）

### 🔄 智能错题本
- **自动收录**：答错题目自动加入复习队列
- **间隔重复**：按1天→3天→7天→15天→30天间隔推送复习
- **掌握度追踪**：记录每题错误次数和熟练等级
- **一键标记**：复习后可标记为"已掌握"，移出复习队列

### 📤 PDF批量导入与解析
- **智能分类**：自动识别题目卷和答案卷
- **板块提取**：从完整试卷中隔离"言语理解与表达"板块
- **正则切割**：多模式题号分割（支持`1.`、`1、`、`(1)`格式）
- **答案匹配**：基于模式识别自动配对题目与正确答案
- **自动分类**：基于规则的分类体系映射到L2/L3层级

---

---

## 🏗️ 系统架构

### 高层数据流转

```
用户输入 (Streamlit UI)
    ↓
意图路由器 (ai_engine.py)
    ├─→ 找题请求 → RAG引擎 (rag_engine.py) → ChromaDB向量检索
    ├─→ 答题反馈 → LLM提示词工程 → LM Studio API
    ├─→ 练习辅助 → 上下文感知对话补全
    └─→ 通用闲聊 → 动态系统提示词 → LLM响应
    ↓
数据库操作 (db_manager.py)
    ├─→ 记录用户行为到SQLite
    ├─→ 基于艾宾浩斯算法更新错题本
    └─→ 同步新题目到ChromaDB向量库
```

### 技术栈详解

| 层级 | 技术选型 | 用途 |
|------|---------|------|
| **前端界面** | Streamlit | 快速UI原型开发，响应式状态管理 |
| **后端逻辑** | Python 3.11+ | 核心业务逻辑、意图路由、数据处理 |
| **LLM推理** | LM Studio + DeepSeek-R1-7B/14B | 通过OpenAI兼容API提供本地LLM服务 |
| **向量数据库** | ChromaDB | 基于Sentence Transformers嵌入的语义搜索 |
| **关系数据库** | SQLite 3.40+ | 题目、用户行为、分析数据的结构化存储 |
| **PDF处理** | pdfplumber | 文本提取与布局感知解析 |
| **文本嵌入** | all-MiniLM-L6-v2 | 轻量级多语言句子嵌入模型 |

### 核心模块职责

```
AI_Coach_Verbal/
├── app.py                  # Streamlit编排器：7个页面，会话状态管理
├── ai_engine.py            # 意图路由器 + LLM提示词工程（383行）
├── rag_engine.py           # 混合检索：向量搜索 + 字符重叠降级
├── pdf_parser.py           # PDF摄入管道：提取→分割→分类→匹配
├── db_manager.py           # SQLite ORM层：CRUD、分析查询、艾宾浩斯逻辑
├── seed_data.py            # 数据库种子脚本：19道覆盖所有分类的样题
├── verbal_ratio.json       # 可配置的考试类型比例（国考/省考分布）
└── text2vec-base-chinese/ # 本地中文语义向量模型
└── database/
    ├── gongkao.db          # SQLite数据库（题目、用户行为、错题本）
    └── chroma_db/          # ChromaDB持久化向量存储
```

---

## 🚀 快速开始

### 前置要求

- **Python**: 3.11或更高版本（[下载地址](https://www.python.org/downloads/)）
- **内存**: 最低8GB（流畅运行LLM建议16GB+）
- **存储**: 约10GB可用空间（模型 + 数据库）
- **操作系统**: Windows 10/11、Linux (Ubuntu 20.04+)、macOS 12+
- **显卡**（可选但推荐）: NVIDIA GPU，6GB+显存用于CUDA加速

### 安装步骤

#### 步骤1：克隆仓库

```bash
git clone https://github.com/your-username/AI_Coach_Verbal.git
cd AI_Coach_Verbal
```

#### 步骤2：创建虚拟环境（推荐）

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

#### 步骤3：安装依赖

```bash
pip install streamlit pandas plotly chromadb sentence-transformers pdfplumber sqlalchemy regex
```

> **注意**：如需GPU加速的LLM推理，请手动安装适合你系统的`llama-cpp-python` wheel文件。详见[故障排除](#故障排除)章节。

下载CUDA 12.1 显卡加速的PyTorch，原因：当你在 `rag_engine.py` 里调用 `SentenceTransformer` 来把中文题目转换成向量时，这个底层转换库**严重依赖 PyTorch**。

- **如果不装这个带 `cu121`（CUDA加速）的包**：Python 会默认用你的 CPU 去慢吞吞地算向量。当你上传几十个 PDF，要把几千道题存入 ChromaDB 时，CPU 可能会算上大半个小时，甚至卡住。
- **装了这个 `cu121` 的包之后**：系统会调用你的 RTX 4060 Ti 显卡。把一道几百字的题目变成向量，显卡只需要 **0.00几秒**。你点击“同步题库”时，瞬间就能跑完！



打开终端，确保你的虚拟环境（`venv`）是激活状态，然后找到这个文件所在的路径，直接执行：

```
pip install torch-2.5.1+cu121-cp311-cp311-win_amd64.whl
```

(如果文件跟 `app.py` 在同一个文件夹，直接输入上面的命令就行；如果不在，记得加上绝对路径，比如 `pip install D:\Downloads\torch...whl`)

#### 步骤4：下载模型

你需要两个模型文件：

1. **LLM模型**（根据硬件选择一个）：
   - **DeepSeek-R1-Distill-Qwen-7B-Q8_0.gguf** (~7GB) - 性能平衡
   - **DeepSeek-R1-Distill-Qwen-14B-Q4_K_M.gguf** (~8GB) - 质量更高，速度较慢
   
   从[Hugging Face](https://huggingface.co/models?search=deepseek-r1)下载并放入`models/`目录。

2. **嵌入模型**：
   ```bash
   # 嵌入模型会在首次运行时自动下载
   # 手动下载：https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2
   ```
   将`all-MiniLM-L6-v2`文件夹放入`models/`。

#### 步骤5：配置LM Studio

本项目使用**LM Studio**作为本地LLM服务器，简化配置流程：

1. **下载LM Studio**：[https://lmstudio.ai/](https://lmstudio.ai/)
2. **加载模型**：
   - 打开LM Studio
   - 点击左侧"Local Server"标签
   - 点击"Select Model" → 选择你下载的`.gguf`文件
   - 调整设置：
     - **Context Length**: 2048
     - **GPU Offload**: Max（如果有NVIDIA显卡）
3. **启动服务器**：
   - 点击"Start Server"按钮
   - 确认运行在`http://127.0.0.1:1234`
4. **测试连接**：
   ```bash
   curl http://127.0.0.1:1234/v1/chat/completions -H "Content-Type: application/json" -d '{"model":"local-model","messages":[{"role":"user","content":"Hello"}]}'
   ```

> **替代方案**：如果不想使用LM Studio，可以修改`ai_engine.py`直接使用`llama-cpp-python`（见[高级配置](#高级配置)）。

#### 步骤6：初始化数据库

```bash
python seed_data.py
```

这将填充19道样题，覆盖所有L2/L3分类。

#### 步骤7：安装中文处理器text2vec-base-chinese

##### 方法1：浏览器手动下载（最直观）

如果你不想写代码，可以直接去国内镜像网站挨个把文件点下来。

1. 在浏览器打开国内镜像直达链接： 👉 [https://hf-mirror.com/shibing624/text2vec-base-chinese/tree/main](https://www.google.com/search?q=https://hf-mirror.com/shibing624/text2vec-base-chinese/tree/main)
2. 在你的项目目录里手动新建一个文件夹，命名为 `text2vec-base-chinese`。
3. 网页上有很多文件，你**只需要下载以下几个核心文件**，放进刚才新建的文件夹里即可：
   - `config.json`
   - `pytorch_model.bin` (这是最大的核心权重文件，大概 300MB 多)
   - `tokenizer.json`
   - `tokenizer_config.json`
   - `vocab.txt`
   - `modules.json`
   - `sentence_bert_config.json`
   - `special_tokens_map.json`

------

##### 方法2：使用 Git 命令行下载（适合极客）

如果你的电脑里安装了 `Git` 和 `Git LFS`（专门用来下大文件的插件），你可以在终端里用这行命令直接克隆整个仓库：

Bash

```
# 设置环境变量指向国内镜像
set HF_ENDPOINT=https://hf-mirror.com

# 下载整个模型仓库
git clone https://hf-mirror.com/shibing624/text2vec-base-chinese
```

##### 💡 检查下载是否成功的标准：

不管你用哪种方法，下载完之后，打开你项目里的 `text2vec-base-chinese` 文件夹，只要里面有 **`pytorch_model.bin`**（或 `model.safetensors`）以及 **`vocab.txt`**、**`config.json`** 等文件，总大小在 **380MB 左右**，就说明下载完美成功了！

#### 步骤8：启动应用

```bash
streamlit run app.py
```

应用会自动在浏览器中打开`http://localhost:8501`。

---

---

## 📖 使用指南

### 模式一：对话练习

1. 从侧边栏选择**"💬 对话练习"**
2. 尝试以下指令：
   - **搜题**："帮我找一道主旨概括题"
   - **关键词搜索**："搜一下关于浮光掠影的题"
   - **直接作答**：当系统显示题目后，回复`A`、`B`、`C`或`D`
3. 查看AI反馈：
   - 错因诊断（为何选错）
   - 题干线索词高亮
   - 苏格拉底式追问标签

### 模式二：智能组卷

1. 导航到**"📝 智能组卷"**
2. 选择组卷模式：
   - **单题型专项**：选择具体L2分类（逻辑填空/片段阅读/语句表达）
   - **大综合模拟**：系统自动按40/40/20比例生成混合卷
   - **错题特训**：从个性化复习队列拉取题目
3. 配置参数：
   - 题目数量滑块（5-40题）
   - 难度偏好
   - 年份范围筛选
4. 点击**"🚀 开始组卷"**生成试卷
5. 逐题作答，使用上一题/下一题按钮导航
6. 完成所有题目后点击查看详细表现报告

**报告包含：**
- 总体正确率和平均响应时间
- 各题型（L2/L3粒度）表现拆解
- AI驱动的学习建议

### 模式三：学情分析

1. 打开**"📊 学情分析"**
2. 探索三个可视化面板：
   - **L2雷达图**：三大题型的整体掌握情况
   - **L3热力图**：9个细分考点的准确率矩阵
   - **趋势曲线**：30天学习进步轨迹，每日粒度

### 模式四：错题复习

1. 进入**"🔄 错题复习"**
2. 系统自动显示今日需复习的错题（基于艾宾浩斯计划）
3. 每道题显示：
   - 错误次数和上次犯错时间戳
   - 正确答案和详细解析
4. 复习后点击**"标记为已掌握"**
5. 系统自动计算下次复习日期

### 模式五：PDF批量上传

1. 选择**"📤 PDF批量上传"**
2. 上传PDF文件（支持多选）：
   - 题目卷（任意文件名）
   - 答案卷（文件名应包含"答案"或"解析"）
3. 配置元数据：
   - 考试年份（如2024）
   - 考试类型（国考/省考/事业单位）
   - 默认L2分类
4. 点击**"🚀 开始智能解析并入库"**
5. 监控进度条并查看导入统计
6. 系统自动同步到向量数据库

---

---

## 📂 目录结构

```
AI_Coach_Verbal/
│
├── app.py                      # Streamlit主应用（850行）
│   ├── 页面1: 对话聊天界面
│   ├── 页面2: 历年真题库浏览
│   ├── 页面3: PDF批量上传与解析
│   ├── 页面4: 智能组卷练习
│   ├── 页面5: 学情分析看板
│   ├── 页面6: 错题复习
│   └── 页面7: 题库管理（CRUD）
│
├── ai_engine.py                # AI对话管理器与意图路由器（383行）
│   ├── AIDialogueManager类
│   ├── 意图分类（question_search / answer_feedback / general_chat）
│   ├── 基于LLM提示词的苏格拉底反馈生成
│   └── LMStudioClient封装（本地LLM API）
│
├── rag_engine.py               # 检索增强生成引擎（92行）
│   ├── 向量同步（SQLite → ChromaDB）
│   ├── 混合搜索：语义向量 + 字符重叠降级
│   └── 同构题检索（相同L3分类）
│
├── pdf_parser.py               # PDF摄入管道（567行）
│   ├── PDFIntelligentParser类
│   ├── 文件分类（题目卷 vs 答案卷）
│   ├── 板块提取（隔离言语理解板块）
│   ├── 基于正则的题目分割（多模式）
│   ├── 自动L2/L3分类（基于规则）
│   └── 答案键匹配（模式识别）
│
├── db_manager.py               # 数据库抽象层（479行）
│   ├── Schema初始化（5张表）
│   ├── 用户行为日志与分析查询
│   ├── 艾宾浩斯遗忘曲线实现
│   ├── 错题本管理
│   └── 练习报告生成
│
├── seed_data.py                # 数据库种子脚本
│   └── 19道覆盖所有L2/L3分类的样题
│
├── verbal_ratio.json           # 可配置的考试类型比例
│   ├── 国考比例
│   ├── 省考比例
│   └── 默认回退比例
│
├── question_type_taxonomy.json # 完整的L2/L3分类体系参考
│
├── database/
│   ├── gongkao.db              # SQLite数据库文件
│   │   ├── verbal_questions（主题库）
│   │   ├── user_actions（学习日志）
│   │   ├── wrong_questions（间隔重复队列）
│   │   ├── pdf_parse_logs（导入历史）
│   │   └── chat_sessions（对话历史）
│   └── chroma_db/              # ChromaDB向量存储
│       └── chroma.sqlite3
│
└── text2vec-base-chinese/ # 本地中文语义向量模型
├── models/
│   ├── DeepSeek-R1-Distill-Qwen-7B-Q8_0.gguf  # LLM模型（需单独下载）
│   └── all-MiniLM-L6-v2/                       # 嵌入模型（自动下载）
│
├── requirements.txt            # Python依赖
├── README.md                   # 英文文档
├── README_CN.md                # 中文文档（本文件）
└── assets/                     # 截图和演示媒体（创建此文件夹）
    └── demo.gif                # [替换为你的实际演示]
```

---

---

## ⚙️ 配置说明

### 自定义题型比例

编辑`verbal_ratio.json`以匹配不同的考试模式：

```json
{
  "国考_言语理解比例": {
    "逻辑填空": 0.40,
    "片段阅读": 0.40,
    "语句表达": 0.20
  },
  "省考_言语理解比例": {
    "逻辑填空": 0.35,
    "片段阅读": 0.45,
    "语句表达": 0.20
  },
  "默认比例": {
    "逻辑填空": 0.40,
    "片段阅读": 0.40,
    "语句表达": 0.20
  }
}
```

### 切换LLM模型

如果想使用不同的模型：

1. 下载你喜欢的`.gguf`模型到`models/`
2. 在LM Studio中加载它
3. 无需修改代码！`LMStudioClient`会自动使用LM Studio中激活的任何模型。

### 高级配置：直接集成llama-cpp-python

对于不想使用LM Studio的用户，修改`ai_engine.py`：

```python
from llama_cpp import Llama

class LocalLLMClient:
    def __init__(self):
        self.llm = Llama(
            model_path="models/DeepSeek-R1-Distill-Qwen-7B-Q8_0.gguf",
            n_ctx=2048,
            n_gpu_layers=-1  # 如有GPU则使用，无限使用gpu就是-1，只用GPU开展n层，就填n，占用显存不同
        )
    
    def create_chat_completion(self, messages, max_tokens=2048, temperature=0.7):
        return self.llm.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature
        )
```

---

---

## 🔍 故障排除

### 问题1："ModuleNotFoundError: No module named 'pdfplumber'"

**解决方案：**
```bash
#虚拟环境下
pip install pdfplumber
```

### 问题2：LM Studio连接失败

**症状：** 错误消息"连接 LM Studio 失败"

**解决方案：**
1. 验证LM Studio服务器正在运行（检查绿色"Server Running"指示器）
2. 确认端口为1234（默认）
3. 手动测试：`curl http://127.0.0.1:1234/v1/chat/completions`
4. 检查防火墙设置未阻止localhost连接

### 问题3：LLM响应缓慢（>10秒）

**优化方案：**
- 使用7B模型而非14B以获得更快的推理速度
- 在LM Studio中启用GPU卸载（设置 → GPU Offload → Max）
- 减少`ai_engine.py`中的`max_tokens`（当前为2048）
- 关闭其他内存密集型应用

### 问题4：CUDA/cuDNN错误（Windows）

**常见错误：** `WinError 0xc000001d` 或 "Illegal instruction"

**根本原因：** CUDA架构与GPU计算能力不匹配。

**解决方案：**
1. 确定GPU的计算能力：[NVIDIA CUDA GPUs](https://developer.nvidia.com/cuda-gpus)
2. 下载正确的`llama-cpp-python` wheel：
   ```bash
   # 例如RTX 4060 Ti（计算能力8.9）
   pip install llama_cpp_python-0.2.90+cu121-cp311-cp311-win_amd64.whl
   ```
3. Wheel文件可在以下位置获取：[llama-cpp-python releases](https://github.com/abetlen/llama-cpp-python/releases)

### 问题5：向量搜索无结果

**调试步骤：**
1. 验证ChromaDB同步：检查`database/chroma_db`文件夹存在且有文件
2. 强制重新同步：
   ```python
   from rag_engine import sync_db_to_vector
   sync_db_to_vector()
   ```
3. 检查SQLite中是否存在题目：
   ```python
   import sqlite3
   conn = sqlite3.connect("database/gongkao.db")
   c = conn.cursor()
   c.execute("SELECT COUNT(*) FROM verbal_questions")
   print(c.fetchone())  # 应该 > 0
   ```

---

---

## 🛣️ 开发路线图

### ✅ 已完成 (V3.1)
- [x] 言语理解板块完整实现
- [x] 19道样题覆盖所有L2/L3分类
- [x] 智能组卷功能（单题型/大综合/错题特训）
- [x] 艾宾浩斯遗忘曲线集成
- [x] 多维度学情分析看板（L2雷达图 + L3热力图）
- [x] 苏格拉底式AI辅导与陷阱分析
- [x] 同构题RAG召回
- [x] PDF批量导入与智能解析
- [x] 中英文双语文档

### 🚧 进行中
- [ ] OCR多模态输入（拍照/截图判题）
- [ ] 多用户账户系统
- [ ] 云端同步以实现跨设备学习连续性
- [ ] 性能优化（目标：<2秒响应时间）

### 📅 计划中 (V4.0+)
- [ ] 判断推理板块（图形推理/定义判断/类比推理）
- [ ] 资料分析板块（图表分析/数据计算）
- [ ] 数量关系板块（数学运算/数字推理）
- [ ] 常识判断板块
- [ ] 政治理论板块
- [ ] 移动应用（Flutter/React Native）
- [ ] 游戏化元素（连续打卡、成就、排行榜）

---

---

## 🤝 贡献指南

欢迎贡献！以下是参与方式：

1. **Fork** 本仓库
2. **创建** 特性分支 (`git checkout -b feature/AmazingFeature`)
3. **提交** 更改 (`git commit -m 'Add some AmazingFeature'`)
4. **推送** 到分支 (`git push origin feature/AmazingFeature`)
5. **开启** Pull Request

### 开发规范

- 遵循PEP 8风格指南
- 为所有公共函数添加docstring
- 为新功能编写单元测试（目标：80%覆盖率）
- 添加功能时更新文档
- 提交PR前在Windows和Linux上测试

### 需要帮助的领域

- 🎨 UI/UX改进（Streamlit自定义组件）
- 🧪 单元测试套件扩展
- 🌐 翻译成其他语言
- 📱 移动应用开发
- 🔧 性能分析与优化

---

---

## 📄 许可证

本项目采用MIT许可证 - 详见[LICENSE](LICENSE)文件。

**免责声明**：考试题目仅用于教育目的。原始考试题目的版权归其各自的考试机构所有。

---

---

## 🙏 致谢

特别感谢以下优秀的开源项目：

- **[Streamlit](https://streamlit.io/)**：构建数据应用的最快方式
- **[ChromaDB](https://www.trychroma.com/)**：AI原生开源向量数据库
- **[LM Studio](https://lmstudio.ai/)**：发现、下载和运行本地LLM
- **[DeepSeek](https://github.com/deepseek-ai)**：强大的开源语言模型
- **[Sentence Transformers](https://www.sbert.net/)**：最先进的句子嵌入模型
- **[pdfplumber](https://github.com/jsvine/pdfplumber)**：PDF文本提取库

---

## 📧 联系与支持

- **项目地址**: [https://github.com/your-username/AI_Coach_Verbal](https://github.com/your-username/AI_Coach_Verbal)
- **问题追踪**: [报告Bug或请求功能](https://github.com/your-username/AI_Coach_Verbal/issues)
- **邮箱**: your-email@example.com

---

<div align="center">

**⭐ 如果这个项目对你的备考有帮助，请给个Star！**

**📢 分享给正在备考的朋友们！**

用 ❤️ 为 aspiring civil servants 打造

</div>
