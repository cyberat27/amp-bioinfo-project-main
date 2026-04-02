import pandas as pd
import numpy as np

def custom_filter(df):
    """
    筛选符合理化要求的抗菌肽序列
    筛选标准：
    1. 长度：15-30个氨基酸
    2. 净电荷：+2到+6
    3. 疏水性：GRAVY指数0.2-0.8
    4. 等电点：8.0-10.5
    5. 分子量：1500-3500 Da
    6. 不稳定性指数：<40（稳定）
    7. 脂肪族指数：>70
    8. 无半胱氨酸（避免二硫键形成）
    """
    
    # 确保所有必要的列都存在
    required_cols = ['sequence', 'length', 'charge', 'gravy', 'pI', 'molecular_weight', 
                    'instability_index', 'aliphatic_index', 'cysteine_count']
    
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"缺少必要的列: {col}")
    
    # 筛选条件
    mask = (
        (df['length'] >= 15) & (df['length'] <= 30) &  # 长度15-30
        (df['charge'] >= 2) & (df['charge'] <= 6) &    # 净电荷+2到+6
        (df['gravy'] >= 0.2) & (df['gravy'] <= 0.8) &  # 疏水性0.2-0.8
        (df['pI'] >= 8.0) & (df['pI'] <= 10.5) &       # 等电点8.0-10.5
        (df['molecular_weight'] >= 1500) & (df['molecular_weight'] <= 3500) &  # 分子量1500-3500
        (df['instability_index'] < 40) &               # 不稳定性指数<40（稳定）
        (df['aliphatic_index'] > 70) &                 # 脂肪族指数>70
        (df['cysteine_count'] == 0)                    # 无半胱氨酸
    )
    
    # 返回筛选后的数据
    filtered_df = df[mask].copy()
    
    # 添加筛选通过标志
    filtered_df['filter_passed'] = True
    
    # 计算筛选通过率
    pass_rate = len(filtered_df) / len(df) * 100 if len(df) > 0 else 0
    print(f"原始序列数: {len(df)}")
    print(f"筛选后序列数: {len(filtered_df)}")
    print(f"筛选通过率: {pass_rate:.2f}%")
    
    # 显示筛选统计信息
    if len(filtered_df) > 0:
        print("\n筛选后序列的统计信息:")
        print(f"平均长度: {filtered_df['length'].mean():.2f}")
        print(f"平均净电荷: {filtered_df['charge'].mean():.2f}")
        print(f"平均疏水性: {filtered_df['gravy'].mean():.2f}")
        print(f"平均等电点: {filtered_df['pI'].mean():.2f}")
        print(f"平均分子量: {filtered_df['molecular_weight'].mean():.2f}")
    
    return filtered_df