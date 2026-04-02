import pandas as pd
import numpy as np

def calculate_sequence_features(seq):
    """计算序列的物理化学特征"""
    # 氨基酸分类
    positive_aa = ['K', 'R', 'H']  # 带正电荷
    negative_aa = ['D', 'E']       # 带负电荷
    hydrophobic_aa = ['A', 'V', 'L', 'I', 'M', 'F', 'W', 'P']  # 疏水性
    hydrophilic_aa = ['N', 'Q', 'S', 'T', 'Y', 'C']  # 亲水性
    special_aa = ['G']  # 甘氨酸
    
    length = len(seq)
    
    # 计算电荷特征
    positive_count = sum(1 for aa in seq if aa in positive_aa)
    negative_count = sum(1 for aa in seq if aa in negative_aa)
    net_charge = positive_count - negative_count
    
    # 计算疏水性/亲水性
    hydrophobic_count = sum(1 for aa in seq if aa in hydrophobic_aa)
    hydrophilic_count = sum(1 for aa in seq if aa in hydrophilic_aa)
    special_count = sum(1 for aa in seq if aa in special_aa)
    
    # 计算各种比例
    hydrophobic_ratio = hydrophobic_count / length if length > 0 else 0
    hydrophilic_ratio = hydrophilic_count / length if length > 0 else 0
    kr_content = (seq.count('K') + seq.count('R')) / length if length > 0 else 0
    
    return {
        'length': length,
        'net_charge': net_charge,
        'positive_count': positive_count,
        'negative_count': negative_count,
        'hydrophobic_ratio': hydrophobic_ratio,
        'hydrophilic_ratio': hydrophilic_ratio,
        'kr_content': kr_content,
        'hydrophobic_count': hydrophobic_count,
        'hydrophilic_count': hydrophilic_count,
        'special_count': special_count
    }

def custom_filter(df):
    """
    自定义过滤器v2.0 - 包含长度、电荷和亲水性筛选
    
    筛选标准：
    1. 长度筛选：15-25个氨基酸（抗菌肽典型范围）
    2. 净电荷：+2到+8（阳离子抗菌肽典型范围）
    3. 疏水性比例：0.3-0.6（平衡疏水性）
    4. K/R含量：≥0.2（确保足够的阳离子性）
    5. 亲水性比例：≥0.1（确保一定亲水性）
    
    参数：
        df: 包含'Sequence'列的DataFrame
        
    返回：
        筛选后的DataFrame
    """
    
    if 'Sequence' not in df.columns:
        raise ValueError("DataFrame必须包含'Sequence'列")
    
    filtered_indices = []
    features_list = []
    
    for idx, row in df.iterrows():
        seq = row['Sequence']
        features = calculate_sequence_features(seq)
        
        # 应用筛选标准
        length_ok = 15 <= features['length'] <= 25
        charge_ok = 2 <= features['net_charge'] <= 8
        hydrophobicity_ok = 0.3 <= features['hydrophobic_ratio'] <= 0.6
        kr_content_ok = features['kr_content'] >= 0.2
        hydrophilicity_ok = features['hydrophilic_ratio'] >= 0.1
        
        # 所有条件必须同时满足
        if all([length_ok, charge_ok, hydrophobicity_ok, kr_content_ok, hydrophilicity_ok]):
            filtered_indices.append(idx)
            # 添加特征到行数据中
            features_list.append(features)
    
    if filtered_indices:
        filtered_df = df.loc[filtered_indices].copy()
        
        # 添加特征列到结果中
        for i, (idx, features) in enumerate(zip(filtered_indices, features_list)):
            for key, value in features.items():
                filtered_df.loc[idx, f'feature_{key}'] = value
        
        # 计算综合评分（可选）
        filtered_df['feature_composite_score'] = (
            filtered_df['feature_net_charge'].clip(2, 8) / 8 * 0.3 +  # 电荷权重30%
            (1 - abs(filtered_df['feature_hydrophobic_ratio'] - 0.45)) / 0.45 * 0.3 +  # 疏水性权重30%
            filtered_df['feature_kr_content'] * 0.2 +  # K/R含量权重20%
            filtered_df['feature_hydrophilic_ratio'] * 0.2  # 亲水性权重20%
        )
        
        # 按综合评分排序
        filtered_df = filtered_df.sort_values('feature_composite_score', ascending=False)
        
        print(f"筛选统计：")
        print(f"  输入序列数: {len(df)}")
        print(f"  通过筛选数: {len(filtered_df)}")
        print(f"  通过率: {len(filtered_df)/len(df)*100:.1f}%")
        print(f"\n筛选标准：")
        print(f"  长度: 15-25 AA")
        print(f"  净电荷: +2到+8")
        print(f"  疏水性比例: 0.3-0.6")
        print(f"  K/R含量: ≥0.2")
        print(f"  亲水性比例: ≥0.1")
        
        return filtered_df
    else:
        print("警告：没有序列通过筛选！")
        print(f"输入序列数: {len(df)}")
        return pd.DataFrame(columns=df.columns)

# 测试函数
if __name__ == "__main__":
    # 创建测试数据
    test_data = {
        'Sequence': [
            'KKLLKKLLKKLLKKLL',  # 16AA，高电荷，合适
            'AAAAAAAAAAAAAAAA',  # 16AA，无电荷，应被过滤
            'KKKKKKKKKKKKKKK',  # 15AA，电荷过高，疏水性不足
            'LLLLLLLLLLLLLLL',  # 15AA，无电荷，应被过滤
            'KLRRLLKKRRLLKKR',  # 15AA，合适
            'KDEDKDEDKDEDKDE',  # 15AA，净电荷为0，应被过滤
        ],
        'AMP_Score': [0.95, 0.85, 0.92, 0.70, 0.96, 0.88],
        'Tox_Score': [0.15, 0.25, 0.10, 0.30, 0.12, 0.18]
    }
    
    test_df = pd.DataFrame(test_data)
    print("测试filter_v2.py:")
    print("=" * 50)
    result = custom_filter(test_df)
    print("\n筛选结果:")
    print(result[['Sequence', 'AMP_Score', 'Tox_Score', 
                  'feature_length', 'feature_net_charge', 
                  'feature_hydrophobic_ratio', 'feature_composite_score']])