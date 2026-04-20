import numpy as np
from scipy.io import loadmat, savemat
from scipy.interpolate import interp1d
import os

# 定义需要处理的人员和序列列表
persons = [1, 3, 5, 7, 8, 9]
sequences = [1, 2, 3, 4, 5, 6, 7, 8]

# 定义一些处理参数
target_horizontal_length = 6400
target_vertical_length = 60  # 微多普勒签名的目标纵轴长度
window_size = 160
step_size = 10

def interpolate_doppler_profile_horizontal(data, target_length):
    original_length = data.shape[1]
    x_original = np.linspace(0, original_length - 1, original_length)
    x_target = np.linspace(0, original_length - 1, target_length)
    data_interp_horizontal = np.zeros((data.shape[0], target_length))

    for i in range(data.shape[0]):
        f = interp1d(x_original, data[i, :], kind='linear')
        data_interp_horizontal[i, :] = f(x_target)
    return data_interp_horizontal

def interpolate_and_compress_micro_doppler(data, target_vertical_length, target_horizontal_length):
    x_original = np.linspace(0, data.shape[0] - 1, data.shape[0])
    x_target = np.linspace(0, data.shape[0] - 1, target_vertical_length)
    data_interp_vertical = np.zeros((target_vertical_length, data.shape[1]))

    for i in range(data.shape[1]):
        f = interp1d(x_original, data[:, i], kind='linear')
        data_interp_vertical[:, i] = f(x_target)

    # 横轴压缩
    if data_interp_vertical.shape[1] != target_horizontal_length:
        compressed_data = data_interp_vertical[:, :target_horizontal_length]
    else:
        compressed_data = data_interp_vertical

    return compressed_data

def add_gaussian_noise(data, noise_scale=0.05):
    data_std = np.std(data)
    noise = np.random.normal(loc=0, scale=noise_scale * data_std, size=data.shape)
    return data + noise

def create_slices(data, prefix, window_size, step_size):
    num_frames = data.shape[1]
    slices = {}
    for i in range(0, num_frames - window_size + 1, step_size):
        slice_segment = data[:, i:i + window_size]
        slice_name = f"{prefix}_slice_{i // step_size + 1:04}"
        slices[slice_name] = slice_segment
    return slices

# 遍历每个 Person 和每个 sequence
for person in persons:
    for seq in sequences:
        # 构造 base_directory 等路径
        base_directory = rf'D:\Code\bachelor\SenseModules_v2\methode2\raw_human_activities_try160\Person{person}\sequence{seq}'
        input_folder = os.path.join(base_directory)
        output_folder_no_noise = os.path.join(base_directory, 'processed_data')
        output_folder_with_noise = os.path.join(base_directory, 'processed_with_noise_data')

        # 检查原始数据文件是否存在，如果不存在则跳过当前循环
        doppler_profile_path = os.path.join(input_folder, 'doppler_profile_data.mat')
        micro_doppler_signature_path = os.path.join(input_folder, 'micro_doppler_signature_data.mat')
        
        if not (os.path.exists(doppler_profile_path) and os.path.exists(micro_doppler_signature_path)):
            print(f"Skipping Person{person}/sequence{seq}: data files not found.")
            continue

        # 读取数据
        doppler_profile_data = loadmat(doppler_profile_path)
        micro_doppler_signature_data = loadmat(micro_doppler_signature_path)

        doppler_profile = doppler_profile_data['doppler_profile'].T
        micro_doppler_signature = micro_doppler_signature_data['micro_doppler_signature']

        print(f"Processing Person{person}/sequence{seq}")
        print("Doppler Profile (转置后) shape:", doppler_profile.shape)
        print("Micro Doppler Signature shape:", micro_doppler_signature.shape)

        # 数据预处理（无噪声）
        doppler_profile_processed_no_noise = interpolate_doppler_profile_horizontal(doppler_profile, target_horizontal_length)
        micro_doppler_signature_processed_no_noise = interpolate_and_compress_micro_doppler(micro_doppler_signature, target_vertical_length, target_horizontal_length)

        # 添加噪声数据
        doppler_profile_processed_with_noise = add_gaussian_noise(doppler_profile_processed_no_noise, noise_scale=0.2)
        micro_doppler_signature_processed_with_noise = add_gaussian_noise(micro_doppler_signature_processed_no_noise, noise_scale=0.2)

        # 转换数据类型（可选）
        doppler_profile_processed_with_noise = doppler_profile_processed_with_noise.astype(np.float32)
        micro_doppler_signature_processed_with_noise = micro_doppler_signature_processed_with_noise.astype(np.float32)
        doppler_profile_processed_no_noise = doppler_profile_processed_no_noise.astype(np.float32)
        micro_doppler_signature_processed_no_noise = micro_doppler_signature_processed_no_noise.astype(np.float32)

        print("处理后数据形状（无噪声）:")
        print("Doppler Profile shape:", doppler_profile_processed_no_noise.shape)
        print("Micro Doppler Signature shape:", micro_doppler_signature_processed_no_noise.shape)

        print("处理后数据形状（有噪声）:")
        print("Doppler Profile shape:", doppler_profile_processed_with_noise.shape)
        print("Micro Doppler Signature shape:", micro_doppler_signature_processed_with_noise.shape)

        # 创建输出文件夹（如果不存在则创建）
        if not os.path.exists(output_folder_no_noise):
            os.makedirs(output_folder_no_noise)

        if not os.path.exists(output_folder_with_noise):
            os.makedirs(output_folder_with_noise)

        # 对无噪声数据切片并保存
        doppler_profile_slices_no_noise = create_slices(doppler_profile_processed_no_noise, 'doppler_profile', window_size, step_size)
        micro_doppler_signature_slices_no_noise = create_slices(micro_doppler_signature_processed_no_noise, 'micro_doppler_signature', window_size, step_size)

        savemat(os.path.join(output_folder_no_noise, 'doppler_profile_slices.mat'), doppler_profile_slices_no_noise)
        savemat(os.path.join(output_folder_no_noise, 'micro_doppler_signature_slices.mat'), micro_doppler_signature_slices_no_noise)

        print("无噪声切片数据已保存到 'processed_data' 文件夹中。")

        # 对有噪声数据切片并保存
        doppler_profile_slices_with_noise = create_slices(doppler_profile_processed_with_noise, 'doppler_profile', window_size, step_size)
        micro_doppler_signature_slices_with_noise = create_slices(micro_doppler_signature_processed_with_noise, 'micro_doppler_signature', window_size, step_size)

        savemat(os.path.join(output_folder_with_noise, 'doppler_profile_slices.mat'), doppler_profile_slices_with_noise)
        savemat(os.path.join(output_folder_with_noise, 'micro_doppler_signature_slices.mat'), micro_doppler_signature_slices_with_noise)

        print("有噪声切片数据已保存到 'processed_with_noise_data' 文件夹中。")
        print("----------------------------------------------------------")

print("所有指定的 Person 和 sequence 都已处理完毕！")
