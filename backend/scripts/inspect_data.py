import pandas as pd
import os

file_path = os.path.join(os.path.dirname(__file__), "../data/tcm_data.csv")

print(f"📂 正在读取文件: {file_path}")


def load_data():
    encodings_to_try = ['utf-8', 'gb18030', 'gbk', 'utf-16', 'big5', 'cp936']
    for enc in encodings_to_try:
        try:
            print(f"🔄 尝试使用 [{enc}] 编码读取...", end="")
            # encoding_errors='replace' 是关键！
            # 它的作用是：万一遇到真的读不出来的乱码字节，就用  替换掉，不要报错卡死程序
            df = pd.read_csv(file_path, encoding=enc, encoding_errors='replace')
            print(" ✅ 成功！")
            return df
        except Exception as e:
            print(f" ❌ 失败")
            continue
            
    return None

df = load_data()
if df is not None:
    print("\n✅ 读取成功！数据概览：")
    print("-" * 50)
    
    # shape 属性告诉你有多少行、多少列
    print(f"📊 数据规模: {df.shape[0]} 行, {df.shape[1]} 列")
    
    print("\n📋 列名列表 (请检查这些名字是否和你的 Excel 一样):")
    print(df.columns.tolist())
    
    print("\n👀 前 3 行数据预览:")
    # head(3) 打印前3行，方便看数据有没有跑偏
    print(df.head(3))
    print("-" * 50)
    
    # 4. 检查是否有空值 (数据清洗关键)
    print("\n🧹 空值检查 (每一列缺失了多少数据):")
    print(df.isnull().sum())