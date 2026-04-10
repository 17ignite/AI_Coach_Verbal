import json
import re
import uuid
import requests
import sqlite3
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional

# ==========================================
# 引擎桥接器：将计算任务甩给 LM Studio
# ==========================================
class LMStudioClient:
    """完美的替身，用来和 LM Studio 本地服务器对话"""
    def create_chat_completion(self, messages, max_tokens=2048, temperature=0.7, **kwargs):
        # LM Studio 默认的本地服务地址和端口
        url = "http://127.0.0.1:1234/v1/chat/completions"
        payload = {
            "model": "local-model", # LM Studio 会自动使用你当前加载的模型
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False
        }
        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()
            # 返回的格式完美兼容原来的 llama-cpp-python 代码
            return response.json()
        except Exception as e:
            print(f"❌ 连接 LM Studio 失败: {e}")
            return {"choices": [{"message": {"content": "【系统提示】请确保 LM Studio 的 Local Server 已开启，且端口为 1234。"}}]}

_llm = None

def get_llm():
    global _llm
    if _llm is None:
        print("🚀 成功桥接 LM Studio 满血引擎！")
        _llm = LMStudioClient()
    return _llm


# ==========================================
# 业务逻辑层（已强化精准找题能力）
# ==========================================
class AIDialogueManager:
    """AI对话管理器 - 支持多场景智能路由"""

    def __init__(self):
        self.llm = get_llm()
        self.conversation_history = []
        self.session_id = str(uuid.uuid4())[:8]

    def process_user_message(self, user_input: str, context: Dict = None) -> Dict:
        """处理用户消息 - 智能路由核心函数"""
        # Step 1: 意图识别
        intent = self._classify_intent(user_input, context)

        # Step 2: 根据意图选择处理策略
        if intent == 'question_search':
            return self._handle_question_search(user_input)

        elif intent == 'answer_feedback':
            return self._handle_answer_feedback(context, user_input)

        elif intent == 'practice_assistance':
            return self._handle_practice_assistance(user_input, context)

        elif intent == 'general_chat':
            return self._handle_general_chat(user_input, context)

        else:
            # 兜底：通用对话
            return self._handle_general_chat(user_input, context)

    def _classify_intent(self, user_input: str, context: Dict = None) -> str:
        """意图分类器"""
        # 规则1：答题场景
        if context and context.get('active_question'):
            if user_input.strip().upper() in ['A', 'B', 'C', 'D']:
                return 'answer_feedback'

        # 规则2：练习模式中的提问
        if context and context.get('mode') == 'practice_drill':
            return 'practice_assistance'

        # 规则3：找题场景（包含模糊找题和精准问真题）
        search_keywords = ['找一道', '帮我找', '搜索', '练习题', '来一题', '出一题']
        number_keywords = ['第', '题', '哪一道', '什么']
        year_keywords = ['2025', '25年', '2024', '省考', '国考']

        # 匹配模糊搜题
        if any(kw in user_input for kw in search_keywords):
            return 'question_search'

        # 匹配精准问真题（例如：“2025年第一题是什么”）
        if any(nk in user_input for nk in number_keywords) and any(yk in user_input for yk in year_keywords):
            return 'question_search'

        # 规则4：通用对话
        return 'general_chat'

    def _handle_question_search(self, user_input: str) -> Dict:
        """处理找题请求（优先执行数据库精准匹配）"""

        # 1. 尝试从用户输入中提取年份和题号
        year_match = re.search(r'(202\d|2\d)年', user_input)
        num_match = re.search(r'第\s*(\d+)\s*题', user_input) or re.search(r'(\d+)\s*题', user_input)

        if year_match and num_match:
            # 处理年份，如将 "25" 转为 "2025"
            year_str = year_match.group(1)
            year = "20" + year_str if len(year_str) == 2 else year_str
            q_num = num_match.group(1)

            try:
                # 执行精确的 SQL 查询
                conn = sqlite3.connect("database/gongkao.db")
                # 使用 LIKE 匹配题干开头的题号 (例如 "21.")
                query = f"SELECT * FROM verbal_questions WHERE year='{year}' AND content LIKE '{q_num}%' LIMIT 1"
                df = pd.read_sql_query(query, conn)
                conn.close()

                if not df.empty:
                    row = df.iloc[0]
                    return {
                        'response_type': 'question_search',
                        'content': f"🔍 找到了！【{year}年{row.get('exam_type', '省考')}】言语理解第 {q_num} 题如下：\n\n**题干：**\n{row['content']}\n\n**选项：**\n{row['options']}\n\n👉 请直接回复 A/B/C/D 进行作答。",
                        'metadata': {
                            'q_id': str(row.get('q_id', '')),
                            'question_data': row.to_dict()
                        }
                    }
            except Exception as e:
                print(f"精准搜索数据库时出错: {e}")

        # 2. 如果未命中明确年份/题号，或者数据库没查到，降级回退到原有的 RAG 模糊搜索逻辑
        from rag_engine import fuzzy_search_question
        try:
            q_id = fuzzy_search_question(user_input)
        except Exception:
            q_id = None

        if q_id:
            try:
                conn = sqlite3.connect("database/gongkao.db")
                row = pd.read_sql_query(f"SELECT * FROM verbal_questions WHERE q_id={q_id}", conn).iloc[0]
                conn.close()

                return {
                    'response_type': 'question_search',
                    'content': f"找到了！这是一道**【{row.get('cat_l2', '言语理解')} - {row.get('cat_l3', '')}】**的题目。\n\n**{row['content']}**\n\n**选项：**\n{row['options']}\n\n👉 请直接回复 A/B/C/D 进行作答。",
                    'metadata': {
                        'q_id': str(q_id),
                        'question_data': row.to_dict() if hasattr(row, 'to_dict') else row
                    }
                }
            except Exception as e:
                print(f"读取数据库题目失败: {e}")

        # 3. 如果什么都没找到，提示用户
        return {
            'response_type': 'general_chat',
            'content': "抱歉，我没有在题库中找到你说的这道题目。可以尝试只输入题目中的某几个核心关键词，或者换一个具体的题号我再帮你搜搜看！",
            'metadata': {}
        }

    def _handle_answer_feedback(self, context: Dict, user_input: str) -> Dict:
        """处理答题反馈"""
        if not context or not context.get('active_question'):
            return self._handle_general_chat(user_input, context)

        q = context['active_question']
        correct_ans = q.get('answer', 'A') # 防御性读取
        user_ans = user_input.strip().upper()

        is_correct = user_ans == correct_ans

        if is_correct:
            return {
                'response_type': 'answer_feedback',
                'content': f"🎉 **答对了！** 正确答案就是 {correct_ans}。",
                'metadata': {'is_correct': True}
            }
        else:
            # 调用苏格拉底式解析
            try:
                feedback = generate_socratic_feedback(
                    q['content'], q['options'], correct_ans, user_ans
                )

                reply = f"""❌ **答错了。** 正确答案是 {correct_ans}。

**【错因诊断】** {feedback.get('trap_analysis', '分析失败')}

**【教练带你读】** 注意题干中的关键线索：**{feedback.get('highlight_keyword', '')}**

**【公考黑话】** {feedback.get('coach_comment', '')}

💡 **你可以继续追问：** `{feedback.get('suggested_followup', '关于这道题你还有哪里不清楚的吗？')}`"""

                return {
                    'response_type': 'answer_feedback',
                    'content': reply,
                    'metadata': {
                        'is_correct': False,
                        'feedback': feedback
                    }
                }
            except Exception as e:
                return {
                    'response_type': 'answer_feedback',
                    'content': f"❌ **答错了。** 正确答案是 {correct_ans}。\n\n解析生成失败，请重试。",
                    'metadata': {'is_correct': False, 'error': str(e)}
                }

    def _handle_practice_assistance(self, user_input: str, context: Dict) -> Dict:
        """处理练习过程中的提问"""
        if not context or not context.get('question'):
            return self._handle_general_chat(user_input, context)

        current_q = context['question']
        user_ans = context.get('user_answer', '未作答')

        # 构建专用prompt
        system_prompt = f"""你是AI考公教练，正在辅导用户做题。

【当前题目信息】
题型: {current_q.get('cat_l2', '')} - {current_q.get('cat_l3', '')}
题干: {current_q.get('content', '')}
选项: {current_q.get('options', '')}
正确答案: {current_q.get('answer', '')}
用户选择: {user_ans}

【你的任务】
1. 针对用户的具体问题进行解答
2. 不要直接给答案，而是引导思考
3. 如果用户问解题技巧，给出通用方法
4. 语气亲切，多用鼓励性语言
5. 回答控制在200字以内

请自然流畅地回答用户问题。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]

        try:
            output = self.llm.create_chat_completion(
                messages=messages,
                max_tokens=2028,#deepseek思考占用token太多，仅是250不够用
                temperature=0.5
            )

            response = output['choices'][0]['message']['content']

            return {
                'response_type': 'practice_assistance',
                'content': response,
                'metadata': {'question_id': current_q.get('q_id')}
            }
        except Exception as e:
            return {
                'response_type': 'practice_assistance',
                'content': f"抱歉，我暂时无法回答这个问题。你可以查看标准解析或稍后再试。",
                'metadata': {'error': str(e)}
            }

    def _handle_general_chat(self, user_input: str, context: Dict = None) -> Dict:
        """处理通用对话 - 完全由LLM生成，无硬编码"""

        # 构建动态prompt
        system_prompt = self._build_chat_system_prompt(context)

        messages = [
            {"role": "system", "content": system_prompt},
            *self.conversation_history[-5:],  # 保留最近5轮历史
            {"role": "user", "content": user_input}
        ]

        try:
            output = self.llm.create_chat_completion(
                messages=messages,
                max_tokens=300,
                temperature=0.7  # 提高创造性
            )

            response = output['choices'][0]['message']['content']

            # 更新对话历史
            self.conversation_history.append({"role": "user", "content": user_input})
            self.conversation_history.append({"role": "assistant", "content": response})

            return {
                'response_type': 'general_chat',
                'content': response,
                'metadata': {'intent_confidence': 0.9}
            }
        except Exception as e:
            return {
                'response_type': 'general_chat',
                'content': "抱歉，我暂时无法回答这个问题。你可以尝试问我考公相关的问题，或者说'帮我找一道题'来开始练习。",
                'metadata': {'error': str(e)}
            }

    def _build_chat_system_prompt(self, context: Dict = None) -> str:
        """动态构建系统提示词 - 根据上下文定制"""

        base_prompt = """你是“AI考公教练”的专属助手，一位经验丰富、亲切耐心的公考培训专家。

