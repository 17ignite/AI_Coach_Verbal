import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
from db_manager import (
    init_db, log_user_action, get_user_stats, get_detailed_stats, 
    generate_practice_report, add_to_wrong_book, get_due_review_questions, 
    get_questions_by_criteria, get_user_stats_summary, get_recent_activity,
    log_pdf_parse
)
from rag_engine import fuzzy_search_question, get_isomorphic_questions
from ai_engine import generate_socratic_feedback, AIDialogueManager
import json
import time
import json
import os

# 读取题型分类配置
TAXONOMY_PATH = os.path.join(os.path.dirname(__file__), "question_type_taxonomy.json")
with open(TAXONOMY_PATH, "r", encoding="utf-8") as f:
    VERBAL_TAXONOMY = json.load(f)

# 提取大类列表：['逻辑填空', '片段阅读', '语句表达', '篇章阅读']
CAT_L2_OPTIONS = list(VERBAL_TAXONOMY.keys())

init_db()
st.set_page_config(page_title="AI考公教练 - 言语特训", layout="wide")

# --- 模拟数据库加载 (测试用) ---
def mock_load_data():
    conn = sqlite3.connect("database/gongkao.db")
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM verbal_questions")
    if c.fetchone()[0] == 0:
        from seed_data import seed_database
        seed_database()
    conn.close()

mock_load_data()

# --- 同步向量库（确保数据最新）---
def ensure_vector_sync():
    """检查并同步向量库"""
    import os
    vector_db_path = "database/chroma_db"
    if not os.path.exists(vector_db_path) or len(os.listdir(vector_db_path)) == 0:
        from rag_engine import sync_db_to_vector
        sync_db_to_vector()

ensure_vector_sync()

# --- 页面路由 ---
if "page" not in st.session_state:
    st.session_state.page = "chat"

# --- 侧边栏导航 ---
with st.sidebar:
    st.header("📚 AI考公教练")
    
    # 页面选择
    page_option = st.radio(
        "选择功能模块",
        ["💬 对话练习", "📚 历年真题库", "📤 PDF批量上传", "📝 智能组卷", "📊 学情分析", "🔄 错题复习", "🗄️ 题库管理"],
        label_visibility="collapsed"
    )
    
    if "对话练习" in page_option:
        st.session_state.page = "chat"
    elif "历年真题" in page_option:
        st.session_state.page = "archive"
    elif "PDF批量上传" in page_option:
        st.session_state.page = "upload"
    elif "智能组卷" in page_option:
        st.session_state.page = "drill"
    elif "学情分析" in page_option:
        st.session_state.page = "analytics"
    elif "错题复习" in page_option:
        st.session_state.page = "review"
    elif "题库管理" in page_option:
        st.session_state.page = "manage"
    
    st.divider()
    
    # 学情雷达图
    st.subheader("📊 能力图谱")
    stats_df = get_user_stats()
    if not stats_df.empty:
        fig = px.line_polar(stats_df, r='acc', theta='cat_l2', line_close=True, range_r=[0,1])
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("快去答题激活你的能力雷达！")

