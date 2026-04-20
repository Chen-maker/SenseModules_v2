import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat
import os

# 定义文件夹路径
base_directory = r'D:\Code\bachelor\SenseModules_v2\methode2\raw_human_activities\Person1\sequence1'
no_noise_folder = os.path.join(base_directory, 'processed_data')
with_noise_folder = os.path.join(base_directory, 'processed_with_noise2_data')

# 定义切片文件路径
no_noise_slices_path = os.path.join(no_noise_folder, 'doppler_profile_slices.mat')
with_noise_slices_path = os.path.join(with_noise_folder, 'doppler_profile_slices.mat')

# 加载切片数据
no_noise_slices = loadmat(no_noise_slices_path)
with_noise_slices = loadmat(with_noise_slices_path)

# 定义切片编号
slice_index = 'slice_003'  # 需要可视化和比较的切片编号

# 提取切片数据
no_noise_slice = no_noise_slices[f'doppler_profile_{slice_index}']
with_noise_slice = with_noise_slices[f'doppler_profile_{slice_index}']

# 绘制对比图
plt.figure(figsize=(12, 6))

# 无噪声切片
plt.subplot(1, 2, 1)
plt.imshow(no_noise_slice, aspect='auto', cmap='viridis')
plt.title(f"Without Noise - {slice_index}")
plt.colorbar()
plt.xlabel('')
plt.ylabel('')

# 有噪声切片
plt.subplot(1, 2, 2)
plt.imshow(with_noise_slice, aspect='auto', cmap='viridis')
plt.title(f"With Noise - {slice_index}")
plt.colorbar()
plt.xlabel('')
plt.ylabel('')

plt.tight_layout()
plt.show()