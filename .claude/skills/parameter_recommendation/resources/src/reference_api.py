import os
import logging
from openai import OpenAI
from dotenv import load_dotenv

# ================= 配置区域 =================
# 优先级: 环境变量 > 项目 .env > 默认值
# 支持的环境变量:
#   LLM_API_KEY
#   LLM_BASE_URL (OpenAI 兼容格式)
#   LLM_MODEL
#   EMBEDDING_MODEL
#   MINMAX_API_KEY (minmax 专用)
#   MINMAX_BASE_URL (minmax 专用)

def find_project_root():
    """查找项目根目录，向上查找 .env 文件"""
    current = os.getcwd()
    while current:
        env_path = os.path.join(current, ".env")
        if os.path.exists(env_path):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None

project_root = find_project_root()
if project_root:
    project_env = os.path.join(project_root, ".env")
    load_dotenv(project_env)
    print(f"从项目配置加载: {project_env}")
else:
    load_dotenv()

def get_env_with_fallback(var_name, project_fallback, default):
    """优先从环境变量读取，否则从项目 .env 读取，最后使用默认值"""
    env_val = os.getenv(var_name)
    if env_val:
        return env_val
    if project_root:
        project_env_path = os.path.join(project_root, ".env")
        if os.path.exists(project_env_path):
            with open(project_env_path, 'r') as f:
                for line in f:
                    if line.strip().startswith(f"{var_name}="):
                        return line.split("=", 1)[1].strip()
    return default

API_KEY = get_env_with_fallback("LLM_API_KEY", None, "sk-xxx")
BASE_URL = get_env_with_fallback("LLM_BASE_URL", None, "https://api.siliconflow.cn/v1")
MINMAX_API_KEY = get_env_with_fallback("MINMAX_API_KEY", None, "")
MINMAX_BASE_URL = get_env_with_fallback("MINMAX_BASE_URL", None, "https://api.minimax.chat/v1")
MINMAX_MODEL = get_env_with_fallback("MINMAX_MODEL", None, "abab6.5s-chat")

EMBEDDING_MODEL = get_env_with_fallback("EMBEDDING_MODEL", None, "BAAI/bge-large-zh-v1.5")
LLM_MODEL = get_env_with_fallback("LLM_MODEL", None, "gpt-4o-mini")

USE_MINMAX = os.getenv("USE_MINMAX", "false").lower() == "true"

if USE_MINMAX and MINMAX_API_KEY:
    print(f"使用 minmax API: {MINMAX_BASE_URL}, Model: {MINMAX_MODEL}")
    client = OpenAI(api_key=MINMAX_API_KEY, base_url=MINMAX_BASE_URL)
else:
    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    print(f"使用通用 API: {BASE_URL}, Model: {LLM_MODEL}")
logger = logging.getLogger(__name__)

def get_embedding(text):
    """
    [Embedding] 输入文本，返回向量 (List[float])
    """
    if not text or not isinstance(text, str):
        return None

    # 预处理：将换行符替换为空格
    text = text.replace("\n", " ")

    try:
        response = client.embeddings.create(
            input=[text],
            model=EMBEDDING_MODEL,
            encoding_format="float"
        ) # 获取embedding的方式
        return response.data[0].embedding
    except Exception as e:
        print(f"Embedding API Error: {e}")
        return None

def get_chat_response(prompt, system_prompt="你是一个有用的助手。", temperature=0.7, think_budget=4096, max_tokens=8192):
    """
    [LLM] 输入提示词，返回模型回复文本
    
    参数:
        prompt (str): 用户的输入
        system_prompt (str): 系统设定
        temperature (float): 随机性 (0-1)
    """
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt}
    ]
    logger.info("======= 提示词 ========")
    logger.info(messages)

    try:
        if USE_MINMAX and MINMAX_API_KEY:
            model = MINMAX_MODEL
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
        else:
            model = LLM_MODEL
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                extra_body={
                    "thinking_budget": think_budget,
                    "min_p": 0.05
                }
            )
        # 友好日志：元信息 + 内容预览
        try:
            usage = getattr(response, "usage", None)
            choice0 = response.choices[0]
            logger.info(
                "LLM resp meta: finish=%s, prompt_tokens=%s, completion_tokens=%s, total_tokens=%s",
                choice0.finish_reason,
                getattr(usage, "prompt_tokens", None),
                getattr(usage, "completion_tokens", None),
                getattr(usage, "total_tokens", None),
            )
        except Exception:
            logger.info("LLM resp meta: (unavailable)")

        # 获取回复内容或 reasoning_content 兜底
        message = response.choices[0].message
        content = getattr(message, "content", None)
        reasoning = getattr(message, "reasoning_content", None)
        if reasoning:
            r_preview = str(reasoning)
            logger.info("======== 推理过程 ========")
            logger.info(r_preview)
            # input("按回车键继续...")
            # logger.info("LLM reasoning preview: %s", r_preview[:400].replace("\n", "\\n"))
        if content:
            preview = str(content)
            logger.info("======== 最终回答 ========")
            logger.info(preview)
            # logger.info("LLM content preview: %s", preview[:400].replace("\n", "\\n"))
        if (not content or not str(content).strip()) and reasoning:
            logger.info("LLM content为空，使用reasoning_content兜底")
            content = reasoning

        return content

    except Exception as e:
        print(f"LLM API Error: {e}")
        return None

# ================= 测试代码 =================
if __name__ == "__main__":
    print("-" * 30)
    print("1. 测试 Embedding...")
    vec = get_embedding("测试文本")
    if vec:
        print(f"Embedding 成功! 维度: {len(vec)}")
    else:
        print("Embedding 失败")

    print("-" * 30)
    print(f"2. 测试 LLM ({LLM_MODEL})...")
    answer = get_chat_response("中国的陶瓷材料发展历史简述", system_prompt="你是一个材料学专家")
    
    if answer:
        print("LLM 回复成功:")
        print(answer[:200] + "...") # 只打印前200个字预览
    else:
        print("LLM 回复失败")
    print("-" * 30)
