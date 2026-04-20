import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import scipy.io as sio

class RangeDopplerPlots:
    def __init__(self, SP_config):
        self.SP_config = SP_config
        self.k = 60

    def _set_k_largest(self, array, k):
        vec = array.flatten()
        sorted_vec = np.sort(vec)[::-1]
        largest_vec = sorted_vec[:k]
        mask = np.isin(array, largest_vec)
        array[~mask] = 0
        return array
    #just plot RP and didnt change anything
    def plot_range_profile(self, range_profile, fig_name='range_profile_plot.png', axis_labels=None, tick_params=None, cmap='viridis',mat_file_name='range_profile_data.mat'):
        # channels 0. can be added to param?

        fig, ax = plt.subplots(figsize=(6, 4), dpi=120)

        # Customize axes and labels if provided
        if axis_labels:
            ax.set_xlabel(axis_labels.get('xlabel', 'Frame'), fontsize=24)
            ax.set_ylabel(axis_labels.get('ylabel', 'Range (m)'), fontsize=24)
        if tick_params:
            ax.tick_params(labelsize=tick_params.get('labelsize', 24))

        # Display the plot
        ax.imshow(np.abs(range_profile), cmap=cmap, aspect='auto')
        fig.tight_layout()

        # Optionally save the figure
        if fig_name:
            fig.savefig(fig_name, format='png', dpi=600, bbox_inches='tight', pad_inches=0.2, transparent=False)

         #保存为.mat文件
        if mat_file_name:
            sio.savemat(mat_file_name, {'range_profile': range_profile})
           



        plt.show()

    def plot_doppler_profile(self, doppler_profile, fig_name='doppler_profile_plot.png', axis_labels=None, tick_params=None, cmap='viridis',mat_file_name='doppler_profile_data.mat'):
        channel = 0 # channels 0. can be added to param?
        doppler_profile = doppler_profile[:,:,channel]
        fig, ax = plt.subplots(figsize=(6, 4), dpi=120)

        # Customize axes and labels if provided
        if axis_labels:
            ax.set_xlabel(axis_labels.get('xlabel', 'Frame'), fontsize=24)
            ax.set_ylabel(axis_labels.get('ylabel', 'Velocity (m/s)'), fontsize=24)
        if tick_params:
            ax.tick_params(labelsize=tick_params.get('labelsize', 24))

        # Display the plot
        ax.imshow(doppler_profile.T, cmap=cmap, aspect='auto')
        fig.tight_layout()

        # Optionally save the figure
        if fig_name:
            fig.savefig(fig_name, format='png', dpi=600, bbox_inches='tight', pad_inches=0.2, transparent=False)
 
         # 保存 doppler_profile 数据为 .mat 文件
        if mat_file_name:
           sio.savemat(mat_file_name, {'doppler_profile': doppler_profile})
           
        plt.show()

    def plot_microDoppler(self, micro_doppler_signature, velocity=None, time=None, fig_name='micro_doppler_plot.png', axis_labels=None, tick_params=None,cmap='viridis',mat_file_name='micro_doppler_signature_data.mat'):
        """
        Plot the micro-Doppler signature.

        Parameters:
        velocity (np.ndarray): Velocity axis data.
        t (np.ndarray): Time axis data.
        micro_doppler_signature (np.ndarray): Micro-Doppler signature data.
        fig_name (str): File name to save the figure (optional).
        axis_labels (dict): Custom axis labels (optional).
        tick_params (dict): Custom tick parameters (optional).
        cmap (str): Color map for the plot (optional).
        """
        fig, ax = plt.subplots(figsize=(6, 4), dpi=120)

        # Customize axes and labels if provided
        if axis_labels:
            ax.set_xlabel(axis_labels.get('xlabel', 'Time'), fontsize=24)
            ax.set_ylabel(axis_labels.get('ylabel', 'Velocity (m/s)'), fontsize=24)
        if tick_params:
            ax.tick_params(labelsize=tick_params.get('labelsize', 24))

        # if velocity and time: #### fix this
        #     # Display the micro-Doppler signature
        #     extent = [time.min(), time.max(), velocity.min(), velocity.max()]
        #ax.imshow(micro_doppler_signature, cmap=cmap, aspect='auto', extent=extent)
        ax.imshow(micro_doppler_signature, cmap=cmap, aspect='auto')

        fig.tight_layout()

        # Optionally save the figure
        if fig_name:
            fig.savefig(fig_name, format='png', dpi=600, bbox_inches='tight', pad_inches=0.2, transparent=False)

        if mat_file_name:
           sio.savemat(mat_file_name, {'micro_doppler_signature': micro_doppler_signature})    

        plt.show()

    def plot_single_rd_frame(self, block_rd, frame_idx, fig_name='', axis_labels=None, tick_params=None, tick_values=None, cmap='viridis', vmax_multiplier=0.7):
        """
        Plot a single frame from an RD block.

        Parameters:
        block_rd (np.ndarray): The RD block data.
        frame_idx (int): Index of the frame to plot.
        fig_name (str): File name to save the figure (optional).
        axis_labels (dict): Custom axis labels (optional).
        tick_params (dict): Custom tick parameters (optional).
        tick_values (dict): Custom tick values and labels (optional).
        cmap (str): Color map for the plot (optional).
        vmax_multiplier (float): Multiplier to adjust the max value for color scale (optional).
        """
        channel = 0
        block_rd_abs = np.abs(block_rd[:,:,:,channel])
        fig, ax = plt.subplots(figsize=(6, 4), dpi=120)

        # Customize axes and labels if provided
        if axis_labels:
            ax.set_xlabel(axis_labels.get('xlabel', 'Velocity (m/s)'), fontsize=24)
            ax.set_ylabel(axis_labels.get('ylabel', 'Range (m)'), fontsize=24)
        if tick_params:
            ax.tick_params(labelsize=tick_params.get('labelsize', 24))

        # Custom tick values and labels
        if tick_values:
            ax.set_xticks(tick_values.get('xticks', [0, block_rd_abs.shape[2] // 2, block_rd_abs.shape[2] - 1]))
            ax.set_xticklabels(tick_values.get('xticklabels', ['1.23', '0', '-1.23']))
            ax.set_yticks(tick_values.get('yticks', [0, block_rd_abs.shape[1] - 1]))
            ax.set_yticklabels(tick_values.get('yticklabels', ['0.5', '0.2']))

        # Find the global minimum and maximum values for color scaling
        vmin = np.min(block_rd_abs)
        vmax = np.max(block_rd_abs) * vmax_multiplier

        # Plot the selected frame
        frame_data = block_rd_abs[frame_idx, :, :]
        ax.imshow(np.flip(frame_data, axis=1), cmap=cmap, aspect='auto', vmin=vmin, vmax=vmax)

        fig.tight_layout()

        # Optionally save the figure
        if fig_name:
            fig.savefig(fig_name, format='pdf', dpi=600, bbox_inches='tight', pad_inches=0.2, transparent=False)

        plt.show()

    def plot_rangeDoppler_block(self, block_rd, fig_name='RD_test', interval=80, axis_labels=None, tick_params=None, tick_values=None, cmap='viridis', vmax_multiplier=0.7,mat_file_name='RD_test_data.mat'):
        """
        Animate the Range-Doppler block.

        Parameters:
        block_rd (np.ndarray): The RD block data.
        fig_name (str): File name to save the animation (optional).
        interval (int): Time interval between frames in the animation (optional).
        axis_labels (dict): Custom axis labels (optional).
        tick_params (dict): Custom tick parameters (optional).
        tick_values (dict): Custom tick values and labels (optional).
        cmap (str): Color map for the animation (optional).
        vmax_multiplier (float): Multiplier to adjust the max value for color scale (optional).
        """
        block_rd = np.abs(block_rd)

        fig, ax = plt.subplots(figsize=(8, 8), dpi=120)

        # Customize axes and labels if provided
        if axis_labels:
            ax.set_xlabel(axis_labels.get('xlabel', 'Velocity (m/s)'), fontsize=24)
            ax.set_ylabel(axis_labels.get('ylabel', 'Range (m)'), fontsize=24)
        if tick_params:
            ax.tick_params(labelsize=tick_params.get('labelsize', 24))

        # Custom tick values and labels
        if tick_values:
            ax.set_xticks(tick_values.get('xticks', [0, block_rd.shape[2] // 2, block_rd.shape[2] - 1]))
            ax.set_xticklabels(tick_values.get('xticklabels', ['1.23', '0', '-1.23']))
            ax.set_yticks(tick_values.get('yticks', [0, block_rd.shape[1] - 1]))
            ax.set_yticklabels(tick_values.get('yticklabels', ['0.5', '0.2']))

        # Find the global minimum and maximum values for color scaling
        vmin = np.min(block_rd)
        vmax = np.max(block_rd) * vmax_multiplier

        # Initial frame setup
        img = ax.imshow(np.zeros_like(block_rd[0, :, :]), cmap=cmap, aspect='auto', vmin=vmin, vmax=vmax)

        def update(frame):
            # Update the data for the new frame
            img.set_data(np.flip(block_rd[frame, :, :], axis=1))
            return img,

        # Create the animation
        ani = animation.FuncAnimation(fig, update, frames=range(block_rd.shape[0]), blit=True, interval=interval)

        # Optionally save the animation
        if fig_name:
            ani.save(fig_name + '.mp4', writer='ffmpeg')
            print("Range-Doppler video saved. ")
        
        if mat_file_name:
           sio.savemat(mat_file_name, {'RD_test': block_rd})
        #plt.show()