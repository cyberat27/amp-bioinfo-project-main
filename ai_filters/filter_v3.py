import pandas as pd
import numpy as np

def custom_filter(df):
    """
    渐进式过滤函数：根据迭代轮数逐步收紧标准
    第一轮：宽松筛选，收集多样性序列
    后续轮次：逐步提高活性要求，降低毒性容忍度
    """
    
    # 检查是否有历史数据来推断当前轮次
    df.columns = [c.upper() for c in df.columns]
    if 'iteration' in df.columns:
        current_iter = df['iteration'].max() + 1
    else:
        # 如果没有历史数据，假设这是第一轮
        current_iter = 1
    
    # 根据迭代轮数设置不同的阈值
    if current_iter == 1:
        # 第一轮：宽松筛选，主要关注多样性
        min_amp = 0.5
        max_tox = 0.5
        min_length = 10
        max_length = 50
    elif current_iter == 2:
        # 第二轮：适度收紧
        min_amp = 0.6
        max_tox = 0.4
        min_length = 12
        max_length = 45
    elif current_iter == 3:
        # 第三轮：进一步收紧
        min_amp = 0.7
        max_tox = 0.3
        min_length = 15
        max_length = 40
    elif current_iter == 4:
        # 第四轮：接近目标
        min_amp = 0.8
        max_tox = 0.25
        min_length = 18
        max_length = 35
    else:
        # 第五轮及以后：严格筛选，追求高活性
        min_amp = 0.85
        max_tox = 0.2
        min_length = 20
        max_length = 30
    
    # 应用基础过滤
    filtered_df = df[
        (df['amp_score'] >= min_amp) &
        (df['tox_score'] <= max_tox)
    ].copy()
    
    # 计算序列长度
    filtered_df['length'] = filtered_df['sequence'].str.len()
    
    # 应用长度过滤
    filtered_df = filtered_df[
        (filtered_df['length'] >= min_length) &
        (filtered_df['length'] <= max_length)
    ]
    
    # 添加额外的质量指标
    if len(filtered_df) > 0:
        # 计算净电荷（简化版：正电荷氨基酸 - 负电荷氨基酸）
        positive_aa = ['K', 'R', 'H']
        negative_aa = ['D', 'E']
        
        def calculate_net_charge(seq):
            pos_count = sum(seq.count(aa) for aa in positive_aa)
            neg_count = sum(seq.count(aa) for aa in negative_aa)
            return pos_count - neg_count
        
        filtered_df['net_charge'] = filtered_df['sequence'].apply(calculate_net_charge)
        
        # 计算疏水性（简化版：疏水氨基酸比例）
        hydrophobic_aa = ['A', 'V', 'L', 'I', 'P', 'F', 'W', 'M']
        
        def calculate_hydrophobicity(seq):
            hydrophobic_count = sum(seq.count(aa) for aa in hydrophobic_aa)
            return hydrophobic_count / len(seq) if len(seq) > 0 else 0
        
        filtered_df['hydrophobicity'] = filtered_df['sequence'].apply(calculate_hydrophobicity)
        
        # 根据迭代轮数应用额外过滤
        if current_iter >= 3:
            # 第三轮开始：要求正净电荷（+2以上）
            filtered_df = filtered_df[filtered_df['net_charge'] >= 2]
        
        if current_iter >= 4:
            # 第四轮开始：要求适度疏水性（0.3-0.7）
            filtered_df = filtered_df[
                (filtered_df['hydrophobicity'] >= 0.3) &
                (filtered_df['hydrophobicity'] <= 0.7)
            ]
    
    # 按活性分数降序排序
    filtered_df = filtered_df.sort_values('amp_score', ascending=False)
    
    # 添加迭代信息
    filtered_df['iteration'] = current_iter
    
    return filtered_df