# ==================== 页面1: 对话练习 ====================
if st.session_state.page == "chat":
    st.title("👨‍🏫 言语理解 - 专属AI教练")
    
    if "messages" not in st.session_state:
        st.session_state.messages = [{"role": "assistant", "content": "你好！我是你的专属AI公考教练。你可以直接问我考点，或者输入如：『帮我找一道关于浮光掠影的题』"}]
        st.session_state.active_question = None
    
    # 初始化对话管理器
    if "dialogue_manager" not in st.session_state:
        st.session_state.dialogue_manager = AIDialogueManager()
    
    # 渲染历史对话
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"], unsafe_allow_html=True)
    
    # 处理用户输入
    if prompt := st.chat_input("说点什么..."):
        # 用户发言
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # AI 响应逻辑 - 使用智能路由
        with st.chat_message("assistant"):
            # 构建上下文
            context = {
                'active_question': st.session_state.get('active_question'),
                'user_stats': get_user_stats_summary(),
                'recent_activity': get_recent_activity()
            }
            
            # 智能处理
            result = st.session_state.dialogue_manager.process_user_message(prompt, context)
            
            # 根据响应类型渲染UI
            if result['response_type'] == 'question_search':
                # 显示题目
                q_data = result['metadata'].get('question_data')
                if q_data:
                    st.session_state.active_question = q_data
                    reply = f"🔍 找到了！这道题考查的是**【{q_data['cat_l2']} - {q_data['cat_l3']}**。\n\n**{q_data['content']}**\n\n{q_data['options']}\n\n👉 **请直接回复 A/B/C/D 进行作答。**"
                else:
                    reply = result['content']
            
            elif result['response_type'] == 'answer_feedback':
                # 答题反馈
                q = st.session_state.active_question
                is_correct = result['metadata'].get('is_correct', False)
                
                # 记录用户行为
                if q:
                    log_user_action(q['q_id'], prompt.upper(), 1 if is_correct else 0, 15.0)
                    if not is_correct:
                        add_to_wrong_book("default_user", q['q_id'])
                
                reply = result['content']
                
                # 如果答错，添加举一反三推荐
                if not is_correct and q:
                    try:
                        isos = get_isomorphic_questions(q['q_id'], q['cat_l3'])
                        if isos:
                            reply += f"\n\n👉 **系统发现你在【{q['cat_l3']}】考点薄弱，题库中还有 {len(isos)} 道同源陷阱题，输入『特训』立刻攻克！**"
                    except:
                        pass
                
                st.session_state.active_question = None
            
            elif result['response_type'] == 'general_chat':
                # 通用对话
                reply = result['content']
            
            else:
                # 兜底
                reply = "抱歉，我暂时无法处理这个请求。"
            
            # 渲染回复
            st.markdown(reply, unsafe_allow_html=True)
            st.session_state.messages.append({"role": "assistant", "content": reply})

# ==================== 页面1.5: 历年真题库 ====================
elif st.session_state.page == "archive":
    st.title("📚 历年真题库")
    st.markdown("> 按年份浏览所有试卷，点击题目可直接练习")
    
    # 获取所有年份
    conn = sqlite3.connect("database/gongkao.db")
    years_df = pd.read_sql_query("SELECT DISTINCT year FROM verbal_questions WHERE year IS NOT NULL ORDER BY year DESC", conn)
    
    if years_df.empty:
        st.info("暂无历年数据")
        conn.close()
    else:
        years = years_df['year'].tolist()
        selected_year = st.selectbox("选择年份", years)
        
        # 获取该年份的所有试卷
        papers_df = pd.read_sql_query(
            "SELECT exam_type, COUNT(*) as q_count FROM verbal_questions WHERE year=? GROUP BY exam_type",
            conn, params=(selected_year,)
        )
        conn.close()
        
        if not papers_df.empty:
            st.markdown(f"### {selected_year}年 试卷列表")
            
            for _, paper in papers_df.iterrows():
                with st.expander(f"📄 {paper['exam_type']} - {paper['q_count']}道题"):
                    # 获取该试卷的题目列表
                    conn = sqlite3.connect("database/gongkao.db")
                    questions = pd.read_sql_query(
                        "SELECT q_id, cat_l2, cat_l3, content, answer FROM verbal_questions WHERE year=? AND exam_type=? LIMIT 20",
                        conn, params=(selected_year, paper['exam_type'])
                    )
                    conn.close()
                    
                    if not questions.empty:
                        for idx, q in questions.iterrows():
                            col1, col2 = st.columns([4, 1])
                            with col1:
                                st.markdown(f"**{idx+1}. [{q['cat_l2']}-{q['cat_l3']}]** {q['content'][:80]}...")
                            with col2:
                                if st.button("练习此题", key=f"prac_{q['q_id']}"):
                                    # 切换到对话模式并加载此题
                                    st.session_state.page = "chat"
                                    conn = sqlite3.connect("database/gongkao.db")
                                    full_q = pd.read_sql_query(f"SELECT * FROM verbal_questions WHERE q_id={q['q_id']}", conn).iloc[0]
                                    conn.close()
                                    st.session_state.active_question = full_q.to_dict() if isinstance(full_q, pd.Series) else full_q
                                    st.session_state.messages = [{
                                        "role": "assistant",
                                        "content": f"已加载题目！请作答：\n\n**{full_q['content']}**\n\n{full_q['options']}\n\n👉 **请直接回复 A/B/C/D 进行作答。**"
                                    }]
                                    st.rerun()
                    else:
                        st.info("该分类下暂无题目")
        else:
            st.info(f"{selected_year}年暂无数据")

