import os
from scipy.io import loadmat
import matplotlib.pyplot as plt

# 设置路径和参数
base_directory = r'D:\Code\bachelor\SenseModules_v2\methode2\raw_human_activities_try320'
persons = ['Person1', 'Person5', 'Person7', 'Person8', 'Person9']  # 指定三个人
sequence = 'sequence5'  # 指定序列
slice_number =40  # 指定切片编号

# 准备存储每个人的指定切片数据
slices_data = {
    "doppler_profile": {},
    "micro_doppler_signature": {}
}

# 遍历每个人的文件夹并加载指定的切片数据
for person in persons:
    # 构建文件夹路径
    output_folder = os.path.join(base_directory, person, sequence, 'processed_data')

    # 加载 Doppler Profile 切片文件
    doppler_slices_path = os.path.join(output_folder, 'doppler_profile_slices.mat')
    doppler_slices = loadmat(doppler_slices_path)

    # 加载 Micro Doppler Signature 切片文件
    micro_doppler_slices_path = os.path.join(output_folder, 'micro_doppler_signature_slices.mat')
    micro_doppler_slices = loadmat(micro_doppler_slices_path)

    # 提取每种数据的指定切片
    slice_key = f'doppler_profile_slice_{slice_number:03}'
    slices_data["doppler_profile"][person] = doppler_slices.get(slice_key)
    slice_key = f'micro_doppler_signature_slice_{slice_number:03}'
    slices_data["micro_doppler_signature"][person] = micro_doppler_slices.get(slice_key)

# 绘制每个人的指定切片
fig, axs = plt.subplots(5, 2, figsize=(12, 12))
fig.suptitle(f'Sequence: {sequence}, Slice: {slice_number}', fontsize=16)

# 定义子图标题
titles = ["Doppler Profile", "Micro Doppler Signature"]

for i, person in enumerate(persons):
    for j, data_type in enumerate(["doppler_profile", "micro_doppler_signature"]):
        ax = axs[i, j]
        data = slices_data[data_type][person]

        if data is not None and data.size > 0:  # 检查数据有效性
            im = ax.imshow(abs(data), aspect='auto', cmap='viridis')
            ax.set_title(f'{person} - {titles[j]}')
            ax.set_xlabel('Time')
            ax.set_ylabel('Frequency')
            fig.colorbar(im, ax=ax, label='Magnitude')
        else:
            ax.text(0.5, 0.5, f"{person} 的 {titles[j]} 数据不可用", ha='center', va='center', fontsize=12)
            ax.axis('off')

plt.tight_layout()
plt.show()
