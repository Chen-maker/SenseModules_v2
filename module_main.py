from module_radar import SensorControl
from module_SignalProcessing import SignalProcessing
from module_plots import RangeDopplerPlots
import numpy as np
#import module_dataAugmentation
import scipy.io as sio
import logging
import json

class RadarApplication:
    def __init__(self, config_path='configuration.json', sensor_connected=False):
        self.config = self.load_config(config_path)
        self.sensor_connected = sensor_connected
        self.init_sensor = None
        self.signal_processing = SignalProcessing(self.config)
        self.plots = RangeDopplerPlots(SP_config=self.signal_processing)

    def load_config(self, path):
        try:
            with open(path, 'r') as fp:
                return json.load(fp)
        except IOError:
            logging.error(f"Unable to open the configuration file: {path}")
            return None
        except json.JSONDecodeError:
            logging.error(f"Error parsing the configuration file: {path}")
            return None

    def initialize_sensor(self):
        if self.sensor_connected:
            try:
                self.init_sensor = SensorControl(self.config)
            except Exception as e:
                logging.error(f"Error initializing sensor: {e}")
        else:
            logging.warning("Sensor not connected. Proceeding with recorded data.")

    def load_recorded_data(self, path):
        try:
            #return sio.loadmat(path + '.mat')['RawData']
            return sio.loadmat(path)['RawData']
        except IOError:
            logging.error(f"Unable to load recorded data from: {path}")
            return None

    def execute(self):
        # Implement your application logic here
        raw_data = None
        if self.sensor_connected:
            self.initialize_sensor()
            if self.init_sensor:
                raw_data = self.init_sensor.record_radar_data()
                # save data
                self.init_sensor.save_data(self.config['pathToData'], raw_data)
        else:
            raw_data = self.load_recorded_data(self.config['pathToData'])

        if raw_data is not None:
            intermediate_results = {}
            for step in self.config['processingSteps']:
                self.process_step(step, raw_data, intermediate_results)
        else:
            logging.error("No raw data available for processing.")

    def process_step(self, step_config, raw_data, intermediate_results):
        step_name = step_config['step']
        params = step_config.get('params', {})
        input_source = step_config.get('input', 'raw')  # default input source is raw data

        step_functions = {
            'reduce_BW': lambda data: self.signal_processing.get_BWreduced_data(data),
            'frame_extraction': lambda data: self.signal_processing.getFrames(data, **params),
            'frame_difference': lambda data: self.signal_processing.calculate_frame_differences(data),
            'flatten_frames': lambda data: self.signal_processing.flatten_frames(data),
            'get_rp': lambda data: self.signal_processing.getRP(data),
            'get_dp': lambda data: self.signal_processing.getDP(data),
            'get_ud': lambda data: self.signal_processing.getMicroDoppler(data),
            'get_rd_block': lambda data: self.signal_processing.getRDBlock(data),
            'get_mf_block': lambda data: self.signal_processing.getMultiFeatureEncoderBlock(data, K=params.get('K', 60)),
        }

        # Determine the input data
        if '.' in input_source:
            step, var = input_source.split('.')
            input_data = intermediate_results.get(step, {}).get(var)
        else:
            input_data = raw_data if input_source == 'raw' else intermediate_results.get(input_source)

        if input_data is None:
            logging.error(f"Invalid input for step: {step_name}")
            return

        # Check if input_data is valid and print its shape
        if hasattr(input_data, 'shape'):
            print(f"{step_name}: Input data shape - {input_data.shape}")
        else:
            print("Unknown input data shape")

        if step_name in step_functions:
            # Processing step
            result = step_functions[step_name](input_data)
            #logging.info(f'### Step name: {step_name} ### Output Shape: {result.shape}')

            intermediate_results[step_name] = result  # Store the result for potential use in later steps
        elif step_name == 'plot_function':
            # General plotting step
            plot_func_name = step_config['plot_func_name']
            if hasattr(self.plots, plot_func_name):
                plot_method = getattr(self.plots, plot_func_name)
                plot_method(input_data, **params)
                logging.info(f'### Plotting using {plot_func_name} ###')
            else:
                logging.error(f"Plot function {plot_func_name} not found in RangeDopplerPlots")
        else:
            logging.error(f"Unknown processing step: {step_name}")
True
def main():
    app = RadarApplication(sensor_connected=False)
    app.execute()

if __name__ == "__main__":
    main()

#mian里面只改一个True或者False就好了
#现在是3200帧，大约是3min23秒