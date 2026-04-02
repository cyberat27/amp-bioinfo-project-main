import os
import json
import pandas as pd
from openai import OpenAI
# 导入你昨天写好的本地类（确保 agent_core.py 和当前文件在同一目录）
from agent_core import BioAgent

# 1. 配置 DeepSeek API
API_KEY = "sk-cad55a7f01f64db8a275c0b87894f3ab" # 把这里换成你的 API Key
client = OpenAI(api_key=API_KEY, base_url="https://api.deepseek.com")

def call_deepseek_brain(history):
    """负责与 DeepSeek 云端大脑通信，强制要求返回 JSON 格式的指令"""
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=history,
        response_format={"type": "json_object"}, # 强制输出 JSON，方便代码解析
        temperature=0.7
    )
    return response.choices[0].message.content

def main():
    print("==================================================")
    print("🚀 启动 LLM 驱动的生信多智能体系统")
    print("🧠 大脑: DeepSeek-Chat (云端)")
    print("💪 躯干: AMPGenix & AMPSorter (本地 RTX 4070)")
    print("==================================================\n")

    # 初始化你昨天写好的本地生物模型
    bio_tools = BioAgent(model_base_dir="./AMP_models")

    # 定义 LLM 的“人设”和“初始任务”
    system_prompt = """
    你是一个顶尖的计算生物学家 AI Agent。你的任务是设计高活性（AMP_Score > 0.95）且低毒性（Tox_Score < 0.15）的抗菌肽。
    你拥有一个本地实验室工具，可以通过输出特定的 JSON 指令来让它为你合成并评估序列。

    你每次必须且只能输出一个包含以下字段的严格 JSON 对象：
    {
        "thought": "你的生物学分析和下一步调参思路",
        "action": "generate",
        "prefix": "你要尝试的氨基酸前缀 (如 K, R, W, S 等)",
        "temp": 0.0到2.0之间的浮点数 (温度，控制多样性),
        "num_samples": 每次生成的数量 (建议在 100 到 300 之间)
    }
    """

    # 这是对话历史记录，Agent 会记住之前失败的教训
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "任务开始！请进行第一次生成参数的尝试。"}
    ]

    max_iterations = 5 # 防止无限循环烧钱
    
    for i in range(max_iterations):
        print(f"\n[第 {i+1} 轮迭代] 等待 DeepSeek 思考中...")
        
        # 1. 询问大脑
        try:
            llm_response = call_deepseek_brain(messages)
            command = json.loads(llm_response)
        except Exception as e:
            print(f"解析大模型回复失败，终止。错误: {e}")
            break

        print(f"🧠 [DeepSeek 思考]: {command.get('thought')}")
        print(f"🔧 [决策参数]: 前缀='{command.get('prefix')}', 温度={command.get('temp')}, 数量={command.get('num_samples')}")

        # 将 LLM 的决定记录到历史中
        messages.append({"role": "assistant", "content": llm_response})

        # 2. 执行本地代码 (调用 RTX 4070)
        print("💪 [本地实验室]: 正在生成和质检序列，请稍候...")
        candidates = bio_tools.generate_seqs(
            prefix=command.get('prefix'), 
            temp=command.get('temp'), 
            num_samples=command.get('num_samples'),
            max_length=15
        )
        
        df = bio_tools.evaluate_seqs(candidates)
        
        # 筛选完美序列
        perfect = df[(df['AMP_Score'] > 0.95) & (df['Tox_Score'] < 0.15)]
        
        if not perfect.empty:
            print(f"\n🎉 成功！DeepSeek 成功指导发现了 {len(perfect)} 条完美序列：")
            print(perfect)
            perfect.to_csv("deepseek_perfect_peptides.csv", index=False)
            break
        else:
            avg_amp = df['AMP_Score'].mean()
            avg_tox = df['Tox_Score'].mean()
            print(f"❌ 本批次失败。平均活性: {avg_amp:.2f}, 平均毒性: {avg_tox:.2f}")
            
            # 3. 构造反馈环境，喂给大脑
            feedback_msg = f"本地实验室报告：本次尝试生成了 {len(df)} 条序列，但没有符合要求的完美序列。平均活性 {avg_amp:.2f}，平均毒性 {avg_tox:.2f}。请分析原因并提供下一轮的 JSON 参数。"
            messages.append({"role": "user", "content": feedback_msg})

    else:
        print("\n达到最大迭代次数，任务结束。")

if __name__ == "__main__":
    main()