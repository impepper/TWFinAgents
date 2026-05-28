import re
import os

def sanitize_report(filepath: str):
    """
    清除報告中的 [[NATIVE_LLM_REQUEST: ...]] 標籤。
    """
    if not os.path.exists(filepath):
        return None

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # 使用非貪婪模式匹配，並處理可能的嵌套或殘留
    # 這裡使用更強大的正則來確保清除所有 NATIVE_LLM_REQUEST 區塊
    sanitized_content = re.sub(r'\[\[NATIVE_LLM_REQUEST:.*?\]\]', '', content, flags=re.DOTALL)
    
    # 再次檢查是否有遺漏的半截標籤 (針對極端情況)
    sanitized_content = re.sub(r'\[\[NATIVE_LLM_REQUEST:.*', '', sanitized_content, flags=re.DOTALL)
    
    # 清理多餘的空行
    sanitized_content = re.sub(r'\n{3,}', '\n\n', sanitized_content)
    
    # 清理殘留的 Python 對象字符串 (如有)
    sanitized_content = re.sub(r"AnalystOutput\(.*?\)", "", sanitized_content, flags=re.DOTALL)
    sanitized_content = re.sub(r"SentimentOutput\(.*?\)", "", sanitized_content, flags=re.DOTALL)
    sanitized_content = re.sub(r"IndustryOutput\(.*?\)", "", sanitized_content, flags=re.DOTALL)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(sanitized_content)
    
    return sanitized_content

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        path = sys.argv[1]
        result = sanitize_report(path)
        if result is not None:
            print(f"Sanitized: {path}")
        else:
            print(f"File not found: {path}")
