#1.数据采集过程：1.在configuratonjson和configurationpy里定义好保存路径。2.Module_mian运行保存数据 然后把工作目录下每次测量的数据转移到对应的sequence里

#数据处理过程：1.在data_processed文件里处理。先在开头路径里改一下保存好的路径，谈后运行开始处理数据，会保存切片到对应的sequence里



#micromicro   861.494368725952
#RP   0.533001303672791 - 0.269467860460281i


59.655067


"""
|-- 数据根目录 (D:\Code\bachelor\SenseModules_v2\methode2\raw_human_activities)
    |-- Person1
    |   |-- sequence1
    |   |   |-- processed_data
    |   |   |   |-- range_profile_slices.mat            # 包含289个切片
    |   |   |   |   |-- range_profile_slice_01           # 切片1, shape: (580, 19200)
    |   |   |   |   |-- range_profile_slice_02           # 切片2, shape: (580, 19200)
    |   |   |   |   |-- ...                              # 一直到 range_profile_slice_19
    |   |   |   |-- doppler_profile_slices.mat           # 包含289个切片
    |   |   |   |   |-- doppler_profile_slice_01         # 切片1, shape: (580, 19200)
    |   |   |   |   |-- doppler_profile_slice_02         # 切片2, shape: (580, 19200)
    |   |   |   |   |-- ...                              # 一直到 doppler_profile_slice_19
    |   |   |   |-- micro_doppler_signature_slices.mat   # 包含289个切片
    |   |   |   |   |-- micro_doppler_signature_slice_01 # 切片1, shape: (580, 19200)
    |   |   |   |   |-- micro_doppler_signature_slice_02 # 切片2, shape: (580, 19200)
    |   |   |   |   |-- ...                              # 一直到 micro_doppler_signature_slice_19
    |   |-- sequence2
    |   |   |-- processed_data
    |   |   |   |-- range_profile_slices.mat             # 同样包含289个切片，结构相同
    |   |   |   |-- doppler_profile_slices.mat
    |   |   |   |-- micro_doppler_signature_slices.mat
    |   |-- sequence3
    |   |   |-- processed_data
    |   |   |   |-- range_profile_slices.mat
    |   |   |   |-- doppler_profile_slices.mat
    |   |   |   |-- micro_doppler_signature_slices.mat
    |
    |-- Person2
    |   |-- sequence1
    |   |   |-- processed_data
    |   |   |   |-- range_profile_slices.mat             # 包含289个切片
    |   |   |   |-- doppler_profile_slices.mat
    |   |   |   |-- micro_doppler_signature_slices.mat
    |   |-- sequence2
    |   |   |-- processed_data
    |   |   |   |-- range_profile_slices.mat             # 包含289个切片，结构相同
    |   |   |   |-- doppler_profile_slices.mat
    |   |   |   |-- micro_doppler_signature_slices.mat
    |   |-- sequence3
    |   |   |-- processed_data
    |   |   |   |-- range_profile_slices.mat
    |   |   |   |-- doppler_profile_slices.mat
    |   |   |   |-- micro_doppler_signature_slices.mat

"""

