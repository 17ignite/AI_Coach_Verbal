import os
# 强制接管底层网络请求，指向国内镜像源
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1" 

from huggingface_hub import snapshot_download

print("🚀 开始【精准过滤版】镜像加速下载...")
snapshot_download(
    repo_id="sentence-transformers/all-MiniLM-L6-v2",
    local_dir="./models/all-MiniLM-L6-v2",
    resume_download=True, 
    max_workers=8,
    # 核心杀招：把所有没用的 ONNX、TensorFlow 和苹果专属格式全部拉黑！
    ignore_patterns=["*.onnx", "*.onnx_data", "*.h5", "*.rust_model", "*.msgpack", "*.ot"] 
)
print("✅ 核心文件下载彻底完成！")