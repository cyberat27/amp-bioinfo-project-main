"""
filter_v1.py - 序列长度筛选器
功能：只保留序列长度大于等于10的氨基酸多肽
"""

import pandas as pd
from typing import Dict, Any

def custom_filter(df: pd.DataFrame) -> pd.DataFrame:
    """
    自定义过滤函数：筛选序列长度大于等于10的氨基酸多肽
    
    参数:
    df: 包含序列数据的DataFrame，必须包含'sequence'列
    
    返回:
    过滤后的DataFrame
    """
    # 检查必要的列是否存在
    if 'sequence' not in df.columns:
        raise ValueError("DataFrame必须包含'sequence'列")
    
    # 计算序列长度
    df['sequence_length'] = df['sequence'].apply(len)
    
    # 筛选长度大于等于10的序列
    filtered_df = df[df['sequence_length'] >= 10].copy()
    
    # 可选：移除临时添加的列
    filtered_df = filtered_df.drop(columns=['sequence_length'], errors='ignore')
    
    # 输出筛选统计信息
    original_count = len(df)
    filtered_count = len(filtered_df)
    removed_count = original_count - filtered_count
    
    print(f"序列长度筛选报告:")
    print(f"原始序列数量: {original_count}")
    print(f"筛选后序列数量: {filtered_count}")
    print(f"移除序列数量: {removed_count}")
    print(f"移除比例: {removed_count/original_count*100:.2f}%")
    
    # 显示被移除序列的长度分布（如果有被移除的）
    if removed_count > 0:
        removed_df = df[df['sequence_length'] < 10]
        print(f"\n被移除序列的长度分布:")
        print(removed_df['sequence_length'].value_counts().sort_index())
    
    return filtered_df

# 测试函数（当直接运行脚本时执行）
if __name__ == "__main__":
    # 创建测试数据
    test_data = {
        'sequence': [
            'ACDEFGHIK',  # 长度9，会被移除
            'ACDEFGHIKL',  # 长度10，会保留
            'ACDEFGHIKLMNOPQRST',  # 长度18，会保留
            'ACDEF',  # 长度5，会被移除
            'ACDEFGHIKLMNOPQRSTUVWXYZ',  # 长度24，会保留
        ],
        'score': [0.8, 0.9, 0.95, 0.7, 0.92]
    }
    
    test_df = pd.DataFrame(test_data)
    print("测试数据:")
    print(test_df)
    print("\n" + "="*50 + "\n")
    
    # 应用筛选
    result_df = custom_filter(test_df)
    
    print("\n筛选结果:")
    print(result_df)