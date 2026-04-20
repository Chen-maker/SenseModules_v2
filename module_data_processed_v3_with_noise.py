import numpy as np
from scipy.io import loadmat, savemat
from scipy.interpolate import interp1d
import os

# 定义文件路径
base_directory = r'D:\Code\bachelor\SenseModules_v2\methode2\raw_human_activities\Person7\sequence8'
input_folder = os.path.join(base_directory)

# 定义输出文件夹
output_folder_no_noise = os.path.join(base_directory, 'processed_data')
output_folder_with_noise = os.path.join(base_directory, 'processed_with_noise_data')

# 定义输入文件路径
doppler_profile_path = os.path.join(input_folder, 'doppler_profile_data.mat')
micro_doppler_signature_path = os.path.join(input_folder, 'micro_doppler_signature_data.mat')

# 读取 .mat 文件中的数据
doppler_profile_data = loadmat(doppler_profile_path)
micro_doppler_signature_data = loadmat(micro_doppler_signature_path)

# 假设数据存储在 .mat 文件中的键名称
doppler_profile = doppler_profile_data['doppler_profile'].T  # shape: 60 x N (转置后)
micro_doppler_signature = micro_doppler_signature_data['micro_doppler_signature']  # shape: 50 x M

# 打印原始数据形状
print("Doppler Profile (转置后) shape:", doppler_profile.shape)
print("Micro Doppler Signature shape:", micro_doppler_signature.shape)

# 目标横轴和纵轴长度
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

# 函数：将 micro_doppler_signature 的纵轴插值到 target_vertical_length，横轴压缩到 target_horizontal_length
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
        compressed_data = data_interp_vertical[:, :target_horizontal_length]  # 截取到精确的长度
    else:
        compressed_data = data_interp_vertical

    return compressed_data

# 添加高斯噪声的函数
def add_gaussian_noise(data, noise_scale=0.05):
    """
    为数据添加高斯噪声。
    参数:
    - data: ndarray，输入数据。
    - noise_scale: float，噪声强度，相对于数据标准差的比例。
    返回:
    - noisy_data: ndarray，添加噪声后的数据。
    """
    data_std = np.std(data)  # 数据标准差
    noise = np.random.normal(loc=0, scale=noise_scale * data_std, size=data.shape)  # 生成高斯噪声
    return data + noise

# 对 doppler_profile 和 micro_doppler_signature 进行处理（不加噪声）
doppler_profile_processed_no_noise = interpolate_doppler_profile_horizontal(doppler_profile, target_horizontal_length)
micro_doppler_signature_processed_no_noise = interpolate_and_compress_micro_doppler(micro_doppler_signature, target_vertical_length, target_horizontal_length)

# 对数据添加噪声
doppler_profile_processed_with_noise = add_gaussian_noise(doppler_profile_processed_no_noise, noise_scale=0.3)
micro_doppler_signature_processed_with_noise = add_gaussian_noise(micro_doppler_signature_processed_no_noise, noise_scale=0.3)

# 转换数据类型以减少内存（可选）
doppler_profile_processed_with_noise = doppler_profile_processed_with_noise.astype(np.float32)
micro_doppler_signature_processed_with_noise = micro_doppler_signature_processed_with_noise.astype(np.float32)
doppler_profile_processed_no_noise = doppler_profile_processed_no_noise.astype(np.float32)
micro_doppler_signature_processed_no_noise = micro_doppler_signature_processed_no_noise.astype(np.float32)

# 打印处理后的数据形状
print("处理后数据形状（无噪声）:")
print("Doppler Profile shape:", doppler_profile_processed_no_noise.shape)
print("Micro Doppler Signature shape:", micro_doppler_signature_processed_no_noise.shape)

print("处理后数据形状（有噪声）:")
print("Doppler Profile shape:", doppler_profile_processed_with_noise.shape)
print("Micro Doppler Signature shape:", micro_doppler_signature_processed_with_noise.shape)

# 定义窗口大小和步长
window_size = 640  # 窗口大小 (640列)
step_size = 20     # 步长

# 手动实现滑动窗口切割并将每个切片作为单独的矩阵保存
def create_slices(data, prefix, window_size, step_size):
    num_frames = data.shape[1]  # 获取列的总数
    slices = {}
    # 逐步切割数据，每个切片的大小为 (60, 640)
    for i in range(0, num_frames - window_size + 1, step_size):
        slice_segment = data[:, i:i + window_size]
        slice_name = f"{prefix}_slice_{i // step_size + 1:03}"
        slices[slice_name] = slice_segment
    return slices

# 创建输出文件夹（如果不存在则创建）
if not os.path.exists(output_folder_no_noise):
    os.makedirs(output_folder_no_noise)

if not os.path.exists(output_folder_with_noise):
    os.makedirs(output_folder_with_noise)

# 针对无噪声数据切片并保存
doppler_profile_slices_no_noise = create_slices(doppler_profile_processed_no_noise, 'doppler_profile', window_size, step_size)
micro_doppler_signature_slices_no_noise = create_slices(micro_doppler_signature_processed_no_noise, 'micro_doppler_signature', window_size, step_size)

# 按照参考的命名规则，只保留 doppler_profile_slices.mat 和 micro_doppler_signature_slices.mat
savemat(os.path.join(output_folder_no_noise, 'doppler_profile_slices.mat'), doppler_profile_slices_no_noise)
savemat(os.path.join(output_folder_no_noise, 'micro_doppler_signature_slices.mat'), micro_doppler_signature_slices_no_noise)

print("无噪声切片数据已保存到 'processed_data' 文件夹中。")

# 针对有噪声数据切片并保存
doppler_profile_slices_with_noise = create_slices(doppler_profile_processed_with_noise, 'doppler_profile', window_size, step_size)
micro_doppler_signature_slices_with_noise = create_slices(micro_doppler_signature_processed_with_noise, 'micro_doppler_signature', window_size, step_size)

savemat(os.path.join(output_folder_with_noise, 'doppler_profile_slices.mat'), doppler_profile_slices_with_noise)
savemat(os.path.join(output_folder_with_noise, 'micro_doppler_signature_slices.mat'), micro_doppler_signature_slices_with_noise)

print("有噪声切片数据已保存到 'processed_with_noise_data' 文件夹中。")
