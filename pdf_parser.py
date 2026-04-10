"""
PDF智能解析模块
支持自动识别言语理解板块、区分题目/答案、智能切割入库
"""

import re
import os
import logging
from typing import List, Dict, Tuple, Optional
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PDFIntelligentParser:
    """PDF智能解析器 - 专门处理公考言语理解题目"""
    
    def __init__(self):
        # 言语理解相关关键词
        self.verbal_keywords = [
            "言语理解", "言语理解与表达", "逻辑填空", 
            "片段阅读", "语句表达", "篇章阅读",
            "第一部分 言语理解与表达"
        ]
        
        # 其他板块关键词（用于确定边界）
        self.other_sections = [
            "数量关系", "判断推理", "资料分析", "常识判断",
            "第二部分", "第三部分", "第四部分", "第五部分"
        ]
        
        # 答案文件关键词
        self.answer_keywords = [
            "答案", "解析", "answer", "solution", "参考",
            "详解", "参考答案", "答案解析"
        ]
    
    def classify_files(self, uploaded_files) -> Tuple[List, List]:
        """
        自动分类题目文件和答案文件
        
        Args:
            uploaded_files: Streamlit上传的文件列表
            
        Returns:
            (question_files, answer_files) 元组
        """
        question_files = []
        answer_files = []
        
        for file in uploaded_files:
            if self._is_answer_file(file.name):
                answer_files.append(file)
                logger.info(f"识别为答案文件: {file.name}")
            else:
                question_files.append(file)
                logger.info(f"识别为题目文件: {file.name}")
        
        return question_files, answer_files
    
    def _is_answer_file(self, filename: str) -> bool:
        """判断是否为答案文件"""
        filename_lower = filename.lower()
        return any(kw in filename_lower for kw in self.answer_keywords)
    
    def extract_text_from_pdf(self, pdf_file) -> str:
        """
        从PDF文件中提取文本
        
        Args:
            pdf_file: PDF文件对象（Streamlit UploadedFile或文件路径）
            
        Returns:
            提取的文本内容
        """
        try:
            import pdfplumber
            
            # 判断是文件对象还是文件路径
            if isinstance(pdf_file, str):
                pdf_path = pdf_file
            else:
                # 保存临时文件
                temp_path = f"temp_{pdf_file.name}"
                with open(temp_path, "wb") as f:
                    f.write(pdf_file.getbuffer())
                pdf_path = temp_path
            
            # 提取文本
            full_text = ""
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    text = page.extract_text()
                    if text:
                        full_text += f"\n--- 第{page_num}页 ---\n"
                        full_text += text
            
            # 清理临时文件
            if not isinstance(pdf_file, str) and os.path.exists(pdf_path):
                os.remove(pdf_path)
            
            logger.info(f"成功提取PDF文本，总长度: {len(full_text)} 字符")
            return full_text
            
        except ImportError:
            raise ImportError("需要安装pdfplumber库: pip install pdfplumber")
        except Exception as e:
            logger.error(f"PDF文本提取失败: {str(e)}")
            raise
    
    def extract_verbal_section(self, full_text: str) -> str:
        """
        从完整试卷中提取言语理解板块
        
        Args:
            full_text: 完整的试卷文本
            
        Returns:
            言语理解板块的文本内容
        """
        # 策略1：查找言语理解板块起始位置
        verbal_start = -1
        verbal_start_line = ""
        
        for keyword in self.verbal_keywords:
            pos = full_text.find(keyword)
            if pos != -1:
                # 找到该关键词所在行的开头
                line_start = full_text.rfind('\n', 0, pos) + 1
                verbal_start = line_start
                verbal_start_line = keyword
                break
        
        if verbal_start == -1:
            logger.warning("未找到言语理解板块标识，返回全文")
            return full_text
        
        logger.info(f"找到言语理解板块起始位置: {verbal_start_line}")
        
        # 策略2：查找言语理解板块结束位置（下一个板块开始）
        verbal_end = len(full_text)
        
        # 从言语理解开始位置之后搜索其他板块
        search_text = full_text[verbal_start:]
        for section_keyword in self.other_sections:
            pos = search_text.find(section_keyword)
            if pos != -1:
                # 找到下一个板块，截取到该位置
                verbal_end = verbal_start + pos
                logger.info(f"找到板块边界: {section_keyword}")
                break
        
        # 提取言语理解板块
        verbal_content = full_text[verbal_start:verbal_end].strip()
        logger.info(f"提取言语理解板块，长度: {len(verbal_content)} 字符")
        
        return verbal_content

    def split_questions(self, content: str) -> List[str]:
        """按题号切割题目"""
        # 修改正则表达式：
        # 1. 匹配 1. 或 21． 或 31、 (加入了中文全角点 '．')
        # 2. 放在换行符后面，避免把正文里的小数(如 3.14)当成题号
        # 3. 取消对尾部空格的强制要求
        pattern = r'\n\s*(?=\d{1,3}[.．、])'

        # 按照新规则进行切割
        parts = re.split(pattern, "\n" + content) # 前面加个换行符方便匹配第一题

        questions = []
        for q in parts:
            # 清理噪音
            q_clean = self._clean_question_text(q)
            # 过滤掉试卷开头的“第三部分 言语理解...请开始答题：”这段废话
            # 只要包含 ABCD 选项的，才认为是真正的题目
            if len(q_clean) > 30 and re.search(r'[ABCD][.．、]', q_clean):
                questions.append(q_clean)

        logger.info(f"成功切割 {len(questions)} 道题目")
        return questions

    
    def _clean_question_text(self, text: str) -> str:
        """清理题目文本（去除页眉页脚等噪音）"""
        # 去除页码标记
        text = re.sub(r'—\s*\d+\s*—', '', text)
        text = re.sub(r'第\s*\d+\s*页', '', text)
        
        # 去除多余空白
        text = re.sub(r'\n\s*\n', '\n', text)
        text = text.strip()
        
        return text
    
    def parse_single_question(self, q_text: str) -> Dict:
        """
        解析单个题目的结构
        
        Args:
            q_text: 单道题目的原始文本
            
        Returns:
            结构化的题目数据
        """
        result = {
            'content': '',      # 题干
            'options': '',      # 选项
            'answer': None,     # 答案（待匹配）
            'cat_l2': None,     # 二级分类
            'cat_l3': None,     # 三级分类
            'raw_text': q_text  # 保留原文
        }
        
        lines = q_text.split('\n')
        
        # 提取题干
        result['content'] = self._extract_stem(lines)
        
        # 提取选项
        result['options'] = self._extract_options(lines)
        
        # 自动分类
        result['cat_l2'], result['cat_l3'] = self._auto_classify(result['content'])
        
        return result

    def _extract_stem(self, lines: List[str]) -> str:
        """提取题干（选项之前的部分）"""
        stem_lines = []

        for line in lines:
            # 遇到选项就停止（加入了全角点 ． 的匹配）
            if re.match(r'^\s*[ABCD][.．、\s]', line):
                break
            stem_lines.append(line)

        stem = '\n'.join(stem_lines).strip()

        # 去除题号前缀（如 "21．"），加入全角点
        stem = re.sub(r'^\d+[.．、]\s*', '', stem)

        return stem[:500]  # 限制长度

    def _extract_options(self, lines: List[str]) -> str:
        """提取选项"""
        option_lines = []
        in_options = False

        for line in lines:
            # 检测选项开始（例如 "A." 或 "A．"）
            if re.match(r'^\s*A[.．、\s]', line):
                in_options = True

            if in_options:
                # 如果遇到新的题号，停止提取
                if re.match(r'^\s*\d+[.．、]', line) and not re.match(r'^\s*\d+[.．、]\s*[ABCD]', line):
                    break
                option_lines.append(line.strip())

        options_text = ' '.join(option_lines)
        return options_text[:300]  # 限制长度

    import re

    def _auto_classify(content: str) -> tuple[str, str]:
        """
        基于题干内容自动判断题型，返回 (cat_l2, cat_l3)
        """
        content = content.lower()

        # ---------------- 1. 逻辑填空 ----------------
        if re.search(r'_{2,}|_{2,}|\(\s*\)|填入画横线部分', content):
            if re.search(r'成语', content):
                return '逻辑填空', '成语辨析'
            elif re.search(r'关联词', content):
                return '逻辑填空', '虚词辨析'
            return '逻辑填空', '实词辨析' # 默认子类

        # ---------------- 2. 语句表达 ----------------
        if re.search(r'将以上|重新排列|语序', content):
            return '语句表达', '语句排序题'
        if re.search(r'填入画横线部分最恰当的一项是', content) and not re.search(r'_{2,}', content):
            return '语句表达', '语句填空题'
        if re.search(r'接下来最可能讲的是', content):
            return '语句表达', '下文推断题'

        # ---------------- 3. 片段阅读 ----------------
        if re.search(r'意在说明|想表达|意在强调', content):
            return '片段阅读', '意图判断题'
        if re.search(r'概括最准确|主旨|中心思想', content):
            return '片段阅读', '主旨概括题'
        if re.search(r'最适合做标题|作为标题', content):
            return '片段阅读', '标题选择题'
        if re.search(r'词语?含义|理解正确的是', content):
            return '片段阅读', '词句理解题'
        if re.search(r'符合原文|说法正确|不正确的是', content):
            return '片段阅读', '细节理解题'

        # ---------------- 4. 篇章阅读 ----------------
        if len(content) > 600 and re.search(r'根据上述文章', content):
            return '篇章阅读', '综合考查'

        # 兜底默认值
        return '片段阅读', '主旨概括题'

    def match_answers(self, questions: List[Dict], answer_content: str) -> List[Dict]:
        """匹配题目、答案和解析"""
        # 调用我们刚刚写的新引擎
        answer_details = self._parse_answer_details(answer_content)

        if not answer_details:
            logger.warning("未能从答案文件中提取到有效答案")
            return questions

        matched_count = 0
        for q in questions:
            q_number = self._extract_question_number(q.get('raw_text', ''))

            if q_number and q_number in answer_details:
                q['answer'] = answer_details[q_number]['answer']
                q['explanation'] = answer_details[q_number]['explanation']
                matched_count += 1
            else:
                q['answer'] = 'A'  # 默认值
                q['explanation'] = '待生成'
                logger.warning(f"题目未匹配到答案: {q['content'][:30]}...")

        logger.info(f"成功匹配 {matched_count}/{len(questions)} 道题的答案和解析")
        return questions

    def _parse_answer_details(self, answer_content: str) -> Dict[str, Dict[str, str]]:
        """
        从答案文本中同时提取 答案 和 解析
        返回格式: {'21': {'answer': 'A', 'explanation': '解析内容...'}}
        """
        details_map = {}
        # 正则匹配：题号 + 点 + 字母 + 后面跟着的所有解析文本（直到遇到下一个题号）
        # (?s) 使 . 能匹配换行符
        pattern = re.compile(r'(?s)(\d+)\s*[.．、]\s*([ABCD])\s*(.*?)(?=\n\s*\d+\s*[.．、]\s*[ABCD]|$)')

        matches = pattern.findall(answer_content)
        for q_num, ans, exp_text in matches:
            # 清理多余的空白，并去掉开头的【解析】字样
            exp_clean = exp_text.strip()
            exp_clean = re.sub(r'^【?解析】?\s*', '', exp_clean).strip()

            details_map[q_num] = {
                'answer': ans,
                'explanation': exp_clean if exp_clean else "暂无解析文本"
            }

        logger.info(f"成功提取了 {len(details_map)} 道题的答案和解析")
        return details_map


    def _extract_question_number(self, q_text: str) -> Optional[str]:
        """从题目文本中提取题号"""
        # 加入全角点 ． 匹配
        match = re.match(r'^\s*(\d+)[.．、]', q_text)
        if match:
            return match.group(1)
        return None
    
    def calculate_reading_burden(self, text: str) -> float:
        """计算阅读负担指数"""
        length = len(text)
        connectives = len(re.findall(r'(但是|然而|因此|所以|不仅|而且|虽然|即便)', text))
        return round((length * 0.5 + connectives * 5) / 100, 2)
    
    def parse_and_save(
        self,
        pdf_file,
        metadata: Dict[str, str],
        answer_file=None
    ) -> Dict:
        """
        一站式解析并保存到数据库
        
        Args:
            pdf_file: 题目PDF文件
            metadata: 元数据 {'year', 'exam_type', 'default_cat_l2'}
            answer_file: 答案PDF文件（可选）
            
        Returns:
            解析结果统计
        """
        from db_manager import init_db, insert_question_with_check
        
        init_db()
        
        result = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'errors': []
        }
        
        try:
            # Step 1: 提取文本
            logger.info("Step 1: 提取PDF文本...")
            full_text = self.extract_text_from_pdf(pdf_file)
            
            # Step 2: 提取言语理解板块
            logger.info("Step 2: 提取言语理解板块...")
            verbal_content = self.extract_verbal_section(full_text)
            
            # Step 3: 切割题目
            logger.info("Step 3: 切割题目...")
            raw_questions = self.split_questions(verbal_content)
            result['total'] = len(raw_questions)
            
            # Step 4: 解析每道题目
            logger.info("Step 4: 解析题目结构...")
            questions = []
            for q_text in raw_questions:
                try:
                    q_data = self.parse_single_question(q_text)
                    questions.append(q_data)
                except Exception as e:
                    result['failed'] += 1
                    result['errors'].append(f"题目解析失败: {str(e)}")
                    logger.error(f"题目解析失败: {str(e)}")
            
            # Step 5: 匹配答案
            if answer_file:
                logger.info("Step 5: 匹配答案...")
                answer_text = self.extract_text_from_pdf(answer_file)
                questions = self.match_answers(questions, answer_text)
            
            # Step 6: 入库
            logger.info("Step 6: 保存到数据库...")
            for q in questions:
                try:
                    # 计算阅读负担
                    reading_burden = self.calculate_reading_burden(q['content'])
                    
                    # 准备入库数据
                    q_data = {
                        'year': metadata.get('year', '2024'),
                        'exam_type': metadata.get('exam_type', '国考'),
                        'content': q['content'],
                        'options': q['options'],
                        'answer': q.get('answer', 'A'),
                        'explanation': q.get('explanation', '待生成'),  # 后续可通过AI生成
                        'cat_l2': q.get('cat_l2', metadata.get('default_cat_l2', '片段阅读')),
                        'cat_l3': q.get('cat_l3', '待分类'),
                        'reading_burden_index': reading_burden,
                        'difficulty': 3,
                        'source_type': 'pdf_import',
                        'parse_confidence': 0.85  # 默认置信度
                    }
                    
                    if insert_question_with_check(q_data):
                        result['success'] += 1
                    else:
                        result['failed'] += 1
                        result['errors'].append(f"入库失败: {q['content'][:50]}")
                        
                except Exception as e:
                    result['failed'] += 1
                    result['errors'].append(f"入库异常: {str(e)}")
                    logger.error(f"入库异常: {str(e)}")
            
            logger.info(f"解析完成！成功: {result['success']}, 失败: {result['failed']}")
            
        except Exception as e:
            logger.error(f"解析过程发生严重错误: {str(e)}")
            result['errors'].append(f"严重错误: {str(e)}")
        
        return result


