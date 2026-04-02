import pandas as pd
import numpy as np

def custom_filter(df):
    """
    兼容大小写的抗菌肽筛选函数
    处理 amp_score、AMP_score、Amp_score 等不同大小写情况
    """
    
    # 创建结果副本
    result_df = df.copy()
    
    # 1. 兼容性处理：统一列名大小写
    # 查找可能的分数列名
    score_columns = [col for col in df.columns if 'score' in col.lower()]
    amp_score_cols = [col for col in score_columns if 'amp' in col.lower()]
    tox_score_cols = [col for col in score_columns if 'tox' in col.lower()]
    
    # 2. 确定使用的列名
    amp_col = None
    tox_col = None
    
    # 优先使用小写列名
    if 'amp_score' in df.columns:
        amp_col = 'amp_score'
    elif 'AMP_score' in df.columns:
        amp_col = 'AMP_score'
    elif 'Amp_score' in df.columns:
        amp_col = 'Amp_score'
    elif amp_score_cols:
        amp_col = amp_score_cols[0]  # 使用第一个找到的
    
    if 'tox_score' in df.columns:
        tox_col = 'tox_score'
    elif 'TOX_score' in df.columns:
        tox_col = 'TOX_score'
    elif 'Tox_score' in df.columns:
        tox_col = 'Tox_score'
    elif tox_score_cols:
        tox_col = tox_score_cols[0]  # 使用第一个找到的
    
    # 3. 检查必要的列是否存在
    if amp_col is None:
        raise ValueError("未找到抗菌肽活性分数列（amp_score/AMP_score/Amp_score）")
    if tox_col is None:
        raise ValueError("未找到毒性分数列（tox_score/TOX_score/Tox_score）")
    
    print(f"使用列名: 活性分数={amp_col}, 毒性分数={tox_col}")
    
    # 4. 基础筛选条件
    # 活性分数 >= 0.9
    mask_amp = df[amp_col] >= 0.9
    
    # 毒性分数 <= 0.2
    mask_tox = df[tox_col] <= 0.2
    
    # 序列长度在 10-50 之间
    mask_length = df['Sequence'].apply(len).between(10, 50)
    
    # 5. 高级筛选条件
    # 疏水性分析：计算疏水性氨基酸比例
    hydrophobic_aa = ['A', 'V', 'L', 'I', 'P', 'F', 'W', 'M']
    def calc_hydrophobic_ratio(seq):
        if not isinstance(seq, str):
            return 0
        hydrophobic_count = sum(1 for aa in seq if aa in hydrophobic_aa)
        return hydrophobic_count / len(seq) if len(seq) > 0 else 0
    
    hydrophobic_ratio = df['Sequence'].apply(calc_hydrophobic_ratio)
    mask_hydrophobic = hydrophobic_ratio.between(0.3, 0.7)  # 适度疏水性
    
    # 净电荷计算：碱性氨基酸为正，酸性氨基酸为负
    basic_aa = ['K', 'R', 'H']
    acidic_aa = ['D', 'E']
    
    def calc_net_charge(seq):
        if not isinstance(seq, str):
            return 0
        basic_count = sum(1 for aa in seq if aa in basic_aa)
        acidic_count = sum(1 for aa in seq if aa in acidic_aa)
        return basic_count - acidic_count
    
    net_charge = df['Sequence'].apply(calc_net_charge)
    mask_charge = net_charge.between(2, 8)  # 适度正电荷
    
    # 6. 综合筛选
    combined_mask = (
        mask_amp & 
        mask_tox & 
        mask_length & 
        mask_hydrophobic & 
        mask_charge
    )
    
    # 7. 添加计算列
    result_df['hydrophobic_ratio'] = hydrophobic_ratio
    result_df['net_charge'] = net_charge
    result_df['length'] = df['Sequence'].apply(len)
    
    # 8. 计算综合评分
    # 活性分数权重最高，毒性分数负权重
    result_df['composite_score'] = (
        df[amp_col] * 0.5 +  # 活性权重 50%
        (1 - df[tox_col]) * 0.3 +  # 低毒性权重 30%
        (hydrophobic_ratio * 0.1) +  # 疏水性权重 10%
        (np.clip(net_charge / 10, 0, 1) * 0.1)  # 电荷权重 10%
    )
    
    # 9. 筛选并排序
    filtered_df = result_df[combined_mask].copy()
    filtered_df = filtered_df.sort_values('composite_score', ascending=False)
    
    print(f"原始数据: {len(df)} 条")
    print(f"筛选后: {len(filtered_df)} 条")
    print(f"筛选通过率: {len(filtered_df)/len(df)*100:.2f}%")
    
    # 10. 输出统计信息
    if len(filtered_df) > 0:
        print("\n筛选结果统计:")
        print(f"平均活性分数: {filtered_df[amp_col].mean():.3f}")
        print(f"平均毒性分数: {filtered_df[tox_col].mean():.3f}")
        print(f"平均疏水性比例: {filtered_df['hydrophobic_ratio'].mean():.3f}")
        print(f"平均净电荷: {filtered_df['net_charge'].mean():.2f}")
        print(f"平均长度: {filtered_df['length'].mean():.1f}")
        print(f"最高综合评分: {filtered_df['composite_score'].max():.3f}")
    
    return filtered_df