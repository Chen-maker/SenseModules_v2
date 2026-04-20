import MiniRadar
from twopilabs.sense.x1000 import SenseX1000
import scipy.io as sio
import numpy as np
import logging
import time

class RadarBase:
    """ Base class for a radar system """

    def __init__(self, fstart: float, fstop: float, fsample: float, nsweeps: int, sweepTime: float, waitTime: float):
        """ Initialize radar with specified parameters """
        self.fstart = fstart
        self.fstop = fstop
        self.nsweeps = nsweeps
        self.sweepTime = sweepTime
        self.waitTime = waitTime
        self.totalDuration = sweepTime + waitTime
        self.f_sample = fsample
        self._calculate_parameters()

    def _calculate_parameters(self):
        """ Calculate radar parameters such as range and velocity """
        lambda_carrier = 3E8 / (self.fstart + (self.fstop - self.fstart) / 2)
        self.v_max = lambda_carrier / (4 * self.totalDuration)
        self.v_delta = lambda_carrier / (2 * self.nsweeps * self.totalDuration)
        self.d_max = 3E8 / 4 * self.f_sample * self.sweepTime / (self.fstop - self.fstart)
        self.d_delta = 3E8 / (2 * 1 / (self.fstop - self.fstart))

class MiniRadarObj(RadarBase):
    """ Radar class serving as an interface for the MiniRadar """
    DEFAULT_PORT = 'COM4'
    DEFAULT_PRESET = 'FTPLWB1BTPL'
    DEFAULT_GAIN = 0
    DEFAULT_VERBOSE = None

    def __init__(self, fstart: float = 126E9, fstop: float = 182E9, nsweeps: int = 50, sweepTime: float = 1.024E-3, waitTime: float = 0.976E-3, **kwargs):
        super().__init__(fstart, fstop, 1E6, nsweeps, sweepTime, waitTime)

        self.port = kwargs.get('port', self.DEFAULT_PORT)
        self.preset = kwargs.get('preset', self.DEFAULT_PRESET)
        self.gain = kwargs.get('gain', self.DEFAULT_GAIN)
        self.verbose_func = kwargs.get('verbose_func', self.DEFAULT_VERBOSE)

        self._initialize_device()

    def _initialize_device(self):
        """ Initialize and configure the radar device """
        try:
            self.device = MiniRadar.Device(self.verbose_func)
            self.device.connect(self.port)
            self._configure_device()
        except Exception as e:
            logging.error(f"Error initializing device: {e}")

    def _configure_device(self):
        """ Configure radar device settings """
        try:
            preset_conf = getattr(MiniRadar.Preset, self.preset)
            self.radarConfig = MiniRadar.Configuration(preset_conf)
            self.radarConfig.setupSweep(self.fstart, self.fstop, self.sweepTime)
            self.radarConfig.setupSweepRepeat(self.nsweeps, self.waitTime)
            self.radarConfig.setIFGain(self.gain)
            self.radarConfig.initDevice(self.device)
            self.device.writeCmd('UID?')
            self.device.writeCmd('TEMP?')
        except Exception as e:
            logging.error(f"Error configuring device: {e}")

    def getSamplesPerSweep(self):
        """ Method to access configuration details """
        pass

    def sweep(self):
        """ Perform a radar sweep and optionally save the data """

        try:
            self.device.cmdStartSweep()
            if_data = self.radarConfig.readIfDataNumpy(self.device)
            if_data = if_data.astype('float64')

            """
            Reshape data from (N_samples, N_chirps) to (N_chirps, 1, N_samples)
            """
            if_data = if_data.reshape(if_data.shape[1], 1 , if_data.shape[0])
            # if_data = np.flip(if_data, axis=0)
            # if_data = if_data.reshape(if_data.shape[1], if_data.shape[0])
            # if_data = if_data[:,np.newaxis,:]
            return if_data
        except Exception as e:
            logging.error(f"Error during sweep: {e}")
            return None

