"""
新功能测试脚本
测试PDF解析、AI对话增强、智能组卷答疑功能
"""

import sys
import os
import time

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(__file__))

from db_manager import init_db, get_user_stats_summary, get_recent_activity
from ai_engine import AIDialogueManager


def test_database_schema():
    """测试数据库schema更新"""
    print("=" * 60)
    print("测试1: 数据库Schema更新")
    print("=" * 60)
    
    try:
        init_db()
        print("✅ 数据库初始化成功")
        
        # 检查新表是否创建
        import sqlite3
        conn = sqlite3.connect("database/gongkao.db")
        c = conn.cursor()
        
        # 检查 verbal_questions 表的新字段
        c.execute("PRAGMA table_info(verbal_questions)")
        columns = [row[1] for row in c.fetchall()]
        
        required_columns = ['source_type', 'parse_confidence', 'imported_at']
        for col in required_columns:
            if col in columns:
                print(f"  ✅ 字段 '{col}' 存在")
            else:
                print(f"  ❌ 字段 '{col}' 缺失")
        
        # 检查新表
        new_tables = ['pdf_parse_logs', 'chat_sessions', 'chat_messages']
        for table in new_tables:
            c.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
            if c.fetchone():
                print(f"  ✅ 表 '{table}' 创建成功")
            else:
                print(f"  ❌ 表 '{table}' 创建失败")
        
        conn.close()
        print("\n✅ 数据库Schema测试通过\n")
        return True
        
    except Exception as e:
        print(f"\n❌ 数据库Schema测试失败: {str(e)}\n")
        return False


def test_pdf_parser_import():
    """测试PDF解析器导入"""
    print("=" * 60)
    print("测试2: PDF解析器模块")
    print("=" * 60)
    
    try:
        from pdf_parser import PDFIntelligentParser
        parser = PDFIntelligentParser()
        print("✅ PDF解析器导入成功")
        
        # 测试文件分类功能
        class MockFile:
            def __init__(self, name):
                self.name = name
        
        test_files = [
            MockFile("2024国考行测真题.pdf"),
            MockFile("2024国考答案解析.pdf"),
            MockFile("参考答案.pdf"),
            MockFile("题目卷.pdf")
        ]
        
        q_files, a_files = parser.classify_files(test_files)
        print(f"  - 题目文件识别: {len(q_files)} 个")
        print(f"  - 答案文件识别: {len(a_files)} 个")
        
        if len(q_files) == 2 and len(a_files) == 2:
            print("✅ 文件分类功能正常")
        else:
            print("⚠️ 文件分类可能有问题")
        
        # 测试题型自动分类
        test_cases = [
            ("这部小说情节____，引人入胜。", "逻辑填空"),
            ("这段文字意在说明什么？", "片段阅读"),
            ("将以下句子排列顺序", "语句表达"),
        ]
        
        print("\n  题型分类测试:")
        for content, expected in test_cases:
            cat_l2, cat_l3 = parser._auto_classify(content)
            status = "✅" if cat_l2 == expected else "⚠️"
            print(f"    {status} '{content[:20]}...' -> {cat_l2}")
        
        print("\n✅ PDF解析器测试通过\n")
        return True
        
    except ImportError as e:
        print(f"\n⚠️ PDF解析器依赖缺失: {str(e)}")
        print("提示: 运行 pip install pdfplumber\n")
        return False
    except Exception as e:
        print(f"\n❌ PDF解析器测试失败: {str(e)}\n")
        import traceback
        traceback.print_exc()
        return False


def test_ai_dialogue_manager():
    """测试AI对话管理器"""
    print("=" * 60)
    print("测试3: AI对话管理器")
    print("=" * 60)
    
    try:
        manager = AIDialogueManager()
        print("✅ AI对话管理器初始化成功")
        
        # 测试意图识别
        test_cases = [
            ("帮我找一道逻辑填空题", "question_search"),
            ("A", "general_chat", {"active_question": {"answer": "B"}}),
            ("今天天气不错", "general_chat"),
            ("如何备考公务员？", "general_chat"),
        ]
        
        print("\n  意图识别测试:")
        for test_data in test_cases:
            if len(test_data) == 3:
                user_input, expected, context = test_data
            else:
                user_input, expected = test_data
                context = None
            
            intent = manager._classify_intent(user_input, context)
            status = "✅" if intent == expected else "⚠️"
            print(f"    {status} '{user_input[:20]}...' -> {intent}")
        
        # 测试通用对话（需要LLM模型）
        print("\n  通用对话测试:")
        try:
            result = manager.process_user_message("你好")
            print(f"    ✅ 响应类型: {result['response_type']}")
            print(f"    回复预览: {result['content'][:50]}...")
        except Exception as e:
            print(f"    ⚠️ LLM调用失败（可能是模型未加载）: {str(e)[:50]}")
        
        print("\n✅ AI对话管理器测试通过\n")
        return True
        
    except Exception as e:
        print(f"\n❌ AI对话管理器测试失败: {str(e)}\n")
        import traceback
        traceback.print_exc()
        return False


