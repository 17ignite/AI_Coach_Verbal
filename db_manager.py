import sqlite3
import pandas as pd
from datetime import datetime
import re

DB_PATH = "database/gongkao.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    # 1. 题目主表 (包含白皮书要求的所有元数据)
    c.execute('''CREATE TABLE IF NOT EXISTS verbal_questions (
        q_id INTEGER PRIMARY KEY AUTOINCREMENT,
        year TEXT,
        exam_type TEXT,
        content TEXT,
        options TEXT,
        answer TEXT,
        explanation TEXT,
        cat_l2 TEXT,
        cat_l3 TEXT,
        reading_burden_index REAL,
        difficulty INTEGER DEFAULT 3,
        source_type TEXT DEFAULT 'manual',
        parse_confidence REAL,
        imported_at TEXT
    )''')
    # 2. 用户行为表 (用于生成雷达图和记忆曲线推送)
    c.execute('''CREATE TABLE IF NOT EXISTS user_actions (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        q_id INTEGER,
        user_answer TEXT,
        is_correct INTEGER,
        time_spent REAL,
        created_at TEXT
    )''')
    # 3. 错题本表 (用于智能组卷和特训)
    c.execute('''CREATE TABLE IF NOT EXISTS wrong_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        q_id INTEGER,
        wrong_count INTEGER DEFAULT 1,
        last_wrong_time TEXT,
        next_review_date TEXT,
        mastery_level INTEGER DEFAULT 0
    )''')
    
    # 4. PDF解析日志表
    c.execute('''CREATE TABLE IF NOT EXISTS pdf_parse_logs (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_name TEXT,
        upload_time TEXT,
        total_questions INTEGER,
        success_count INTEGER,
        failed_count INTEGER,
        parse_status TEXT,
        error_details TEXT,
        processing_time REAL
    )''')
    
    # 5. 对话历史表
    c.execute('''CREATE TABLE IF NOT EXISTS chat_sessions (
        session_id TEXT PRIMARY KEY,
        user_id TEXT,
        session_type TEXT,
        created_at TEXT,
        last_active TEXT,
        message_count INTEGER DEFAULT 0
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS chat_messages (
        message_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT,
        role TEXT,
        content TEXT,
        timestamp TEXT,
        metadata TEXT,
        FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id)
    )''')
    
    conn.commit()
    conn.close()

def calculate_reading_burden(text):
    """计算阅读负担指数：字数 + 连接词密度"""
    length = len(text)
    connectives = len(re.findall(r'(但是|然而|因此|所以|不仅|而且|虽然|即便)', text))
    return round((length * 0.5 + connectives * 5) / 100, 2)