class SenseRadar(RadarBase):
    """ Radar class serving as an interface for the SenseX1000 """
    DEFAULT_TRACE = [0]  # Default to a single trace

    def __init__(self, fstart: float, fstop: float, nsweeps: int, sweepTime: float, waitTime: float, **kwargs):
        super().__init__(fstart, fstop, 5E6, nsweeps, sweepTime, waitTime)

        self.trace_list = kwargs.get('trace_list', self.DEFAULT_TRACE)
        self._initialize_device()

    def _initialize_device(self):
        """ Initialize and configure the SenseX1000 radar device """
        try:
            devices = SenseX1000.find_devices()
            if not devices:
                raise Exception("No SenseX1000 devices found")

            self.device = SenseX1000.open_device(devices[0], timeout=30)
            self._configure_device()
        except Exception as e:
            logging.error(f"Error initializing SenseX1000 device: {e}")

    def _configure_device(self):
        """ Configure SenseX1000 radar device settings """
        try:
            self.device.core.rst()
            self.device.core.cls()
            self.device.sense.frequency_start(self.fstart)
            self.device.sense.frequency_stop(self.fstop)
            self.device.sense.sweep_count(self.nsweeps)
            self.device.sense.sweep_time(self.sweepTime)
            self.device.sense.sweep_period(self.totalDuration)
            self.device.calc.trace_list(self.trace_list)  # Default: single channel capture
            self.config = self.device.sense.dump()
            print('Connected to SCPI Resource')
        except Exception as e:
            logging.error(f"Error configuring SenseX1000 device: {e}")

    def getSamplesPerSweep(self):
        """ Method to access configuration details """
        return self.config['SWEEP']['POINTS']

    def sweep(self):
        """ Perform a radar sweep """
        try:
            acq = self.device.initiate.immediate_and_receive()
            data = acq.read().array

            return data
        except Exception as e:
            logging.error(f"Error during SenseX1000 sweep: {e}")
            return None

class SensorControl:
    def __init__(self, config):
        self.config = config
        self._initialize_parameters()
        self.sensor = self._initialize_sensor()

    def _initialize_parameters(self):
        radar_settings = self.config.get('radar_settings', {})
        self.sensor_type = self.config.get('sensor_type')
        self.fstart = radar_settings.get('fstart')
        self.fstop = radar_settings.get('fstop')
        self.sweepTime = radar_settings.get('sweepTime')
        self.TotalTime = radar_settings.get('totalDuration')
        self.waitTime = self.TotalTime - self.sweepTime
        self.nsweeps = radar_settings.get('nsweeps')
        self.f_sample = radar_settings.get('f_sample')
        self.N_samples = int(np.round(self.sweepTime * self.f_sample) + 1)
        self.Nframes = radar_settings.get('Nframes')
        self.T_CPI = radar_settings.get('T_CPI')

    def _initialize_sensor(self):
        """ Initialize the appropriate radar sensor based on the provided type """
        if self.sensor_type == 'MiniRadar':
            self.port = self.config['radar_settings']['port']
            return MiniRadarObj(fstart=self.fstart, fstop=self.fstop, nsweeps=self.nsweeps, sweepTime=self.sweepTime, waitTime=self.waitTime, port=self.port)
        elif self.sensor_type == 'SenseX1000':
            return SenseRadar(fstart=self.fstart, fstop=self.fstop, nsweeps=self.nsweeps, sweepTime=self.sweepTime, waitTime=self.waitTime)
        else:
            logging.error("Invalid sensor type selected.")
            return None

    def precise_sleep(self,target_duration):
        """ Sleep for the target duration using time.sleep() and a busy-wait loop for higher precision """
        end_time = time.perf_counter() + target_duration
        while True:
            remaining = end_time - time.perf_counter()
            if remaining <= 0:
                break
            if remaining > 0.001:
                time.sleep(remaining - 0.001)  # Sleep for most of the remaining time
            else:
                time.sleep(0)  # Switch to a busy-wait loop for the final bit of time

    def record_radar_data(self):
        """ Record data from the radar sensor """
        raw_data = np.empty((int(self.Nframes), int(self.nsweeps), 1, int(self.N_samples)))
        if self.sensor:
            print('### Start Recording ###')
            for frame in range(self.Nframes):
                frame_start_time = time.perf_counter()
                raw_data[frame] = self.sensor.sweep()
                frame_end_time = time.perf_counter()
                frame_processing_time = frame_end_time - frame_start_time

                if frame_processing_time < self.T_CPI:
                    self.precise_sleep(self.T_CPI - frame_processing_time)
                else:
                    logging.error(
                        f"Processing time for frame {frame} exceeded CPI: {frame_processing_time * 1E3:.2f} ms > {self.T_CPI * 1E3:.2f} ms")

                frame_end_time_2 = time.perf_counter()
                print(f"CPI for frame {frame}: {(frame_end_time_2 - frame_start_time) * 1E3:.2f} ms")
            print('### Stop Recording ###')
            return raw_data
        else:
            logging.error("Sensor not initialized.")
            return None

    @staticmethod
    def save_data(file_name, data):
        """ Save radar data to a file """
        try:
            sio.savemat(file_name=file_name, mdict={'RawData': data})
        except Exception as e:
            logging.error(f"Error saving data: {e}")