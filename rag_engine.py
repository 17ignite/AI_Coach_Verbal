import os
# 【新增】强制让 transformers 库闭嘴，只输出严重错误(error)，屏蔽所有警告(warning)
os.environ["TRANSFORMERS_VERBOSITY"] = "error"

import warnings
# 【新增】忽略 Python 的所有 UserWarning 级别警告
warnings.filterwarnings("ignore")
import chromadb
import sqlite3
from chromadb.utils import embedding_functions

chroma_client = chromadb.PersistentClient(path="database/chroma_db")

# 【核心修改】：直接使用本地相对路径加载模型
# 假设你复制过来的文件夹名字就叫 'text2vec-base-chinese'
# 并且它和 rag_engine.py 在同一个大目录下
embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="./text2vec-base-chinese")

collection = chroma_client.get_or_create_collection(name="verbal_q_bank", embedding_function=embed_fn)

def sync_db_to_vector():
    """将 SQLite 的题目同步到向量库"""
    conn = sqlite3.connect("database/gongkao.db")
    c = conn.cursor()
    c.execute("SELECT q_id, content, cat_l2, cat_l3 FROM verbal_questions")
    rows = c.fetchall()
    conn.close()

    if not rows: return

    ids, docs, metas = [], [], []
    for row in rows:
        ids.append(str(row[0]))
        docs.append(row[1])
        metas.append({"cat_l2": row[2], "cat_l3": row[3]})

    collection.upsert(documents=docs, metadatas=metas, ids=ids)
    print(f"✅ 向量库同步完成！共同步 {len(rows)} 道题目")

def remove_from_vector(q_id):
    """从向量库移除题目"""
    try:
        collection.delete(ids=[str(q_id)])
        print(f"✅ 已从向量库移除题目 {q_id}")
    except Exception as e:
        print(f"⚠️ 向量库移除失败: {e}")

def fuzzy_search_question(query_text, top_k=1):
    """自然语言找题（升级版：中文向量 + 智能降级全库扫描）"""
    # 1. 先尝试高精度的中文向量检索
    try:
        results = collection.query(query_texts=[query_text], n_results=top_k)
        if results['ids'] and results['ids'][0]:
            return int(results['ids'][0][0])
    except Exception as e:
        print(f"向量检索失败，降级为纯文本检索: {e}")

    # 2. 如果向量检索没找到，启动智能暴力扫描
    conn = sqlite3.connect("database/gongkao.db")
    c = conn.cursor()
    c.execute("SELECT q_id, content FROM verbal_questions")
    all_qs = c.fetchall()
    conn.close()

    stop_words = "帮我找一下道题有关涉及到提到关键字的了是啊呢"
    clean_query = "".join([char for char in query_text if char not in stop_words])

    best_match_id = None
    max_overlap = 0

    for q_id, content in all_qs:
        overlap = sum(1 for char in clean_query if char in content)
        if overlap > max_overlap and overlap >= 3:
            max_overlap = overlap
            best_match_id = q_id

    return best_match_id

def get_isomorphic_questions(q_id, cat_l3, top_k=3):
    """获取同构题 (举一反三) - 基于相同三级考点"""
    from db_manager import get_questions_by_criteria
    questions = get_questions_by_criteria(cat_l3=cat_l3, exclude_ids=[q_id], limit=top_k)
    return [q['q_id'] for q in questions]


# 【新增函数】：用于在题库管理中删除题目时同步删除向量
def remove_from_vector(q_id):
    try:
        collection.delete(ids=[str(q_id)])
        print(f"✅ 已从向量库移除题目 {q_id}")
    except Exception as e:
        print(f"⚠️ 向量库移除失败: {e}")