def log_user_action(q_id, user_ans, is_correct, time_spent):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO user_actions (user_id, q_id, user_answer, is_correct, time_spent, created_at)
                 VALUES (?, ?, ?, ?, ?, ?)''', 
              ("default_user", q_id, user_ans, is_correct, time_spent, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()
    
def get_user_stats():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("""
        SELECT q.cat_l2, AVG(u.is_correct) as acc, COUNT(u.log_id) as total 
        FROM user_actions u JOIN verbal_questions q ON u.q_id = q.q_id 
        GROUP BY q.cat_l2
    """, conn)
    conn.close()
    return df

def get_detailed_stats():
    """获取详细的L3级别统计数据，用于增强雷达图"""
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("""
        SELECT q.cat_l2, q.cat_l3, AVG(u.is_correct) as acc, COUNT(u.log_id) as total 
        FROM user_actions u JOIN verbal_questions q ON u.q_id = q.q_id 
        GROUP BY q.cat_l2, q.cat_l3
    """, conn)
    conn.close()
    return df

def generate_practice_report(question_ids, user_answers, correct_answers, times_spent):
    """生成练习报告"""
    conn = sqlite3.connect(DB_PATH)
    report = {}
    
    # 计算总体正确率
    correct_count = sum([1 for u, c in zip(user_answers, correct_answers) if u == c])
    report['total_questions'] = len(question_ids)
    report['correct_count'] = correct_count
    report['accuracy'] = round(correct_count / len(question_ids) * 100, 2) if question_ids else 0
    report['avg_time'] = round(sum(times_spent) / len(times_spent), 2) if times_spent else 0
    
    # 按题型统计
    placeholders = ','.join(['?' for _ in question_ids])
    query = f"SELECT q_id, cat_l2, cat_l3 FROM verbal_questions WHERE q_id IN ({placeholders})"
    q_df = pd.read_sql_query(query, conn, params=question_ids)
    
    type_stats = []
    for _, row in q_df.iterrows():
        idx = question_ids.index(row['q_id'])
        is_correct = 1 if user_answers[idx] == correct_answers[idx] else 0
        type_stats.append({
            'q_id': row['q_id'],
            'cat_l2': row['cat_l2'],
            'cat_l3': row['cat_l3'],
            'is_correct': is_correct,
            'time_spent': times_spent[idx]
        })
    
    stats_df = pd.DataFrame(type_stats)
    if not stats_df.empty:
        report['by_type'] = stats_df.groupby(['cat_l2', 'cat_l3']).agg(
            accuracy=('is_correct', 'mean'),
            avg_time=('time_spent', 'mean'),
            count=('is_correct', 'count')
        ).round(2).to_dict('index')
    
    # 推荐下一步练习方向
    if not stats_df.empty:
        weakest = stats_df.groupby('cat_l3')['is_correct'].mean().idxmin()
        report['recommendation'] = f"建议继续强化{weakest}题"
    
    conn.close()
    return report

def add_to_wrong_book(user_id, q_id):
    """将错题加入错题本，并计算下次复习时间（艾宾浩斯遗忘曲线）"""
    from datetime import datetime, timedelta
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # 检查是否已存在
    c.execute("SELECT wrong_count FROM wrong_questions WHERE user_id=? AND q_id=?", (user_id, q_id))
    result = c.fetchone()
    
    now = datetime.now()
    # 艾宾浩斯遗忘曲线间隔：1天、3天、7天、15天、30天
    intervals = [1, 3, 7, 15, 30]
    
    if result:
        new_count = result[0] + 1
        interval_idx = min(new_count - 1, len(intervals) - 1)
        next_review = now + timedelta(days=intervals[interval_idx])
        c.execute("""UPDATE wrong_questions 
                     SET wrong_count=?, last_wrong_time=?, next_review_date=? 
                     WHERE user_id=? AND q_id=?""",
                  (new_count, now.strftime("%Y-%m-%d %H:%M:%S"), 
                   next_review.strftime("%Y-%m-%d"), user_id, q_id))
    else:
        next_review = now + timedelta(days=1)
        c.execute("""INSERT INTO wrong_questions (user_id, q_id, wrong_count, last_wrong_time, next_review_date, mastery_level)
                     VALUES (?, ?, 1, ?, ?, 0)""",
                  (user_id, q_id, now.strftime("%Y-%m-%d %H:%M:%S"), next_review.strftime("%Y-%m-%d")))
    
    conn.commit()
    conn.close()

def get_due_review_questions(user_id, limit=10):
    """获取需要复习的错题（基于艾宾浩斯遗忘曲线）"""
    from datetime import datetime
    
    conn = sqlite3.connect(DB_PATH)
    today = datetime.now().strftime("%Y-%m-%d")
    
    query = """
        SELECT w.q_id, v.content, v.options, v.answer, v.cat_l2, v.cat_l3, w.wrong_count
        FROM wrong_questions w
        JOIN verbal_questions v ON w.q_id = v.q_id
        WHERE w.user_id=? AND w.next_review_date <= ?
        ORDER BY w.next_review_date ASC
        LIMIT ?
    """
    
    df = pd.read_sql_query(query, conn, params=(user_id, today, limit))
    conn.close()
    return df.to_dict('records')

def get_questions_by_criteria(cat_l2=None, cat_l3=None, year_range=None, 
                               difficulty=None, exclude_ids=None, limit=10):
    """根据条件筛选题目，支持智能组卷"""
    conn = sqlite3.connect(DB_PATH)
    
    conditions = []
    params = []
    
    if cat_l2:
        conditions.append("cat_l2 = ?")
        params.append(cat_l2)
    
    if cat_l3:
        conditions.append("cat_l3 = ?")
        params.append(cat_l3)
    
    if year_range and len(year_range) == 2:
        conditions.append("year BETWEEN ? AND ?")
        params.extend(year_range)
    
    if difficulty:
        conditions.append("difficulty >= ?")
        params.append(difficulty)
    
    if exclude_ids:
        placeholders = ','.join(['?' for _ in exclude_ids])
        conditions.append(f"q_id NOT IN ({placeholders})")
        params.extend(exclude_ids)
    
    where_clause = " AND ".join(conditions) if conditions else "1=1"
    query = f"SELECT * FROM verbal_questions WHERE {where_clause} ORDER BY RANDOM() LIMIT ?"
    params.append(limit)
    
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df.to_dict('records')


def insert_question_with_check(q_data: dict) -> bool:
    """
    插入题目到数据库（带重复检查）
    
    Args:
        q_data: 题目数据字典，包含所有字段
        
    Returns:
        是否成功插入
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    try:
        # 检查是否已存在相同题目（基于内容）
        c.execute("SELECT q_id FROM verbal_questions WHERE content = ?", (q_data['content'],))
        if c.fetchone():
            return False
        
        # 插入新题目
        c.execute("""
            INSERT INTO verbal_questions 
            (year, exam_type, content, options, answer, explanation, 
             cat_l2, cat_l3, reading_burden_index, difficulty, source_type, parse_confidence, imported_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            q_data.get('year', '2024'),
            q_data.get('exam_type', '国考'),
            q_data['content'],
            q_data.get('options', ''),
            q_data.get('answer', 'A'),
            q_data.get('explanation', '待生成'),
            q_data.get('cat_l2', '片段阅读'),
            q_data.get('cat_l3', '待分类'),
            q_data.get('reading_burden_index', 0),
            q_data.get('difficulty', 3),
            q_data.get('source_type', 'manual'),
            q_data.get('parse_confidence', 1.0),
            q_data.get('imported_at', datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        ))
        
        conn.commit()
        return True
        
    except Exception as e:
        print(f"数据库操作失败: {str(e)}")
        conn.rollback()
        return False
    finally:
        conn.close()


def log_pdf_parse(file_name: str, total: int, success: int, failed: int, 
                  status: str, errors: str, processing_time: float):
    """记录PDF解析日志"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute("""
        INSERT INTO pdf_parse_logs 
        (file_name, upload_time, total_questions, success_count, failed_count, 
         parse_status, error_details, processing_time)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        file_name,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        total,
        success,
        failed,
        status,
        errors[:500],  # 限制长度
        processing_time
    ))
    
    conn.commit()
    conn.close()


def save_chat_session(session_id: str, user_id: str, session_type: str):
    """保存或更新对话会话"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    c.execute("""
        INSERT OR REPLACE INTO chat_sessions 
        (session_id, user_id, session_type, created_at, last_active, message_count)
        VALUES (?, ?, ?, ?, ?, COALESCE(
            (SELECT message_count FROM chat_sessions WHERE session_id = ?), 0
        ))
    """, (session_id, user_id, session_type, now, now, session_id))
    
    conn.commit()
    conn.close()


def save_chat_message(session_id: str, role: str, content: str, metadata: str = None):
    """保存对话消息"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    c.execute("""
        INSERT INTO chat_messages (session_id, role, content, timestamp, metadata)
        VALUES (?, ?, ?, ?, ?)
    """, (session_id, role, content, now, metadata))
    
    # 更新会话的消息计数和最后活跃时间
    c.execute("""
        UPDATE chat_sessions 
        SET message_count = message_count + 1, last_active = ?
        WHERE session_id = ?
    """, (now, session_id))
    
    conn.commit()
    conn.close()


def get_user_stats_summary() -> dict:
    """获取用户统计摘要（用于AI对话上下文）"""
    conn = sqlite3.connect(DB_PATH)
    
    # 总体正确率
    c = conn.cursor()
    c.execute("""
        SELECT AVG(is_correct) as accuracy, COUNT(*) as total
        FROM user_actions
        WHERE user_id = 'default_user'
    """)
    row = c.fetchone()
    
    summary = {
        'accuracy': round(row[0] * 100, 2) if row[0] else 0,
        'total_questions': row[1] or 0
    }
    
    # 薄弱考点
    c.execute("""
        SELECT q.cat_l3, AVG(u.is_correct) as acc, COUNT(*) as cnt
        FROM user_actions u
        JOIN verbal_questions q ON u.q_id = q.q_id
        WHERE u.user_id = 'default_user'
        GROUP BY q.cat_l3
        HAVING cnt >= 3
        ORDER BY acc ASC
        LIMIT 3
    """)
    weak_areas = [row[0] for row in c.fetchall()]
    summary['weak_areas'] = ', '.join(weak_areas) if weak_areas else '暂无'
    
    conn.close()
    return summary


def get_recent_activity() -> str:
    """获取最近学习活动描述"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # 查询最近一次活动
    c.execute("""
        SELECT created_at, is_correct
        FROM user_actions
        WHERE user_id = 'default_user'
        ORDER BY created_at DESC
        LIMIT 1
    """)
    row = c.fetchone()
    
    if row:
        last_time = row[0]
        is_correct = row[1]
        status = "答对了" if is_correct else "答错了"
        return f"最近{last_time.split(' ')[0]}练习时{status}"
    
    return "新用户，尚未开始练习"

# 处理数据的更新和删除
def update_question(q_id: int, q_data: dict) -> bool:
    """更新题目内容"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute("""
            UPDATE verbal_questions 
            SET year=?, exam_type=?, content=?, options=?, answer=?, 
                explanation=?, cat_l2=?, cat_l3=?, difficulty=?
            WHERE q_id=?
        """, (
            q_data['year'], q_data['exam_type'], q_data['content'],
            q_data['options'], q_data['answer'], q_data['explanation'],
            q_data['cat_l2'], q_data['cat_l3'], q_data['difficulty'],
            q_id
        ))
        conn.commit()
        return True
    except Exception as e:
        print(f"更新失败: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def delete_question(q_id: int) -> bool:
    """删除题目及相关关联数据"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        # 删除主表
        c.execute("DELETE FROM verbal_questions WHERE q_id=?", (q_id,))
        # 同步删除用户行为记录和错题本记录，保持数据干净
        c.execute("DELETE FROM user_actions WHERE q_id=?", (q_id,))
        c.execute("DELETE FROM wrong_questions WHERE q_id=?", (q_id,))
        conn.commit()
        return True
    except Exception as e:
        print(f"删除失败: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()