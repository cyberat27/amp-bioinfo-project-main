import os
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com' # 设置使用国内 Hugging Face 镜像源
import torch
import torch.nn.functional as F
import pandas as pd
from transformers import GPT2Tokenizer, GPT2LMHeadModel, GPT2ForSequenceClassification, GPT2Config

class BioAgent:
    def __init__(self, model_base_dir="./AMP_models"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"[*] Agent 启动中，使用设备: {self.device}")

        # 1. 加载 Tokenizer
        print("[*] 正在加载语言规则 (Tokenizer)...")
        self.tokenizer = GPT2Tokenizer.from_pretrained('gpt2')
        self.tokenizer.padding_side = "left"
        self.tokenizer.pad_token = self.tokenizer.eos_token

        # 2. 加载生成大模型 (AMPGenix)
        print("[*] 正在加载序列生成器 (AMPGenix)...")
        self.generator = GPT2LMHeadModel.from_pretrained(f"{model_base_dir}/AmpGenix").to(self.device)
        self.generator.eval()

        # 3. 加载评估模型 (初始化结构，然后再加载你下载的权重)
        print("[*] 正在加载活性与毒性检测员...")
        config = GPT2Config.from_pretrained(f"{model_base_dir}/ProteoGPT", num_labels=2) # 假设基础大模型目录
        
        self.sorter = GPT2ForSequenceClassification(config).to(self.device)
        self.sorter.resize_token_embeddings(len(self.tokenizer))
        self.sorter.config.pad_token_id = self.sorter.config.eos_token_id
        self.sorter.load_state_dict(torch.load(f"{model_base_dir}/AmpSorter/best_model.pt", map_location=self.device))
        self.sorter.eval()

        self.tox_model = GPT2ForSequenceClassification(config).to(self.device)
        self.tox_model.resize_token_embeddings(len(self.tokenizer))
        self.tox_model.config.pad_token_id = self.tox_model.config.eos_token_id
        self.tox_model.load_state_dict(torch.load(f"{model_base_dir}/BioToxiPept/best_model.pt", map_location=self.device))
        self.tox_model.eval()

        print("[*] 所有模型加载完毕！GPU 待命中！\n")

    def generate_seqs(self, prefix, temp, num_samples=200, max_length=15):
        """生成工具：调用 HuggingFace 原生生成算法"""
        input_ids = self.tokenizer.encode(prefix, return_tensors='pt').to(self.device)
        
        # 为了高效，直接生成多条
        input_ids = input_ids.repeat(num_samples, 1)
        
        with torch.no_grad():
            outputs = self.generator.generate(
                input_ids,
                max_length=max_length,
                do_sample=True,
                temperature=temp,
                top_k=30,
                pad_token_id=self.tokenizer.pad_token_id
            )
        
        # 解码并清理生成的文本
        seqs = []
        for output in outputs:
            text = self.tokenizer.decode(output, skip_special_tokens=True).strip()
            # 简单清理可能出现的特殊字符
            text = text.replace('\n', '').replace(' ', '')
            seqs.append(text)
        return list(set(seqs)) # 去重

    def evaluate_seqs(self, seqs):
        """评估工具：打分"""
        if not seqs:
            return pd.DataFrame()
            
        inputs = self.tokenizer(seqs, return_tensors="pt", padding=True, truncation=True, max_length=50).to(self.device)
        
        with torch.no_grad():
            # 算活性
            amp_logits = self.sorter(**inputs)[0]
            amp_probs = F.softmax(amp_logits, dim=1)[:, 1].tolist()
            
            # 算毒性
            tox_logits = self.tox_model(**inputs)[0]
            tox_probs = F.softmax(tox_logits, dim=1)[:, 1].tolist()
            
        return pd.DataFrame({
            'Sequence': seqs,
            'AMP_Score': amp_probs,
            'Tox_Score': tox_probs
        })

    def run_task(self, target_prefix="K", target_length=15):
        """Agent 大脑循环：自动修正"""
        current_temp = 1.0
        
        for iteration in range(1, 6): # 最多试错 5 次
            print(f"=== 第 {iteration} 次尝试 | 前缀: {target_prefix} | 温度: {current_temp:.1f} ===")
            
            # 1. 采取行动
            print("  -> 正在生成序列...")
            candidates = self.generate_seqs(target_prefix, current_temp, num_samples=20, max_length=target_length)
            
            # 2. 观察结果
            print("  -> 正在进行双重检验...")
            df = self.evaluate_seqs(candidates)
            
            # 设定目标：活性 > 80%，毒性 < 20%
            perfect = df[(df['AMP_Score'] > 0.95) & (df['Tox_Score'] < 0.2)]
            
            # 3. 思考反馈
            if not perfect.empty:
                print(f"\n🎉 成功！找到了 {len(perfect)} 条符合要求的序列：")
                print(perfect)
                perfect.to_csv("perfect_peptides.csv", index=False)
                return
            else:
                avg_tox = df['Tox_Score'].mean()
                avg_amp = df['AMP_Score'].mean()
                print(f"  -> 失败。本批次平均活性: {avg_amp:.2f}, 平均毒性: {avg_tox:.2f}")
                
                # 动态调参逻辑
                if avg_tox > 0.6:
                    print("  -> 🧠 Agent 分析：整体毒性偏高。决定降低温度以提高保守性。")
                    current_temp -= 0.2
                else:
                    print("  -> 🧠 Agent 分析：活性不足。尝试更换起始氨基酸为 'W'。")
                    target_prefix = "W"
                    
            if current_temp < 0.2:
                current_temp = 1.0 # 重置温度
                print("  -> 🧠 Agent 分析：温度过低导致多样性崩溃，重置温度。")

        print("任务结束，未能找到完美序列，请调整评估阈值或增加生成数量。")

if __name__ == "__main__":
    # 确保文件夹路径正确
    agent = BioAgent(model_base_dir="./AMP_models")
    # 启动任务！
    agent.run_task(target_prefix="K", target_length=15)