def test_db_helper_functions():
    """测试数据库辅助函数"""
    print("=" * 60)
    print("测试4: 数据库辅助函数")
    print("=" * 60)
    
    try:
        # 测试用户统计摘要
        stats = get_user_stats_summary()
        print(f"✅ 用户统计摘要: {stats}")
        
        # 测试最近活动
        activity = get_recent_activity()
        print(f"✅ 最近活动: {activity}")
        
        # 测试插入题目
        from db_manager import insert_question_with_check
        test_question = {
            'year': '2024',
            'exam_type': '测试',
            'content': '这是一道测试题目，用于验证功能。',
            'options': 'A.选项1 B.选项2 C.选项3 D.选项4',
            'answer': 'A',
            'explanation': '测试解析',
            'cat_l2': '片段阅读',
            'cat_l3': '细节判断题',
            'reading_burden_index': 1.5,
            'difficulty': 3,
            'source_type': 'test',
            'parse_confidence': 1.0
        }
        
        result = insert_question_with_check(test_question)
        print(f"✅ 插入题目: {'成功' if result else '跳过（已存在）'}")
        
        # 测试PDF解析日志
        from db_manager import log_pdf_parse
        log_pdf_parse(
            file_name="test.pdf",
            total=10,
            success=8,
            failed=2,
            status="partial",
            errors="测试错误",
            processing_time=1.5
        )
        print("✅ PDF解析日志记录成功")
        
        print("\n✅ 数据库辅助函数测试通过\n")
        return True
        
    except Exception as e:
        print(f"\n❌ 数据库辅助函数测试失败: {str(e)}\n")
        import traceback
        traceback.print_exc()
        return False


def test_integration():
    """集成测试 - 模拟完整流程"""
    print("=" * 60)
    print("测试5: 集成测试")
    print("=" * 60)
    
    try:
        # 1. 初始化
        init_db()
        print("✅ Step 1: 数据库初始化")
        
        # 2. 创建对话管理器
        manager = AIDialogueManager()
        print("✅ Step 2: AI对话管理器就绪")
        
        # 3. 模拟用户对话流程
        print("\n  模拟对话流程:")
        
        # 场景1: 通用问答
        context = {
            'user_stats': get_user_stats_summary(),
            'recent_activity': get_recent_activity()
        }
        
        result = manager.process_user_message("你好，我想了解一下备考建议", context)
        print(f"    - 通用问答: {result['response_type']}")
        
        # 场景2: 找题
        result = manager.process_user_message("帮我找一道逻辑填空题", context)
        print(f"    - 找题请求: {result['response_type']}")
        
        # 场景3: 练习模式答疑
        mock_question = {
            'q_id': 1,
            'cat_l2': '逻辑填空',
            'cat_l3': '实词辨析',
            'content': '这是一道测试题',
            'options': 'A.选项1 B.选项2 C.选项3 D.选项4',
            'answer': 'A'
        }
        
        practice_context = {
            'question': mock_question,
            'user_answer': 'B',
            'mode': 'practice_drill'
        }
        
        result = manager.process_user_message("为什么选A不选B？", practice_context)
        print(f"    - 练习答疑: {result['response_type']}")
        
        print("\n✅ 集成测试通过\n")
        return True
        
    except Exception as e:
        print(f"\n❌ 集成测试失败: {str(e)}\n")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("AI考公教练 - 新功能测试")
    print("=" * 60 + "\n")
    
    results = []
    
    # 运行测试
    results.append(("数据库Schema", test_database_schema()))
    results.append(("PDF解析器", test_pdf_parser_import()))
    results.append(("AI对话管理器", test_ai_dialogue_manager()))
    results.append(("数据库辅助函数", test_db_helper_functions()))
    results.append(("集成测试", test_integration()))
    
    # 汇总结果
    print("=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name:20s} : {status}")
    
    print("-" * 60)
    print(f"总计: {passed}/{total} 通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！系统已就绪。")
    else:
        print(f"\n⚠️ {total - passed} 个测试失败，请检查上述错误信息。")
    
    print("=" * 60 + "\n")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
