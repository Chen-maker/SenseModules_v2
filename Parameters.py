import sys
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QDoubleValidator, QIntValidator
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout,QHBoxLayout, QLineEdit, QLabel, QSlider, QPushButton

# Constants
SPEED_OF_LIGHT = 3e8
f_sample = 5e6

class RadarConfigurator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Radar Configuration")

        # Initialize parameters
        self.fstart = 126e9
        self.fstop = 156e9
        self.sweepTime = 0.25e-3
        self.stopTime = 0.1e-3
        self.N_chirps = 60
        self.N_frames = 3200
        self.T_process = 40.0e-3
        self.range_filter_limits = [0.2, 3.1]  # [low, high]
        self.range_filter_idx = [0, round(self.sweepTime * f_sample)]

        # Set up layout
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Add sliders
        self.add_slider_with_input("fstart","GHz", 126, 182, int(self.fstart*1e-9), layout, step=1)
        self.add_slider_with_input("fstop","GHz", 126, 182, int(self.fstop * 1e-9), layout, step=1)
        self.add_slider_with_input("sweepTime","ms", 0.1, 10, self.sweepTime*1e3, layout, step=0.2, decimal_places=2)
        self.add_slider_with_input("stopTime","ms", 0.1, 10, self.stopTime * 1e3, layout, step=0.2, decimal_places=2)
        self.add_slider_with_input("N_chirps","", 1, 120, self.N_chirps, layout, step=10)
        self.add_slider_with_input("N_frames","", 1, 5000, self.N_frames, layout, step=100)
        self.add_slider_with_input("T_process","ms", 0, 80, self.T_process * 1e3, layout, step=0.1, decimal_places=1)

        # Add a button to compute configurations
        self.compute_button = QPushButton("Compute Configuration")
        self.compute_button.clicked.connect(self.compute_configurations)
        layout.addWidget(self.compute_button)

        # Results display
        self.results_label = QLabel("")
        self.shapes_label = QLabel("")
        layout.addWidget(self.results_label)
        layout.addWidget(self.shapes_label)

    def add_slider_with_input(self, label_text, unit, min_value, max_value, default, layout, step=1.0, decimal_places=0):
        """Create a slider with a QLineEdit for exact input that synchronizes with a single attribute, handling both integers and floats."""
        label = QLabel(f"{label_text}: {default} {unit}")
        layout.addWidget(label)

        # Horizontal layout to hold both slider and line edit
        sub_layout = QHBoxLayout()

        # Slider setup
        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(min_value * (10 ** decimal_places))
        slider.setMaximum(max_value * (10 ** decimal_places))
        slider.setValue(default * (10 ** decimal_places))
        slider.setSingleStep(step * (10 ** decimal_places))

        # LineEdit setup
        line_edit = QLineEdit()
        line_edit.setText(str(default))
        if decimal_places > 0:
            line_edit.setValidator(QDoubleValidator(min_value, max_value, decimal_places))
        else:
            line_edit.setValidator(QIntValidator(min_value, max_value))

        # Add widgets to the horizontal layout
        sub_layout.addWidget(slider)
        sub_layout.addWidget(line_edit)
        layout.addLayout(sub_layout)

        # Update the label and synchronize values function
        def update_value_from_slider(value):
            actual_value = value / (10 ** decimal_places)
            line_edit.setText(f"{actual_value:.{decimal_places}f}")
            label.setText(f"{label_text}: {actual_value:.{decimal_places}f} {unit}")
            self.sync_attribute(label_text, actual_value)


        def update_value_from_line_edit(text):
            try:
                value = float(text) * (10 ** decimal_places)
                if min_value * (10 ** decimal_places) <= value <= max_value * (10 ** decimal_places):
                    slider.setValue(int(value))
                    label.setText(f"{label_text}: {text} {unit}")
                    self.sync_attribute(label_text, float(text))
            except ValueError:
                pass  # handle or ignore invalid input

        slider.valueChanged.connect(update_value_from_slider)
        line_edit.textChanged.connect(update_value_from_line_edit)

        # Synchronize the initial value
        self.sync_attribute(label_text, default)

    def sync_attribute(self, label_text, value):
        if label_text == "N_chirps":
            self.N_chirps = int(value)
        elif label_text == "N_frames":
            self.N_frames = int(value)
        elif label_text == "fstart":
            self.fstart = int(value*1e9)
        elif label_text == "fstop":
            self.fstop = int(value*1e9)
        elif label_text == "sweepTime":
            self.sweepTime = value*1e-3
        elif label_text == "stopTime":
            self.stopTime = value*1e-3
        elif label_text == "T_process":
            self.T_process = value*1e-3


    def compute_configurations(self):
        """Compute and display radar configurations based on slider values."""
        try:
            # if self.N_chirps_total % self.N_frames != 0:
            #     raise ValueError(
            #         f"The total number of chirps ({self.N_chirps_total}) cannot be evenly divided into {self.N_frames} frames.")

            totalDuration = self.sweepTime + self.stopTime
            if totalDuration == 0:
                raise ValueError("Total duration cannot be zero.")

            N_chirps_total = self.N_chirps * self.N_frames
            totalDuration = self.sweepTime + self.stopTime
            mid_freq = (self.fstart + self.fstop) / 2
            lambda_carrier = SPEED_OF_LIGHT / mid_freq
            v_max = lambda_carrier / (4 * totalDuration)
            v_delta = lambda_carrier / (2 * self.N_chirps * totalDuration)
            d_max = SPEED_OF_LIGHT / 4 * f_sample * self.sweepTime / (self.fstop - self.fstart)
            d_delta = SPEED_OF_LIGHT / 2 * 1 / (self.fstop - self.fstart)

            T_meas = self.N_chirps * totalDuration
            T_res = T_meas + self.T_process
            T_max = self.N_frames * T_res

            ### variables
            N_samples = int(np.round(self.sweepTime * f_sample) + 1)
            offset = round(f_sample * self.sweepTime // 2)
            self.range_filter_idx[0] = offset - round(self.range_filter_limits[1] / d_delta)
            self.range_filter_idx[1] = offset - round(self.range_filter_limits[0] / d_delta)
            stft_nperseg = 50
            stft_noverlap = 20
            num_time_windows_stft = int(np.ceil((N_chirps_total-1) / (stft_nperseg-stft_noverlap)))
            ### Shapes
            shape_rawData = (N_chirps_total, 1, N_samples)
            shape_frameExtraction = (self.N_frames, self.N_chirps, 1, N_samples)
            shape_rangeProfile = (self.range_filter_idx[1]-self.range_filter_idx[0], N_chirps_total-1, 1)
            shape_DopplerProfile = (self.N_frames-1, self.N_chirps, 1)
            shape_rangeDoppler = (self.N_frames-1, self.range_filter_idx[1] - self.range_filter_idx[0], self.N_chirps, 1)
            shape_uDoppler = (self.N_chirps//2, num_time_windows_stft)


            self.results_label.setText(f"v_max: {np.round(v_max,3)} m/s\nv_delta: {np.round(v_delta*1e2,3)} cm/s\nd_max: {np.round(d_max,3)} m\n"
                                       f"d_delta: {np.round(d_delta*1e3,2)} mm\nT_meas: {np.round(T_meas*1e3,2)} ms\nT_res: {np.round(T_res*1e3,2)} ms\nT_max: {np.round(T_max,2)} s")
            self.shapes_label.setText(f"shape_rawData: {shape_rawData} - {np.prod(shape_rawData)/1000}k\nshape_frameExtraction: {shape_frameExtraction} - {np.prod(shape_frameExtraction)/1000}k\n"
                                      f"shape_rangeProfile: {shape_rangeProfile} - {np.prod(shape_rangeProfile)/1000}k\nshape_DopplerProfile: {shape_DopplerProfile} - {np.prod(shape_DopplerProfile)/1000}k\n"
                                      f"shape_rangeDoppler: {shape_rangeDoppler} - {np.prod(shape_rangeDoppler)/1000}k\nshape_uDoppler: {shape_uDoppler} - {np.prod(shape_uDoppler)/1000}k")

        except ValueError as e:
            self.results_label.setText(str(e))
            self.shapes_label.setText(str(e))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = RadarConfigurator()
    window.show()
    sys.exit(app.exec())
