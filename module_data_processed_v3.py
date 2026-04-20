import numpy as np
from scipy.io import loadmat, savemat
from scipy.interpolate import interp1d
from numpy.lib.stride_tricks import sliding_window_view
import os

# 定义文件路径
base_directory = r'D:\Code\bachelor\SenseModules_v2\methode2\raw_human_activities\Person7\sequence8'
input_folder = os.path.join(base_directory)
output_folder = os.path.join(base_directory, 'processed_data')

# 定义输入文件路径
doppler_profile_path = os.path.join(input_folder, 'doppler_profile_data.mat')
micro_doppler_signature_path = os.path.join(input_folder, 'micro_doppler_signature_data.mat')

# 定义输出文件路径
output_doppler_profile_path = os.path.join(output_folder, 'doppler_profile_processed.mat')
output_micro_doppler_signature_path = os.path.join(output_folder, 'micro_doppler_signature_processed.mat')

# 读取 .mat 文件中的数据
doppler_profile_data = loadmat(doppler_profile_path)
micro_doppler_signature_data = loadmat(micro_doppler_signature_path)

# 假设数据存储在 .mat 文件中的键名称
doppler_profile = doppler_profile_data['doppler_profile'].T  # 转置后 shape: 60 x 3199
micro_doppler_signature = micro_doppler_signature_data['micro_doppler_signature']  # shape: 50 x 6401

# 打印原始数据形状
print("原始数据形状:")
print("Doppler Profile (转置后) shape:", doppler_profile.shape)
print("Micro Doppler Signature shape:", micro_doppler_signature.shape)

# 目标横轴长度
target_horizontal_length = 6400
target_vertical_length = 60  # 微多普勒签名的目标纵轴长度

# 插值函数，用于调整 doppler_profile 的横轴到 target_horizontal_length
def interpolate_doppler_profile_horizontal(data, target_length):
    original_length = data.shape[1]
    x_original = np.linspace(0, original_length - 1, original_length)
    x_target = np.linspace(0, original_length - 1, target_length)
    data_interp_horizontal = np.zeros((data.shape[0], target_length))

    for i in range(data.shape[0]):
        f = interp1d(x_original, data[i, :], kind='linear')
        data_interp_horizontal[i, :] = f(x_target)
    return data_interp_horizontal

# 修改后的函数：将 micro_doppler_signature 的纵轴插值到 60，横轴压缩到 6400
def interpolate_and_compress_micro_doppler(data, target_vertical_length, target_horizontal_length):
    # 纵轴插值
    x_original = np.linspace(0, data.shape[0] - 1, data.shape[0])
    x_target = np.linspace(0, data.shape[0] - 1, target_vertical_length)
    data_interp_vertical = np.zeros((target_vertical_length, data.shape[1]))

    for i in range(data.shape[1]):
        f = interp1d(x_original, data[:, i], kind='linear')
        data_interp_vertical[:, i] = f(x_target)

    # 横轴压缩（确保最终列数为 target_horizontal_length）
    if data_interp_vertical.shape[1] != target_horizontal_length:
        factor = data_interp_vertical.shape[1] / target_horizontal_length
        compressed_data = data_interp_vertical[:, :target_horizontal_length]  # 截取到精确的长度
    else:
        compressed_data = data_interp_vertical

    return compressed_data

# 对 doppler_profile 和 micro_doppler_signature 进行处理
doppler_profile_processed = interpolate_doppler_profile_horizontal(doppler_profile, target_horizontal_length)
micro_doppler_signature_processed = interpolate_and_compress_micro_doppler(micro_doppler_signature, target_vertical_length, target_horizontal_length)

# 转换数据类型以减少内存
doppler_profile_processed = doppler_profile_processed.astype(np.float32)
micro_doppler_signature_processed = micro_doppler_signature_processed.astype(np.float32)  # 降低精度

# 打印处理后的数据形状
print("处理后数据形状:")
print("Doppler Profile Processed shape:", doppler_profile_processed.shape)
print("Micro Doppler Signature Processed shape:", micro_doppler_signature_processed.shape)

# 创建 processed_data 文件夹
if not os.path.exists(output_folder):
    os.makedirs(output_folder)

# 保存处理后的数据到 processed_data 文件夹
savemat(output_doppler_profile_path, {'doppler_profile_processed': doppler_profile_processed})
savemat(output_micro_doppler_signature_path, {'micro_doppler_signature_processed': micro_doppler_signature_processed})

print("所有处理后的文件已保存到 'processed_data' 文件夹中。")



# 加载处理后的数据
doppler_profile_data = loadmat(os.path.join(output_folder, 'doppler_profile_processed.mat'))
micro_doppler_signature_data = loadmat(os.path.join(output_folder, 'micro_doppler_signature_processed.mat'))

# 提取实际的数组
doppler_profile = doppler_profile_data['doppler_profile_processed']
micro_doppler_signature = micro_doppler_signature_data['micro_doppler_signature_processed']

# 定义窗口大小和步长
window_size = 640  # 窗口大小 (640列)
step_size = 20     # 步长

# 手动实现滑动窗口切割并将每个切片作为单独的矩阵保存
def create_slices(data, prefix):
    num_frames = data.shape[1]  # 获取列的总数
    slices = {}

    # 逐步切割数据，每个切片的大小为 (60, 640)
    for i in range(0, num_frames - window_size + 1, step_size):
        slice_segment = data[:, i:i + window_size]  # 获取一个 (60, 640) 的切片
        slice_name = f"{prefix}_slice_{i // step_size + 1:03}"  # 将切片编号格式化为三位数
        slices[slice_name] = slice_segment  # 将切片添加到字典中

    return slices

# 创建切片字典
doppler_profile_slices = create_slices(doppler_profile, 'doppler_profile')
micro_doppler_signature_slices = create_slices(micro_doppler_signature, 'micro_doppler_signature')

# 将所有切片字典保存为单个 .mat 文件
savemat(os.path.join(output_folder, 'doppler_profile_slices.mat'), doppler_profile_slices)
savemat(os.path.join(output_folder, 'micro_doppler_signature_slices.mat'), micro_doppler_signature_slices)

print("所有切片已生成并保存为单个文件，每个切片作为单独的矩阵变量。")