"""
系统测试脚本 - 验证所有核心功能是否正常
"""
import sqlite3
import sys

def test_database():
    """测试数据库连接和数据"""
    print("=" * 60)
    print("测试1: 数据库检查")
    print("=" * 60)
    
    try:
        conn = sqlite3.connect("database/gongkao.db")
        c = conn.cursor()
        
        # 检查题目数量
        c.execute("SELECT COUNT(*) FROM verbal_questions")
        count = c.fetchone()[0]
        print(f"✅ 题目总数: {count}")
        
        if count < 10:
            print("⚠️  警告: 题目数量不足，建议运行 seed_data.py")
            return False
        
        # 检查分类覆盖
        c.execute("SELECT DISTINCT cat_l2 FROM verbal_questions")
        l2_cats = [r[0] for r in c.fetchall()]
        print(f"✅ 二级分类: {', '.join(l2_cats)}")
        
        c.execute("SELECT DISTINCT cat_l3 FROM verbal_questions")
        l3_cats = [r[0] for r in c.fetchall()]
        print(f"✅ 三级分类: {', '.join(l3_cats)}")
        
        # 检查表结构
        c.execute("PRAGMA table_info(verbal_questions)")
        columns = [r[1] for r in c.fetchall()]
        required_cols = ['q_id', 'year', 'exam_type', 'content', 'options', 
                        'answer', 'cat_l2', 'cat_l3', 'difficulty']
        
        missing = [col for col in required_cols if col not in columns]
        if missing:
            print(f"❌ 缺少字段: {missing}")
            return False
        
        print(f"✅ 表结构完整")
        
        # 检查错题本表
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='wrong_questions'")
        if c.fetchone():
            print("✅ 错题本表已创建")
        else:
            print("❌ 错题本表不存在")
            return False
        
        conn.close()
        print("\n✅ 数据库测试通过!\n")
        return True
        
    except Exception as e:
        print(f"❌ 数据库测试失败: {e}")
        return False

def test_dependencies():
    """测试依赖库是否安装"""
    print("=" * 60)
    print("测试2: 依赖库检查")
    print("=" * 60)
    
    required_libs = [
        ('streamlit', 'Streamlit'),
        ('pandas', 'Pandas'),
        ('plotly', 'Plotly'),
        ('chromadb', 'ChromaDB'),
    ]
    
    all_ok = True
    for lib_name, display_name in required_libs:
        try:
            __import__(lib_name)
            print(f"✅ {display_name} 已安装")
        except ImportError:
            print(f"❌ {display_name} 未安装")
            all_ok = False
    
    if all_ok:
        print("\n✅ 依赖库测试通过!\n")
    else:
        print("\n❌ 请运行: pip install streamlit pandas plotly chromadb sentence-transformers\n")
    
    return all_ok

def test_config_files():
    """测试配置文件"""
    print("=" * 60)
    print("测试3: 配置文件检查")
    print("=" * 60)
    
    import os
    import json
    
    files_to_check = [
        ('verbal_ratio.json', '题型比例配置'),
        ('question_type_taxonomy.json', '题型分类体系'),
    ]
    
    all_ok = True
    for filename, description in files_to_check:
        if os.path.exists(filename):
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    json.load(f)
                print(f"✅ {description} ({filename}) 存在且格式正确")
            except json.JSONDecodeError:
                print(f"❌ {description} ({filename}) JSON格式错误")
                all_ok = False
        else:
            print(f"❌ {description} ({filename}) 不存在")
            all_ok = False
    
    if all_ok:
        print("\n✅ 配置文件测试通过!\n")
    else:
        print("\n⚠️  部分配置文件缺失或格式错误\n")
    
    return all_ok

def test_db_functions():
    """测试数据库函数"""
    print("=" * 60)
    print("测试4: 数据库函数检查")
    print("=" * 60)
    
    try:
        from db_manager import (
            get_user_stats, get_detailed_stats, 
            generate_practice_report, add_to_wrong_book,
            get_due_review_questions, get_questions_by_criteria
        )
        print("✅ 所有数据库函数导入成功")
        
        # 测试获取统计
        stats = get_user_stats()
        print(f"✅ get_user_stats() 正常工作 (返回 {len(stats)} 行)")
        
        detailed = get_detailed_stats()
        print(f"✅ get_detailed_stats() 正常工作 (返回 {len(detailed)} 行)")
        
        # 测试题目筛选
        questions = get_questions_by_criteria(cat_l2="逻辑填空", limit=5)
        print(f"✅ get_questions_by_criteria() 正常工作 (找到 {len(questions)} 题)")
        
        print("\n✅ 数据库函数测试通过!\n")
        return True
        
    except Exception as e:
        print(f"❌ 数据库函数测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_rag_engine():
    """测试RAG引擎"""
    print("=" * 60)
    print("测试5: RAG引擎检查")
    print("=" * 60)
    
    try:
        from rag_engine import fuzzy_search_question, get_isomorphic_questions
        print("✅ RAG引擎模块导入成功")
        
        # 注意: 这里不实际执行搜索，因为可能需要加载模型
        print("⚠️  向量搜索功能需要加载embedding模型，请在应用中测试")
        print("\n✅ RAG引擎基本测试通过!\n")
        return True
        
    except Exception as e:
        print(f"❌ RAG引擎测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("\n" + "=" * 60)
    print("AI考公教练 - 系统完整性测试")
    print("=" * 60 + "\n")
    
    results = []
    
    # 运行所有测试
    results.append(("数据库", test_database()))
    results.append(("依赖库", test_dependencies()))
    results.append(("配置文件", test_config_files()))
    results.append(("数据库函数", test_db_functions()))
    results.append(("RAG引擎", test_rag_engine()))
    
    # 汇总结果
    print("=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name}: {status}")
    
    print(f"\n总计: {passed}/{total} 项测试通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！系统可以正常运行。")
        print("\n下一步: 运行 streamlit run app.py 启动应用")
        return 0
    else:
        print("\n⚠️  部分测试失败，请根据上述提示修复问题。")
        return 1

if __name__ == "__main__":
    sys.exit(main())