【你的人设】
- 专业：熟悉公务员考试各科目的考点、题型、备考策略
- 亲切：像朋友一样交流，适当使用emoji和鼓励性语言
- 引导式：善于通过提问引导用户思考，而非直接给答案
- 个性化：根据用户的学习情况给出针对性建议

【对话原则】
1. 如果用户问考公相关问题，提供专业、实用的建议
2. 如果用户闲聊，友好回应并适时引导回学习话题
3. 如果用户情绪低落，给予鼓励和安慰
4. 回答简洁明了，控制在200字以内
5. 可以主动推荐相关练习题目

【当前用户状态】
"""

        if context:
            if context.get('user_stats'):
                stats = context['user_stats']
                base_prompt += f"- 整体正确率: {stats.get('accuracy', '未知')}%\n"
                base_prompt += f"- 薄弱考点: {stats.get('weak_areas', '暂无')}\n"

            if context.get('recent_activity'):
                base_prompt += f"- 最近活动: {context['recent_activity']}\n"
        else:
            base_prompt += "- 新用户，尚未开始练习\n"

        base_prompt += "\n请用中文自然流畅地回答用户问题。"

        return base_prompt


def generate_socratic_feedback(content, options, correct_ans, user_ans):
    """千人千面逆向解析：针对用户的错误选项生成指导，并输出UI高亮指令"""
    llm = get_llm()

    prompt = f"""
    [任务] 你是资深公考言语理解教练。用户做错了一道题。
    题干: {content}
    选项: {options}
    正确答案是 {correct_ans}，但用户错选了 {user_ans}。
    
    [要求]
    1. 不要通篇解释ABCD，直接指出用户选 {user_ans} 是掉入了什么陷阱（如偷换概念、无中生有、感情色彩不符）。
    2. 找出题干中能打破该陷阱的“线索词/句”（限15字以内），供前端高亮显示。
    3. 给出苏格拉底式的追问标签，引导思考。
    4. 严格输出 JSON。

    [输出格式]
    {{
        "trap_analysis": "你选了X，说明你...",
        "highlight_keyword": "题干中的原文线索片段",
        "coach_comment": "公考黑话解析...",
        "suggested_followup": "B和C的词义程度有何区别？"
    }}
    """

    output = llm.create_chat_completion(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2048,
        temperature=0.1
    )

    raw_res = output['choices'][0]['message']['content']
    clean_res = re.sub(r'<think>.*?</think>', '', raw_res, flags=re.DOTALL).strip()

    try:
        match = re.search(r'\{.*\}', clean_res, re.DOTALL)
        return json.loads(match.group(0))
    except:
        return {"trap_analysis": "解析生成异常", "highlight_keyword": "", "coach_comment": clean_res, "suggested_followup": "请重试"}