import numpy as np
import scipy.signal as signal
from scipy.signal import stft
from scipy.signal import hilbert
import logging
#simple1.mat has RawData,import it as data
#data.shape=(N_frames, N_chirps_per_frame, N_channels, N_samples)
#N_frames:
#
#
##RawData 矩阵的形状为： (3200, 60, 1, 1251)
#
class SignalProcessing:
    SPEED_OF_LIGHT = 3E8  # Speed of light in m/s

    def __init__(self, config):
        self.config = config   #应该是一个字典，把字典赋值config给self.config
        self._initialize_parameters()  
        self._calculate_parameters()

    def _initialize_parameters(self):
        radar_settings = self.config.get('radar_settings', {}) #把self.config里的'radar_settings' 给 radar_settings
        self.sensor_type = self.config.get('sensor_type')      #把self.config里的'sensor_type' 给 self.sensor_type

        self.fstart = radar_settings.get('fstart')
        self.fstop = radar_settings.get('fstop')
        self.sweepTime = radar_settings.get('sweepTime')
        self.totalDuration = radar_settings.get('totalDuration')
        self.nsweeps = radar_settings.get('nsweeps')
        self.f_sample = radar_settings.get('f_sample')

        self.distance_RX = radar_settings.get('distance_RX', None)
        self.reduction_percentage = self.config.get('reduction_percentage', 0)
        self.use_zp_keep_dim = self.config.get('use_zp_keep_dim', True)
        self.shapeOfCube = self.config.get('shapeOfCube')
        range_filter_limits = self.config.get('range_filter_limits', [0, 0])
        self.range_filter_low = range_filter_limits[0]
        self.range_filter_high = range_filter_limits[1]
        self.window_type = 'hann'

    'Methods to calculate parameters'
    def _calculate_parameters(self):
        if not (self.fstart and self.fstop and self.totalDuration and self.nsweeps and self.f_sample):
            logging.error("Radar settings parameters are missing.")
            return

        mid_freq = (self.fstart + self.fstop) / 2 # 
        self.lambda_carrier = self.SPEED_OF_LIGHT / mid_freq   #算出波长 
        self.v_max = self.lambda_carrier / (4 * self.totalDuration)  #计算雷达系统能够检测的最大速度(v_max)
        self.v_delta = self.lambda_carrier / (2 * self.nsweeps * self.totalDuration)  #速度分辨率是雷达系统能够分辨的最小速度差异(v_delta)
        self.d_max = self.SPEED_OF_LIGHT / 4 * self.f_sample * self.sweepTime / (self.fstop - self.fstart)  #这一行代码用于计算雷达系统能够检测的最大距离 (d_max)
        self.d_delta = self.SPEED_OF_LIGHT / 2 * 1 / (self.fstop - self.fstart)  #这一行代码用于计算雷达系统的距离分辨率 (d_delta)
        self.d_delta *= (1 - self.reduction_percentage / 100)  ## if zp is used, use bin spacing instead of range resolution??

        self._calculate_velocity_filter()
        self._calculate_range_and_velocity_axes()

    def _calculate_velocity_filter(self):
        velocity_filter_range = [0, self.v_max]  #速度范围是0到self.v_max
        # velocity_filter_range = [2*self.v_delta,self.v_max]  #为什么不用？
        self.velocity_filter_index = [
            round(velocity_filter_range[0] / self.v_delta),  
            round(velocity_filter_range[1] / self.v_delta)   #把速度最大值分成最小分辨率的整数倍(n)，然后作为速度index=[0,n*delta],这是一个只有两个元素的列表
        ]

    def _calculate_range_and_velocity_axes(self):
        reduction_factor = 1 / (1 - self.reduction_percentage / 100)
        self.offset = round(self.f_sample * self.sweepTime * reduction_factor / 2)
        # self.offset = round(self.f_sample * self.sweepTime // 2) # Leander
        self.filter_range = [0, 0]  # init: [0,0]. final:[350,440]
        self.filter_range[1] = self.offset - int(np.floor(self.range_filter_low / self.d_delta))
        self.filter_range[0] = self.offset - int(np.floor(self.range_filter_high / self.d_delta))

        self.range_axis = self.d_max - self.d_delta * np.arange(start=self.filter_range[0],
                                                                stop=self.filter_range[1])
        # self.range_axis = np.flip(self.range_axis[(-self.filter_range[1] + self.offset):(-self.filter_range[0] + self.offset)])
        # np.flip(np.linspace(0.2,0.5,90))
        self.velocity_axis = np.concatenate(
            (self.v_delta * np.arange(start=-self.nsweeps // 2, stop=0),
             self.v_delta * np.arange(start=0, stop=self.nsweeps // 2)), axis=0)

        # cut velocity axis according to velocity_filter_index
        vel_offset = int(np.ceil(self.nsweeps / 2))
        self.velocity_axis = np.concatenate(
            (self.velocity_axis[:(vel_offset - self.velocity_filter_index[0])],
             self.velocity_axis[(vel_offset + self.velocity_filter_index[0] + 1):]), axis=0)

    'Methods to configure new BW'
    def _adjust_bandwidth(self):
        bandwidth = self.fstop - self.fstart
        center_frequency = (self.fstart + self.fstop) / 2
        # Reduce the bandwidth by the specified percentage
        new_bandwidth = bandwidth * (1 - self.reduction_percentage / 100)
        # Adjust the start and stop frequencies around the center frequency with the new bandwidth
        new_fstart = center_frequency - new_bandwidth / 2
        new_fstop = center_frequency + new_bandwidth / 2
        return new_fstart, new_fstop

    def _adjust_sweep_time(self):
        # Reduce the sweepTime by the specified percentage
        new_sweepTime = self.sweepTime * (1 - self.reduction_percentage / 100)
        # Adjust the waitTime to keep totalTime the same
        new_waitTime = self.totalDuration - new_sweepTime
        return new_sweepTime, new_waitTime

    def _adjust_BW_Tsw(self):
        """
        Adjusts both the bandwidth and sweep time.
        """
        self.fstart, self.fstop = self._adjust_bandwidth()
        self.sweepTime, self.waitTime = self._adjust_sweep_time()

    def get_BWreduced_data(self,data: np.ndarray, Keep_Dim_Use_ZP=True)-> np.ndarray:
        """
        Process raw data with reduced bandwidth.
        data.shape[2] is the number of ADC samples (N_samples).
        """
        nsamples = data.shape[2]

        # 1- Calculate new configurations
        self._adjust_BW_Tsw()
        self._calculate_parameters()

        # 2- Process raw data
        # calculate the number of elements to be removed
        num_zeros = int(nsamples * 0.5 * self.reduction_percentage / 100)
        zp_data = data.copy()
        if Keep_Dim_Use_ZP:
            # set the first and last num_zeros elements to zero along n_samples axis
            zp_data[..., :num_zeros] = 0
            zp_data[..., -num_zeros:] = 0
        else:
            # remove the first and last elements along n_samples axis
            zp_data = data[..., num_zeros:-num_zeros]

        return zp_data

    'Transformation methods'
    @staticmethod
    def _applyThreshold(data: np.ndarray,threshold: float)-> np.ndarray:
        """ apply threshold search on two dimensional matrix """
        # 1. Check for 2 dimensional input array
        if len(data.shape) < 2:
            return np.zeros(1)
        dataCopy = np.copy(data)
        for i in np.arange(dataCopy.shape[0]):
            for j in np.arange(dataCopy.shape[1]):
                if np.abs(dataCopy[i,j]) < threshold:
                    dataCopy[i,j] = 0
        return dataCopy

    def transform2DFFT(self,data: np.ndarray)-> np.ndarray:  
        """
        Compute 2D FFT for each frame of the data.
        Applies a window and normalizes the data before performing the FFT.

        Parameters:
        data (np.ndarray): Input data array.

        Returns:
        np.ndarray: Transformed data after applying 2D FFT.
        """
        # Define window and scaling factor
        windowRange = signal.windows.get_window(window=self.window_type,Nx=data.shape[0])  #data.shape[0]就是N_frames，画面的帧数，是一个数字
        windowDoppler = signal.windows.get_window(window=self.window_type,Nx=data.shape[1]) #data是一个n*m的数据，计算得到的是1*n的数组（具体的数据计算参考公式）
        norm_factor = 1 / (np.sum(windowRange) * np.sum(windowDoppler)) 

        # Apply window to data
        data = data * windowDoppler
        data = data.T * windowRange
        data = norm_factor * data.T

        # Calculate 2D FFT
        #pwr = int(np.ceil(np.log2(data.shape[0])))
        #dataFFT = np.fft.fftn(data,s=[2**pwr,data.shape[1]]) # Leander
        dataFFT = np.fft.fftn(data)
        dataFFT = np.fft.fftshift(dataFFT) # over all axes

        # Cut out single-sided spectrum and correct for power
        dataFFT = 2*dataFFT[:dataFFT.shape[0]//2,:]
        return dataFFT

    def transform1DFFT(self, data_1channel: np.ndarray, fft_axis=0) -> np.ndarray:
        """
        Compute 1D FFT for a single channel of the data.
        Applies a window and normalizes the data before performing the FFT.

        Parameters:
        data_1channel (np.ndarray): Input data array for a single channel.
        fft_axis (int): Axis along which the FFT is computed (default: 0).

        Returns:
        np.ndarray: Transformed data after applying 1D FFT, as complex64.
        """
        # Adjust the window range based on the fft_axis
        window_size = data_1channel.shape[fft_axis]
        windowRange = signal.windows.get_window(self.window_type, window_size)
        if fft_axis == 0:
           windowRange = windowRange[:, np.newaxis]  # For fft_axis=0, shape should be (N, 1)
        else:
           windowRange = windowRange[np.newaxis, :]  # For fft_axis=1, shape should be (1, N)

        norm_factor = 1 / np.sum(windowRange.flatten())  # Normalization factor
        data_1channel = data_1channel * windowRange  # Apply window
        data_1channel = norm_factor * data_1channel  # Normalize

        # Ensure data_1channel is complex64
        data_1channel = data_1channel.astype(np.float64)

        # Perform FFT and FFT shift, and ensure result is complex64
        dataFFT = np.fft.fft(data_1channel, axis=fft_axis).astype(np.float32)
        dataFFT = np.fft.fftshift(dataFFT, axes=fft_axis).astype(np.float32)

        # Slicing to get single-sided spectrum, adjust based on the fft_axis
        slice_index = dataFFT.shape[fft_axis] // 2
        if fft_axis == 0:
           dataFFT = 2 * dataFFT[:slice_index, :]
        else:
           dataFFT = 2 * dataFFT[:, :slice_index]

        # Ensure the final output is complex64
        return dataFFT.astype(np.float64)

    def background_subtraction(self, data: np.ndarray) -> np.ndarray:
        pass

    def MTI_filter(self, data: np.ndarray, alpha=0.9, delete_cols=20) -> np.ndarray:
        num_rows, num_cols = data.shape
        # Initialize the clutter and output arrays
        C = np.zeros((num_rows, num_cols))
        s_prime = np.zeros((num_rows, num_cols))
        # Process the data to remove clutter
        for t  in range(num_cols):
            C[:,t] = alpha * C[:,t - 1] + (1 - alpha) * data[:,t]
            s_prime[:,t] = data[:,t] - C[:,t]
        s_prime = s_prime[:, delete_cols:]
        # return s_prime
        ################# Clipped And Normalized Data After MTI Filter ###############
        # Define the clipping range (2nd to 98th percentile)
        lower_percentile_2_98 = np.percentile(s_prime, 30)
        upper_percentile_2_98 = np.percentile(s_prime, 99)

        # Clip the data to the specified range
        clipped_after_mti_data_2_98 = np.clip(s_prime, lower_percentile_2_98, upper_percentile_2_98)

        # Normalize the clipped data
        norm_clipped_after_mti_data_2_98 = (clipped_after_mti_data_2_98 - np.min(clipped_after_mti_data_2_98)) / (
                    np.max(clipped_after_mti_data_2_98) - np.min(clipped_after_mti_data_2_98))
        return norm_clipped_after_mti_data_2_98

    @staticmethod
    def getFrames(data: np.ndarray, N_frames) -> np.ndarray:   
        """
        Reshape data from (N_chirps, N_channels, N_samples) to (N_frames, N_chirps_per_frame, N_channels, N_samples)
        """
        N_chirps, N_channels, N_samples = data.shape

        # Calculate the number of chirps per frame
        N_chirps_per_frame = N_chirps // N_frames

        # Check if the data can be evenly divided into frames
        if N_chirps % N_frames != 0:
            raise ValueError(f"The total number of chirps ({N_chirps}) cannot be evenly divided into {N_frames} frames.")

        # Reshape the data
        reshaped_data = data[:N_frames * N_chirps_per_frame].reshape(N_frames, N_chirps_per_frame, N_channels, N_samples)
        return reshaped_data

    @staticmethod
    def flatten_frames(data: np.ndarray) -> np.ndarray:  #每帧的chirp数量整合到一个数据，(2, 3, 4, 5)到(6, 4, 5)
        """
        Reshape radar data from (N_frames, N_chirps_per_frame, N_channels, N_samples)
        to (N_chirps, N_channels, N_samples).

        Parameters:
        data (numpy.ndarray): Input radar data of shape (N_frames, N_chirps_per_frame, N_channels, N_samples)

        Returns:
        numpy.ndarray: Reshaped radar data of shape (N_chirps, N_channels, N_samples)
        """
        N_frames, N_chirps_per_frame, N_channels, N_samples = data.shape
        N_chirps = N_frames * N_chirps_per_frame
        reshaped_data = np.reshape(data, (N_chirps, N_channels, N_samples))
        return reshaped_data

    @staticmethod
    def calculate_frame_differences(frames: np.ndarray) -> np.ndarray:    # 把相邻的两帧矩阵里的每个数据做插值组成新矩阵数据
        # Calculate differences along the first axis (assumed to be the frame axis)
        frame_differences = np.diff(frames, axis=0)
        # Optionally, you can append a zero-filled frame at the end to match the original shape
        # zero_frame = np.zeros_like(frames[0])
        # frame_differences = np.vstack([frame_differences, zero_frame])
        return frame_differences

    def getRP(self,data: np.ndarray)-> np.ndarray: #计算目标对于雷达的距离
        """
        Compute the range profile (RP) from the input data.

        Parameters:
        data (np.ndarray): Input data array with shape (slow_time, channels, fast_time).

        Returns:
        np.ndarray: Range profile with shape (filtered_range, slow_time - 1 chirp, channels).
        """
        # Compute FFT of single channels, cut to ROI, and sum over all channels.
        # in_data shape: (slow_time, channels, fast_time)
        # out_data shape: (filtered_range, slow_time - 1chirp, channels)
        RP = np.zeros(shape=(self.filter_range[1] - self.filter_range[0], data.shape[0] - 1, data.shape[1]), dtype='complex')
        for channel in np.arange(data.shape[1]):
            # (slow_time (or N_chirps), channels, fast_time (or N_samples)) -> (slow_time, fast_time) -> (slow_time, fast_time) -> (fast_time, slow_time)
            data_1channel = np.copy(data[:, channel, :].T)  # -> (slow_time, fast_time) -> (fast_time, slow_time)
            data_1channel -= data_1channel[:,0][:,np.newaxis] # Subtract the first chirp from all chirps
            data_1channel = data_1channel[:,1:]  # Remove the first chirp -> (fast_time, slow_time - 1chirp)
            # Apply 1D-FFT
            dataFFT = self.transform1DFFT(data_1channel, fft_axis=0)
            # Extract the filtered range and store in the RP array
            RP[:, :, channel] = dataFFT[self.filter_range[0]: self.filter_range[1], :]  # -> (filtered_range, slow_time - 1chirp)
        return RP

    def getDP(self,data: np.ndarray)-> np.ndarray: #计算目标对于雷达的速度
        """
        Compute the Doppler Profile (DP) from the input data.

        Parameters:
        data (np.ndarray): Input data array with shape (N_frames, N_chirps_per_frame, N_channels, N_samples).

        Returns:
        np.ndarray: Doppler Profile with shape (N_frames, N_chirps_per_frame - 1, N_channels).
        """
        N_frames, N_chirps_per_frame, N_channels, _ = data.shape[0], data.shape[1], data.shape[2], data.shape[3]
        offset_points = 0 # To do: should be fixed
        DP_real = np.zeros(shape=(N_frames, N_chirps_per_frame-offset_points, N_channels))
        for channel in range(N_channels):
            for frame in range(N_frames):
                # At this point data.array is of dimension N_chirps_per_frame x N_channels x N_samples
                # Compute FFT of single frames and channels and cut to ROI
                data_frame = np.transpose(np.squeeze(data[frame, :, channel, :])) #N_samples x N_chirps_per_frame
                dataFFT = self.transform2DFFT(data_frame)
                dataFFT = dataFFT[self.filter_range[0]:self.filter_range[1], :]
                dataFFT = np.abs(dataFFT)

                # DP. vector of Doppler values at a single frame.
                DP_real[frame, :, channel] = np.sum(np.abs(dataFFT), axis=0)  # 1 / dataFFT.shape[0] *
        return DP_real

    def getMicroDoppler(self,data: np.ndarray): #得出速度，时间，微多普勒特征
        """
        Compute the micro-Doppler signature from the input data.

        Parameters:
        data (np.ndarray): Input data array.

        Returns:
        Tuple containing the velocity, time, and micro-Doppler signature.
        """
        # To do: fix channels
        channel = 0

        data_1channel = data[:, channel, self.filter_range[0]:self.filter_range[1]].T  # -> (slow_time, fast_time) -> (fast_time, slow_time)
        data_1channel = data_1channel - data_1channel[:, 0][:, np.newaxis] # Subtract the first chirp from all chirps
        data_1channel = data_1channel[:, 1:]  # # Remove the first chirp -> (fast_time, slow_time - 1chirp)

        # Apply the Hilbert transform
        data_1channel = hilbert(data_1channel, axis=0)

        # Perform STFT
        fs = 1 / (self.v_delta / 2)
        velocity, t, Zxx = stft(data_1channel, fs=fs, nperseg=50, noverlap=20, return_onesided=False, axis=1)
        Zxx = np.fft.fftshift(Zxx, axes=1)
        Zxx = np.flip(Zxx, axis=1)

        # Compute the micro-Doppler signature
        # velocity = self.lambda_carrier / 2 * f
        micro_doppler_signature = np.abs(Zxx)
        #micro_doppler_signature = np.log10(micro_doppler_signature)
        micro_doppler_signature = np.sum(micro_doppler_signature, axis=0)
        # micro_doppler_signature = np.abs(Zxx[40,...]) ** 2
        return {
            'velocity': velocity,
            'time': t,
            'signature': micro_doppler_signature
        }

    def getRDBlock(self,data: np.ndarray)-> np.ndarray:  #在不同距离，速度下的反射特性
        """
        Compute the Range-Doppler (RD) block from input data.

        Parameters:
        data (np.ndarray): Input data array with shape (num_frames, num_chirps, num_channels, samples).

        Returns:
        np.ndarray: RD block with shape (num_frames, filter_range_size, num_chirps, num_channels).
        """
        num_frames, num_chirps, num_channels, _ = data.shape
        filter_range_size = self.filter_range[1] - self.filter_range[0]

        # Initialize the RD block array
        RDblock = np.zeros(shape=(num_frames, filter_range_size, num_chirps, num_channels), dtype='complex')

        for frame in range(num_frames):
            for channel in range(num_channels):
                # 2D FFT transformation on data per frame and channel
                dataFFT = self.transform2DFFT(np.transpose(data[frame, :, channel, :]))

                # Applying range filter
                dataFFT = dataFFT[self.filter_range[0]:self.filter_range[1], :]

                # Applying velocity filter
                offset = self.nsweeps // 2
                velocity_filter_start, velocity_filter_end = (offset - self.velocity_filter_index[0],
                                                             offset + self.velocity_filter_index[0] + 1)
                '''
                dataFFT = np.concatenate((dataFFT[:, :velocity_filter_start], dataFFT[:, velocity_filter_end:]), axis=1)
                '''
                ### or:
                # Ensuring the shapes match by padding or truncating the dataFFT array
                if velocity_filter_start > 0:
                    dataFFT = np.concatenate((dataFFT[:, :velocity_filter_start], dataFFT[:, velocity_filter_end:]),
                                             axis=1)

                # Ensure the resulting dataFFT has the correct number of chirps
                if dataFFT.shape[1] < num_chirps:
                    padding = num_chirps - dataFFT.shape[1]
                    dataFFT = np.pad(dataFFT, ((0, 0), (0, padding)), mode='constant', constant_values=0)
                elif dataFFT.shape[1] > num_chirps:
                    dataFFT = dataFFT[:, :num_chirps]
                #####
                RDblock[frame, :, :, channel] = dataFFT

        return RDblock

    def getMultiFeatureEncoderBlock(self, RDcomplex: np.ndarray, K=60) -> np.ndarray:  #该编码块提供了目标的反射强度、距离、速度和角度信息
        """
        Compute a multi-feature encoder block from RD complex data.

        Parameters:
        RDcomplex (np.ndarray): Input RD block with shape (frames, range_bins, velocity_bins, channels).
        K (int): Number of points with the largest magnitude to consider.

        Returns:
        np.ndarray: Multi-feature block with shape (frames, K, features). (4 features: magnitude,range,velocity,angle)
        """
        num_frames, _, _, num_channels = RDcomplex.shape
        multiFeatureBlock = np.zeros(shape=(num_frames, K, 4)) # 4 features: magnitude, range, velocity, angle

        # perform index search for K points with largest magnitude in RD
        for frame in range(num_frames):
            for channel in range(num_channels):
                RD = RDcomplex[frame,:,:,channel].copy()

                for k in range(K):
                    i, j = np.unravel_index(np.abs(RD).argmax(), RD.shape)
                    magnitude = np.abs(RD[i, j])
                    range_val = self.range_axis[i]
                    velocity  = self.velocity_axis[j]
                    angle = 0

                    if num_channels == 2:
                        # Calculate angle for dual-channel data
                        phase_diff = np.angle(RDcomplex[frame, i, j, 1]) - np.angle(RDcomplex[frame, i, j, 0])
                        angle = 0.5 * np.arcsin(self.lambda_carrier / (2 * np.pi * self.distance_RX) * phase_diff)

                    multiFeatureBlock[frame, k, :] = [magnitude, range_val, velocity, angle]
                    RD[i, j] = -np.inf  # Mark the used point as processed

        return multiFeatureBlock 


#先算RP,DP,MDP,RDBP,MFEBP