# ==================== 页面2: PDF批量上传 ====================
elif st.session_state.page == "upload":
    st.title("📤 PDF批量上传与智能解析")
    st.markdown("> 支持批量上传题目PDF和答案PDF，系统将自动识别、切割并匹配入库")
    
    # 上传区域
    uploaded_files = st.file_uploader(
        "选择PDF文件（可多选）",
        type=['pdf'],
        accept_multiple_files=True,
        help="支持同时上传题目卷和答案卷，系统会自动识别并匹配"
    )
    
    if uploaded_files:
        st.markdown(f"### 📋 已选择 {len(uploaded_files)} 个文件")
        
        # 初始化解析器
        from pdf_parser import PDFIntelligentParser
        parser = PDFIntelligentParser()
        
        # 文件分类
        question_files, answer_files = parser.classify_files(uploaded_files)
        
        if question_files:
            st.success(f"📝 题目文件: {len(question_files)} 个")
            for f in question_files:
                st.caption(f"- {f.name}")
        
        if answer_files:
            st.info(f"🔑 答案文件: {len(answer_files)} 个")
            for f in answer_files:
                st.caption(f"- {f.name}")
        
        # 配置解析参数
        with st.expander("⚙️ 解析配置", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                exam_year = st.text_input("年份", "2024", help="例如: 2024")
                exam_type = st.selectbox("考试类型", ["国考", "省考", "事业单位"], index=0)
            with col2:
                cat_l2_default = st.selectbox("默认二级分类", ["逻辑填空", "片段阅读", "语句表达"])
                auto_detect = st.checkbox("自动检测题型", value=True, help="基于内容自动判断题型分类")
        
        # 开始解析按钮
        if st.button("🚀 开始智能解析并入库", type="primary", use_container_width=True):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            start_time = time.time()
            total_success = 0
            total_failed = 0
            all_errors = []
            
            try:
                # 对每个题目文件进行解析
                for file_idx, pdf_file in enumerate(question_files):
                    status_text.text(f"正在解析第 {file_idx + 1}/{len(question_files)} 个文件: {pdf_file.name}")
                    progress_bar.progress(int((file_idx / len(question_files)) * 50))
                    
                    # 准备元数据
                    metadata = {
                        'year': exam_year,
                        'exam_type': exam_type,
                        'default_cat_l2': cat_l2_default
                    }
                    
                    # 匹配对应的答案文件（如果有）
                    answer_file = None
                    if answer_files:
                        # 简单策略：使用第一个答案文件
                        answer_file = answer_files[0]
                    
                    # 解析并保存
                    result = parser.parse_and_save(pdf_file, metadata, answer_file)
                    
                    total_success += result['success']
                    total_failed += result['failed']
                    all_errors.extend(result['errors'])
                    
                    progress_bar.progress(int(((file_idx + 1) / len(question_files)) * 90))
                
                # 同步到向量库
                status_text.text("正在同步向量库...")
                from rag_engine import sync_db_to_vector
                sync_db_to_vector()
                
                processing_time = time.time() - start_time
                
                # 记录日志
                for pdf_file in question_files:
                    log_pdf_parse(
                        file_name=pdf_file.name,
                        total=result['total'],
                        success=result['success'],
                        failed=result['failed'],
                        status='success' if result['failed'] == 0 else 'partial',
                        errors='; '.join(all_errors[:10]),
                        processing_time=processing_time
                    )
                
                progress_bar.progress(100)
                status_text.text(f"✅ 解析完成！")
                
                # 显示结果
                st.success(f"🎉 成功解析并入库 {total_success} 道题目！")
                
                if total_failed > 0:
                    st.warning(f"⚠️ {total_failed} 道题目解析失败")
                    with st.expander("查看错误详情"):
                        for error in all_errors[:20]:  # 最多显示20条
                            st.text(error)
                
                st.info("💡 提示：答案解析可以在'对话练习'中通过AI生成，或手动编辑数据库补充。")
                
            except ImportError as e:
                st.error(f"❌ 缺少依赖库: {str(e)}")
                st.info("请运行: pip install pdfplumber")
            except Exception as e:
                st.error(f"❌ 解析失败: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
    
    else:
        st.info("👆 请上传PDF文件开始解析")
        
        # 使用指南
        with st.expander("📖 使用指南"):
            st.markdown("""
            ### 上传步骤
            1. **准备PDF文件**：题目PDF和答案PDF（可选）
            2. **批量上传**：点击上传区域，选择多个PDF文件
            3. **配置参数**：设置年份、考试类型等元数据
            4. **开始解析**：系统自动识别、切割、匹配并入库
            
            ### 注意事项
            - PDF应为文字版（非扫描件），否则需要OCR支持
            - 题目应按数字题号排列（如 1. 2. 3.）
            - 答案文件名建议包含“答案”或“解析”关键词
            - 系统会自动提取“言语理解与表达”板块内容
            - 题型会自动识别分类（逻辑填空/片段阅读/语句表达）
            """)

# ==================== 页面3: 智能组卷 ====================
elif st.session_state.page == "drill":
    st.title("📝 智能组卷练习")
    st.markdown("> 根据你的需求定制专属练习卷，支持单题型突破和综合模拟")
    
    # 组卷模式选择
    col1, col2 = st.columns(2)
    with col1:
        drill_mode = st.selectbox(
            "选择组卷模式",
            ["单题型专项练习", "大综合练习", "错题特训"]
        )
    
    # 参数配置
    with st.expander("⚙️ 高级设置", expanded=True):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            question_count = st.slider("题目数量", 5, 40, 10, step=5)
        
        with col2:
            difficulty = st.select_slider(
                "难度偏好",
                options=["只出错题", "简单", "中等", "困难", "随机出题"],
                value="随机出题"
            )
        
        with col3:
            year_range = st.selectbox(
                "年份范围",
                ["全部年份", "近1年", "近3年", "近5年"]
            )
    
    # 根据模式生成试卷
    if st.button("🚀 开始组卷", type="primary", use_container_width=True):
        with st.spinner("正在智能组卷..."):
            time.sleep(1)  # 模拟组卷过程
            
            # 解析难度
            diff_map = {"简单": 1, "中等": 3, "困难": 5, "随机出题": None}
            diff_value = diff_map.get(difficulty, None)
            
            # 解析年份
            current_year = datetime.now().year
            year_map = {
                "全部年份": None,
                "近1年": (str(current_year - 1), str(current_year)),
                "近3年": (str(current_year - 3), str(current_year)),
                "近5年": (str(current_year - 5), str(current_year))
            }
            year_val = year_map.get(year_range, None)
            
            questions = []
            
            if drill_mode == "单题型专项练习":
                # 选择具体题型
                cat_l2 = st.session_state.get('selected_cat_l2', '逻辑填空')
                cat_l2 = st.selectbox("选择题型", ["逻辑填空", "片段阅读", "语句表达"])
                st.session_state.selected_cat_l2 = cat_l2
                
                questions = get_questions_by_criteria(
                    cat_l2=cat_l2,
                    year_range=year_val,
                    difficulty=diff_value,
                    limit=question_count
                )
                
            elif drill_mode == "大综合练习":
                # 读取比例配置
                try:
                    with open("verbal_ratio.json", "r", encoding="utf-8") as f:
                        ratio_config = json.load(f)
                        ratios = ratio_config["默认比例"]
                except:
                    ratios = {"逻辑填空": 0.4, "片段阅读": 0.4, "语句表达": 0.2}
                
                # 按比例抽取
                for cat_l2, ratio in ratios.items():
                    count = max(1, int(question_count * ratio))
                    qs = get_questions_by_criteria(
                        cat_l2=cat_l2,
                        year_range=year_val,
                        difficulty=diff_value,
                        limit=count
                    )
                    questions.extend(qs)
                
                # 打乱顺序
                import random
                random.shuffle(questions)
                questions = questions[:question_count]
                
            elif drill_mode == "错题特训":
                # 从错题本获取需要复习的题目
                due_questions = get_due_review_questions("default_user", limit=question_count)
                questions = due_questions
            
            if not questions:
                st.warning("⚠️ 没有找到符合条件的题目，请调整筛选条件")
            else:
                st.session_state.practice_questions = questions
                st.session_state.practice_start_time = time.time()
                st.session_state.current_q_index = 0
                st.session_state.user_answers = {}
                st.success(f"✅ 已成功生成包含 {len(questions)} 道题的练习卷！")
    
    # 显示练习界面
    if "practice_questions" in st.session_state and st.session_state.practice_questions:
        questions = st.session_state.practice_questions
        total = len(questions)
        current_idx = st.session_state.get('current_q_index', 0)
        
        # 创建两列布局：主答题区 + AI答疑侧边栏
        col_main, col_chat = st.columns([3, 1])
        
        with col_main:
            # 进度条
            progress = (current_idx + 1) / total
            st.progress(progress)
            st.caption(f"第 {current_idx + 1}/{total} 题")
            
            q = questions[current_idx]
            
            # 显示题目
            st.markdown(f"### 📌 题目 {current_idx + 1}")
            st.info(f"**考点**: {q.get('cat_l2', '')} - {q.get('cat_l3', '')}")
            st.write(q['content'])
            st.write(q['options'])
            
            # 答题区域
            col1, col2, col3 = st.columns([1, 1, 2])
            
            with col1:
                if st.button("⬅️ 上一题", disabled=current_idx == 0):
                    st.session_state.current_q_index -= 1
                    st.rerun()
            
            with col2:
                if st.button("下一题 ➡️", disabled=current_idx == total - 1):
                    st.session_state.current_q_index += 1
                    st.rerun()
            
            # 答案选择
            answer = st.radio("请选择答案:", ["A", "B", "C", "D"], key=f"q_{current_idx}")
            
            if st.button("提交答案", type="primary"):
                st.session_state.user_answers[q['q_id']] = answer
                
                # 判断对错
                is_correct = answer == q['answer']
                
                if is_correct:
                    st.success("✅ 回答正确！")
                else:
                    st.error(f"❌ 回答错误！正确答案是 **{q['answer']}**")
                    
                    # 显示解析
                    with st.expander("📖 查看解析", expanded=True):
                        st.write(q.get('explanation', '暂无解析'))
                        
                        if st.button("加入错题本"):
                            add_to_wrong_book("default_user", q['q_id'])
                            st.success("已加入错题本！")
                        
                        # 同构题推荐
                        isos = get_isomorphic_questions(q['q_id'], q['cat_l3'])
                        if isos:
                            st.info(f"💡 推荐练习：该考点还有 {len(isos)} 道相似题目")
            
            # 提交整卷
            if len(st.session_state.user_answers) == total:
                if st.button("📊 查看练习报告", type="primary", use_container_width=True):
                    # 计算报告
                    q_ids = [q['q_id'] for q in questions]
                    user_ans = [st.session_state.user_answers.get(qid, '') for qid in q_ids]
                    correct_ans = [q['answer'] for q in questions]
                    times = [15.0] * total  # 简化：每题15秒
                    
                    report = generate_practice_report(q_ids, user_ans, correct_ans, times)
                    
                    # 显示报告
                    st.markdown("## 📊 练习报告")
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("正确率", f"{report['accuracy']}%")
                    with col2:
                        st.metric("总题数", report['total_questions'])
                    with col3:
                        st.metric("平均用时", f"{report['avg_time']}秒/题")
                    
                    # 按题型统计
                    if 'by_type' in report:
                        st.markdown("### 📈 各题型表现")
                        type_df = pd.DataFrame(report['by_type']).T
                        st.dataframe(type_df, use_container_width=True)
                    
                    # 建议
                    if 'recommendation' in report:
                        st.warning(f"💡 **下一步建议**: {report['recommendation']}")
                    
                    # 清空练习状态
                    if st.button("开始新练习"):
                        del st.session_state.practice_questions
                        del st.session_state.user_answers
                        st.rerun()
        
        with col_chat:
            # AI答疑侧边栏
            st.markdown("### 💬 AI教练答疑")
            
            # 折叠控制
            chat_expanded = st.checkbox("展开对话", value=True, key=f"chat_expand_{current_idx}")
            
            if chat_expanded:
                # 显示当前题目摘要
                st.info(f"**当前**: {q.get('cat_l2', '')}")
                
                # 快捷问题
                st.markdown("**快捷提问**:")
                
                # 获取用户当前答案
                user_current_ans = st.session_state.user_answers.get(q['q_id'], '未作答')
                
                if st.button("为什么选这个？", key=f"why_correct_{current_idx}"):
                    question_text = "请解释正确答案的原因和解题思路"
                    # 调用AI
                    context = {
                        'question': q,
                        'user_answer': user_current_ans,
                        'mode': 'practice_drill'
                    }
                    result = st.session_state.dialogue_manager.process_user_message(question_text, context)
                    st.info(result['content'])
                
                if st.button("我的选项哪错了？", key=f"why_wrong_{current_idx}"):
                    question_text = f"我选了{user_current_ans}，哪里错了？"
                    context = {
                        'question': q,
                        'user_answer': user_current_ans,
                        'mode': 'practice_drill'
                    }
                    result = st.session_state.dialogue_manager.process_user_message(question_text, context)
                    st.info(result['content'])
                
                if st.button("解题技巧", key=f"tips_{current_idx}"):
                    question_text = "这道题有什么解题技巧或方法？"
                    context = {
                        'question': q,
                        'user_answer': user_current_ans,
                        'mode': 'practice_drill'
                    }
                    result = st.session_state.dialogue_manager.process_user_message(question_text, context)
                    st.info(result['content'])
                
                # 自定义提问
                st.markdown("---")
                user_question = st.text_input(
                    "向AI提问:",
                    placeholder="例如：这道题的关键词是什么？",
                    key=f"custom_q_{current_idx}"
                )
                
                if user_question and st.button("发送", key=f"send_{current_idx}"):
                    context = {
                        'question': q,
                        'user_answer': user_current_ans,
                        'mode': 'practice_drill'
                    }
                    result = st.session_state.dialogue_manager.process_user_message(user_question, context)
                    st.info(result['content'])

# ==================== 页面3: 学情分析 ====================
elif st.session_state.page == "analytics":
    st.title("📊 多维度学情分析看板")
    
    # L2级别雷达图
    st.markdown("### 🎯 二级分类能力雷达")
    stats_df = get_user_stats()
    if not stats_df.empty:
        fig = px.line_polar(stats_df, r='acc', theta='cat_l2', line_close=True, range_r=[0,1])
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无数据，请先完成一些练习")
    
    # L3级别详细分析
    st.markdown("### 🔍 三级考点详细分析")
    detailed_stats = get_detailed_stats()
    if not detailed_stats.empty:
        # 热力图展示
        pivot_df = detailed_stats.pivot_table(index='cat_l2', columns='cat_l3', values='acc', fill_value=0)
        fig_heatmap = px.imshow(pivot_df, text_auto='.2f', aspect="auto", color_continuous_scale="RdYlGn")
        fig_heatmap.update_layout(height=400)
        st.plotly_chart(fig_heatmap, use_container_width=True)
        
        # 详细数据表
        st.markdown("### 📋 详细统计数据")
        detailed_stats['acc_percent'] = (detailed_stats['acc'] * 100).round(2)
        st.dataframe(detailed_stats[['cat_l2', 'cat_l3', 'acc_percent', 'total']], use_container_width=True)
    else:
        st.info("暂无详细统计数据")
    
    # 趋势分析
    st.markdown("### 📈 学习趋势")
    conn = sqlite3.connect("database/gongkao.db")
    trend_df = pd.read_sql_query("""
        SELECT DATE(created_at) as date, AVG(is_correct) as daily_acc, COUNT(*) as daily_count
        FROM user_actions
        WHERE user_id = 'default_user'
        GROUP BY DATE(created_at)
        ORDER BY date DESC
        LIMIT 30
    """, conn)
    conn.close()
    
    if not trend_df.empty:
        fig_trend = px.line(trend_df, x='date', y='daily_acc', title="近30天正确率趋势")
        fig_trend.update_layout(height=300)
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("暂无趋势数据")

# ==================== 页面4: 错题复习 ====================
elif st.session_state.page == "review":
    st.title("🔄 基于艾宾浩斯遗忘曲线的错题复习")
    
    # 获取待复习题目
    due_questions = get_due_review_questions("default_user", limit=20)
    
    if not due_questions:
        st.success("🎉 太棒了！当前没有需要复习的错题")
        st.info("继续加油，保持良好状态！")
    else:
        st.markdown(f"### 📚 今日需复习 **{len(due_questions)}** 道错题")
        
        for idx, q in enumerate(due_questions):
            with st.expander(f"❌ 错题 {idx+1}: {q['cat_l2']} - {q['cat_l3']} (错误次数: {q['wrong_count']})"):
                st.write(q['content'])
                st.write(q['options'])
                
                col1, col2 = st.columns(2)
                with col1:
                    st.info(f"正确答案: **{q['answer']}**")
                with col2:
                    if st.button("标记为已掌握", key=f"master_{q['q_id']}"):
                        # TODO: 更新掌握程度
                        st.success("已标记！继续保持！")
                
                if q.get('explanation'):
                    st.markdown("**解析:**")
                    st.write(q['explanation'])


# ==================== 页面5: 题库管理 (CRUD) ====================
elif st.session_state.page == "manage":
    st.title("🗄️ 题库管理后台")
    st.markdown("> 在这里对底层的 SQLite 数据库进行增删改查，修改后将自动同步至 AI 向量大脑。")

    # 引入我们刚才新加的数据库和向量库函数
    from db_manager import update_question, delete_question, insert_question_with_check
    from rag_engine import sync_db_to_vector, remove_from_vector

    tab1, tab2, tab3, tab4 = st.tabs(["🔍 题目浏览", "➕ 新增题目", "✏️ 编辑题目", "🗑️ 删除题目"])

    # --- Tab 1: 查 (Read) ---
    with tab1:
        st.subheader("📚 现有题目一览")
        conn = sqlite3.connect("database/gongkao.db")
        # 增加简单的筛选器
        col1, col2 = st.columns(2)
        with col1:
            filter_cat = st.selectbox("按题型筛选", ["全部"] + CAT_L2_OPTIONS)
        with col2:
            search_kw = st.text_input("题干关键词搜索")

        query = "SELECT q_id, year, exam_type, cat_l2, cat_l3, content, answer FROM verbal_questions WHERE 1=1"
        params = []
        if filter_cat != "全部":
            query += " AND cat_l2 = ?"
            params.append(filter_cat)
        if search_kw:
            query += " AND content LIKE ?"
            params.append(f"%{search_kw}%")

        df_questions = pd.read_sql_query(query + " ORDER BY q_id DESC", conn, params=params)
        conn.close()

        st.dataframe(df_questions, use_container_width=True, height=400)
        st.caption(f"共找到 {len(df_questions)} 道题目。请记住需要操作的 q_id。")

    # --- Tab 2: 增 (Create) ---
    with tab2:
        st.subheader("➕ 手动录入新题")
        with st.form("add_question_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            new_year = c1.text_input("年份 (如 2024)", "2024")
            new_exam = c2.text_input("考试类型", "省考")
            new_diff = c3.slider("难度级别", 1, 5, 3)

            new_cat_l2 = st.selectbox("二级分类", CAT_L2_OPTIONS)
            # 根据选中的 l2，动态获取 l3 的列表
            new_cat_l3 = st.selectbox("三级分类", VERBAL_TAXONOMY[new_cat_l2])

            new_content = st.text_area("题干内容 (必填)", height=150)
            new_options = st.text_area("选项内容 (如 A.xxx B.xxx C.xxx D.xxx)", height=100)
            new_answer = st.selectbox("正确答案", ["A", "B", "C", "D"])
            new_exp = st.text_area("题目解析 (可选)", height=100)

            submitted_add = st.form_submit_button("💾 保存并入库", type="primary")
            if submitted_add:
                if not new_content:
                    st.error("题干内容不能为空！")
                else:
                    new_q_data = {
                        'year': new_year, 'exam_type': new_exam, 'content': new_content,
                        'options': new_options, 'answer': new_answer, 'explanation': new_exp,
                        'cat_l2': new_cat_l2, 'cat_l3': new_cat_l3, 'difficulty': new_diff,
                        'source_type': 'manual_input'
                    }
                    if insert_question_with_check(new_q_data):
                        sync_db_to_vector() # 同步向量库
                        st.success("✅ 新题录入成功并已同步至 AI 向量库！")
                    else:
                        st.warning("⚠️ 题目可能已存在或录入失败。")

    # --- Tab 3: 改 (Update) ---
    with tab3:
        st.subheader("✏️ 编辑现有题目")
        edit_q_id = st.number_input("请输入要编辑的题目 ID (q_id)", min_value=1, step=1)

        if st.button("获取题目数据"):
            conn = sqlite3.connect("database/gongkao.db")
            q_to_edit = pd.read_sql_query("SELECT * FROM verbal_questions WHERE q_id=?", conn, params=(edit_q_id,))
            conn.close()

            if q_to_edit.empty:
                st.error("❌ 找不到该 ID 的题目，请前往'题目浏览'核对。")
                st.session_state.edit_data = None
            else:
                st.session_state.edit_data = q_to_edit.iloc[0].to_dict()
                st.success("✅ 数据获取成功，请在下方修改。")

        if st.session_state.get('edit_data'):
            data = st.session_state.edit_data
            with st.form("edit_question_form"):
                e_c1, e_c2, e_c3 = st.columns(3)
                e_year = e_c1.text_input("年份", data.get('year', ''))
                e_exam = e_c2.text_input("考试类型", data.get('exam_type', ''))
                e_diff = e_c3.slider("难度", 1, 5, int(data.get('difficulty', 3)))

                                # 替换原来的 e_cat_l2 和 e_cat_l3
                # 计算当前大类在列表中的索引（如果找不到默认选 0）
                l2_index = CAT_L2_OPTIONS.index(data.get('cat_l2')) if data.get('cat_l2') in CAT_L2_OPTIONS else 0
                e_cat_l2 = st.selectbox("二级分类", CAT_L2_OPTIONS, index=l2_index)

                # 计算当前小类在列表中的索引
                l3_options = VERBAL_TAXONOMY[e_cat_l2]
                l3_index = l3_options.index(data.get('cat_l3')) if data.get('cat_l3') in l3_options else 0
                e_cat_l3 = st.selectbox("三级分类", l3_options, index=l3_index)

                e_content = st.text_area("题干内容", data.get('content', ''), height=150)
                e_options = st.text_area("选项", data.get('options', ''), height=100)
                e_answer = st.selectbox("答案", ["A", "B", "C", "D"], index=["A", "B", "C", "D"].index(data.get('answer', 'A')))
                e_exp = st.text_area("解析", data.get('explanation', ''), height=100)

                if st.form_submit_button("💾 提交修改", type="primary"):
                    updated_data = {
                        'year': e_year, 'exam_type': e_exam, 'content': e_content,
                        'options': e_options, 'answer': e_answer, 'explanation': e_exp,
                        'cat_l2': e_cat_l2, 'cat_l3': e_cat_l3, 'difficulty': e_diff
                    }
                    if update_question(edit_q_id, updated_data):
                        sync_db_to_vector() # 更新向量库 (upsert)
                        st.success(f"✅ 题目 {edit_q_id} 修改成功，向量引擎已更新！")
                        st.session_state.edit_data = None # 清空表单
                    else:
                        st.error("修改失败，请检查日志。")

    # --- Tab 4: 删 (Delete) ---
    with tab4:
        st.subheader("🗑️ 危险操作：彻底删除题目")
        del_q_id = st.number_input("请输入要删除的题目 ID (q_id)", min_value=1, step=1, key="del_input")
        st.warning("注意：删除题目将同步清除与之相关的用户错题本记录和 AI 向量数据，且不可恢复！")

        if st.button("🚨 确认彻底删除", type="primary"):
            if delete_question(del_q_id):
                remove_from_vector(del_q_id)
                st.success(f"✅ 题目 {del_q_id} 及其所有关联数据已被彻底删除！")
            else:
                st.error("❌ 删除失败，题目可能不存在。")