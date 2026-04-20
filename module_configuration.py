import json
#RawData 矩阵的形状为： (3200, 60, 1, 1251)
###     ###
def get_processingSteps():
    return {
        "processingSteps": [
            {"step": "frame_difference", "input": "raw"},         #输入raw原始数据，得到frame_difference
            {"step": "flatten_frames", "input": "raw"},           #输入raw原属数据，得到flatten_frames
            {"step": "get_rp", "input": "flatten_frames"},        #输入flatten_frames，格式是 (192000, 1, 1251) uses the original raw data
            {"step": "get_dp", "input": "frame_difference"},      #输入frame_difference，格式是 (3199, 60, 1, 1251)   DP为3199x60
            {"step": "get_ud", "input": "flatten_frames"},        #输入flatten_frames，格式是 (192000, 1, 1251) get_ud also uses the original raw data  得到ms；50x6401
            {"step": "get_rd_block", "input": "frame_difference"},#输入frame_difference，格式是 (3199, 60, 1, 1251)
           

            {"step": "plot_function", "plot_func_name": "plot_range_profile", "input": "get_rp", "params": {}, "fig_name": "range_profile_plot.png" ,"mat_file_name": "range_profile_data.mat" },
            {"step": "plot_function", "plot_func_name": "plot_doppler_profile", "input": "get_dp", "params": {},"fig_name": "doppler_profile_plot.png" ,"mat_file_name": "doppler_profile_data.mat"},
            {"step": "plot_function", "plot_func_name": "plot_microDoppler", "input": "get_ud.signature", "params": {}, "fig_name": "micro_doppler_plot.png","mat_file_name": "micro_doppler_signature_data.mat"}, 
            {"step": "plot_function", "plot_func_name": "plot_single_rd_frame", "input": "get_rd_block", "params": {"frame_idx": 40}}, #dont need save
            {"step": "plot_function", "plot_func_name": "plot_rangeDoppler_block", "input": "get_rd_block", "params": {},"fig_name": "RD_test.mp4","mat_file_name": "RD_test_data.mat"},
            #// Additional steps can be added here
        ]
    }
###     ###
def get_path_config():
    return {
        #"pathToData": 'raw_cont_gest',

        #"pathToData": 'sample_for_test/sample1.mat',
        "pathToData": 'raw_human_activities/Person7/sequence8/sample1.mat',

        "pathToDataRoot": 'raw_human_activities',
        "pathToMLDataset": 'ML_dataset',
        "pathToYOLODataset": 'yolo_dataset',
        "savePathMulti": 'MultiFeatureBlock_25sweepsBW_new',
        "savePathRD": 'RD_block_data_25sweepsBW_new',
        "savePathMicroDoppler": 'microDoppler_data',
        "savePathRangeProfile": 'RangeProfileData',
    }

def get_signal_processing_config():
    return {
        "reduction_percentage": 0,
        "use_zp_keep_dim": True,
        "range_filter_limits": [0.2, 3.1],
        "detectionAlgorithm": {
            "type": "STA_LTA_VarWin_DP",                #"type": "STA_LTA_VarWin_DP" or "STA_LTA_VarWin_RD" or "STA_LTA_FixWin_RD"
            "preset": "SenseRadar_absolute_25_DP_HAR"},  # "preset": "SenseRadar_absolute_25_DP_4t" or "SenseRadar_absolute_25"
        "persons": ['Person1', 'Person2'], #, 'Person3', 'Person4','Person5', 'Person6','Person7', 'Person8', 'Person9', 'Person10'
        "test_persons": ['Person1'],
        "gestures": ['sequence1', 'sequence2','sequence3', 'sequence4','sequence5'],
        "samplesPerGesture": 2,
        "image_sizes": [(640, 640)],
        # ... other signal processing configurations
        "test_gesture": [0,1,2],
        "AllGesturesAugmented": False,
        "use_balanced_classes": False,
        "samples_factor": 40,
    }

def get_machine_learning_config():
    return {
        "matFilePaths": ['HGR_10P_3G_newAug_Dataset_p1_BW.mat', 'HGR_10P_3G_newAug_Dataset_p2_BW.mat'],
        "bestWeightsPath": 'best_weights_model1_HGR_newAug_10P_3G_v1_cv_BW',
        "loocvPath": 'resultsLeaveOnePersonOut_10P_3G_v1_BW',
        "CM_Path": 'CM_10P_3G_pfull_BW',
        "validation_split": 0.15
    }

def get_radar_config(sensor_type):
    if sensor_type == 'SenseX1000':
        return {
            "fstart": 126E9,
            "fstop": 156E9,
            "nsweeps": 60,
            "sweepTime": 0.25E-3,
            "totalDuration": 0.35E-3,
            "f_sample": 5E6,
            "distance_RX": 2e-3,
            "Nframes": 3200,
            "T_CPI": 60.0E-3,
        }
    elif sensor_type == 'MiniRadar':
        return {
            "fstart": 126E9,
            "fstop": 182E9,
            "nsweeps": 500,
            "sweepTime": 4E-3,
            "totalDuration": 6E-3,
            "f_sample": 1E6,
            "Nframes": 500,
            "T_CPI": 0.1E-3,
            "port": 'COM4',
        }
    else:
        raise ValueError("Unsupported sensor type")

###     ###
def generate_config(sensor_type):
    config = {
        "sensor_type": sensor_type,
        "radar_settings": get_radar_config(sensor_type),
        **get_path_config(),
        **get_signal_processing_config(),
        **get_machine_learning_config(),
        **get_processingSteps()
    }
    return config

# Usage
sensor_type = 'SenseX1000'  # 'SenseX1000' or 'MiniRadar'
config = generate_config(sensor_type)

# Write the configuration to a JSON file
with open('configuration.json', 'w') as fp:
    json.dump(config, fp, indent=4)