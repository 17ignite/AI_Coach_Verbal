-- AI考公教练 - 数据库扩展脚本
-- 为言语理解与表达模块的智能组卷练习功能

-- 1. 练习会话表：管理用户的练习会话
CREATE TABLE IF NOT EXISTS practice_sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT 'default_user',
    mode TEXT NOT NULL CHECK (mode IN ('single_type', 'comprehensive')),
    target_type TEXT, -- 二级题型名称(单题型模式时有效)
    total_questions INTEGER NOT NULL CHECK (total_questions BETWEEN 5 AND 40),
    difficulty_filter TEXT CHECK (difficulty_filter IN ('all', 'medium_hard', 'wrong_only')),
    year_range_start INTEGER,
    year_range_end INTEGER,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'completed', 'abandoned')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    total_time_spent REAL DEFAULT 0.0
);

-- 2. 练习题目关联表：记录会话中的具体题目及答题情况
CREATE TABLE IF NOT EXISTS session_questions (
    session_id TEXT NOT NULL,
    q_id INTEGER NOT NULL,
    sequence_order INTEGER NOT NULL,
    user_answer TEXT,
    is_correct BOOLEAN,
    time_spent REAL DEFAULT 0.0,
    submitted_at TIMESTAMP,
    PRIMARY KEY (session_id, q_id),
    FOREIGN KEY (session_id) REFERENCES practice_sessions(session_id) ON DELETE CASCADE,
    FOREIGN KEY (q_id) REFERENCES verbal_questions(q_id) ON DELETE CASCADE
);

-- 3. 题型比例配置表：存储不同考试类型的题型分布
CREATE TABLE IF NOT EXISTS verbal_ratios (
    exam_type TEXT PRIMARY KEY,
    fill_blank_ratio REAL NOT NULL CHECK (fill_blank_ratio BETWEEN 0 AND 1),
    reading_ratio REAL NOT NULL CHECK (reading_ratio BETWEEN 0 AND 1),
    sentence_ratio REAL NOT NULL CHECK (sentence_ratio BETWEEN 0 AND 1),
    description TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. 用户特训包表：存储基于记忆曲线的特训题目
CREATE TABLE IF NOT EXISTS drill_packages (
    package_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL DEFAULT 'default_user',
    target_date DATE NOT NULL,
    q_id INTEGER NOT NULL,
    reason TEXT, -- 'wrong_answer', 'weak_area', 'memory_curve'
    priority INTEGER DEFAULT 1,
    is_completed BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (q_id) REFERENCES verbal_questions(q_id) ON DELETE CASCADE
);

-- 5. 题目质量评分表：用于加权随机召回
CREATE TABLE IF NOT EXISTS question_quality (
    q_id INTEGER PRIMARY KEY,
    difficulty_score REAL, -- 基于阅读负担指数和用户平均正确率
    quality_score REAL DEFAULT 1.0, -- 基于来源年份和人工校验
    usage_count INTEGER DEFAULT 0, -- 被抽中次数
    last_used TIMESTAMP,
    FOREIGN KEY (q_id) REFERENCES verbal_questions(q_id) ON DELETE CASCADE
);

-- 6. 索引优化
CREATE INDEX IF NOT EXISTS idx_sessions_user ON practice_sessions(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_sessions_status ON practice_sessions(status);
CREATE INDEX IF NOT EXISTS idx_session_questions_session ON session_questions(session_id, sequence_order);
CREATE INDEX IF NOT EXISTS idx_drill_packages_user_date ON drill_packages(user_id, target_date);
CREATE INDEX IF NOT EXISTS idx_drill_packages_pending ON drill_packages(user_id, target_date, is_completed) WHERE is_completed = FALSE;

-- 7. 插入默认题型比例配置
INSERT OR IGNORE INTO verbal_ratios (exam_type, fill_blank_ratio, reading_ratio, sentence_ratio, description) VALUES
('国考通用', 0.4, 0.4, 0.2, '国考言语理解标准题型分布'),
('省考通用', 0.35, 0.45, 0.2, '省考言语理解标准题型分布'),
('通用模板', 0.38, 0.42, 0.2, '通用模板，适用于未明确考试类型');

-- 8. 更新现有表结构（如果需要）
-- 为verbal_questions表添加索引优化
CREATE INDEX IF NOT EXISTS idx_questions_cat_l2 ON verbal_questions(cat_l2);
CREATE INDEX IF NOT EXISTS idx_questions_year ON verbal_questions(year);
CREATE INDEX IF NOT EXISTS idx_questions_complexity ON verbal_questions(reading_burden_index);

-- 9. 创建视图：用户各题型正确率统计
CREATE VIEW IF NOT EXISTS user_category_stats AS
SELECT
    u.user_id,
    q.cat_l2,
    q.cat_l3,
    COUNT(u.log_id) as total_attempts,
    SUM(CASE WHEN u.is_correct = 1 THEN 1 ELSE 0 END) as correct_count,
    CAST(SUM(CASE WHEN u.is_correct = 1 THEN 1 ELSE 0 END) AS REAL) / COUNT(u.log_id) as accuracy_rate,
    AVG(u.time_spent) as avg_time_spent,
    MAX(u.created_at) as last_attempt
FROM user_actions u
JOIN verbal_questions q ON u.q_id = q.q_id
GROUP BY u.user_id, q.cat_l2, q.cat_l3;

-- 10. 创建触发器：自动更新题目使用次数
CREATE TRIGGER IF NOT EXISTS update_question_usage
AFTER INSERT ON session_questions
BEGIN
    UPDATE question_quality
    SET usage_count = usage_count + 1, last_used = CURRENT_TIMESTAMP
    WHERE q_id = NEW.q_id;
END;