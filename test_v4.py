import pandas as pd
from ai_filters import filter_v4

# 1. 加载全新的、结构统一的 CSV
try:
    df = pd.read_csv('chat_perfect_peptides.csv')
    print(f"✅ 成功读取 CSV，共 {len(df)} 条高活性候选序列。")
    
    # 2. 打印前几行看看 v4 到底多出了哪些列（电荷、疏水性等）
    print("\n📊 当前数据列名：", df.columns.tolist())
    print(df.head(3))
    
    # 3. 再次运行 v4 过滤，验证逻辑是否健壮
    print("\n正在执行 v4 逻辑审计...")
    final_df = filter_v4.custom_filter(df)
    
    # 4. 看看综合得分最高的序列
    if 'total_score' in final_df.columns: # 假设 v4 存了这列
        top_peptide = final_df.sort_values('total_score', ascending=False).iloc[0]
        print(f"\n🏆 综合评分最高的序列是: {top_peptide['Sequence']}")
        print(f"   AMP 分数: {top_peptide['AMP_Score']}")
        
except Exception as e:
    print(f"❌ 运行失败，原因: {e}")