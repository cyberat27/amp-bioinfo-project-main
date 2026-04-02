import pandas as pd
import numpy as np
from typing import Dict, Any

def custom_filter(df: pd.DataFrame) -> pd.DataFrame:
    """
    第一版过滤脚本：从低活性序列中筛选有潜力的序列
    策略：多特征综合评分 + 模式识别
    """
    if len(df) == 0:
        return df
    
    # 创建副本避免修改原数据
    filtered_df = df.copy()
    
    # 基础筛选条件（相对宽松，因为初始活性低）
    # 1. 活性至少大于0.02（比上一轮稍高）
    # 2. 毒性控制在一定范围内
    # 3. 合理的物理化学特征
    
    mask = (
        (filtered_df['activity'] > 0.02) &
        (filtered_df['toxicity'] < 0.25) &
        (filtered_df['length'] >= 12) & (filtered_df['length'] <= 45) &
        (filtered_df['hydrophobicity'] >= 0.3) & (filtered_df['hydrophobicity'] <= 0.7)
    )
    
    filtered_df = filtered_df[mask].copy()
    
    if len(filtered_df) == 0:
        return filtered_df
    
    # 计算综合潜力评分
    # 活性权重最高，毒性负权重，其他特征适当考虑
    filtered_df['potential_score'] = (
        filtered_df['activity'] * 0.8 -  # 活性最重要
        filtered_df['toxicity'] * 0.4 +   # 毒性惩罚
        (1 - abs(filtered_df['hydrophobicity'] - 0.5)) * 0.1 +  # 适中疏水性
        np.clip(filtered_df['net_charge'], -3, 5) * 0.05  # 适当电荷
    )
    
    # 识别序列模式：计算氨基酸组成特征
    def analyze_aa_pattern(seq):
        """分析氨基酸模式"""
        if pd.isna(seq):
            return 0
        seq = str(seq)
        # 计算带正电氨基酸比例（Lys, Arg, His）
        pos_charged = sum(1 for aa in seq if aa in 'KRH')
        # 计算疏水性氨基酸比例（A, V, L, I, F, W, M）
        hydrophobic = sum(1 for aa in seq if aa in 'AVLIFWM')
        # 计算半胱氨酸比例（可能形成二硫键）
        cysteine = seq.count('C')
        
        return pos_charged/len(seq) * 0.3 + hydrophobic/len(seq) * 0.2 + min(cysteine, 3)/len(seq) * 0.1
    
    filtered_df['pattern_score'] = filtered_df['sequence'].apply(analyze_aa_pattern)
    
    # 最终评分：潜力评分 + 模式评分
    filtered_df['final_score'] = filtered_df['potential_score'] + filtered_df['pattern_score'] * 0.3
    
    # 按最终评分排序
    filtered_df = filtered_df.sort_values('final_score', ascending=False)
    
    # 输出统计信息
    print("=== 第一版过滤结果 ===")
    print(f"输入序列数: {len(df)}")
    print(f"过滤后序列数: {len(filtered_df)}")
    print(f"最高活性: {filtered_df['activity'].max() if len(filtered_df) > 0 else 0:.4f}")
    print(f"最高毒性: {filtered_df['toxicity'].max() if len(filtered_df) > 0 else 0:.4f}")
    print(f"最高综合评分: {filtered_df['final_score'].max() if len(filtered_df) > 0 else 0:.4f}")
    
    # 如果有序列，输出前3个最佳序列的特征
    if len(filtered_df) > 0:
        print("\n最佳序列特征:")
        for i in range(min(3, len(filtered_df))):
            seq_info = filtered_df.iloc[i]
            print(f"序列 {i+1}: {seq_info['sequence'][:20]}...")
            print(f"  活性: {seq_info['activity']:.4f}, 毒性: {seq_info['toxicity']:.4f}")
            print(f"  长度: {seq_info['length']}, 疏水性: {seq_info['hydrophobicity']:.3f}")
    
    return filtered_df