import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat
import os

# 定义文件夹路径
base_directory = r'D:\Code\bachelor\SenseModules_v2\methode2\raw_human_activities\Person1\sequence1'
no_noise_folder = os.path.join(base_directory, 'processed_data')
with_noise1_folder = os.path.join(base_directory, 'processed_with_noise_data')
with_noise2_folder = os.path.join(base_directory, 'processed_with_noise2_data')

# 定义切片文件路径
no_noise_slices_path = os.path.join(no_noise_folder, 'doppler_profile_slices.mat')
with_noise1_slices_path = os.path.join(with_noise1_folder, 'doppler_profile_slices.mat')
with_noise2_slices_path = os.path.join(with_noise2_folder, 'doppler_profile_slices.mat')

# 加载切片数据
no_noise_slices = loadmat(no_noise_slices_path)
with_noise1_slices = loadmat(with_noise1_slices_path)
with_noise2_slices = loadmat(with_noise2_slices_path)

# 定义切片编号
slice_index = 'slice_003'  # 需要可视化和比较的切片编号

# 提取切片数据
no_noise_slice = no_noise_slices[f'doppler_profile_{slice_index}']
with_noise1_slice = with_noise1_slices[f'doppler_profile_{slice_index}']
with_noise2_slice = with_noise2_slices[f'doppler_profile_{slice_index}']

# 绘制对比图
plt.figure(figsize=(18, 6))

# 无噪声切片
plt.subplot(1, 3, 1)
plt.imshow(no_noise_slice, aspect='auto', cmap='viridis')
plt.title(f"Without Noise - {slice_index}")



# 有噪声1切片
plt.subplot(1, 3, 2)
plt.imshow(with_noise1_slice, aspect='auto', cmap='viridis')
plt.title(f"With Noise 1 - {slice_index}")



# 有噪声2切片
plt.subplot(1, 3, 3)
plt.imshow(with_noise2_slice, aspect='auto', cmap='viridis')
plt.title(f"With Noise 2 - {slice_index}")


plt.tight_layout()
plt.show()
