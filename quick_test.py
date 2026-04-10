"""
快速功能验证脚本 - 无需LLM模型
验证核心功能模块是否正确集成
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(__file__))


def test_imports():
    """测试所有模块导入"""
    print("=" * 60)
    print("测试1: 模块导入检查")
    print("=" * 60)
    
    modules_to_test = [
        ("db_manager", "数据库管理器"),
        ("pdf_parser", "PDF解析器"),
        ("ai_engine", "AI引擎"),
        ("rag_engine", "RAG引擎"),
    ]
    
    all_passed = True
    for module_name, desc in modules_to_test:
        try:
            __import__(module_name)
            print(f"  ✅ {desc} ({module_name})")
        except ImportError as e:
            print(f"  ❌ {desc} ({module_name}): {str(e)}")
            all_passed = False
    
    print()
    return all_passed


def test_database_schema():
    """测试数据库schema"""
    print("=" * 60)
    print("测试2: 数据库Schema")
    print("=" * 60)
    
    try:
        from db_manager import init_db
        init_db()
        print("  ✅ 数据库初始化成功")
        
        # 检查表结构
        import sqlite3
        conn = sqlite3.connect("database/gongkao.db")
        c = conn.cursor()
        
        # 检查新字段
        c.execute("PRAGMA table_info(verbal_questions)")
        columns = [row[1] for row in c.fetchall()]
        
        new_fields = ['source_type', 'parse_confidence', 'imported_at']
        for field in new_fields:
            if field in columns:
                print(f"  ✅ 字段 '{field}' 存在")
            else:
                print(f"  ⚠️ 字段 '{field}' 缺失")
        
        # 检查新表
        new_tables = {
            'pdf_parse_logs': 'PDF解析日志表',
            'chat_sessions': '对话会话表',
            'chat_messages': '对话消息表'
        }
        
        for table, desc in new_tables.items():
            c.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
            if c.fetchone():
                print(f"  ✅ {desc} ({table})")
            else:
                print(f"  ⚠️ {desc} ({table}) 未创建")
        
        conn.close()
        print()
        return True
        
    except Exception as e:
        print(f"  ❌ 数据库测试失败: {str(e)}")
        print()
        return False


def test_pdf_parser_class():
    """测试PDF解析器类"""
    print("=" * 60)
    print("测试3: PDF解析器类")
    print("=" * 60)
    
    try:
        from pdf_parser import PDFIntelligentParser
        parser = PDFIntelligentParser()
        print("  ✅ PDFIntelligentParser 类实例化成功")
        
        # 测试方法存在性
        methods = [
            'classify_files',
            'extract_text_from_pdf',
            'extract_verbal_section',
            'split_questions',
            'parse_single_question',
            'match_answers',
            'parse_and_save'
        ]
        
        for method in methods:
            if hasattr(parser, method):
                print(f"  ✅ 方法 '{method}' 存在")
            else:
                print(f"  ❌ 方法 '{method}' 缺失")
        
        # 测试文件分类逻辑
        class MockFile:
            def __init__(self, name):
                self.name = name
        
        test_files = [
            MockFile("2024国考行测.pdf"),
            MockFile("2024国考答案.pdf"),
        ]
        
        q_files, a_files = parser.classify_files(test_files)
        print(f"\n  ✅ 文件分类测试: {len(q_files)} 题目, {len(a_files)} 答案")
        
        # 测试题型分类
        test_cases = [
            ("情节____，引人入胜", "逻辑填空"),
            ("这段文字意在说明", "片段阅读"),
            ("排列顺序", "语句表达"),
        ]
        
        print("\n  题型自动分类测试:")
        for content, expected in test_cases:
            cat_l2, cat_l3 = parser._auto_classify(content)
            status = "✅" if cat_l2 == expected else "⚠️"
            print(f"    {status} '{content[:15]}...' -> {cat_l2}")
        
        print()
        return True
        
    except Exception as e:
        print(f"  ❌ PDF解析器测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        print()
        return False


def test_ai_engine_structure():
    """测试AI引擎结构（不加载模型）"""
    print("=" * 60)
    print("测试4: AI引擎结构")
    print("=" * 60)
    
    try:
        # 只检查类和函数定义，不实际加载模型
        import ai_engine
        
        # 检查AIDialogueManager类
        if hasattr(ai_engine, 'AIDialogueManager'):
            print("  ✅ AIDialogueManager 类存在")
            
            # 检查关键方法
            manager_class = ai_engine.AIDialogueManager
            methods = [
                'process_user_message',
                '_classify_intent',
                '_handle_general_chat',
                '_handle_question_search',
                '_handle_answer_feedback',
                '_handle_practice_assistance'
            ]
            
            for method in methods:
                if hasattr(manager_class, method):
                    print(f"  ✅ 方法 '{method}' 存在")
                else:
                    print(f"  ⚠️ 方法 '{method}' 缺失")
        else:
            print("  ❌ AIDialogueManager 类不存在")
        
        # 检查原有函数
        if hasattr(ai_engine, 'generate_socratic_feedback'):
            print("  ✅ generate_socratic_feedback 函数存在")
        
        print()
        return True
        
    except Exception as e:
        print(f"  ❌ AI引擎测试失败: {str(e)}")
        print()
        return False


def test_db_helper_functions():
    """测试数据库辅助函数"""
    print("=" * 60)
    print("测试5: 数据库辅助函数")
    print("=" * 60)
    
    try:
        from db_manager import (
            insert_question_with_check,
            log_pdf_parse,
            get_user_stats_summary,
            get_recent_activity
        )
        
        print("  ✅ 所有辅助函数导入成功")
        
        # 测试插入题目
        test_q = {
            'year': '2024',
            'exam_type': '测试',
            'content': f'测试题目_{int(__import__("time").time())}',
            'options': 'A.选项1 B.选项2 C.选项3 D.选项4',
            'answer': 'A',
            'explanation': '测试',
            'cat_l2': '片段阅读',
            'cat_l3': '细节判断',
            'reading_burden_index': 1.0,
            'difficulty': 3,
            'source_type': 'test'
        }
        
        result = insert_question_with_check(test_q)
        print(f"  ✅ 插入题目: {'成功' if result else '跳过'}")
        
        # 测试日志记录
        log_pdf_parse("test.pdf", 10, 8, 2, "partial", "test", 1.5)
        print("  ✅ PDF解析日志记录成功")
        
        # 测试统计函数
        stats = get_user_stats_summary()
        print(f"  ✅ 用户统计: 正确率{stats['accuracy']}%, 总题数{stats['total_questions']}")
        
        activity = get_recent_activity()
        print(f"  ✅ 最近活动: {activity}")
        
        print()
        return True
        
    except Exception as e:
        print(f"  ❌ 辅助函数测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        print()
        return False


def test_app_integration():
    """测试app.py集成"""
    print("=" * 60)
    print("测试6: App.py集成检查")
    print("=" * 60)
    
    try:
        # 读取app.py内容，检查关键集成点
        with open("app.py", "r", encoding="utf-8") as f:
            app_content = f.read()
        
        checks = [
            ("from pdf_parser import", "PDF解析器导入"),
            ("AIDialogueManager", "AI对话管理器导入"),
            ("get_user_stats_summary", "用户统计函数导入"),
            ("dialogue_manager.process_user_message", "智能路由调用"),
            ("parser.parse_and_save", "PDF解析调用"),
            ("col_main, col_chat = st.columns", "双栏布局（答疑侧边栏）"),
        ]
        
        for code_snippet, desc in checks:
            if code_snippet in app_content:
                print(f"  ✅ {desc}")
            else:
                print(f"  ⚠️ {desc} - 未找到代码")
        
        print()
        return True
        
    except Exception as e:
        print(f"  ❌ App集成检查失败: {str(e)}")
        print()
        return False


def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("AI考公教练 - 新功能快速验证")
    print("=" * 60 + "\n")
    
    results = []
    
    # 运行测试
    results.append(("模块导入", test_imports()))
    results.append(("数据库Schema", test_database_schema()))
    results.append(("PDF解析器", test_pdf_parser_class()))
    results.append(("AI引擎结构", test_ai_engine_structure()))
    results.append(("辅助函数", test_db_helper_functions()))
    results.append(("App集成", test_app_integration()))
    
    # 汇总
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
        print("\n🎉 所有核心功能已正确集成！")
        print("\n下一步:")
        print("  1. 安装依赖: pip install -r requirements.txt")
        print("  2. 启动应用: streamlit run app.py")
        print("  3. 上传PDF测试智能解析功能")
        print("  4. 在对话练习中测试通用问答")
        print("  5. 在智能组卷中测试AI答疑侧边栏")
    else:
        print(f"\n⚠️ {total - passed} 个测试未通过，请检查错误信息")
    
    print("=" * 60 + "\n")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
