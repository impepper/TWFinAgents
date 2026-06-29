import os
from datetime import datetime
from typing import List, Dict, Optional

class EvolutionManager:
    """
    進化管理器 (Evolution Manager)
    負責維護 Agent 的長短期進化記憶 (Evolution.md)。
    """

    def __init__(self, agents_dir: Optional[str] = None):
        self.agents_dir = agents_dir or "agents"

    def _get_evolution_path(self, agent_name: str) -> str:
        agent_path = os.path.join(self.agents_dir, agent_name)
        os.makedirs(agent_path, exist_ok=True)
        return os.path.join(agent_path, "Evolution.md")

    def load_evolution(self, agent_name: str) -> Dict[str, List[str]]:
        """
        載入 Agent 的進化檔案 (支援新舊格式)
        """
        path = self._get_evolution_path(agent_name)
        data = {
            "lessons": [],
            "rules": []
        }

        if not os.path.exists(path):
            self._initialize_evolution_file(path, agent_name)
            return data

        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        current_section = None
        for line in lines:
            line = line.strip()
            # 支援新格式標題
            if "## 歷史教訓" in line or "Historical Lessons" in line:
                current_section = "lessons"
                continue
            elif "## 推薦規則" in line or "Applied Rules" in line:
                current_section = "rules"
                continue
            
            # 支援舊格式標題 (### YYYY-MM-DD: [Ticker])
            if line.startswith("### "):
                current_section = "lessons"
                header_content = line[4:].strip()
                data["lessons"].append(f"[Legacy Record] {header_content}")
                continue

            if current_section:
                if line.startswith("- "):
                    content = line[2:].strip()
                    data[current_section].append(content)
                elif line and not line.startswith("#"):
                    # 處理非清單格式的內容 (舊格式的描述)
                    data[current_section].append(line)
        
        return data

    def add_lesson(self, agent_name: str, lesson: str, ticker: str = "N/A"):
        """
        新增一條歷史教訓
        """
        path = self._get_evolution_path(agent_name)
        date_str = datetime.now().strftime("%Y-%m-%d")
        new_entry = f"- [{date_str}] [{ticker}] {lesson}"
        
        if not os.path.exists(path):
            self._initialize_evolution_file(path, agent_name)
            
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
            
        # 如果檔案中沒有「## 歷史教訓」標題，則追加一個
        if "## 歷史教訓" not in content and "Historical Lessons" not in content:
            with open(path, "a", encoding="utf-8") as f:
                f.write("\n\n## 歷史教訓 (Historical Lessons)\n")
                f.write(new_entry + "\n")
        else:
            # 找到標題並插入
            lines = content.splitlines()
            new_lines = []
            found = False
            for line in lines:
                new_lines.append(line)
                if ("## 歷史教訓" in line or "Historical Lessons" in line) and not found:
                    new_lines.append(new_entry)
                    found = True
            
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(new_lines) + "\n")
        
        print(f"[EvolutionManager] Added lesson for {agent_name} to {path}")

    def _initialize_evolution_file(self, path: str, agent_name: str):
        content = f"""# Evolution - {agent_name}

## 歷史教訓 (Historical Lessons)

## 推薦規則 (Applied Rules)
"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[EvolutionManager] Initialized {path}")
