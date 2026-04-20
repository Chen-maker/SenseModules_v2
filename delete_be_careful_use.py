import os
import shutil

# 定义要处理的人员和序列列表
persons = [1, 3, 5, 7, 8, 9]
sequences = [1, 2, 3, 4, 5, 6, 7, 8]

# 基础路径
base_path = r'D:\Code\bachelor\SenseModules_v2\methode2\raw_human_activities_try160'

for person in persons:
    for seq in sequences:
        sequence_path = os.path.join(base_path, f'Person{person}', f'sequence{seq}')
        
        # 如果文件夹不存在，直接抛出错误并停止
        if not os.path.exists(sequence_path):
            raise FileNotFoundError(f"目录不存在: {sequence_path}")

        # 列出当前 sequence 文件夹下的所有内容
        items = os.listdir(sequence_path)
        
        # 要保留的文件夹列表
        keep_folders = ['processed_data', 'processed_with_noise_data']
        
        for item in items:
            item_path = os.path.join(sequence_path, item)
            
            # 如果是文件夹且不在保留列表中，则删除整个文件夹
            if os.path.isdir(item_path) and item not in keep_folders:
                shutil.rmtree(item_path)
                print(f"删除文件夹: {item_path}")
            # 如果是文件则删除
            elif os.path.isfile(item_path):
                os.remove(item_path)
                print(f"删除文件: {item_path}")

print("清理完成！")
