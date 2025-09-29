"""
Vanna SQL生成器插件包
"""

__version__ = "1.0.0"
__author__ = "Vanna SQL Generator Team"
__description__ = "基于Vanna框架和向量数据库的智能SQL生成工具"

# 导入主要类和函数
try:
    from .core.vanna_sql_generator import VannaSQLGenerator
    from .core.knowledge_parts_manager import KnowledgePartsManager
    from .core.field_info_manager import FieldInfoManager
    from .core.model_manager import ModelManager, ModelProvider
    from .utils.installer import install_dependencies, setup_environment
    
    __all__ = [
        'VannaSQLGenerator',
        'KnowledgePartsManager',
        'FieldInfoManager',
        'ModelManager',
        'ModelProvider',
        'install_dependencies',
        'setup_environment'
    ]
except ImportError as e:
    # 如果导入失败，提供基本信息
    print(f"警告: 部分模块导入失败: {e}")
    __all__ = []

def get_version():
    """获取版本信息"""
    return __version__

def get_info():
    """获取插件信息"""
    return {
        "name": "vanna-sql-generator",
        "version": __version__,
        "description": __description__,
        "author": __author__
    }

