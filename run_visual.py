#!/usr/bin/env python3
"""
SuiSui 可视化工作流程入口
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.visual_bot import run_visual_workflow

def main():
    # 要发送的推文内容
    tweet_text = "hello，疯狂星期四 - 来自碎碎"
    
    print("[SuiSui] 启动可视化工作流程")
    print("-" * 60)
    
    # 运行可视化流程（有界面模式）
    success = run_visual_workflow(tweet_text, headless=False)
    
    if success:
        print("\n[OK] 工作流程完成！")
    else:
        print("\n[X] 工作流程失败")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
