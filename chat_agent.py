import os
import json
import importlib.util
import subprocess
import pandas as pd
from openai import OpenAI
from agent_core import BioAgent

# 1. 填入你的 DeepSeek API Key
API_KEY = "sk-cad55a7f01f64db8a275c0b87894f3ab"
client = OpenAI(api_key=API_KEY, base_url="https://api.deepseek.com")

def main():
    print("==================================================")
    print("👩‍🔬 欢迎使用抗菌肽对话助手 (AMP-Chat) - 自进化版 👨‍🔬")
    print("【新增】输入 '开启自主模式 [目标]' 让助手进入自动迭代循环")
    print("输入 'quit' 结束对话。")
    print("==================================================\n")

    print("[*] 正在预热显卡和本地模型，请稍候...")
    bio_tools = BioAgent(model_base_dir="./AMP_models")
    print("[*] 准备就绪！\n")

    # 工具说明书保持不变
    tools = [
        {
            "type": "function",
            "function": {
                "name": "run_amp_pipeline",
                "description": "调用本地显卡，生成抗菌肽序列并进行评分。当要求生成、寻找序列时调用此工具。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "prefix": {"type": "string", "description": "起始氨基酸前缀"},
                        "temp": {"type": "number", "description": "生成温度"},
                        "num_samples": {"type": "integer", "description": "生成数量"},
                        "top_k": {"type": "integer", "description": "保留最高分序列数量，无要求传 0"},
                        "min_amp_score": {"type": "number", "description": "活性最低底线，默认 0.9"},
                        "max_tox_score": {"type": "number", "description": "毒性最高上限，默认 0.2"}
                    },
                    "required": ["prefix", "temp", "num_samples"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "write_evaluation_filter",
                "description": "编写并保存自定义 Python 过滤函数。遇到特定物理特征筛选需求时调用。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "filename": {"type": "string", "description": "文件名，需以.py结尾"},
                        "code": {"type": "string", "description": "代码，必须包含接收并返回 df 的 custom_filter 函数"},
                        "commit_msg": {"type": "string", "description": "用于 Git 提交的说明"}
                    },
                    "required": ["filename", "code", "commit_msg"]
                }
            }
        }
    ]

    messages = [{
        "role": "system", 
        "content": """你是大创生信专家。你拥有自主实验权。
        【重要指令】：
        1. 如果实验目标已圆满达成，或者达到用户设定的迭代次数，请在回复的最末尾务必加上 '[[DONE]]' 标记。
        2. 不要说废话，直接给出分析和结论。"""
    }]
    # --- 自主模式变量 ---
    auto_mode = False
    target_goal = ""
    last_result_summary = "尚未开始实验。"

    while True:
        # 1. 决定输入源：是人说话，还是 AI 自己给自己下指令
        if not auto_mode:
            user_input = input("👤 你: ")
            if user_input.strip() in ['quit', 'exit', '退出']:
                print("👋 再见！")
                break
            
            # 触发自主模式的暗号
            if "开启自主模式" in user_input:
                auto_mode = True
                target_goal = user_input.replace("开启自主模式", "").strip()
                print(f"🚀 [系统]: 自主迭代模式开启！目标: {target_goal}")
                user_input = f"现在开始自主迭代实验。目标是：{target_goal}。请先分析现状并决定第一步动作。"
        else:
            # 自主模式下的自动 Prompt
            print("🤖 [自主模式运行中]...")
            user_input = f"这是自主迭代模式。当前目标：{target_goal}。上一轮实验反馈如下：{last_result_summary}。请基于此结果，自主选择改进过滤脚本或继续生成。如果目标已达成，请回复'任务完成'。"

        messages.append({"role": "user", "content": user_input})

        # 2. 调用大模型
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
            tools=tools
        )
        
        msg = response.choices[0].message
        messages.append(msg)

        # 定义一个变量来统一存放助手的最终回话内容
        assistant_reply_content = ""

        # ========================================================
        # 3. 处理工具调用（逻辑分支）
        # ========================================================
        if msg.tool_calls:
            tool_call = msg.tool_calls[0]
            func_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            
            # --- 分支 1：如果是生成序列 ---
            if func_name == "run_amp_pipeline":
                print(f"   ∟ 执行: 显卡生成 (前缀={args['prefix']}, 规模={args['num_samples']})")
                candidates = bio_tools.generate_seqs(prefix=args['prefix'], temp=args['temp'], num_samples=args['num_samples'])
                df = bio_tools.evaluate_seqs(candidates)
                
                # 过滤逻辑
                amp_threshold = args.get('min_amp_score', 0.9)
                tox_threshold = args.get('max_tox_score', 0.2)
                perfect = df[(df['AMP_Score'] > amp_threshold) & (df['Tox_Score'] < tox_threshold)]
                
                # 加载 AI 插件
                if not perfect.empty and os.path.exists("ai_filters"):
                    filter_files = sorted([f for f in os.listdir("ai_filters") if f.endswith('.py')])
                    if filter_files:
                        latest_filter = filter_files[-1]
                        try:
                            spec = importlib.util.spec_from_file_location("custom_mod", os.path.join("ai_filters", latest_filter))
                            foo = importlib.util.module_from_spec(spec)
                            spec.loader.exec_module(foo)
                            perfect = foo.custom_filter(perfect)
                        except Exception as e:
                            print(f"   ⚠️ 插件 {latest_filter} 运行报错: {e}")

                top_k = args.get('top_k', 0)
                if top_k > 0 and not perfect.empty:
                    perfect = perfect.sort_values(by='AMP_Score', ascending=False).head(top_k)

                # 更新反馈摘要
                if not perfect.empty:
                    last_result_summary = f"成功找到 {len(perfect)} 条序列，最高活性 {perfect['AMP_Score'].max():.4f}。"
                    save_file = "chat_perfect_peptides.csv"
                    perfect.to_csv(save_file, mode='a', header=not os.path.exists(save_file), index=False)
                else:
                    last_result_summary = "实验未找到符合标准的序列，可能标准太严或前缀不合适。"

                result_str = f"实验反馈: {last_result_summary}"
                messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": result_str})

            # --- 分支 2：如果是写代码插件 ---
            elif func_name == "write_evaluation_filter":
                os.makedirs("ai_filters", exist_ok=True)
                existing_files = [f for f in os.listdir("ai_filters") if f.startswith("filter_v") and f.endswith(".py")]
                
                if existing_files:
                    import re
                    versions = [int(re.findall(r'\d+', f)[0]) for f in existing_files if re.findall(r'\d+', f)]
                    next_version = max(versions) + 1
                else:
                    next_version = 1
                
                safe_filename = f"filter_v{next_version}.py"
                file_path = os.path.join("ai_filters", safe_filename)

                print(f"   ∟ 执行: 自动增量保存 -> {safe_filename}")
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(args['code'])
                
                try:
                    subprocess.run(["git", "add", file_path], check=True, capture_output=True)
                    subprocess.run(["git", "commit", "-m", f"AI_Self_Update: {args['commit_msg']} (Version {next_version})"], check=True, capture_output=True)
                except: pass

                last_result_summary = f"已成功保存新版本 {safe_filename}。下一轮实验将自动加载此脚本。"
                messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": last_result_summary})

            # 4. 重要：工具跑完之后，请求助手进行总结
            final_response = client.chat.completions.create(model="deepseek-chat", messages=messages)
            assistant_reply = final_response.choices[0].message
            assistant_reply_content = assistant_reply.content
            print(f"\n🤖 助手: {assistant_reply_content}\n")
            messages.append(assistant_reply)

        else:
            # --- 分支 3：助手直接说话（没有调用工具） ---
            assistant_reply_content = msg.content
            print(f"\n🤖 助手: {assistant_reply_content}\n")

        # ========================================================
        # 【关键修复】：全局检测“任务完成”
        # ========================================================
        if "[[DONE]]" in assistant_reply_content or "任务完成" in assistant_reply_content:
            auto_mode = False
            print("🏁 [系统]: 接收到 [[DONE]] 信号，实验闭环圆满结束。")

if __name__ == "__main__":
    main()