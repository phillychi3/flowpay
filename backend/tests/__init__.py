"""
測試套件初始化
"""

import sys
from pathlib import Path

# 將 backend 目錄加入 Python path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))