# 工具函数
def insert_question_with_check(q_data: Dict) -> bool:
    """
    插入题目到数据库（带重复检查）
    
    Args:
        q_data: 题目数据字典
        
    Returns:
        是否成功插入
    """
    import sqlite3
    from db_manager import DB_PATH
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    try:
        # 检查是否已存在相同题目（基于内容相似度）
        c.execute("SELECT q_id FROM verbal_questions WHERE content = ?", (q_data['content'],))
        if c.fetchone():
            logger.info(f"题目已存在，跳过: {q_data['content'][:30]}...")
            return False
        
        # 插入新题目
        c.execute("""
            INSERT INTO verbal_questions 
            (year, exam_type, content, options, answer, explanation, 
             cat_l2, cat_l3, reading_burden_index, difficulty, source_type, parse_confidence, imported_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            q_data['year'],
            q_data['exam_type'],
            q_data['content'],
            q_data['options'],
            q_data['answer'],
            q_data.get('explanation', '待生成'),
            q_data['cat_l2'],
            q_data['cat_l3'],
            q_data['reading_burden_index'],
            q_data.get('difficulty', 3),
            q_data.get('source_type', 'pdf_import'),
            q_data.get('parse_confidence', 0.85),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))
        
        conn.commit()
        return True
        
    except Exception as e:
        logger.error(f"数据库操作失败: {str(e)}")
        conn.rollback()
        return False
    finally:
        conn.close()
